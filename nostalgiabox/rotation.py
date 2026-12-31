"""Optional channel rotations. A numbered lap always contains every file once."""
from __future__ import annotations

import math
import random
import re
from collections import defaultdict, deque
from copy import copy

from .channel import BroadcastSchedule, PlayRequest, natural_sort_key
from .probe import DEFAULT_EPISODE_SECONDS
from .playlist import ShuffleBag

MODES = ("legacy", "sequential", "renew", "balanced", "blocks", "chronological", "antirepeat")

_SEASON = re.compile(r"(?:saison|season|s)[ ._-]*(\d{1,3})", re.I)
_EPISODE = re.compile(r"(?:s(\d{1,3})[ ._-]*e|(\d{1,3})x)(\d{1,4})", re.I)
_NUMBER = re.compile(r"(?:episode|ep|e)?[ ._-]*(\d{1,4})", re.I)


def _keys(path):
    """Group season folders together; support flat mixed SxxExx libraries too."""
    folder = path.parent
    season = _SEASON.fullmatch(folder.name)
    if season:
        folder = folder.parent
    tag = _EPISODE.search(path.stem)
    if tag:
        prefix = path.stem[:tag.start()].strip(" ._-")
        if prefix and not season:
            folder = folder / prefix
        number = int(tag[1] or tag[2]), int(tag[3])
    else:
        ep = _NUMBER.match(path.stem)
        number = int(season[1]) if season else 1, int(ep[1]) if ep else -1
    return natural_sort_key(str(folder)), number, natural_sort_key(str(path))


def _series_order(paths, mode, block):
    ordered = sorted((_keys(path), path) for path in paths)
    if mode == "sequential":
        return [path for _, path in ordered]
    if mode == "chronological":
        # Rank untagged files naturally within each show and season. Tagged
        # files retain their episode numbers even when episodes are missing.
        ranks = defaultdict(int)
        timeline = []
        for (series, (season, episode), name), path in ordered:
            if episode < 0:
                ranks[series, season] += 1
                episode = ranks[series, season]
            timeline.append((season, episode, series, name, path))
        return [row[-1] for row in sorted(timeline)]

    groups = defaultdict(deque)
    for (series, _, _), path in ordered:
        groups[series].append(path)
    pending = deque(groups.values())
    result = []
    size = block if mode == "blocks" else 1
    while pending:
        group = pending.popleft()
        result.extend(group.popleft() for _ in range(min(size, len(group))))
        if group:
            pending.append(group)
    return result


def configure(channel, mode, block, avoid, seen):
    """Install a policy without consuming the channel's legacy shuffle stream."""
    if (mode not in MODES
            or type(block) is not int or not 1 <= block <= 10
            or type(avoid) is not int or not 0 <= avoid <= 50):
        raise ValueError("Invalid rotation options")
    if mode == "sequential":
        seen = ()  # Strict sequence takes precedence over viewing history.
    key = (mode, block, avoid, frozenset(seen)) if mode != "legacy" else None
    if key == channel._rotation_key:
        return
    channel._rotation_key = key
    channel._rotation = _Rotation(channel, *key) if key and channel.episodes else None
    channel._preview = None
    if channel._rotation is not None:
        channel._rotation.select(channel._on_air or channel._resume_path)
    channel._broadcast = None
    channel.broadcast_epoch = None


class _Rotation:
    def __init__(self, channel, mode, block, avoid, seen):
        self.seed = f"{channel.number}:{channel.config.path}:{mode}"
        self.base = list(channel.episodes)
        self.mode = mode
        if mode in ("sequential", "blocks", "balanced", "chronological"):
            self.base = _series_order(self.base, mode, block)
        else:
            random.Random(self.seed).shuffle(self.base)
        self.seen = seen.intersection(self.base)
        if self.seen:
            self.base.sort(key=self.seen.__contains__)
        self.width = max(1, len(self.base) - max(1, avoid))
        self.lap = 0
        self.order = self.cycle(0)
        self.index = -1

    def cycle(self, lap):
        # Reserve a different tail each lap. The previous tail is then known
        # without replaying all preceding laps, even far into a broadcast.
        if self.mode == "antirepeat":
            # Moving only inside a band of width n-gap bounds the displacement
            # between adjacent laps to n-gap-1. Thus even a random seek has
            # at least gap intervening files, without an unbounded history.
            if self.width == 1:
                return self.base
            rng = random.Random(f"{self.seed}:{lap}")
            paths = []
            for i in range(0, len(self.base), self.width):
                band = self.base[i:i + self.width]
                # Keep the unseen/seen partition even in a straddling band.
                cut = max(0, len(self.base) - len(self.seen) - i)
                for part in (band[:cut], band[cut:]):
                    if part:
                        tail = part.pop(lap % len(part))
                        rng.shuffle(part)
                        paths.extend(part)
                        paths.append(tail)
            return paths
        if self.mode != "renew":
            return self.base
        paths = self.base.copy()
        if len(paths) > 2:
            last = paths.pop(lap % len(paths))
            random.Random(f"{self.seed}:{lap}").shuffle(paths)
            if paths[0] == self.base[(lap - 1) % len(self.base)]:
                paths[0], paths[1] = paths[1], paths[0]
            paths.append(last)
            if self.seen:
                paths.sort(key=self.seen.__contains__)
        return paths

    def select(self, path):
        if path is not None and (self.index < 0 or self.order[self.index] != path):
            try:
                self.index = self.order.index(path)
            except ValueError:
                pass

    def next(self):
        self.index += 1
        if self.index == len(self.order):
            self.index = 0
            self.lap += 1
            self.order = self.cycle(self.lap)
        return self.order[self.index]


class RotationSchedule(BroadcastSchedule):
    """Seek by lap number, not by simulating all draws since the Unix epoch.

    Keep the same aligned episode/duration lists as BroadcastSchedule so
    Studio.observe can update the active duration and cycle in place.
    """

    def __init__(self, rotation, times):
        self.rotation = rotation
        self.lap = 0
        self._episodes = rotation.order
        self._epoch = 0.0
        self.current = None
        self.refresh(times)

    def refresh(self, times):
        # Other channels can have measured these files since the last tune.
        self._durations = [_duration(times, p)[0] for p in self._episodes]
        self._cycle = math.fsum(self._durations)

    def turn(self, lap):
        if lap != self.lap:
            times = dict(zip(self._episodes, self._durations))
            self._episodes = self.rotation.cycle(lap)
            self._durations = [times[p] for p in self._episodes]
            self.lap = lap

    def at(self, when):
        delta, elapsed = divmod(when - self._epoch, self._cycle)
        self.turn(self.lap + int(delta))
        # A newly measured episode length must affect this lap's remainder,
        # not retroactively change the millions of seconds before this lap.
        self._epoch = when - elapsed
        for path, duration in zip(self._episodes, self._durations):
            # A float epoch loses sub-microsecond precision. A guide boundary
            # rounded down must not briefly replay the previous file's tail.
            if elapsed < duration - 0.000002:
                self.current = path
                return PlayRequest(path, max(0.0, elapsed))
            elapsed -= duration
        self.turn(self.lap + 1)
        self._epoch = when
        self.current = self._episodes[0]
        return PlayRequest(self.current)

    def anchor(self, path, when):
        if self.current is None:
            self.at(when)
        super().anchor(path, when)
        self.current = path

    def following(self, previous, when):
        if self.current is None:
            # Policy changed during playback, before the first tune.
            self.at(when - self._durations[self._episodes.index(previous)])
        i = self._episodes.index(previous) + 1
        if i == len(self._episodes):
            self.turn(self.lap + 1)
            i = 0
        path = self._episodes[i]
        self.anchor(path, when)
        return PlayRequest(path)


def _broadcast_slots(ch, start, end, now, current, position, limit):
    ch._broadcast = copy(ch._broadcast)
    if ch._broadcast is None:
        origin = now - position if current is not None and ch._rotation is not None else now
        ch.tune_in(now=origin)
    schedule = ch._broadcast
    if isinstance(schedule, RotationSchedule):
        schedule.refresh(ch.air_times)
    overrun = None
    if current is not None and current in ch.episodes:
        i = schedule._episodes.index(current)
        if schedule._durations[i] <= position:
            # The real player trumps an expired estimate. Keep the extra
            # minute provisional and local to this forecast only.
            overrun = current
            schedule._durations = schedule._durations.copy()
            schedule._durations[i] = position + 60.0
            schedule._cycle = math.fsum(schedule._durations)
        schedule.anchor(current, now - position)
    first = schedule.at(start)
    i = schedule._episodes.index(first.path)
    t = float(start) - first.start
    result = []
    while t < end and len(result) < limit:
        if i == len(schedule._episodes):
            if isinstance(schedule, RotationSchedule):
                schedule.turn(schedule.lap + 1)
            i = 0
        path = schedule._episodes[i]
        stop = t + schedule._durations[i]
        estimated = path == overrun or _duration(ch.air_times, path)[1]
        result.append((path, t, stop, estimated))
        t = stop
        i += 1
    return result


def _preview(channel):
    # Only cursors, the shuffle queue and its RNG change during a preview.
    # Share immutable lap orders, media paths and the read-only duration cache.
    ch = copy(channel)
    ch._rotation = copy(channel._rotation)
    ch._rng = copy(channel._rng)
    if channel._bag is not None:
        ch._bag = copy(channel._bag)
        ch._bag._queue = channel._bag._queue.copy()
        ch._bag._rng = ch._rng
    if ch.air_times is None:
        ch.air_times = {}  # never probe media from the guide
    return ch


def sample(channel, mode, block, avoid, seen, limit=8):
    """Example lap, not a forecast of the playhead. Never advance the live bag."""
    if not channel.episodes:
        return []
    if mode != 'legacy':
        return _Rotation(channel, mode, block, avoid,
                         frozenset() if mode == 'sequential' else frozenset(seen)).order[:limit]
    if channel._in_order:
        return channel.episodes[:limit]
    ch = _preview(channel)
    ch._rotation = None
    if ch.tune_in_mode == 'broadcast':
        ch._broadcast = None
        ch.tune_in(now=0)
        return ch._broadcast._episodes[:limit]
    bag = ShuffleBag(ch.episodes, ch._rng)
    return [bag.next() for _ in range(min(limit, len(ch.episodes)))]


def _duration(times, path):
    value = times.get(path)
    if type(value) in (float, int) and value > 0 and math.isfinite(value):
        return max(1.0, float(value)), False
    return DEFAULT_EPISODE_SECONDS, True


def slots(channel, start, end, now, current, position, limit=120):
    """Return full slots intersecting [start, end), without consuming a draw."""
    if channel.is_empty or start >= end or limit <= 0:
        return []
    ch = _preview(channel)
    if ch.tune_in_mode == "broadcast":
        return _broadcast_slots(ch, start, end, now, current, position, limit)
    if current is not None and current in ch.episodes:
        ch.mark_playing(current)
        request = PlayRequest(current, position)
        t, offset = float(now) - position, 0.0
    else:
        request = ch.tune_in(now=now)
        t, offset = float(now), request.start
    pending = ch._preview
    result = []
    # Only legacy shuffle (variable offsets and RNG state) needs a speculative
    # draw budget. Other orders can jump complete laps at the first boundary.
    count = len(ch.episodes)
    can_skip = ch._rotation is not None or ch._in_order
    budget = 2 * count + 2 if can_skip else 86400
    for _ in range(budget + limit):
        if t >= end or len(result) >= limit:
            break
        duration, estimated = _duration(ch.air_times, request.path)
        stop = t + max(1.0, duration - offset)
        if t <= now and stop <= now:
            stop, estimated = now + 60.0, True
        if stop > start:
            result.append((request.path, t, stop, estimated))
        t = stop
        if pending is not None:
            request = pending
            pending = None
            ch.mark_playing(request.path)
        else:
            if can_skip and start - t >= count:
                cursor = ch._rotation.index if ch._rotation else ch._cursor
                if cursor == count - 1:
                    lap = math.fsum(_duration(ch.air_times, p)[0] for p in ch.episodes)
                    skipped = int((start - t) // lap)
                    t += skipped * lap
                    if ch._rotation:
                        ch._rotation.lap += skipped
                    can_skip = False
            request = ch.advance()
        offset = request.start
    return result
