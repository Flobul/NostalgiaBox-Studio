"""Opt-in local TV features. Hardware controls remain in the TV main loop."""

from __future__ import annotations

import json
import logging
import math
import re
from dataclasses import replace
from datetime import datetime
from .actions import Action, InputEvent
import os
import tempfile
import time
import threading
import stat
from concurrent.futures import Future
from pathlib import Path

log = logging.getLogger(__name__)


def atomic(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as fp:
        try:
            fp.write(data)
            fp.flush()
            os.fsync(fp.fileno())
            fp.close()
            os.replace(fp.name, path)
        finally:
            Path(fp.name).unlink(missing_ok=True)


def read_json(path):
    try:
        data = json.loads(path.read_bytes())
        if isinstance(data, dict):
            return data
    except (OSError, ValueError, RecursionError):
        pass
    return {}


from .extensions import Extensions


class LocalTV(Extensions):
    def __init__(self, app, folder):
        self.app = app
        self.started = app._clock()
        self.folder = Path(folder)
        self.file = self.folder / "resume.json"
        self.positions = {}
        self.next_save = app._clock() + 15
        self.next_backup = app._clock() + 60
        self.previous = None
        self.settings = self.folder / "settings.json"
        self.revision = 0
        self.schedule = []
        self.seen = set()
        self.last_minute = None
        self.pending_episode = None
        self.bus = None
        self.upcoming = {}
        self.preview = self.warm = None
        self.studio = None
        if getattr(app, "media_index", None) is not None:
            from .studio import Studio

            self.studio = Studio(self)
        self.sample_after = 0
        self.watching = self.position = None
        self.since = 0
        self.retry = False
        from .pairing import Pairing
        self.pairing = Pairing(self)
        if self.studio:
            from .portable import recover
            recover(self.folder)
            self.portable_preview = None
        self.init_extensions()
        self.station = None
        if self.studio:
            from .station import Station
            self.station = Station(self)

    def backup(self):
        path = os.environ.get("NBX_CONFIG_BACKUP")
        if not path:
            return
        folder = self.folder / "backups"
        try:
            original = Path(path)
            if (
                original.is_symlink()
                or not original.is_file()
                or original.stat().st_size > 1048576
            ):
                return
            data = original.read_bytes()
            snapshots = sorted(
                f
                for f in folder.glob("config-*.yaml")
                if re.fullmatch(r"config-[0-9]+[.]yaml", f.name)
            )
            if not data or (snapshots and snapshots[-1].read_bytes() == data):
                return
            atomic(folder / f"config-{time.time_ns()}.yaml", data)
            for f in snapshots[:-4]:
                f.unlink(missing_ok=True)
        except OSError:
            log.warning("cannot save config snapshot", exc_info=True)

    def start(self):
        self.backup()
        app = self.app
        if os.environ.get("NBX_SOCKET"):
            from .local_bus import Bus

            try:
                self.bus = Bus(os.environ["NBX_SOCKET"], os.environ.get("NBX_GROUP"))
            except (OSError, KeyError):
                log.exception("control unavailable; keeping IR operation")
        if self.studio:
            self.studio.load()
            self.station.configure()
            self.station.restore_grid()
            self.voice.sync()
        else:
            for f in (self.settings, self.folder / "settings.previous.json"):
                data = read_json(f)
                if data and self._settings(data, loading=True) == 200:
                    break
        if app.config.tune_in == "resume":
            data = read_json(self.file)
            # A committed edit may outlive its resume write. A saved path can
            # still be valid but refer to the former order of the playlist.
            if self.studio and data.get("revision", 0) != self.revision:
                return
            saved = data.get("positions")
            for ch in app.lineup:
                item = saved.get(str(ch.number)) if isinstance(saved, dict) else None
                if not isinstance(item, list) or len(item) != 2:
                    continue
                path, pos = item
                if (
                    isinstance(path, str)
                    and Path(path) in ch.episodes
                    and type(pos) in (int, float)
                    and 0 <= pos <= 604800
                ):
                    ch.remember(Path(path), pos)
                    self.positions[str(ch.number)] = item
            last = data.get("last")
            if (
                type(last) is int
                and str(last) in self.positions
                and (not self.studio or self.studio.options["remember_last"])
            ):
                app.lineup.select_number(last)

    def save(self):
        app = self.app
        if app.config.tune_in != "resume" or app._switch_deadline is not None:
            return
        if not app.standby and not app.powered_off:
            app._remember_position()
        for ch in app.lineup:
            if ch._resume_path is not None and math.isfinite(ch._resume_position):
                self.positions[str(ch.number)] = [
                    str(ch._resume_path),
                    ch._resume_position,
                ]
        versioned = self.studio is not None and self.revision > 0
        if not self.positions and not (versioned and self.studio.index):
            return
        snapshot = {"last": app.lineup.current.number, "positions": self.positions}
        if versioned:
            snapshot["revision"] = self.revision
        payload = json.dumps(snapshot).encode()
        if payload != self.previous:
            try:
                atomic(self.file, payload)
                self.previous = payload
            except OSError:
                log.warning("cannot save resume state", exc_info=True)
                return False

    @staticmethod
    def _warm(path, root, future):
        # One bounded background read. Only regular files in this channel;
        # discard bytes immediately, leaving read-ahead to the OS page cache.
        total = 0
        try:
            if not path.resolve().is_relative_to(root.resolve()):
                return
            fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
            with os.fdopen(fd, "rb", buffering=0) as f:
                if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                    return
                for _ in range(16):
                    block = f.read(256 * 1024)
                    if not block:
                        break
                    total += len(block)
        except (OSError, RuntimeError, ValueError):
            log.info("next episode not yet readable")
        finally:
            future.set_result(total)

    def advance(self):
        self.watching = None
        if self.studio and self.studio.release_finished():
            return self.app.lineup.current.tune_in()
        channel = self.app.lineup.current
        return self.upcoming.pop(channel.number, None) or channel.advance()

    def monitor(self, now):
        app = self.app
        if self.tv.in_break or app.standby or not app._playing_path or app._switch_deadline is not None:
            self.watching = None
            return
        ch = app.lineup.current
        key = (ch.number, app._playing_path)
        pos = app.player.get_time_pos()
        if type(pos) not in (int,float) or not 0<=pos<1e12:
            pos=None
        if self.studio and pos and pos >= 2:
            self.studio.observe(ch, app._playing_path)
        if key != self.watching or getattr(app.player, "is_paused", lambda: False)() or (self.station and self.station.paused):
            self.watching, self.position, self.since, self.retry = key, pos, now, False
        elif pos is not None and (
            self.position is None or abs(pos - self.position) > 0.25
        ):
            self.position, self.since, self.retry = pos, now, False
        elif now - self.since >= (
            self.studio.options["watchdog"] if self.studio else 45
        ):
            # Never reboot the device. Retry the current stream once, then skip.
            self.since = now
            if not self.retry:
                self.retry = True
                log.warning("playback stalled: retry channel %s", ch.number)
                app.player.play(app._playing_path, start=self.position or 0.0)
            else:
                log.warning("playback stalled: advance channel %s", ch.number)
                app._advance_current()
            return
        if (
            pos is not None
            and (not self.studio or self.studio.options["preload"])
            and pos >= 2
            and ch.tune_in_mode == "resume"
            and len(ch.episodes) > 1
            and ch.number not in self.upcoming
            and (not self.warm or self.warm.done())
        ):
            self.preview = ch.advance()
            if self.preview:
                self.upcoming[ch.number] = self.preview
                self.warm = Future()
                threading.Thread(
                    target=self._warm,
                    daemon=True,
                    args=(self.preview.path, ch.config.path, self.warm),
                ).start()

    def tick(self, now):
        if self.studio:
            self.pairing.tick(now)
            self.tv.tick(now)
            self.station.draw_badge()
            self.voice.tick()
            self.studio.poll()
        if self.bus:
            self.bus.dispatch(self)
        if self.pending_episode is not None:
            self._deliver_episode(now)
        if now >= self.sample_after:
            self.sample_after = now + 1
            if self.station:
                self.station.sample(now)
            self.monitor(now)
            self.daily(datetime.now())
        if now >= self.next_backup:
            self.next_backup = now + 60
            self.backup()
        if now >= self.next_save:
            self.next_save = now + (
                self.studio.options["save_interval"] if self.studio else 15
            )
            self.save()

    def _settings(self, data, loading=False):
        if set(data) != {"channels", "schedule", "revision"}:
            return 400
        channels, schedule, rev = data["channels"], data["schedule"], data["revision"]
        lineup = self.app.lineup
        if (
            type(rev) is not int
            or rev < 0
            or type(channels) is not list
            or len(channels) != len(lineup)
            or type(schedule) is not list
            or len(schedule) > 24
        ):
            return 400
        if not loading and rev != self.revision:
            return 409
        names = {}
        for row in channels:
            if not isinstance(row, dict) or set(row) != {"number", "name"}:
                return 400
            n, name = row["number"], row["name"]
            if (
                type(n) is not int
                or not lineup.has_number(n)
                or n in names
                or not isinstance(name, str)
                or not name.strip()
                or len(name) > 36
                or not name.isprintable()
                or any(c in name for c in "{}\\")
            ):
                return 400
            names[n] = name.strip()
        times = set()
        for r in schedule:
            if (
                not isinstance(r, dict)
                or set(r) != {"time", "channel"}
                or type(r["channel"]) is not int
                or not lineup.has_number(r["channel"])
                or not isinstance(r["time"], str)
                or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", r["time"])
                or r["time"] in times
            ):
                return 400
            times.add(r["time"])
        rows = sorted(schedule, key=lambda x: x["time"])
        if not loading:
            rev += 1
            new = dict(revision=rev, channels=channels, schedule=rows)
            try:
                old = dict(
                    revision=self.revision,
                    channels=self.channels(),
                    schedule=self.schedule,
                )
                atomic(self.folder / "settings.previous.json", json.dumps(old).encode())
                atomic(self.settings, json.dumps(new).encode())
            except OSError:
                log.warning("settings not saved", exc_info=True)
                return 503
        for ch in lineup:
            ch.config = replace(ch.config, name=names[ch.number])
        self.schedule = rows
        self.revision = rev
        return 200

    def _deliver_episode(self, now):
        item, limit = self.pending_episode
        if self.app.standby or now > limit or item not in self.schedule:
            self.pending_episode = None
        elif self.app._switch_deadline is None:
            self.pending_episode = None
            self.studio.play(item["channel"], item["episode"])

    def daily(self, wall):
        key = wall.strftime("%Y-%m-%d %H:%M")
        if key == self.last_minute:
            return
        self.last_minute = key
        self.seen = {k for k in self.seen if k[:10] == key[:10]}
        if key in self.seen:
            return
        for item in self.schedule:
            if item["time"] == key[-5:] and wall.isoweekday() in item.get(
                "days", range(1, 8)
            ):
                if not self.app.standby:
                    if self.studio and item.get("episode"):
                        # Retain this slot until the current switch finishes,
                        # even if the minute rolls over during the transition.
                        deadline = self.app._switch_deadline
                        if deadline is None:
                            self.studio.play(item["channel"], item["episode"])
                        else:
                            self.pending_episode = (item, deadline + 2.0)
                    else:
                        self.app.select_channel_number(item["channel"])
                self.seen.add(key)
                break

    def channels(self):
        return [{"number": c.number, "name": c.name} for c in self.app.lineup]

    def _intro(self):
        a = self.app
        if (not self.station or not self.station.v['controls'] or a.standby or self.retry
                or self.tv.in_break or self.pairing.active or a._switch_deadline is not None
                or a._playing_path not in a.lineup.current.episodes):
            return None
        media = self.studio.media
        key = media.paths.get(a._playing_path)
        interval = media.intro(key) if key and key not in media.inactive else None
        if interval:
            start, end = interval
            position = a.player.get_time_pos()
            duration = self.station.duration() or media.inspection.get(key).get('duration', 0)
            if position is not None and start <= position < end < duration:
                return key, end
        return None

    def state(self):
        a = self.app
        intro = self._intro()
        status = (
            "standby"
            if a.standby
            else "switching"
            if a._switch_deadline is not None
            else "waiting"
            if not a._playing_path or self.position is None or self.retry
            else "playing"
        )
        return dict(
            channel=a.lineup.current.number,
            channels=self.channels(),
            volume=a.volume,
            muted=a.muted,
            standby=a.standby,
            status=status,
            **({'intro':intro[0]} if intro else {}),
            **({'remaining':self.station.allowance()} if self.station and self.station.v['budget'] else {}),
            **({'paused':bool(self.station.paused)} if self.station and self.station.v['controls'] else {}),
            schedule=self.schedule,
            revision=self.revision,
        )

    def _command(self, d):
        act = d.get("action")
        a = self.app
        if type(act) is not str:
            return 400
        if a.standby and act != "standby":
            return 409
        if act in ("channel", "volume"):
            v = d.get("value")
            if set(d) != {"action", "value"} or type(v) is not int:
                return 400
            if act == "channel" and a.lineup.has_number(v):
                a.select_channel_number(v)
            elif act == "volume" and 0 <= v <= 100:
                # Never invoke the IR-only 'volume below zero' power action.
                a._set_volume(v, unmute=True)
            else:
                return 400
        else:
            allowed = {
                "up": Action.CHANNEL_UP,
                "down": Action.CHANNEL_DOWN,
                "mute": Action.MUTE,
                "info": Action.INFO,
                "last": Action.LAST_CHANNEL,
                "standby": Action.POWER,
            }
            if act not in allowed or set(d) != {"action"}:
                return 400
            a.handle_event(InputEvent(allowed[act]))
        return 200

    def request(self, route, body):
        code = 400
        if isinstance(body, dict):
            if self.studio and route in ("sessions", "revoke", "authenticate"):
                return self.pairing.sessions.request(route, body)
            if self.studio and route == "display-code":
                return self.pairing.display_code(body)
            if self.studio and route == "pair":
                return self.pairing.exchange(body)
            if self.pairing.active and route == "tv":
                return 409, {}
            if body and route in ('ir', 'command', 'tv', 'episode', 'update', 'restore', 'mix'):
                self.ir_power.cancel()
            if self.studio and route in ("ir","features","mix","capture","tv"):
                return self.extension(route,body)
            if self.station and route == 'station':
                try:
                    return self.station.request(body)
                except OSError:
                    return 503, {}
            if self.studio and route == 'enrichment':
                return self.studio.media.enrichment(body)
            if self.studio and route == "media":
                if body.get('op') == 'preview_rule':
                    return self.studio.preview_rule(body)
                if body.get('op') == 'skip_intro':
                    intro = self._intro()
                    if not intro or body != {'op':'skip_intro', 'id':intro[0]}:
                        return 409, {}
                    self.ir_power.cancel()
                    try:
                        paused = self.station.paused
                        self.app.player.seek(intro[1])
                        if paused:
                            self.station.pause(True)
                    except (OSError, RuntimeError):
                        return 503, {}
                    return 200, self.state()
                return self.studio.media.request(body)
            if self.studio and route == 'explore':
                from .explorer import request
                return request(self.studio, body)
            if self.studio and route == 'storage':
                from .source_access import request
                return request(self.studio, body)
            if self.studio and route == "rescan" and not body:
                return self.studio.rescan()
            if self.studio and route == "portable":
                from .portable import request
                return request(self, body)
            if self.studio and route == "update":
                return self.studio.apply(body)
            if self.studio and route == "restore":
                return self.studio.restore(body)
            if (
                self.studio
                and route == "episode"
                and set(body) == {"channel", "episode"}
            ):
                result = self.studio.play(body["channel"], body["episode"])
                return result, self.state() if result == 200 else {}
            if route == "studio" and not body and self.studio:
                return 200, self.studio.view()
            if route == "information" and not body:
                from .station_info import snapshot

                return 200, snapshot(self)
            if route == "settings":
                if self.studio:
                    # Reject stale editors instead of silently erasing weekdays or playlists.
                    return 409, {}
                code = self._settings(body)
            elif route == "command":
                code = self._command(body)
            elif route == "state" and not body:
                code = 200
        return (code, self.state() if code == 200 else {})

    def close(self):
        self.ir_power.cancel()
        self.pairing.cancel()
        self.save()
        if self.station:
            self.station.clear_badge()
            try:
                self.station.flush()
            except OSError:
                log.warning("cannot save local station state", exc_info=True)
        self.voice.close()
        self.tv.close()
        if self.bus:
            self.bus.close()