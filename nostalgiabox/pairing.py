"""Local TV access. The player loop serializes key presses and socket requests."""
from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import stat
from time import time

from . import tv_osd as osd
from .actions import Action, InputEvent
from .input.keyboard import HoldRelease, PhysicalPress

SLOT = 24
PAIRING_HOLD = 3
ROLES = ('remote', 'admin')
LABELS = ('Télécommande', 'Administration', 'Révoquer tous les navigateurs')
CONFIRM = ('Annuler', 'Révoquer tous les navigateurs')
MAX_AGE = 90 * 86400
MAX_SESSIONS = 32


def valid_name(value):
    return isinstance(value, str) and 0 < len(value) <= 40 and value.isprintable() and bool(value.strip())


class BrowserSessions:
    """The trusted gateway enforces roles; only the player reads or writes state."""

    def __init__(self, path):
        self.path = path
        self.rows = self._load()
        self.saved = {key: row['last_seen'] for key, row in self.rows.items()}

    def _load(self):
        from .local_tv import read_json
        try:
            info = self.path.lstat()
        except OSError:
            return {}
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_mode & 0o077 or info.st_size > 65536):
            return {}
        rows = read_json(self.path)
        if len(rows) > MAX_SESSIONS:
            return {}
        return {key: row for key, row in rows.items()
                if re.fullmatch('[a-f0-9]{32}', key) and isinstance(row, dict)
                and set(row) == {'digest', 'name', 'role', 'created', 'last_seen'}
                and type(row['digest']) is str and re.fullmatch('[a-f0-9]{64}', row['digest'])
                and valid_name(row['name']) and row['role'] in ROLES
                and type(row['created']) is int and type(row['last_seen']) is int}

    def _commit(self, rows):
        from .local_tv import atomic
        try:
            atomic(self.path, json.dumps(rows).encode())  # private 0600, atomic replace
        except OSError:
            return False
        self.rows = rows
        self.saved = {key: row['last_seen'] for key, row in rows.items()}
        return True

    def reset(self):
        return self._commit({})

    def _prune(self):
        now = int(time())
        for key, row in list(self.rows.items()):
            if not row['created'] <= now < row['created'] + MAX_AGE:
                del self.rows[key]
        return now

    def issue(self, name, role):
        now = self._prune()
        if len(self.rows) >= MAX_SESSIONS:
            return 409, {}
        token = secrets.token_urlsafe(32)
        key = secrets.token_hex(16)  # independently generated public revocation handle
        row = dict(name=name, role=role, created=now, last_seen=now,
                   digest=hashlib.sha256(token.encode()).hexdigest())
        if not self._commit({**self.rows, key: row}):
            return 503, {}
        return 200, dict(id=key, role=role, token=token, max_age=MAX_AGE)

    def request(self, route, data):
        now = self._prune()
        if route == 'sessions' and not data:
            return 200, {'sessions': [dict(id=key, name=row['name'], role=row['role'],
                                           created=row['created'], last_seen=row['last_seen'])
                                      for key, row in self.rows.items()]}
        if route == 'revoke' and set(data) == {'id'} and type(data['id']) is str:
            if data['id'] not in self.rows:
                return 404, {}
            updated = self.rows.copy()
            del updated[data['id']]
            return (200 if self._commit(updated) else 503), {}
        if route == 'authenticate' and set(data) == {'token'}:
            token = data['token']
            if type(token) is str and re.fullmatch('[A-Za-z0-9_-]{43}', token):
                digest = hashlib.sha256(token.encode()).hexdigest()
                for key, row in self.rows.items():
                    if hmac.compare_digest(row['digest'], digest):
                        row['last_seen'] = now
                        # Keep polling accurate in memory without an fsync every 5 s.
                        if now - self.saved[key] >= 60:
                            self._commit(self.rows)
                        return 200, dict(id=key, role=row['role'])
            return 401, {}
        return 400, {}


class Pairing:
    def __init__(self, local):
        self.local = local
        self.app = local.app
        self.device = None
        self._hold_down = None
        self.code = None
        self.cursor = 0
        self.deadline = 0
        self.window_after = 0
        self.retry_clear_at = None
        self.web_peer = None
        self.hide_at = 0
        self.displays = []
        self.attempts = []
        self.sessions = BrowserSessions(local.folder / 'pairing.json')

    @property
    def active(self):
        return self.device is not None or bool(self.hide_at)

    def cancel(self):
        self._hold_down = None
        self.web_peer = self.code = None
        self._hide()

    def _hide(self):
        if self.active:
            self.device = None
            self.hide_at = 0
            # Never sample a possibly stale compositor frame. On an uncertain
            # removal keep window capture disabled until a verified cleanup.
            self.window_after = float('inf')
            self._clear_private()

    def _clear_private(self):
        if self.app.player.clear_overlay(SLOT) is True:
            self.window_after = self.app._clock() + 2
            self.retry_clear_at = None
        else:
            # Never leave a redeemable code on a stuck overlay.
            self.web_peer = self.code = None
            self.retry_clear_at = self.app._clock() + .5

    def _connected(self, device):
        return any(device is opened for backend in self.local.remote.devices
                   for opened in backend._devices)

    def display_code(self, data):
        if (set(data) != {'ip', 'role'} or not isinstance(data['ip'], str)
                or data['role'] not in ROLES):
            return 400, {}
        try:
            peer = ipaddress.ip_address(data['ip'])
        except ValueError:
            return 400, {}
        now = self.app._clock()
        self.tick(now)
        power = self.local.ir_power
        if (self.device is not None or self._hold_down or not self._can_open()
                or power.down or power.armed or now < self.local.remote.deadline
                or (self.web_peer is not None and peer != self.web_peer)):
            return 409, {}
        self.displays = [ts for ts in self.displays if now - ts < 60]
        if self.active or len(self.displays) >= 3:
            return 429, {}
        if self.app.player.power_display_ready() is not True:
            return 503, {}
        self.displays.append(now)
        self.web_peer = peer
        self._standby = self.app.standby
        self.hide_at = now + 5
        self.options = LABELS
        self.cursor = ROLES.index(data['role'])
        self._issue_code(now)
        self._show()
        return (200 if self.active else 503), {}

    def _issue_code(self, now):
        self.code = f'{secrets.randbelow(1_000_000):06d}'
        self.deadline = now + 120
        self.errors = 0

    def tick(self, now):
        if not self.active and self.retry_clear_at is not None and now >= self.retry_clear_at:
            self._clear_private()
        if self.web_peer is not None:
            if (now >= self.deadline or self.app.standby != self._standby
                    or (self.active and self.app.player.power_display_ready() is not True)):
                self.cancel()
            elif self.active and now >= self.hide_at:
                self._hide()  # Stop blocking controls; keep the one-time exchange alive.
            return
        if self.active and (now >= self.deadline or self.app.standby != self._standby
                            or self.epoch != self.local.remote.gesture_epoch
                            or not self._connected(self.device)
                            or self.app.player.power_display_ready() is not True):
            self.cancel()

    def _can_open(self):
        return (not self.app._digit_buffer and not self.local.tv.page
                and self.app._switch_deadline is None)

    def handle(self, event):
        now = self.app._clock()
        self.tick(now)
        if self.hide_at:
            if isinstance(event, PhysicalPress):
                self.cancel()
            return True
        # Both edges must belong to this prompt. Any other input, cancellation
        # or screen change invalidates the pending DOWN before its release.
        pending, self._hold_down = self._hold_down, None
        remote = self.local.remote
        if isinstance(event, HoldRelease):
            if pending is None:
                return self.active
            down, can_open = pending
            if (event.press is not down or not self._connected(down.device)
                    or down.gesture_epoch != remote.gesture_epoch or down.action != remote.hold_action
                    or not -0.05 <= now - event.when <= 1):
                return self.active
            held = event.when - down.when
            if not 0 <= held <= 10:
                return self.active
            if held < PAIRING_HOLD:
                if self.active and held >= 1:
                    # An almost-complete hold is neither consent nor a tap to cancel.
                    self._show('Maintenez 3 s puis relâchez, ou utilisez Studio')
                elif self.active:
                    self.cancel()
                else:
                    self.app.handle_event(InputEvent(down.action))
                return True
            # During playback the shortcut still opens Guide. In standby,
            # remotes without OK can open the role picker, never a code in
            # one gesture. A power transition cancels both pending edges.
            if not self.active:
                if not can_open or not self._can_open():
                    return True
                if not self.app.standby:
                    self.local.tv.handle(InputEvent(Action.GUIDE))
                    return True
            event, action = down, Action.ENTER
        elif not isinstance(event, PhysicalPress):
            return self.active
        elif not self._connected(event.device) or not -0.05 <= now - event.when <= 1:
            return self.active or event.action == remote.hold_action
        elif event.gesture_epoch != remote.gesture_epoch:
            return True
        else:
            action = event.action
        if self.active and (event.device is not self.device or event.when < self.ready):
            return True
        if action == remote.hold_action and not (self.active and self.code):
            # Even in a menu defer mute until UP. A transition ending during
            # the hold must not turn a blocked press into a Guide shortcut.
            self._hold_down = (event, not self.active and self._can_open())
            return True
        if not self.active:
            if action != Action.ENTER or not self._can_open():
                return False
            self.cancel()  # A local user always takes precedence over a hidden web code.
            self._standby = self.app.standby
            self.device = event.device
            self.epoch = remote.gesture_epoch
            self.options = LABELS
            self.cursor = 0
            self.deadline = now + 60
        elif self.code or action in (Action.BACK, Action.LAST_CHANNEL):
            self.cancel()
            return True
        elif action in (Action.NAV_DOWN, Action.CHANNEL_DOWN, Action.NAV_RIGHT, Action.VOLUME_UP):
            self.cursor = (self.cursor + 1) % len(self.options)
        elif action in (Action.NAV_UP, Action.CHANNEL_UP, Action.NAV_LEFT, Action.VOLUME_DOWN):
            self.cursor = (self.cursor - 1) % len(self.options)
        elif action == Action.ENTER and self.options is CONFIRM:
            self.cancel()
            if self.cursor == 1:
                ok = self.sessions.reset()
                self.app.overlay.show_message('Navigateurs révoqués' if ok else 'Échec de la révocation')
            return True
        elif action == Action.ENTER and self.cursor == len(ROLES):
            self.options = CONFIRM
            self.cursor = 0
        elif action == Action.ENTER:
            self._issue_code(now)
        else:
            self.cancel()
            return True
        self._show()
        self.ready = self.app._clock() + .2  # A press queued before the prompt cannot confirm.
        return True

    def _show(self, hint=None):
        title = 'Révoquer tous les navigateurs ?' if self.options is CONFIRM else 'Studio · Associer un navigateur'
        parts = [osd._box(150, 128, 980, 460, '28170B'),
                 osd._text(207, 165, 46, title, 34, 'B8F957')]
        if self.code:
            parts += [osd._text(207, 249, 36, LABELS[self.cursor], 36),
                      osd._text(430, 317, 112, self.code, 6, 'B8F957'),
                      osd._text(207, 493, 30, 'Visible 5 s · Code unique valable 2 min' if self.hide_at
                                else 'Code unique · 2 min · Retour ou Muet : annuler', 50)]
        else:
            for i, label in enumerate(self.options):
                selected = i == self.cursor
                parts.append(osd._text(207, 254 + 72*i, 38, ('> ' if selected else '  ') + label,
                                       38, 'B8F957' if selected else 'F1F6FF'))
            shortcut = {'mute': 'Muet', 'info': 'Info'}.get(self.local.remote.pairing_hold)
            validate = 'Valider : OK'
            if shortcut:
                validate += f' ou {shortcut} {PAIRING_HOLD} s, puis relâcher'
            parts += [osd._text(207, 478, 28, '↑ ↓ ou P+ P− · Retour ou Muet bref : annuler', 52),
                      osd._text(207, 524, 28, hint or validate, 52)]
        if self.app.player.show_private_prompt(SLOT, '\n'.join(parts), osd.WIDTH, osd.HEIGHT) is not True:
            self.cancel()

    def exchange(self, data):
        now = self.app._clock()
        self.tick(now)
        if set(data) != {'ip', 'name', 'code'} or type(data['ip']) is not str:
            return 400, {}
        try:
            peer = ipaddress.ip_address(data['ip'])
        except ValueError:
            return 400, {}
        # Bounded sliding window, including requests made without a pending code.
        self.attempts = [(at, ip) for at, ip in self.attempts if now - at < 60]
        if len(self.attempts) >= 20 or sum(ip == peer for _, ip in self.attempts) >= 5:
            return 429, {}
        self.attempts.append((now, peer))
        if self.web_peer is not None and peer != self.web_peer:
            return 401, {}
        name = data['name']
        if not valid_name(name):
            return 400, {}
        value = data['code']
        if (not self.code or not isinstance(value, str) or not re.fullmatch('[0-9]{6}', value)
                or not hmac.compare_digest(self.code, value)):
            if self.code:
                self.errors += 1
                if self.errors >= 5:
                    self.cancel()
            return 401, {}
        self.cancel()
        if value in name:  # Never persist or publish a code pasted into both fields.
            return 400, {}
        return self.sessions.issue(name.strip(), ROLES[self.cursor])
