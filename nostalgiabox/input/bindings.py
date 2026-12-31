"""One key at a time, only from a receiver explicitly scoped in config.yaml."""
from __future__ import annotations

import json
import re
import threading
from .keyboard import KeyboardBackend
from .keymap import evdev_defaults
from ..actions import Action, InputEvent
from ..local_tv import atomic, read_json

KEY = re.compile(r"(?:KEY|BTN)_[A-Z0-9_]{1,48}")
ACTIONS = {a.name.lower(): InputEvent(a) for a in Action if a not in {Action.QUIT, Action.DIGIT}}
ACTIONS.update({str(i): InputEvent.digit(i) for i in range(10)})
ACTIONS['none'] = None
_LABELS = {event: name for name, event in ACTIONS.items()}
_LABELS[InputEvent(Action.QUIT)] = 'quit'  # Display only, never assignable in Studio.


def _labels(mapping):
    return {key: _LABELS[event] for key, event in mapping.items()
            if type(key) is str and KEY.fullmatch(key) and event in _LABELS}


_DEFAULTS = _labels(evdev_defaults())
_PAIRING_HOLDS = ('mute', 'info', 'none')


def valid_replacement(mapping, hold):
    return (hold in _PAIRING_HOLDS and type(mapping) is dict and len(mapping) <= 180
            and all(type(k) is str and KEY.fullmatch(k) and type(v) is str and v in ACTIONS
                    for k, v in mapping.items()))


class Bindings:
    def __init__(self, folder, backends, clock):
        self.path = folder / 'remote.json'
        self.clock = clock
        self.lock = threading.Lock()
        self.deadline = 0
        self.captured = None
        self.unrecognized = False
        self.last = (None,0)
        # The manager creates at most one keyboard. Only a scoped one may learn or bind.
        keyboards = [b for b in backends if isinstance(b, KeyboardBackend)]
        self._yaml = _labels(keyboards[0]._overrides) if keyboards else {}
        self.devices = [b for b in keyboards if (b._name_filter or '').strip() or b._device_paths]
        self.mapping = {}
        self.pairing_hold = 'mute'
        self.revision = 0
        self.gesture_epoch = 0  # Invalidate queued presses on learn or reconfiguration.
        data = read_json(self.path)
        if (type(data.get('revision')) is int and type(data.get('keys')) is dict
            and all(KEY.fullmatch(k) and type(v) is str and v in ACTIONS for k,v in data['keys'].items())):
            self.mapping = data['keys']
            self.revision = data['revision']
            hold = data.get('pairing_hold', 'mute')
            self.pairing_hold = hold if hold in _PAIRING_HOLDS else 'none'
        self.events = {k:ACTIONS[v] for k,v in self.mapping.items()}
        for b in self.devices:
            b.bindings = self

    @property
    def hold_action(self):
        event = ACTIONS[self.pairing_hold]
        return event.action if event else None

    def capture(self, backend, key, value):
        if backend not in self.devices:
            return False
        with self.lock:
            now = self.clock()
            if key is None or not KEY.fullmatch(key) or key in ('KEY_UNKNOWN', 'KEY_RESERVED'):
                if now < self.deadline and value == 1:
                    self.unrecognized = True
                return now < self.deadline
            if now < self.deadline:
                if value == 1:
                    self.unrecognized = False
                    self.deadline = 0
                    self.captured = key
                    self.expires = now+30
                    self.last=(key,now)
                return True
            if self.captured == key and value == 2 and now < self.expires:
                return True
            if value == 1:
                prev,when=self.last
                if key == prev and now-when < (0.12 if key[-1].isdigit() else 0.19):
                    return True
                self.last=(key,now)
            return False

    def protects_power(self, mapping):
        # Never turn a power key into an association gesture through the editor or an import.
        return all(action not in ('enter', 'mute', 'info') or self.mapping.get(key) == action
                   or 'power' not in (_DEFAULTS.get(key), self._yaml.get(key), self.mapping.get(key))
                   for key, action in mapping.items())

    def install(self, state):
        # Called under self.lock after validation and durable write.
        self.pairing_hold = state['pairing_hold']
        self.mapping = state['keys']
        self.events = {k:ACTIONS[v] for k,v in self.mapping.items()}
        self.revision = state['revision']
        self.gesture_epoch += 1
        self.unrecognized = False
        self.captured = None
        self.deadline = 0

    def request(self, body):
        with self.lock:
            now = self.clock()
            if self.captured and now >= self.expires:
                self.captured=None
            if body and not self.devices:
                return 409, {'error':'Configurez le nom ou le chemin du récepteur dédié.'}
            if body == {'op':'learn'} or body == {'op':'cancel'}:
                self.captured=None
                self.unrecognized = False
                self.deadline= now + 15 if body['op']=='learn' else 0
                self.gesture_epoch += 1
            elif body:
                hold = self.pairing_hold
                if body.get('op') == 'replace':
                    mapping = body.get('keys')
                    hold = body.get('pairing_hold', hold)
                    if (set(body) - {'pairing_hold'} != {'op', 'keys', 'revision'}
                            or type(body['revision']) is not int or not valid_replacement(mapping, hold)):
                        return 400, {}
                    if body['revision'] != self.revision:
                        return 409, {'error':'La configuration a changé. Rechargez les touches.'}
                    mapping = dict(mapping)
                else:
                    op=body.get('op'); key=body.get('key'); action=body.get('action')
                    if (op not in ('bind','forget') or type(key) is not str or not KEY.fullmatch(key)
                        or type(body.get('revision')) is not int or
                        (op=='bind' and (set(body)!={'op','key','action','revision'} or type(action) is not str or action not in ACTIONS))
                        or (op=='forget' and set(body)!={'op','key','revision'})):
                        return 400,{}
                    if body['revision'] != self.revision:
                        return 409,{'error':'La configuration a changé. Rechargez les touches.'}
                    mapping=dict(self.mapping)
                    if op=='bind':
                        mapping[key]=action
                    else:
                        mapping.pop(key,None)
                if len(mapping)>180:
                    return 400,{}
                if not self.protects_power(mapping):
                    return 400, {'error': 'Cette touche est réservée à la veille.'}
                state = {'revision': self.revision + 1, 'keys': mapping, 'pairing_hold': hold}
                atomic(self.path, json.dumps(state).encode())
                self.install(state)
            return 200,{'available':bool(self.devices),'opened':any(b._devices for b in self.devices),
              'keys':self.mapping,'revision':self.revision,'actions':list(ACTIONS),
              'pairing_hold':self.pairing_hold,
              'defaults':_DEFAULTS.copy(),'yaml':self._yaml.copy(),
              'learning':now<self.deadline,'captured':self.captured,'unrecognized':self.unrecognized}
