"""Opt-in technical catalogue. Only the single background worker touches media."""
from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from copy import deepcopy
from dataclasses import dataclass
import fcntl
import hashlib
import json
import logging
import math
import os
from pathlib import Path
import re
import selectors
import sqlite3
import stat
import subprocess
import threading
import time

from . import source_access

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class _Item:
    source: str
    alias: str
    root: Path
    path: Path
    signature: tuple


@dataclass(frozen=True)
class _Record:
    signature: tuple
    data: dict
    digest: str = ''


class _Cancelled(Exception):
    pass


@contextmanager
def _gate():
    # The maintenance service creates this file on first use, then takes LOCK_EX.
    try:
        gate = source_access.GATE.open('rb')
    except FileNotFoundError:
        if source_access.locked():
            raise _Cancelled
        yield
    else:
        with gate:
            try:
                fcntl.flock(gate, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except OSError:
                raise _Cancelled from None
            yield


def _check(fd, signature):
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or signature != (info.st_ino, info.st_size, info.st_mtime_ns):
        raise OSError('Media changed')


@contextmanager
def _pinned(item):
    # Anchor every component: neither a replaced directory nor a FIFO may
    # redirect a previously approved catalogue path between scan and probe.
    from .library import identity
    if (not item.root.is_absolute() or item.root == Path('/') or '..' in item.path.parts
            or not item.path.is_relative_to(item.root) or identity(item.root) != item.source):
        raise OSError('Invalid source')
    if item.alias:
        if not source_access.enabled() or dict(source_access.roots()).get(item.alias) != item.root:
            raise OSError('Secondary source offline')
    elif source_access.enabled():
        if not source_access.primary_ready(item.root):
            raise OSError('Primary source offline')
    elif os.environ.get('NBX_REQUIRE_MOUNT') == '1' and not item.root.is_mount():
        raise OSError('Not mounted')
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    directory = os.open('/', flags | os.O_DIRECTORY)
    try:
        for part in item.path.parts[1:-1]:
            child = os.open(part, flags | os.O_DIRECTORY, dir_fd=directory)
            os.close(directory)
            directory = child
        fd = os.open(item.path.name, flags, dir_fd=directory)
        try:
            _check(fd, item.signature)
            yield fd
        finally:
            os.close(fd)
    finally:
        os.close(directory)


@contextmanager
def _open(item):
    with _pinned(item) as fd:
        before = os.fstat(fd)
        yield fd
        # Re-open by name as well as checking the pinned inode: replacing the
        # entire path while ffprobe runs leaves the old descriptor readable.
        with _pinned(item) as current:
            after = os.fstat(current)
            if not os.path.samestat(before, after) or before.st_ctime_ns != after.st_ctime_ns:
                raise OSError('Media changed')


_PROBE_SECONDS = 12
_MAX_OUTPUT = 512 * 1024
_HASH_SECONDS = 3600


def _digest(fd, size, stop):
    # Cap throughput at 32 MiB/s. No sampling or partial hashes on error/stop.
    end = time.monotonic() + _HASH_SECONDS
    digest = hashlib.sha256()
    os.lseek(fd, 0, os.SEEK_SET)
    while size > 0:
        if stop.is_set():
            raise _Cancelled
        if time.monotonic() >= end:
            raise TimeoutError
        chunk = os.read(fd, min(size, 1024 * 1024))
        if not chunk:
            raise OSError('Short read')
        digest.update(chunk)
        size -= len(chunk)
        if stop.wait(len(chunk) / (32 * 1024 * 1024)):
            raise _Cancelled
    return digest.hexdigest()


def _probe(fd, stop):
    # stdin is a pinned regular file. /dev/fd/0 retains seeking on older
    # FFmpeg releases without the fd: protocol. No network or playlist formats.
    command = ['ffprobe', '-v', 'error', '-threads', '1', '-cpucount', '1',
               '-max_alloc', '67108864', '-probesize', '5000000', '-analyzeduration', '5000000',
               '-protocol_whitelist', 'file', '-format_whitelist',
               'mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,mpeg,mpegts,mpegvideo',
               '-show_entries', 'format=duration,bit_rate:stream=codec_type,codec_name,width,height,'
               'duration,bit_rate,color_transfer:stream_tags=language:stream_disposition=attached_pic:'
               'chapter=start_time,end_time:chapter_tags=title', '-of', 'json', '/dev/fd/0']
    end = time.monotonic() + _PROBE_SECONDS
    output = bytearray()
    errors = 0
    env = os.environ.copy()
    env.pop('FFREPORT', None)  # Prevent inherited diagnostic file writes.
    with subprocess.Popen(command, stdin=fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env) as proc:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout, selectors.EVENT_READ)
                selector.register(proc.stderr, selectors.EVENT_READ)
                while selector.get_map() or proc.poll() is None:
                    if stop.is_set():
                        raise _Cancelled
                    if time.monotonic() >= end or len(output) + errors > _MAX_OUTPUT:
                        raise TimeoutError
                    for event, _ in selector.select(.05):
                        data = os.read(event.fd, 16384)
                        if not data:
                            selector.unregister(event.fd)
                        elif event.fileobj is proc.stdout:
                            output.extend(data)
                        else:
                            errors += len(data)
        finally:
            if proc.poll() is None:
                proc.kill()
    if proc.returncode or not output or len(output) + errors > _MAX_OUTPUT:
        raise ValueError('Probe failed')
    return json.loads(output), bool(errors)


def _number(value, default=0):
    try:
        value = float(value)
    except (ValueError, TypeError, OverflowError):
        return default
    return value if math.isfinite(value) and 0 <= value < 2**53 else default


def _token(value):
    return value.lower() if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,32}', value) else ''


def _intro(chapters, duration):
    # Never infer an intro from silence, a chapter number or end credits.
    for chapter in chapters:
        title = chapter.get('tags', {}).get('title', '').strip().casefold()
        if not re.fullmatch(r"intro|opening(?: credits| theme)?|g[eé]n[eé]rique(?: d['’]ouverture| de d[eé]but)?", title):
            continue
        start = _number(chapter.get('start_time'), -1)
        end = _number(chapter.get('end_time'))
        if 0 <= start <= 300 and 0 < end - start <= 300 and end < duration:
            return [start, end]
    return []


def _empty(status):
    return dict(status=status, video='', width=0, height=0, bitrate=0, hdr='', audio=[],
                subtitles=[], duration=0, duplicate='', intro=[])


def _technical(raw, errors):
    data = _empty('unreadable')
    video = {}
    for stream in raw.get('streams', []):
        kind = stream.get('codec_type')
        if kind == 'video' and not video and not stream.get('disposition', {}).get('attached_pic'):
            video = stream
        elif kind in ('audio', 'subtitle'):
            tracks = data['audio' if kind == 'audio' else 'subtitles']
            if len(tracks) < 64:
                tracks.append(dict(codec=_token(stream.get('codec_name')),
                                   language=_token(stream.get('tags', {}).get('language'))))
    if not video:
        return data
    container = raw.get('format', {})
    data.update(video=_token(video.get('codec_name')), width=int(_number(video.get('width'))),
                height=int(_number(video.get('height'))),
                bitrate=int(_number(container.get('bit_rate')) or _number(video.get('bit_rate'))),
                duration=_number(container.get('duration')) or _number(video.get('duration')),
                hdr={'smpte2084': 'HDR10', 'arib-std-b67': 'HLG'}.get(video.get('color_transfer'), ''))
    data['intro'] = _intro(raw.get('chapters', []), data['duration'])
    incomplete = not all(data[k] for k in ('video', 'width', 'height', 'duration'))
    data['status'] = 'suspect' if errors or incomplete else 'ok'
    return data


def _cached(data):
    # Never forward arbitrary JSON from disk to the Studio, even after corruption.
    result = _empty(data['status'])
    if result['status'] not in ('ok', 'unreadable', 'suspect', 'unavailable'):
        raise ValueError
    result['video'] = _token(data['video'])
    for field in ('width', 'height', 'bitrate'):
        result[field] = int(_number(data[field]))
    result['duration'] = _number(data['duration'])
    if data['hdr'] in ('HDR10', 'HLG'):
        result['hdr'] = data['hdr']
    for field in ('audio', 'subtitles'):
        result[field] = [dict(codec=_token(t['codec']), language=_token(t['language']))
                         for t in data[field][:64]]
    if data['intro']:
        start, end = data['intro']
        result['intro'] = _intro([dict(start_time=start, end_time=end, tags={'title': 'intro'})],
                                 result['duration'])
    return result


def _local_file(path):
    if path.parent.is_symlink():
        raise OSError('Unsafe library folder')
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise OSError('Unsafe local file')
    return True


class Inspection:
    def __init__(self, folder):
        self.folder = Path(folder)
        self._marker = self.folder / 'inspection.enabled'
        self._db = self.folder / 'inspection.sqlite3'
        try:
            self._enabled = _local_file(self._marker)
        except OSError:
            self._enabled = False
        self._lock = threading.Lock()
        self._reading = threading.Event()
        self._running = False
        self._stop = threading.Event()
        self._items = {}
        self._results = {}
        self._members = defaultdict(set)
        self._cache = {}
        self._done = self._errors = self.revision = 0
        try:
            if not _local_file(self._db):
                return
            with closing(sqlite3.connect(self._db, timeout=.1)) as db:
                for source, key, signature, data, digest in db.execute(
                        'SELECT source,id,signature,data,digest FROM inspection ORDER BY rowid DESC LIMIT 60000'):
                    try:
                        if not digest or re.fullmatch('[a-f0-9]{64}', digest):
                            self._cache[source, key] = _Record(tuple(json.loads(signature)),
                                                              _cached(json.loads(data)), digest)
                    except (TypeError, ValueError, KeyError, RecursionError):
                        continue
        except (OSError, sqlite3.Error):
            log.warning('Inspection: cannot read local cache')

    def _save(self, item, key, record):
        try:
            _local_file(self._db)
            with closing(sqlite3.connect(self._db, timeout=.1)) as db, db:
                db.execute('CREATE TABLE IF NOT EXISTS inspection (source TEXT, id TEXT, signature TEXT,'
                           'data TEXT, digest TEXT, PRIMARY KEY(source,id))')
                db.execute('INSERT OR REPLACE INTO inspection VALUES(?,?,?,?,?)',
                           (item.source, key, json.dumps(record.signature), json.dumps(record.data), record.digest))
        except (OSError, sqlite3.Error):
            log.warning('Inspection: cannot update local cache')

    @property
    def reading(self):
        """Include in source_access.request's busy check, even during stop."""
        return self._reading.is_set()

    def get(self, key):
        with self._lock:
            record = self._results.get(key)
            if not record:
                return {}
            members = self._members.get(record.digest, ())
            # Derive the opaque group label from a catalogue ID, never the media hash.
            group = hashlib.sha256(('group:' + min(members)).encode()).hexdigest()[:16] if len(members) > 1 else ''
        return dict(deepcopy(record.data), duplicate=group)

    def sync(self, library, index):
        roots = getattr(index, 'roots', {})
        identities = getattr(index, 'identities', {})
        items = {key: _Item(library.sources[key], name if name in roots else '',
                            roots.get(name, library.root), path, identities.get(path, ()))
                 for name, group in index.items() for key, path in group.items()
                 if key not in library.inactive and library.paths.get(path) == key}
        with self._lock:
            if items != self._items:
                self._stop.set()
                self._items = items
                self._done = self._errors = 0
            results = {}
            for key, source in library.sources.items():
                record = self._cache.get((source, key))
                if not record:
                    continue
                # The catalogue may have indexed a replacement while inspection was off.
                # Match its last persisted identity even when the source is now offline.
                if key in library.inactive:
                    known = library.offline_signatures.get(key)
                    valid = known and known == ':'.join(map(str, record.signature))
                else:
                    valid = key in items and items[key].signature == record.signature
                if valid:
                    results[key] = record
                else:
                    self._cache.pop((source, key))
            if results != self._results:
                self._results = results
                self._members.clear()
                for key, record in results.items():
                    if record.digest:
                        self._members[record.digest].add(key)
                self.revision += 1
            if self._enabled:
                self._schedule()

    def request(self, body):
        if type(body) is not dict or set(body) != {'op'} or body['op'] not in (
                'inspect', 'inspect_stop', 'inspect_status'):
            return 400, {}
        op = body['op']
        if op == 'inspect' and source_access.locked():
            return 409, {}
        with self._lock:
            if op != 'inspect_status':
                self._enabled = op == 'inspect'
                if not self._enabled:
                    self._stop.set()
                try:
                    present = _local_file(self._marker)
                    if self._enabled and not present:
                        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
                        self._marker.touch(mode=0o600, exist_ok=False)
                    elif not self._enabled and present:
                        self._marker.unlink(missing_ok=True)
                except OSError:
                    self._stop.set()
                    self._enabled = False
                    return 503, {}
                if self._enabled:
                    self._schedule()
            return 200, dict(running=self._running, enabled=self._enabled, total=len(self._items),
                             done=self._done, errors=self._errors)

    def _schedule(self):
        if self._running and not self._stop.is_set():
            return
        self._stop = threading.Event()
        self._done = self._errors = 0
        if not self._running and self._items:
            self._running = True
            threading.Thread(target=self._run, name='inspection', daemon=True).start()

    def _inspect(self, item, stop, cached, candidate):
        self._reading.set()
        try:
            with _gate(), _open(item) as fd:
                if stop.is_set():
                    raise _Cancelled
                digest = cached.digest if cached else ''
                if cached and cached.data['status'] != 'unavailable':
                    data = cached.data
                else:
                    try:
                        data = _technical(*_probe(fd, stop))
                    except (OSError, subprocess.SubprocessError):
                        data = _empty('unavailable')
                    except (ValueError, RecursionError, AttributeError, TypeError):
                        data = _empty('unreadable')
                if candidate and not digest:
                    try:
                        digest = _digest(fd, item.signature[1], stop)
                    except TimeoutError:
                        data = dict(data, status='unavailable')
                return _Record(item.signature, data, digest)
        except (OSError, ValueError):
            return _Record(item.signature, _empty('unavailable'))
        finally:
            self._reading.clear()

    def _run(self):
        while True:
            with self._lock:
                items, stop = self._items, self._stop
            try:
                sizes = Counter(item.signature[1] for item in items.values() if len(item.signature) == 3)
                for key, item in items.items():
                    candidate = len(item.signature) == 3 and sizes[item.signature[1]] > 1
                    with self._lock:
                        if stop.is_set():
                            break
                        cached = self._results.get(key)
                        if cached and cached.data['status'] != 'unavailable' and (not candidate or cached.digest):
                            self._done += 1
                            self._errors += cached.data['status'] != 'ok'
                            continue
                    record = self._inspect(item, stop, cached, candidate)
                    with self._lock:
                        if stop.is_set():
                            break
                        if cached != record:
                            if cached and cached.digest:
                                self._members[cached.digest].discard(key)
                            if record.digest:
                                self._members[record.digest].add(key)
                            self._results[key] = self._cache[item.source, key] = record
                            self.revision += 1
                        self._done += 1
                        self._errors += record.data['status'] != 'ok'
                    self._save(item, key, record)
            except _Cancelled:
                pass
            except Exception:
                log.warning('Inspection: background analysis interrupted')
                with self._lock:
                    self._errors += 1
            with self._lock:
                if stop is self._stop or not self._enabled:
                    self._running = False
                    return
