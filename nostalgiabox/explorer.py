"""Browse only the index. A single standby probe reads at most 16 MiB."""
from concurrent.futures import Future
import os
import re
import stat
from threading import Thread
import time

from . import source_access


def _read(path, fingerprint, future, app):
    start = time.monotonic()
    count = 0
    fd = None
    try:
        for part in path.parts:
            new = os.open(part, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=fd)
            if fd is not None:
                os.close(fd)
            fd = new
        s = os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or (s.st_ino, s.st_size, s.st_mtime_ns) != fingerprint:
            raise ValueError()
        for _ in range(64):
            if not app.standby or time.monotonic()-start > 5:
                raise ValueError()
            buf = os.read(fd, 262144)
            if not buf:
                break
            count += len(buf)
        elapsed = time.monotonic()-start
        if not count or elapsed > 5:
            raise ValueError()
        result = dict(state='done', bytes=count, rate=round(count/max(elapsed, .000001)))
    except (OSError, ValueError):
        result = dict(state='error')
    finally:
        if fd is not None:
            os.close(fd)
    future.set_result(result)


def request(studio, body):
    index = studio.index
    if body == {'op':'result'}:
        job = getattr(studio, 'read_job', None)
        if job is None:
            return 404, {}
        return 200, job.result() if job.done() else dict(state='reading')
    if body.get('op') == 'list' and set(body)=={'op','folder','offset'}:
        folder, offset = body['folder'], body['offset']
        if (type(folder) is not str or (folder and folder not in studio.directories)
                or type(offset) is not int or not 0 <= offset <= 30000):
            return 400, {}
        prefix = folder+'/' if folder else ''
        entries = [dict(name=p[len(prefix):], directory=True) for p in studio.directories
                   if p.startswith(prefix) and '/' not in p[len(prefix):]]
        top = folder.split('/')[0]
        if folder:
            from .studio import media_path
            parent = media_path(index, studio.root, folder)
            entries.extend(dict(name=p.name, id=k, size=index.signature[p][0])
                           for k,p in index.get(top, {}).items() if p.parent == parent)
        return 200, dict(files=entries[offset:offset+60], total=len(entries),
                         offline=sorted(x or '/' for x in index.offline), scanning=studio.scanning)
    key = body.get('id')
    if (body.get('op') != 'read' or set(body) != {'op','id'} or not isinstance(key,str)
            or not re.fullmatch('[a-f0-9]{20}', key)):
        return 400, {}
    if (not studio.app.standby or studio.scanning or source_access.locked()
            or studio.app._switch_deadline is not None or studio.local.tv.in_break
            or (studio.probe and not studio.probe.done())):
        return 409, {}
    for top, rows in index.items():
        if key not in rows:
            continue
        if (top if top in index.roots else None) in index.offline:
            return 409, {}
        path = rows[key]
        if not path.is_absolute() or '..' in path.parts or path not in index.identities:
            return 409, {}
        studio.read_job = studio.probe = Future()
        try:
            Thread(target=_read, args=(path,index.identities[path],studio.probe,studio.app), daemon=True).start()
        except RuntimeError:
            studio.probe.set_result(dict(state='error'))
            return 503, {}
        return 202, {}
    return 404, {}
