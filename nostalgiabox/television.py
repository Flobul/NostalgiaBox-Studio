"""Optional TV controls, driven only from TVApp's main loop."""

from __future__ import annotations

import logging
import math
from typing import TYPE_CHECKING

from . import tv_osd as osd
from .actions import Action, InputEvent
from .identity import Identity
from .tv_menu import Menu
from .tv_i18n import tr
from .tv_picture import Picture

if TYPE_CHECKING:
    from .channel import PlayRequest

log = logging.getLogger(__name__)


class Television:
    def __init__(self, local):
        self.local = local
        self.app = local.app
        self._notice = None
        self._closed = False
        self._break_request = None
        self._clip_index = 0
        self._sequence = []
        self._custom = False
        self._filling = False
        self._bedtime = None
        self._picture = Picture(local)
        self._menu = Menu(self)
        self.identity = Identity(self)
        self._opening = False

    @property
    def page(self) -> osd.Page | None:
        """Immutable menu snapshot, including the actual highlighted path."""
        return self._menu.page

    def _enabled(self, feature):
        return not self._closed and self.local.features.get(feature, False)

    def handle(self, event: InputEvent) -> bool:
        if self._closed or self.app.standby:
            return False
        action = event.action
        if action == Action.CRT and self._enabled("crt_remote"):
            self._show("crt_remote", (tr("picture"), self._picture.cycle()))
            return True
        if action == Action.BEDTIME and self._enabled("bedtime"):
            self._toggle_bedtime()
            return True
        consumed = self._menu.handle(action)
        if not consumed and action in (Action.VOLUME_UP, Action.VOLUME_DOWN, Action.MUTE):
            self._hide()
        return consumed

    def _time_left(self):
        # A monotonic deadline remains effective on pause, missing media or
        # zapping. Only read mpv on this button press, never in the tick loop.
        player = self.app.player
        try:
            remaining = float(player._mpv.duration) - float(player.get_time_pos())
            if math.isfinite(remaining) and 0 < remaining <= 25 * 60:
                return remaining
        except Exception:  # no mpv, no timing info, or output being torn down
            pass
        return None

    def _toggle_bedtime(self):
        if self._bedtime is not None:
            self._bedtime = None
            self._show("bedtime", (tr("bedtime"), tr("cancelled")))
            return
        remaining = self._time_left()
        # Give the decoder time to report EOF instead of cutting the credits.
        delay = remaining + 5 if remaining is not None else 15 * 60
        self._bedtime = self.app._clock() + delay
        self._warning = delay
        message = tr("at_end") if remaining is not None else tr("within_15")
        self._show("bedtime", (tr("standby"), message), (tr("cancel"), tr("press_again")))

    def _sleep(self):
        self._bedtime = None
        if not self.app.standby:
            self.app._toggle_standby()
        self.cancel()

    def _check_bedtime(self, now):
        if not self._enabled("bedtime"):
            self._bedtime = None
        if self._bedtime is None:
            return
        remaining = self._bedtime - now
        if remaining <= 0:
            self._sleep()
            return
        for mark in (60, 300):
            if remaining <= mark < self._warning:
                self._warning = mark
                self._show("bedtime", (tr("standby"), tr("in_minutes", minutes=mark // 60)),
                           (tr("cancel"), tr("press_again")))
                break

    def _show(self, feature, first, second=None):
        self._menu.close()
        self.app.player.set_overlay(osd.NOTICE, osd.banner(first, second), osd.WIDTH, osd.HEIGHT)
        self._notice = (feature, self.app._clock() + 5)

    def _hide(self):
        if self._notice:
            self.app.player.clear_overlay(osd.NOTICE)
            self._notice = None

    def zap(self, *, info=False) -> None:
        if self.app.standby:
            return
        if self.identity.sync(self.app._clock(), zap=not info, info=info):
            return
        if not self._enabled("now_next"):
            return
        ch = self.app.lineup.current
        if self.in_break:
            current, following = tr("interlude"), self._break_request.path
        else:
            current, following = self._menu.label(self.app._playing_path), self.local.peek(ch)
        self._show("now_next", (tr("now"), current), (tr("next"), self._menu.label(following)))

    @property
    def in_break(self) -> bool:
        return self._break_request is not None

    @property
    def pending_path(self):
        return self._break_request.path if self.in_break else None

    @property
    def sleep_at_end(self):
        return self._bedtime is not None and self._enabled('bedtime')

    def opening(self, request):
        rule = self.identity.rule()
        if not rule or not rule['startup'] or self.app.standby or self._closed:
            return False
        clip = self.local.station.openings.get(rule['startup'])
        if not clip:
            return False
        self._sequence = []
        self._custom = self._filling = False
        self._opening = self._begin(request, clip, 15)
        return self._opening

    def intercept(self, request: PlayRequest | None) -> bool:
        """Natural EOF only. Never advance the channel a second time."""
        if self.app.standby or self.in_break:
            return False
        if self.sleep_at_end:
            self._sleep()
            # Standby may have saved the final frame. Resume at the next
            # episode on wake, not at the credits or a discarded interlude.
            ch = self.app.lineup.current
            if request is not None and getattr(ch, "tune_in_mode", None) == "resume":
                ch.remember(request.path, request.start)
            return True
        if request is None or not self.local.break_clips:
            return False
        station = getattr(self.local,'station',None)
        air = getattr(self.local, 'onair', None)
        plan = air.fill_plan() if air else None
        self._filling = plan is not None
        if plan is None and station:
            plan = station.break_plan(self.app.lineup.current)
        self._custom = plan is not None
        if plan is not None:
            clips, timeout = plan
            if not clips:
                return False
            clip, *self._sequence = clips
        else:
            if not self._enabled('intermissions'):
                return False
            clips = self.local.break_clips
            clip = clips[self._clip_index % len(clips)]
            self._clip_index += 1
            self._sequence, timeout = [],300
        return self._begin(request, clip, timeout)

    def _begin(self, request, clip, timeout):
        self._break_request = request
        self._break_channel = self.app.lineup.current.number
        self._break_until = self.app._clock() + timeout  # watchdog is off during an interlude
        self._hide()
        try:
            self._clip, self._clip_started = clip, self.app._clock()
            self.app.player.play(clip)
        except Exception:
            self._break_request = None
            log.warning("Skipping unavailable interlude", exc_info=True)
            return False
        return True

    def finish_break(self, *, natural=False) -> None:
        """EOF, decoder failure or timeout: hand the original request back once."""
        if natural and self.in_break and self._custom:
            elapsed = self.app._clock() - self._clip_started
            if 0 < elapsed <= 300:
                self.local.station.measure(self._clip,elapsed)
        if self.in_break and self.sleep_at_end:
            self._sleep()
            return
        air = getattr(self.local, 'onair', None)
        if self.in_break and air and (self.local.station.ended() or air.ended()):
            return
        if (self.in_break and self._custom and self._sequence and self.app._clock()<self._break_until
                and not self.app.standby and self.app.lineup.current.number==self._break_channel
                and (self._filling or self.local.station.rule(self.app.lineup.current)['breaks'])):
            try:
                self._clip, self._clip_started = self._sequence.pop(0), self.app._clock()
                self.app.player.play(self._clip)
                return
            except Exception:
                self._sequence.clear()
        opening, self._opening = self._opening, False
        request, self._break_request = self._break_request, None
        if request is None or self.app.standby:
            return
        if self.app.lineup.current.number == self._break_channel:
            self._hide()
            if air:
                self.app._play_request(request, continuation=True)
            else:
                self.app._play_request(request)
            if opening:
                self.zap()

    def tick(self, now: float) -> None:
        if self._closed:
            return
        self._picture.sync(self._enabled("crt_remote"))
        if self.app.standby:
            self.cancel()
            return
        self._check_bedtime(now)
        enabled = (self._filling or self.local.station.rule(self.app.lineup.current)['breaks']
                   if self.in_break and self._custom else self._enabled('intermissions'))
        if self._opening:
            rule = self.identity.rule()
            enabled = rule and self.local.station.openings.get(rule['startup']) == self._clip
        if self.in_break and (not enabled or now >= self._break_until):
            self.finish_break()
        self._menu.tick(now)
        if self._notice:
            feature, until = self._notice
            if now >= until or not self._enabled(feature):
                self._hide()

        self.identity.sync(now)

    def cancel(self) -> None:
        self.identity.clear()
        self._opening = False
        self._break_request = None
        self._menu.close()
        if self.app.standby:
            self._bedtime = None
        self._hide()

    def close(self) -> None:
        self.cancel()
        self._picture.sync(False)
        self._bedtime = None
        self._closed = True
