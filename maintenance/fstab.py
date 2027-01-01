"""Control only the systemd units generated from a single approved fstab row.

No edits, unit creation, enablement, daemon reload, forced or lazy unmounts.
"""
from pathlib import Path
import stat

from . import storage
from .commands import SYSTEMCTL, run
from .policy import require, trusted_dir

DENY = 'Montage système non conforme : vérifiez la configuration locale.'
PREFIX = [SYSTEMCTL, '--no-pager', '--no-ask-password']
DEPENDENTS = ('RequiredBy', 'BoundBy', 'ConsistsOf', 'PropagatesStopTo')
CHECK = ('SourcePath', 'FragmentPath', 'Where', 'What', 'DropInPaths', 'NeedDaemonReload',
         'ForceUnmount', 'LazyUnmount', *DEPENDENTS)


def _entries():
    path = Path('/etc/fstab')
    trusted_dir(path.parent)
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022
            and info.st_size <= 1024 * 1024, DENY)
    lines = path.read_text(encoding='ascii', errors='replace').splitlines()
    return [s.split() for s in lines if s.strip() and not s.lstrip().startswith('#')]


def _opts(p, path):
    lines = [parts for parts in _entries() if len(parts) >= 2 and parts[1].rstrip('/') == path]
    require(len(lines) == 1 and len(lines[0]) >= 4, DENY)
    source, target, fs, options = lines[0][:4]
    kinds = ('cifs',) if p['type'] == 'smb' else ('nfs', 'nfs4')
    require(source == p['source'] and target == path and fs in kinds, DENY)
    flags = set(options.split(','))
    require(('noauto' in flags or 'x-systemd.automount' in flags) and
            not flags.intersection(('bind', 'rbind', 'user', 'users', 'owner', 'group')), DENY)
    return flags


def _checked(unit, p, path):
    raw = run([*PREFIX, 'show', '--all', '--property=' + ','.join(CHECK), unit], 'Vérification du montage', timeout=5)
    values = dict(line.split('=', 1) for line in raw.splitlines() if '=' in line)
    require(values.get('Where') == path and values.get('SourcePath') == '/etc/fstab'
            and values.get('FragmentPath') == '/run/systemd/generator/' + unit
            and values.get('DropInPaths') == '' and values.get('NeedDaemonReload') == 'no'
            and all(values.get(key) == '' for key in DEPENDENTS), DENY)
    if unit.endswith('.mount'):
        require(values.get('What') == p['source'] and values.get('ForceUnmount') == 'no'
                and values.get('LazyUnmount') == 'no', DENY)


class Fstab:
    def independent(self, target):
        require(not any(len(parts) >= 2 and parts[1].rstrip('/') == target for parts in _entries()), DENY)

    def inspect(self, p, path, rows):
        flags = _opts(p, path)
        demand = 'x-systemd.automount' in flags
        here = [r for r in rows if r.target == path]
        autofs = [r for r in here if r.kind == 'autofs']
        volumes = [r for r in here if r.kind != 'autofs']
        kinds = ('cifs',) if p['type'] == 'smb' else ('nfs', 'nfs4')
        require(not any(r.target.startswith(path + '/') or (r.target != '/' and path.startswith(r.target + '/'))
                        for r in rows), DENY)
        require(len(autofs) <= int(demand) and all(r.source == 'systemd-1' for r in autofs), DENY)
        require(len(volumes) <= 1 and all(r.source == p['source'] and r.kind in kinds and r.root == '/'
                                          for r in volumes), DENY)
        return 'demand' if demand else 'manual'

    def switchable(self, p, path):
        flags = _opts(p, path)
        return flags.issuperset(storage.FLAGS) and not flags.intersection(('rw', 'suid', 'dev', 'exec'))

    def switch(self, p, path, mounting):
        before = storage.read_mounts()
        mode = self.inspect(p, path, before)
        # A pre-existing rw host share may be observed/adopted, never recreated as rw.
        require(self.switchable(p, path), DENY)
        here = [r for r in before if r.target == path]
        require(any(r.kind != 'autofs' for r in here) != mounting, DENY)
        require(all(r.kind == 'autofs' or r.flags.issuperset(storage.FLAGS) for r in here), DENY)
        trusted_dir(Path(path).parent)
        if not here:
            trusted_dir(Path(path))
            require(not any(Path(path).iterdir()), DENY)
        stem = path[1:].replace('-', r'\x2d').replace('/', '-')
        units = [stem + '.mount']
        if mode == 'demand':
            units.append(stem + '.automount')
        for unit in units:
            _checked(unit, p, path)
        current = storage.read_mounts()
        require(self.inspect(p, path, current) == mode and self.switchable(p, path)
                and [r for r in current if r.target == path] == here, DENY)
        # One ordered transaction for both units; no competing mount(8) on this target.
        run([*PREFIX, '--job-mode=fail', 'start' if mounting else 'stop', *units],
            'Commande du montage système', timeout=60, capture=False)
        if not mounting:
            require(not any(r.target == path for r in storage.read_mounts()), DENY)