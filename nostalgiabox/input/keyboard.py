"""Keyboard / USB / IR remote input via Linux evdev.

Most cheap "media remotes" (and IR remotes bridged through a USB receiver or
LIRC's uinput) show up to Linux as ordinary keyboard-like input devices. This
backend reads their key-down events straight from ``/dev/input/event*`` using
the ``evdev`` package - no X server or desktop required, which is exactly what
we want on a headless Pi wired to a TV.
"""

from __future__ import annotations

import logging
import os
import select
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from ..actions import Action, InputEvent
from .base import InputBackend
from .keymap import evdev_key_to_event

log = logging.getLogger(__name__)

# Key-event values reported by evdev: 0=up, 1=down, 2=autorepeat.
_KEY_UP = 0
_KEY_DOWN = 1
_KEY_REPEAT = 2

# Channel surfing may repeat while the key is held. Volume and mute must not:
# Flirc often delays or drops the key-up, and the kernel then keeps sending
# autorepeat. Treating those as more presses is why one tap kept raising the
# sound after the on-screen bar had gone.
_REPEAT_ACTIONS = frozenset({Action.CHANNEL_UP, Action.CHANNEL_DOWN})


def key_event_should_emit(value: int, action: Action, *, allow_repeat: bool) -> bool:
    """Return True when this evdev key state should become one app action.

    ``value`` is 0 (released), 1 (pressed), or 2 (autorepeat). A press emits
    once. A release never emits. Autorepeat emits only for channel keys, and
    only when the backend allows it. Volume, mute, digits, and power ignore
    repeat, so a stuck or missed key-up cannot keep stepping.
    """
    if value == _KEY_DOWN:
        return True
    if value == _KEY_REPEAT and allow_repeat and action in _REPEAT_ACTIONS:
        return True
    return False


@dataclass(frozen=True)
class PowerEdge:
    """Private evdev event. Never part of the public, assignable Action enum."""

    device: object
    key: str
    value: int
    when: float


@dataclass(frozen=True)
class PhysicalPress(InputEvent):
    """Only a fresh key-down from a scoped evdev receiver, never an RPC intent."""

    device: object = None
    when: float = 0
    gesture_epoch: int = 0


@dataclass(frozen=True)
class HoldRelease:
    """Private completion of one scoped DOWN for Guide or an active prompt."""

    press: PhysicalPress
    when: float
    action = None


class KeyboardBackend(InputBackend):
    """Reads remote/keyboard events from evdev input devices."""

    name = "keyboard"

    def __init__(
        self,
        *,
        device_paths: Optional[Sequence[str]] = None,
        name_filter: Optional[str] = None,
        grab: bool = False,
        allow_repeat: bool = True,
        overrides: Optional[Dict[str, Optional[InputEvent]]] = None,
    ) -> None:
        super().__init__()
        self._device_paths = list(device_paths) if device_paths else None
        self._name_filter = name_filter.lower() if name_filter else None
        self._grab = grab
        self._allow_repeat = allow_repeat
        # Per-key action overrides from config (key name -> InputEvent or None).
        self._overrides = dict(overrides or {})
        self.bindings = None
        self._devices: List = []
        self.power_device = None
        self._hold_down = None
        self._exclusive = []

    def _lookup(self, key_name: str) -> Optional[InputEvent]:
        """Config overrides win over the built-in defaults."""
        if self.bindings and key_name in self.bindings.events:
            return self.bindings.events.get(key_name)
        if key_name in self._overrides:
            return self._overrides[key_name]  # may be None (explicitly unbound)
        return evdev_key_to_event(key_name)

    @staticmethod
    def is_available() -> bool:
        try:
            import evdev  # noqa: F401
        except ImportError:
            return False
        return True

    def _flirc_mode(self):
        return (os.environ.get('NBX_IR_POWER') == '1' and self.bindings is not None
                and self._name_filter == 'flirc')

    @staticmethod
    def _udev_allows_hold(lines):
        # Debian 12: G: includes historical tags, Q: lists the current tags.
        return ('E:NBX_IR_DEDICATED=1' in lines and 'Q:nbx-flirc' in lines
                and 'Q:power-switch' not in lines)

    def _isolated(self, dev):
        try:
            number = os.fstat(dev.fd).st_rdev
            data = Path('/run/udev/data') / f'c{os.major(number)}:{os.minor(number)}'
            return self._udev_allows_hold(data.read_text(errors='replace').splitlines())
        except OSError:
            return False

    def _open_devices(self):
        import evdev
        from evdev import ecodes

        paths = self._device_paths or evdev.list_devices()
        devices = []
        for path in paths:
            try:
                dev = evdev.InputDevice(path)
            except (OSError, PermissionError) as exc:
                log.warning("cannot open input device %s: %s", path, exc)
                continue
            try:
                caps = dev.capabilities()
            except OSError:
                dev.close()
                continue
            if ecodes.EV_KEY not in caps:
                dev.close()
                continue
            if self._name_filter and self._name_filter not in (dev.name or "").lower():
                dev.close()
                continue
            # logind also listens for KEY_POWER and KEY_SLEEP. Only claim this
            # explicitly scoped receiver, never a keyboard or the chassis button.
            dedicated = (self._flirc_mode()
                         and (dev.info.vendor, dev.info.product) == (0x20A0, 0x0001))
            if dedicated or self._grab:
                try:
                    dev.grab()
                    self._exclusive.append(dev)
                except OSError:
                    if dedicated:
                        log.warning('FLIRC busy, skipping non-exclusive input %s', path)
                        dev.close()
                        continue
                    log.warning("could not grab %s (continuing ungrabbed)", dev.name)
            if dedicated and self.power_device is None and any(
                (key := _code_to_name(getattr(ecodes, 'keys', ecodes.KEY), code)) and
                (event := self._lookup(key)) and event.action == Action.POWER
                for code in caps[ecodes.EV_KEY]
            ):
                from ..ir_power import exchange
                # devtmpfs may publish the node slightly before udev finishes.
                for _ in range(10):
                    if self._isolated(dev) or self._stop.wait(0.1):
                        break
                if not self.stopping and self._isolated(dev) and exchange(check=True):
                    self.power_device = dev
                    log.info("exclusive FLIRC power input: %s", path)
                else:
                    log.warning("FLIRC isolation or power helper unavailable, standby only")
            log.info("listening to input device: %s (%s)", dev.name, path)
            devices.append(dev)
        return devices

    def _run(self) -> None:
        if not self.is_available():
            log.error("evdev is not installed; keyboard/remote input disabled")
            return
        while not self.stopping:
            try:
                self._listen()
            finally:
                self._close()
            if not self._flirc_mode() or self._stop.wait(1):
                return

    def _listen(self):
        self._devices = self._open_devices()
        if not self._devices:
            log.warning("no usable input devices found for the keyboard backend")
            return

        from evdev import ecodes

        fd_to_device = {dev.fd: dev for dev in self._devices}
        dropped = set()
        while fd_to_device and not self.stopping:
            try:
                r, _, _ = select.select(fd_to_device, [], [], 0.5)
            except (OSError, ValueError):
                break
            for fd in r:
                dev = fd_to_device.get(fd)
                if dev is None:
                    continue
                try:
                    for event in dev.read():
                        if event.type == ecodes.EV_SYN:
                            if event.code == ecodes.SYN_DROPPED:
                                self._hold_down = None
                                self._cancel_power(dev)
                                dropped.add(fd)
                            elif event.code == ecodes.SYN_REPORT:
                                dropped.discard(fd)
                        elif fd not in dropped and event.type == ecodes.EV_KEY:
                            self._handle_key_event(event, dev)
                except BlockingIOError:
                    continue
                except OSError:
                    log.warning("input device %s disappeared", getattr(dev, "path", "?"))
                    if self._flirc_mode():
                        # Reopen the whole composite device with a new identity.
                        return
                    fd_to_device.pop(fd, None)
                    if self._hold_down and self._hold_down[1] is dev:
                        self._hold_down = None
                    self._cancel_power(dev)
                    if self.power_device is dev:
                        self.power_device = None
                    self._devices = list(fd_to_device.values())
                    dev.close()

    def _cancel_power(self, dev):
        if dev is self.power_device and dev is not None:
            self.emit(PowerEdge(dev, "", -1, self.bindings.clock()))

    def _handle_key_event(self, event, dev=None) -> None:
        from evdev import ecodes

        key_name = _code_to_name(getattr(ecodes, 'keys', ecodes.KEY), event.code)
        physical = dev is not None and dev is self.power_device
        # Invalidate before learning/debounce: even a suppressed second DOWN
        # makes a subsequent UP ambiguous. Kernel repeats are not new edges.
        if self._hold_down and event.value in (_KEY_DOWN, _KEY_UP):
            code, device, press = self._hold_down
            self._hold_down = None
            if event.code == code and dev is device:
                if event.value == _KEY_DOWN:
                    self._hold_down = (code, dev, None)  # wait for UP to resync
                else:
                    lag = time.time() - event.timestamp() if hasattr(event, 'timestamp') else 0
                    if press is not None and -0.05 <= lag <= 1:
                        self.emit(HoldRelease(press, self.bindings.clock() - lag))
                    return
        if key_name is None:
            if self.bindings and event.value == _KEY_DOWN:
                self.bindings.capture(self, None, event.value)
            if physical and event.value == _KEY_DOWN:
                self._cancel_power(dev)
            return
        if event.value != _KEY_UP and self.bindings and self.bindings.capture(self, key_name, event.value):
            # Learning and debounce suppress actions, not evidence of an
            # ambiguous DOWN. Never pair a later UP with the previous press.
            if physical and event.value == _KEY_DOWN:
                self._cancel_power(dev)
            return
        epoch = self.bindings.gesture_epoch if self.bindings else 0
        input_event = self._lookup(key_name)
        if physical and input_event and input_event.action == Action.POWER:
            if event.value in (_KEY_DOWN, _KEY_UP):
                now = self.bindings.clock()
                # evdev's default timestamps are CLOCK_REALTIME. Reject backlog;
                # use the event time, not the speed of the TV rendering loop.
                lag = time.time() - event.timestamp() if hasattr(event, 'timestamp') else 0
                if not -0.05 <= lag <= 1:
                    self._cancel_power(dev)
                else:
                    self.emit(PowerEdge(dev, key_name, event.value, now - lag))
            return
        if input_event is None or event.value == _KEY_UP:
            if physical and event.value == _KEY_DOWN:
                self._cancel_power(dev)
            return
        if not key_event_should_emit(
            event.value, input_event.action, allow_repeat=self._allow_repeat
        ):
            return
        if (self.bindings is not None and event.value == _KEY_DOWN and dev is not None
                and any(dev is opened for opened in self._devices)):
            lag = time.time() - event.timestamp() if hasattr(event, 'timestamp') else 0
            if not -0.05 <= lag <= 1 and input_event.action == self.bindings.hold_action:
                self._cancel_power(dev)
                return  # Never reinterpret a stale hold as an immediate tap.
            if -0.05 <= lag <= 1:
                input_event = PhysicalPress(input_event.action, input_event.value, dev,
                                            self.bindings.clock() - lag, epoch)
                if input_event.action == self.bindings.hold_action:
                    if self._hold_down:
                        return
                    self._hold_down = (event.code, dev, input_event)
        self.emit(input_event)

    def _close(self) -> None:
        # tick() checks the device identity; a reopened fd is a different
        # InputDevice. Do not enqueue an extra key ahead of the next press.
        self.power_device = None
        self._hold_down = None
        devices, self._devices = self._devices, []
        for dev in devices:
            try:
                if any(dev is grabbed for grabbed in self._exclusive):
                    dev.ungrab()
            except OSError:
                pass
            try:
                dev.close()
            except OSError:
                pass
        self._exclusive.clear()


def _code_to_name(key_table, code: int) -> Optional[str]:
    """evdev's KEY table maps a code to a name or a list of aliases."""
    name = key_table.get(code)
    if name is None:
        return None
    if isinstance(name, (list, tuple)):
        return name[0] if name else None
    return name


__all__ = ["KeyboardBackend", "key_event_should_emit"]
