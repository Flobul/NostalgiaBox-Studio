"""Physical FLIRC power gestures. State belongs to the player thread only."""
from __future__ import annotations

import logging
import math
import socket

from . import tv_osd as osd
from .tv_i18n import tr

log = logging.getLogger(__name__)
PROMPT = 23
SOCKET = '/run/nbx-power.sock'


def exchange(*, check):
    """The caller cannot supply a path, a command or parameters. No retries."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(6)
            conn.connect(SOCKET)
            conn.sendall(b'CHECK\n' if check else b'OFF\n')
            conn.shutdown(socket.SHUT_WR)
            return conn.recv(3, socket.MSG_WAITALL) == b'OK\n'
    except OSError:
        log.warning('power socket not confirmed', exc_info=True)
        return False


class IRPower:
    HOLD = 3
    CONFIRM = 10
    DEBOUNCE = 0.35

    def __init__(self, local):
        self.local = local
        self.app = local.app
        self.down = self.armed = None
        self.deadline = 0
        self.shown = None

    @property
    def device(self):
        return next((b.power_device for b in self.local.remote.devices if b.power_device is not None), None)

    def cancel(self):
        self.down = self.armed = None
        if self.shown is not None:
            self.app.player.clear_overlay(PROMPT)
            self.shown = None

    def _show(self, text):
        if text != self.shown:
            ass = osd.banner((tr("power_question"), text), (tr("cancel"), tr("power_cancel")))
            if self.app.player.show_power_prompt(PROMPT, ass, osd.WIDTH, osd.HEIGHT) is not True:
                log.warning('IR shutdown cancelled: TV prompt unavailable')
                self.app.player.clear_overlay(PROMPT)
                self.shown = None
                self.cancel()
                return
            self.shown = text

    def tick(self, now):
        first = self.armed or self.down
        if first is None:
            return
        if first.device is not self.device or now >= self.deadline:
            self.cancel()
        elif self.local.tv.page is not None and (self.armed or now - first.when >= self.HOLD):
            # mpv bitmap menus cover even high-z ASS overlays. Never arm behind one.
            self.cancel()
        elif self.armed and self.app.player.power_display_ready() is not True:
            self.cancel()
        elif self.armed:
            self._show(tr("power_press", seconds=math.ceil(self.deadline - now)))
        elif now - first.when >= self.HOLD:
            self._show(tr("power_release"))

    def edge(self, event):
        now = self.app._clock()
        self.tick(now)
        if (event.value not in (0, 1) or self.device is None or event.device is not self.device
                or not -0.05 <= now - event.when <= 1):
            self.cancel()
            return
        if event.value == 1:
            if self.down:
                self.cancel()  # ambiguous edges (lost release); never infer a confirmation
            elif self.armed:
                if event.key != self.armed.key or event.when < self.ready:
                    self.cancel()
                else:
                    self.down = event
            else:
                self.down = event
                self.deadline = event.when + self.HOLD + self.CONFIRM
            return
        first, self.down = self.down, None
        if not first or first.key != event.key or event.when < first.when:
            self.cancel()
            return
        held = event.when - first.when
        if self.armed:
            self.cancel()
            if held < self.HOLD:
                self._confirm()
        elif held < self.HOLD:
            self.cancel()
            self.app._toggle_standby()
        else:
            self.armed = event
            self.deadline = now + self.CONFIRM
            self.tick(now)
            # A queued edge that predates the successful prompt cannot confirm.
            self.ready = self.app._clock() + self.DEBOUNCE

    def _confirm(self):
        log.info("shutdown confirmed by physical FLIRC input")
        if not self.app.standby:
            self.app._toggle_standby()  # remembers the position and stops mpv first
        if (self.app.standby and self.app.player.wait_stopped() is True
                and self.local.save() is not False and self.request()):
            self.app.overlay.show_message(tr("power_down"), duration=5)
        else:
            log.error("shutdown not confirmed (stop, save or system request failed)")
            self.app.overlay.show_message(tr("power_failed"), duration=6)

    @staticmethod
    def request():
        return exchange(check=False)
