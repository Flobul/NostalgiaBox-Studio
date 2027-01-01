"""Opt-in source enrolment: root owns the endpoints; Studio owns only preferences."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
from time import monotonic

from . import storage
from .fstab import Fstab
from .policy import Error, SOURCE_ROOT, decode, require, trusted_dir, trusted_file

STATE = Path('/var/lib/nbx-maint/sources.json')
PUBLISHED = Path('/run/nbx-maint/sources.json')
ACTIONS = ('source_test', 'source_add', 'source_adopt', 'source_edit', 'source_remove',
           'source_mount', 'source_unmount', 'source_attach')
NOT_READY = 'Vérifiez la source, son autorisation et son état de montage.'


def preferences(label, mode):
    return (type(label) is str and 0 < len(label) <= 48 and label.strip() == label
            and label.isprintable() and '/' not in label and '\\' not in label
            and mode in ('manual', 'demand', 'startup', 'insert'))


def valid_request(body):
    fields = {'action', 'id', 'confirm'}
    if body['action'] in ('source_add', 'source_edit'):
        fields.update(('mode', 'label'))
        if not preferences(body.get('label'), body.get('mode')):
            return False
    return body.keys() == fields and body['confirm'] is True


def _atomic(path, value, public=False):
    trusted_dir(path.parent)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(json.dumps(value).encode())
            tmp.flush()
            if public:
                os.fchmod(tmp.fileno(), 0o644)
            os.fsync(tmp.fileno())
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


class Sources:
    def __init__(self, cfg, player, reader, state=STATE, published=PUBLISHED, fstab=None):
        self.profiles, self.primary = cfg['sources'], cfg['media_root']
        self.reader, self.state, self.published, self.fstab = reader, state, published, fstab or Fstab()
        self.extra = storage.Storage(dict(media_root=str(SOURCE_ROOT), mounts=[
            p for p in self.profiles if not p.get('fstab')]), player)
        self.extra.fstab = self.fstab
        self.issues = {}
        self.tested = {}
        try:
            trusted_file(state)
            require(state.stat().st_size <= 65536)
            saved = decode(state.read_bytes())
            require(type(saved) is dict)
        except FileNotFoundError:
            saved = {}
        self.saved = {}
        for p in self.profiles:
            key = p['id']
            pref = saved.get(key)
            if pref is not None:
                require(type(pref) is dict and pref.keys() == {'label', 'mode', 'binding'}
                        and preferences(pref['label'], pref['mode']))
                if pref['binding'] == self._binding(p):
                    self.saved[key] = pref
        self.startup = {key for key, pref in self.saved.items() if pref['mode'] == 'startup'}
        self.last_demand = {}
        self.inserted = set()
        self._publish()

    def _binding(self, profile):
        raw = json.dumps([self.primary, profile], sort_keys=True).encode()
        return hashlib.sha256(raw).hexdigest()

    def _publish(self):
        _atomic(self.published, [p['id'] for p in self.extra.profiles if p['id'] in self.saved], True)

    def _save(self, p, pref=None):
        saved = self.saved.copy()
        if pref is not None:
            saved[p['id']] = dict(pref, binding=self._binding(p))
        else:
            saved.pop(p['id'])
        _atomic(self.state, saved)
        self.saved = saved
        self._publish()
        self.tested.pop(p['id'], None)

    def _inspect(self, p, rows):
        if p.get('fstab'):
            live = [r for r in rows if r.target == self.primary and r.kind != 'autofs']
            item = dict(id=p['id'], type=p['type'], source=p['source'], target=self.primary,
                        mounted=bool(live), host_ro='ro' in live[0].flags if live else None,
                        conflict=False, fstab=True, switchable=False)
            try:
                item['system_mode'] = self.fstab.inspect(p, self.primary, rows)
                item['switchable'] = (all(r.flags.issuperset(storage.FLAGS) for r in live)
                                      and self.fstab.switchable(p, self.primary) is True)
            except (Error, OSError):
                item['conflict'] = True
        else:
            item = self.extra._inspect(p, rows)
        key = p['id']
        pref = self.saved.get(key, {})
        return dict(item, wizard=True, managed=bool(pref), mode=pref.get('mode'),
                    direct=bool(p.get('fstab') or p['type'] == 'usb'),
                    label=pref.get('label', key), issue=self.issues.get(key),
                    tested=self.tested.get(key, 0) > monotonic())

    def list(self):
        rows = storage.read_mounts()
        return [self._inspect(p, rows) for p in self.profiles]

    def _verify(self, p, session, mounted, *, detaching=False):
        rows = storage.read_mounts()
        item = self._inspect(p, rows)
        require(not item['conflict'] and item['mounted'] == mounted, NOT_READY)
        row = next((r for r in rows if r.target == item['target'] and r.kind != 'autofs'), None)
        if detaching and item.get('stale'):
            session.verify(item['target'], row, probe=False)
        else:
            session.verify(item['target'], row)
        # A player probe may have taken seconds; never act on a replacement volume.
        if row:
            require(row in storage.read_mounts(), NOT_READY)
        return row

    def _switch(self, p, mount):
        if p.get('fstab'):
            self.fstab.switch(p, self.primary, mount)
        else:
            self.extra._switch('mount' if mount else 'unmount', p)

    def _connect(self, p, session, temporary=False, attach=False):
        self._switch(p, True)
        target = self.primary if p.get('fstab') else str(SOURCE_ROOT / p['id'])
        created = next((r for r in storage.read_mounts() if r.target == target and r.kind != 'autofs'), None)
        require(created, NOT_READY)
        keep = False
        try:
            self._verify(p, session, True)
            if attach:
                # This very mount has passed the reader test; publish only after that probe.
                self._save(p, dict(label=p['id'], mode='manual'))
            keep = not temporary
        finally:
            if not keep and not p.get('fstab'):
                require(created in storage.read_mounts(), NOT_READY)
                self._switch(p, False)
                self._verify(p, session, False)

    def change(self, action, p, pref):
        require(action in ACTIONS and p in self.profiles)
        key = p['id']
        with self.reader.hold(self.primary) as session:
            item = self._inspect(p, storage.read_mounts())
            require(not item['conflict'], NOT_READY)
            managed, mounted = item['managed'], item['mounted']
            if action == 'source_test':
                self.tested.pop(key, None)
                require(not p.get('fstab') or (managed and mounted), NOT_READY)
                require(managed or not mounted, NOT_READY)
                if mounted:
                    self._verify(p, session, True)
                else:
                    self._connect(p, session, temporary=True)
                self.tested[key] = monotonic() + 300
            elif action == 'source_adopt':
                require(p.get('fstab') and not managed and mounted, NOT_READY)
                self._verify(p, session, True)
                self._save(p, dict(label=key, mode=item['system_mode']))
            elif action == 'source_add':
                require(not managed and not p.get('fstab') and not mounted, NOT_READY)
                require(self.tested.get(key, 0) > monotonic(), 'Testez la lecture avant de valider la source.')
                self._verify(p, session, False)
                self._save(p, pref)
            elif action == 'source_attach':
                require(p['type'] == 'usb' and not managed and not mounted, NOT_READY)
                self._connect(p, session, attach=True)
            elif action in ('source_mount', 'source_unmount'):
                # A root-approved system volume does not need a saved Studio preference.
                mounting = action == 'source_mount'
                require(managed or p.get('fstab') or (not mounting and p['type'] == 'usb'), NOT_READY)
                require(mounting != mounted and item.get('switchable', True), NOT_READY)
                if mounting:
                    self._connect(p, session)
                else:
                    self._verify(p, session, True, detaching=True)
                    self._switch(p, False)
                    self._verify(p, session, False)
            else:
                require(managed, NOT_READY)
                if action == 'source_edit':
                    if item.get('system_mode') == 'demand':
                        require(pref['mode'] == 'demand', NOT_READY)
                    self._verify(p, session, mounted)
                    self._save(p, pref)
                elif action == 'source_remove':
                    require(not mounted or p.get('fstab'), NOT_READY)
                    self._verify(p, session, mounted)
                    self._save(p)
            if action != 'source_test':
                self.startup.discard(key)
                if p['type'] == 'usb':
                    # Respect manual detach until a physical absence has been observed.
                    self.inserted.add(key)
                self.last_demand[key] = session.demand
                session.changed = True
            self.issues.pop(key, None)
            messages = {'source_test': 'Lecture vérifiée.', 'source_mount': 'Montage vérifié.',
                        'source_attach': 'Montage vérifié.', 'source_unmount': 'Démontage vérifié.'}
            return {'message': messages.get(action, 'Source mise à jour.')}

    def auto(self):
        # One attempt per service start or explicit request. Never reconnect on a status poll.
        candidates = [p for p in self.profiles if p['id'] in self.startup or
                      (not p.get('fstab') and self.saved.get(p['id'], {}).get('mode') == 'demand')]
        arrivals = set()
        for p in self.profiles:
            key = p['id']
            if p['type'] != 'usb' or self.saved.get(key, {}).get('mode') != 'insert':
                continue
            try:
                if not storage.usb_device(p):
                    self.inserted.discard(key)
                elif key not in self.inserted:
                    arrivals.add(key)
                    candidates.append(p)
            except OSError:
                self.issues[key] = NOT_READY
        if not candidates:
            return
        try:
            with self.reader.hold(self.primary) as session:
                for p in candidates:
                    key = p['id']
                    if key in arrivals:
                        self.inserted.add(key)  # one attempt, even if probing fails
                    elif key not in self.startup and (not session.demand or self.last_demand.get(key) == session.demand):
                        continue
                    self.startup.discard(key)
                    self.last_demand[key] = session.demand
                    try:
                        item = self._inspect(p, storage.read_mounts())
                        require(not item['conflict'], NOT_READY)
                        if not item['mounted']:
                            self._connect(p, session)
                            session.changed = True
                        self.issues.pop(key, None)
                    except Error as exc:
                        self.issues[key] = str(exc)
                    except OSError:
                        self.issues[key] = NOT_READY
        except (Error, OSError):
            return  # Keep the request until the player is idle and the lock is available.