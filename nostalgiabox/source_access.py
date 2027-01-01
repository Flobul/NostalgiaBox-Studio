"""Player half of the maintenance interlock. No privileged operations."""
from concurrent.futures import Future
import fcntl
import json
import os
from pathlib import Path
import re
from threading import Thread

GATE = Path('/run/nbx-maint/storage.lock')
BASE = Path('/srv/nostalgiabox/sources')
PUBLISHED = Path('/run/nbx-maint/sources.json')
ID = r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}'


def enabled():
    return os.environ.get('NBX_STORAGE') == '1'


def locked():
    try:
        with GATE.open('rb') as fd:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        return False
    except FileNotFoundError:
        return False
    except OSError:
        return True


def _probe(target, done):
    # Read a directory entry in the actual player namespace and account. Never return names.
    ok = False
    try:
        if os.statvfs(target).f_flag & os.ST_RDONLY and os.access(target, os.R_OK | os.X_OK):
            with os.scandir(target) as entries:
                next(entries, None)
                ok = True
    except OSError:
        pass
    finally:
        done.set_result(ok)


def request(studio, body):
    app, local = studio.app, studio.local
    if (not locked() or not app.standby or app._switch_deadline is not None or local.tv.in_break
            or studio.media.inspection.reading
            or studio.scanning or (local.warm and not local.warm.done())
            or (studio.probe and not studio.probe.done())):
        return 409, {}
    if not body:
        return 200, dict(root=str(studio.root), demand=studio.demand, extra=enabled())
    if set(body) == {'standby_once'} and body['standby_once'] is True:
        import json
        state = local.state()
        marker = local.folder / 'standby.once'
        try:
            with os.fdopen(os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600), 'w') as f:
                json.dump({key:state[key] for key in ('channel', 'volume', 'muted')}, f)
                f.flush()
                os.fsync(f.fileno())
        except OSError:
            return 409, {}
        return 200, {}
    if set(body) == {'refresh'} and body['refresh'] is True:
        studio.refresh_sources = True
        return 200, {}
    if set(body) == {'probe'} and type(body['probe']) is str:
        path = Path(body['probe'])
        parent = BASE if enabled() else studio.root
        if path == studio.root or (path.parent == parent and re.fullmatch(ID, path.name)):
            studio.probe = Future()
            Thread(target=_probe, args=(path, studio.probe), daemon=True).start()
            return 200, studio.probe
    return 400, {}


def primary_ready(root):
    if not enabled():
        return True
    if locked():
        return False
    if os.environ.get('NBX_REQUIRE_MOUNT') != '1':
        return True
    from .station_info import _media_mounts
    rows = _media_mounts(root)
    return bool(rows and len(rows) == 1 and rows[0]['target'] == str(root) and rows[0]['read_only'])


def approved():
    try:
        names = json.loads(PUBLISHED.read_bytes())
    except FileNotFoundError:
        return []
    if (type(names) is not list or len(names) > 16 or
            not all(isinstance(s, str) and re.fullmatch(ID, s) for s in names)):
        raise ValueError('Invalid source manifest')
    return names


def roots():
    from .station_info import _media_mounts
    if locked():
        raise OSError('Storage busy')
    for name in approved():
        path = BASE / name
        rows = _media_mounts(path)
        visible = rows and len(rows) == 1 and rows[0]['target'] == str(path) and rows[0]['read_only']
        yield '@' + name, path if visible else None