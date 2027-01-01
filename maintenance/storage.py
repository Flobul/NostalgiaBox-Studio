"""Read-only mounts selected by profile. Never stat a mounted NAS to report status."""
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from typing import NamedTuple

from .commands import MOUNT, UMOUNT, run
from .policy import Error, decode, require, trusted_dir, trusted_file

STATE = Path('/var/lib/nbx-maint/reconnect.json')
CREDENTIALS = Path('/etc/nbx-maint/credentials')
FLAGS = ('ro', 'nosuid', 'nodev', 'noexec')


class Mount(NamedTuple):
    ident: str
    device: str
    root: str
    target: str
    flags: set
    kind: str
    source: str


def parse_mounts(text):
    rows = []
    for line in text.splitlines():
        left, _, right = line.partition(' - ')
        a, b = left.split(), right.split()
        require(len(a) >= 6 and len(b) >= 3, 'Table des montages illisible.')
        rows.append(Mount(a[0], a[2], a[3], a[4], set(a[5].split(',')), b[0], b[1]))
    return rows


def read_mounts():
    return parse_mounts(Path('/proc/self/mountinfo').read_text(encoding='ascii', errors='replace'))


def _by_uuid(profile):
    return '/dev/disk/by-uuid/' + profile['uuid']


def usb_device(profile):
    try:
        info = os.stat(_by_uuid(profile))
        dev = f'{os.major(info.st_rdev)}:{os.minor(info.st_rdev)}'
        bus = os.path.realpath('/sys/dev/block/' + dev)
        if stat.S_ISBLK(info.st_mode) and re.search(r'/usb[0-9]+/', bus):
            return dev, (info.st_ino, info.st_ctime_ns)
    except FileNotFoundError:
        pass
    return None


def prepare_target(path):
    trusted_dir(path.parent)
    try:
        path.mkdir(mode=0o755)
    except FileExistsError:
        pass
    else:
        # The service uses UMask=0077 for its private state. Keep only a
        # newly created empty mountpoint readable after failure or unmount.
        path.chmod(0o755)
    trusted_dir(path)
    require(not any(path.iterdir()), 'Le dossier cible doit être vide.')


def _mount(profile, player, path):
    flags = list(FLAGS)
    ids = [f'uid={player[0]}', f'gid={player[1]}']
    if profile['type'] == 'usb':
        source, kind = _by_uuid(profile), profile['fs']
        flags += ['noload'] if kind == 'ext4' else ids + ['dmask=0027', 'fmask=0137']
    elif profile['type'] == 'smb':
        source, kind = profile['source'], 'cifs'
        secret = CREDENTIALS / profile['credentials']
        trusted_file(secret)
        flags += ids + ['vers=3.0', 'file_mode=0440', 'dir_mode=0550', f'credentials={secret}']
    else:
        source, kind = profile['source'], 'nfs'
        flags += ['vers=4', 'proto=tcp', 'fg', 'retry=0']
    run([MOUNT, '-t', kind, '-o', ','.join(flags), '--', source, path],
        'Montage impossible : vérifier support, accès et outils installés', timeout=45, capture=False)


def _key(profile):
    return profile['id'] + ':' + profile['uuid']


class Storage:
    def __init__(self, cfg, player, state=STATE):
        self.profiles = cfg['mounts']
        self.root = Path(cfg['media_root'])
        self.player = player
        self.state = state
        self.reader = None  # Set by the service for legacy profiles; Sources holds its own session.
        self.fstab = None
        self.seen = {}  # profile -> (kernel mount ID, device identity), only for known USB mounts
        self.issues = {}
        try:
            trusted_file(state)
            saved = decode(state.read_bytes())
            require(type(saved) is dict and all(type(v) is bool for v in saved.values()))
        except FileNotFoundError:
            saved = {}
        self.auto_flags = {_key(p): saved.get(_key(p), p['reconnect'])
                           for p in self.profiles if 'reconnect' in p}

    def _save(self, profile, enabled):
        require('reconnect' in profile and type(enabled) is bool, 'Reconnexion non autorisée.')
        values = {**self.auto_flags, _key(profile): enabled}
        trusted_dir(self.state.parent)
        with tempfile.NamedTemporaryFile(dir=self.state.parent, delete=False) as tmp:
            try:
                tmp.write(json.dumps(values).encode())
                tmp.flush()
                os.fsync(tmp.fileno())
                os.replace(tmp.name, self.state)
            finally:
                Path(tmp.name).unlink(missing_ok=True)
        self.auto_flags = values

    def _inspect(self, profile, rows):
        ident, kind = profile['id'], profile['type']
        path = str(self.root / ident)
        matches = [r for r in rows if r.target == path]
        row = matches[0] if matches else None
        # Never create a directory inside an existing share or touch an ancestor autofs.
        conflict = len(matches) > 1 or any(r.target.startswith(path + '/') or
                                           (r.target != '/' and path.startswith(r.target + '/')) for r in rows)
        if row and not row.flags.issuperset(FLAGS):
            conflict = True
        status = dict(id=ident, type=kind, target=path, mounted=bool(row), issue=self.issues.get(ident))
        if kind == 'usb':
            device = usb_device(profile)
            known = self.seen.get(ident)
            stale = False
            if row:
                if known and known[0] == row.ident and known[1][0] == row.device:
                    stale = device != known[1]
                elif not device or row.device != device[0]:
                    conflict = True
                if (row.kind != profile['fs'] or row.root != '/'
                        or any(r.device == row.device and r.target != path for r in rows)):
                    conflict = True
            elif device and any(r.device == device[0] for r in rows):
                conflict = True
            status.update(uuid=profile['uuid'], fs=profile['fs'], available=bool(device),
                          stale=stale, reconnect=self.auto_flags.get(_key(profile)))
        else:
            status.update(source=profile['source'])
            types = ('cifs',) if kind == 'smb' else ('nfs', 'nfs4')
            if row and (row.source != profile['source'] or row.kind not in types or row.root != '/'):
                conflict = True
        if self.fstab:
            try:
                self.fstab.independent(path)
            except (OSError, Error):
                conflict = True
        status['conflict'] = conflict
        return status

    def list(self):
        rows = read_mounts() if self.profiles else []
        return [self._inspect(p, rows) for p in self.profiles]

    def change(self, action, profile, enabled=None):
        if action == 'reconnect':
            self._save(profile, enabled)
            message = 'Reconnexion USB activée.' if enabled else 'Reconnexion USB désactivée.'
        else:
            self._switch(action, profile)
            message = 'Montage vérifié.' if action == 'mount' else 'Démontage vérifié.'
        self.issues.pop(profile['id'], None)
        return {'message': message}

    def _switch(self, action, profile, automatic=False):
        if self.reader is None:
            return self._perform(action, profile, automatic)
        path = str(self.root / profile['id'])
        with self.reader.hold(str(self.root), extra=False) as session:
            row = self._perform(action, profile, automatic, session)
            try:
                session.verify(path, row)
            except (Error, OSError):
                # Roll back a failed read test only while our exact mount still exists.
                if row and row in read_mounts():
                    self._perform('unmount', profile, automatic=True)
                raise
            session.changed = True

    def _perform(self, action, profile, automatic, session=None):
        before = read_mounts()
        item = self._inspect(profile, before)
        require(not item['conflict'], 'Montage étranger ou point occupé. Vérification locale requise.')
        path = item['target']
        mounting = action == 'mount'
        if mounting:
            require(not item['mounted'] and item.get('available', True), 'Déjà monté ou support USB absent.')
            prepare_target(Path(path))
            _mount(profile, self.player, path)
        else:
            require(action == 'unmount' and item['mounted'], 'Support non monté.')
            require(automatic or not item.get('reconnect'), 'Désactivez d’abord la reconnexion USB.')
            trusted_dir(self.root)
            row = next(r for r in before if r.target == path)
            if session:
                if item.get('stale'):
                    session.verify(path, row, probe=False)
                else:
                    session.verify(path, row)
            current = read_mounts()
            require(row in current and not self._inspect(profile, current)['conflict'],
                    'Montage étranger ou point occupé. Vérification locale requise.')
            run([UMOUNT, '--no-canonicalize', '--internal-only', '--', path],
                'Démontage impossible : arrêter la lecture ou vérifier le réseau', timeout=30, capture=False)
        rows = read_mounts()
        check = self._inspect(profile, rows)
        require(check['mounted'] == mounting and not check['conflict'], 'État du montage à vérifier localement.')
        if item['type'] == 'usb':
            if mounting:
                self._remember(profile, rows)
            else:
                self.seen.pop(item['id'], None)
        return next((r for r in rows if r.target == path), None)

    def _remember(self, profile, rows):
        row = next(r for r in rows if r.target == str(self.root / profile['id']))
        device = usb_device(profile)
        require(device and device[0] == row.device, 'Support USB déconnecté pendant le montage.')
        self.seen[profile['id']] = (row.ident, device)

    def auto(self):
        """Called by the serialized worker, including when no browser is connected."""
        for p in self.profiles:
            if 'reconnect' not in p or not self.auto_flags[_key(p)]:
                continue
            try:
                rows = read_mounts()
                item = self._inspect(p, rows)
                require(not item['conflict'], 'Point occupé : intervention locale requise.')
                if item['stale']:
                    self._switch('unmount', p, automatic=True)
                elif item['mounted']:
                    self._remember(p, rows)
                if item['available'] and (not item['mounted'] or item['stale']):
                    self._switch('mount', p, automatic=True)
                self.issues.pop(p['id'], None)
            except Error as exc:
                self.issues[p['id']] = str(exc)
            except OSError:
                self.issues[p['id']] = 'Reconnexion impossible : vérifier le support et les droits locaux.'