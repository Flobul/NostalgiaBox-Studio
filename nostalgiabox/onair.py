"""Studio playout. All decisions run on the TV loop, from the in-memory catalogue."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import islice
from pathlib import Path

from . import planning, source_access
from .channel import PlayRequest


@dataclass(frozen=True)
class LivePoint:
    number: int
    path: Path
    position: float
    clock: float
    wall: datetime
    insert: bool


class OnAir:
    def __init__(self, local):
        self.local, self.a, self.s = local, local.app, local.studio
        self.active = None
        self.insert = False
        self.starts = set()
        self.trailers = set()
        self.trailer = None
        self.deferred = None
        self.wall = None
        self.point = None

    @property
    def replaying(self):
        return self.point is not None

    def now(self):
        if self.wall is None:
            return datetime.now()
        return self.wall + timedelta(seconds=self.a._clock() - self.sample_time)

    def cancel(self):
        self.point = None
        self.local.pending_episode = None
        self.trailer = None
        self.deferred = None
        self.active = None
        self.insert = False

    def allowed(self):
        return not (self.a.standby or self.a.powered_off or self.local.pairing.active
                    or not self.local.station.allowed() or source_access.locked())

    def resolve(self, number, key):
        media = self.s.media
        if key not in media.entries or key in media.inactive:
            return None
        ch = next((ch for ch in self.a.lineup if ch.number == number), None)
        if ch:
            return next((p for p in ch.episodes if media.paths.get(p) == key), None)

    def play_insert(self, number, path, position=0):
        # An insert does not consume a shuffle draw, change a bookmark or
        # re-anchor a broadcast schedule (unlike an explicit Studio.play).
        a = self.a
        a._remember_position()
        self.local.tv.cancel()
        if number != a.lineup.current.number:
            a._last_channel_number = a.lineup.current.number
            a.lineup.select_number(number)
        self.insert = True
        self.local.station.logged = None
        self.local.watching = self.local.station.last = None
        self.local.station.pause_bar(False)
        a._playing_path = path
        a._arm_stall(path)
        a.player.play(path, start=position)
        a._apply_output_volume()
        a._show_info()

    def replay(self, number, key):
        station = self.local.station
        a = self.a
        if (not station.v['history'] or (number, key) not in station.airings
                or not self.allowed() or self.local.tv.in_break or self.trailer
                or a._switch_deadline is not None or not a._playing_path):
            return 409
        path = self.resolve(number, key)
        if not path:
            return 409
        if not self.point:
            pos = a.player.get_time_pos()
            if type(pos) not in (int, float) or not 0 <= pos < 1e12:
                pos = 0
            self.point = LivePoint(a.lineup.current.number, a._playing_path, pos,
                                   a._clock(), self.now(), self.insert)
        self.local.ir_power.cancel()
        self.play_insert(number, path)
        return 200

    def live(self):
        a, point = self.a, self.point
        if not point or not self.allowed() or a._switch_deadline is not None:
            return 409
        self.local.ir_power.cancel()
        # A request or EOF can land just before the next one-second sample.
        wall = self.now()
        self.daily(wall)
        self.point = None
        slot, self.deferred = self.deferred, None
        if slot and slot[2] in self.local.schedule:
            elapsed = max(0, (wall - slot[0]).total_seconds())
            if (not slot[1] or wall < slot[1]) and self.start(slot, elapsed):
                return 200
            if a.lineup.select_number(slot[2]['channel']):
                a.tune_current(show_static=False)
                return 200
        ch = a.lineup.select_number(point.number)
        if (not ch or point.path not in ch.episodes
                or self.active and (wall >= self.active[1] or self.active[2] not in self.local.schedule)):
            a.tune_current(show_static=False)
            return 200
        pos = point.position + max(0, a._clock() - point.clock)
        if point.insert:
            self.play_insert(point.number, point.path, pos)
        elif ch.tune_in_mode == 'broadcast':
            active = self.active
            a.tune_current(show_static=False)
            self.active = active
        else:
            self.advance_to(ch, point.path, pos)
        return 200

    def advance_to(self, ch, path, pos):
        # Consume only elapsed draws, including the already reserved one.
        # Bound work even for a long replay over a channel of short clips.
        for _ in range(120):
            duration = self.duration(path)
            if not duration or pos < duration:
                break
            following = self.local.upcoming.pop(ch.number, None) or ch.advance()
            path, pos = following.path, pos - duration + following.start
            ch.mark_playing(path)
        else:
            pos = 0
        ch.remember(path, pos)
        self.a._play_request(PlayRequest(path, pos), continuation=True)
        self.a._show_info()

    def duration(self, path):
        value = self.s.air_times.get(path)
        key = self.s.media.paths.get(path)
        if not value and key:
            value = self.s.media.inspection.get(key).get('duration')
        return value if type(value) in (float, int) and 0 < value <= 604800 else 0

    def fill_plan(self):
        if not self.active or not self.active[2].get('fill'):
            return None
        remaining = (self.active[1] - self.now()).total_seconds()
        if not 0 < remaining <= 300:
            return None
        station = self.local.station
        rule = station.rule(self.a.lineup.current)
        if (rule['suppress'] and not rule['breaks']) or not self.allowed():
            return [], 0
        # A slot can opt into filling independently of regular intermissions.
        # Honour a configured folder, count and maximum; never probe files.
        window = min(remaining, rule['maximum']) if rule['breaks'] else remaining
        limit = rule['count'] if rule['breaks'] else 12
        pool = [(self.duration(p), p) for p in islice(station.clips.values(), 512)
                if not rule['folder'] or p.parent == station.folders.get(rule['folder'])]
        clips, left = [], window
        for duration, path in sorted(pool, reverse=True):
            if 0 < duration <= left:
                clips.append(path)
                left -= duration
                if len(clips) == limit or not left:
                    break
        return clips, window

    def preview(self, slot, wall):
        start, _, row = slot
        if ('trailer' not in row or start in self.trailers or start in self.starts
                or self.a._switch_deadline is not None or self.local.tv.in_break):
            return False
        path = self.resolve(row['channel'], row['trailer'])
        if not path:
            return False
        # A one-second sample may land just after the ideal frame. Don't
        # interrupt another programme for the tail of a missed trailer.
        late = self.duration(path) - (start - wall).total_seconds()
        if not 0 <= late < 2:
            return False
        self.trailers.add(start)
        if not self.allowed() or self.local.station.paused:
            return False
        self.play_insert(row['channel'], path, late)
        self.trailer = slot
        return True

    def start(self, slot, position=0):
        start, end, row = slot
        number, episode = row['channel'], row.get('episode')
        if episode:
            path = self.resolve(number, episode)
            if not path:
                return False
            if end:
                self.play_insert(number, path, position)
            elif self.s.play(number, episode, position) != 200:
                return False
        elif number == self.a.lineup.current.number and (self.insert or self.local.tv.in_break):
            self.a.tune_current(show_static=False)
        elif not self.a.select_channel_number(number):
            return False
        self.deferred = None
        self.trailer = None
        self.active = slot if end else None
        return True

    def deliver(self, now):
        slot, limit = self.local.pending_episode
        if (now > limit or slot[2] not in self.local.schedule or not self.allowed()
                or slot[1] and self.now() >= slot[1]):
            self.local.pending_episode = None
        elif self.a._switch_deadline is None:
            self.local.pending_episode = None
            self.start(slot)

    def ended(self):
        if self.replaying:
            return self.live() == 200
        if self.trailer or self.active and self.now() >= self.active[1]:
            return self.daily(self.now(), ended=True)
        return False

    def daily(self, wall, ended=False):
        self.wall, self.sample_time = wall, self.a._clock()
        if not self.local.schedule and not self.active and not self.trailer:
            return
        first = wall.date() - timedelta(days=1)
        self.starts = {t for t in self.starts if t.date() >= first}
        self.trailers = {t for t in self.trailers if t.date() >= first}
        slots = planning.occurrences(self.local.schedule, first, 3)
        minute = wall.replace(second=0, microsecond=0)
        expired = self.active and wall >= self.active[1]
        due = next((slot for slot in reversed(slots) if slot[0] <= wall and
                    (slot[0] == minute or slot[1] and wall < slot[1]
                     or self.point and slot[0] > self.point.wall
                     or expired and slot[0] >= self.active[1])), None)
        if due and due[0] not in self.starts:
            self.starts.add(due[0])
            self.deferred = due if self.allowed() else None
        if self.replaying:
            return False
        if (expired and not ended and self.active in slots and not self.local.tv.in_break
                and self.active[2].get('overrun') == 'finish'):
            return False
        if self.deferred:
            slot, self.deferred = self.deferred, None
            if slot in slots and (not slot[1] or wall < slot[1]) and self.allowed():
                deadline = self.a._switch_deadline
                if deadline is not None:
                    self.local.pending_episode = (slot, deadline + 2.0)
                    return False
                if self.start(slot):
                    return True
        if (self.active and (expired or self.active not in slots)
                or self.trailer and (ended or wall >= self.trailer[0] or self.trailer not in slots)):
            if ended and self.active and not self.insert and not self.trailer:
                # A normal channel already owns this episode. Let the caller
                # advance once (or finish an interlude) instead of retuning it.
                self.active = None
                return False
            if self.allowed() and self.a._switch_deadline is None:
                self.a.tune_current(show_static=False)
                return True
        if not self.active and not self.trailer:
            following = next((slot for slot in slots if slot[0] > wall), None)
            if following:
                return self.preview(following, wall)
        return False
