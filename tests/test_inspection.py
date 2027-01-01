"""Exercise inspection independently of the TV/Studio integration."""
import fcntl
import hashlib
import json
import os
import threading
import shutil
import subprocess
import time
from types import SimpleNamespace

import pytest

from nostalgiabox import source_access
from nostalgiabox.library import identity
from nostalgiabox.studio import catalogue


@pytest.fixture
def media(tmp_path, monkeypatch):
    monkeypatch.setattr(source_access, 'GATE', tmp_path / 'storage.lock')
    monkeypatch.delenv('NBX_STORAGE', raising=False)
    monkeypatch.delenv('NBX_REQUIRE_MOUNT', raising=False)
    root = tmp_path / 'media'
    (root / 'Films').mkdir(parents=True)
    return root / 'Films' / 'Private.mkv'


def sync(engine, media):
    root = media.parent.parent
    index = catalogue(root)
    paths = {p: k for group in index.values() for k, p in group.items()}
    sources = {k: identity(index.roots.get(name, root)) for name, group in index.items() for k in group}
    engine.sync(SimpleNamespace(root=root, paths=paths, sources=sources, inactive=set()), index)
    return paths[media]


def status(engine, op='inspect_status'):
    code, state = engine.request({'op': op})
    assert code == 200
    return state


def wait(engine):
    deadline = time.monotonic() + 5
    while status(engine)['running']:
        assert time.monotonic() < deadline
        time.sleep(.01)
    return status(engine)


def test_explicit_opt_in_and_stop_survive_restart(tmp_path, media):
    from nostalgiabox.inspection import Inspection
    media.write_bytes(b'broken')
    folder = tmp_path / 'library'
    engine = Inspection(folder)
    key = sync(engine, media)
    assert not engine.get(key) and not engine.reading
    assert status(engine) == dict(running=False, enabled=False, done=0, total=1, errors=0)
    assert engine.request({'op': 'inspect', 'path': str(media)})[0] == 400
    assert not status(engine)['enabled']
    assert status(engine, 'inspect')['enabled']
    assert wait(engine) == dict(running=False, enabled=True, done=1, total=1, errors=1)
    assert engine.get(key)['status'] == ('unreadable' if shutil.which('ffprobe') else 'unavailable')
    assert engine.revision > 0
    assert 'Private' not in json.dumps(engine.get(key))
    engine = Inspection(folder)
    assert status(engine)['enabled']
    sync(engine, media)
    assert wait(engine)['done'] == 1
    assert not status(engine, 'inspect_stop')['enabled']
    media.write_bytes(b'changed file')
    engine = Inspection(folder)
    sync(engine, media)
    assert not status(engine)['enabled'] and not status(engine)['running']
    assert not engine.get(key)


@pytest.fixture
def movie(media, tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        pytest.skip('requires ffmpeg and ffprobe')
    sub = tmp_path / 'subtitle.srt'
    sub.write_text('1\n00:00:00,000 --> 00:00:01,000\nHello\n')
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                    'color=s=128x72:d=4:r=2,setparams=color_trc=smpte2084:colorspace=bt2020nc:color_primaries=bt2020',
                    '-f', 'lavfi', '-i', 'anullsrc=d=4', '-i', str(sub),
                    '-f', 'ffmetadata', '-i', 'pipe:0', '-map_chapters', '3',
                    '-metadata:s:a:0', 'language=fra', '-metadata:s:s:0', 'language=eng',
                    '-threads', '1', '-c:v', 'mpeg4', '-color_trc', 'smpte2084',
                    '-c:a', 'pcm_s16le', '-c:s', 'srt', str(media)],
                   input=';FFMETADATA1\n[CHAPTER]\nTIMEBASE=1/1000\nSTART=500\nEND=2000\ntitle=Générique\n'.encode(),
                   check=True, timeout=10)
    return media


def test_technical_data_from_real_media(tmp_path, movie):
    from nostalgiabox.inspection import Inspection
    original = movie.read_bytes()
    engine = Inspection(tmp_path / 'library')
    key = sync(engine, movie)
    status(engine, 'inspect')
    assert wait(engine)['errors'] == 0
    data = engine.get(key)
    assert data['bitrate'] > 0
    assert data == dict(status='ok', video='mpeg4', width=128, height=72, hdr='HDR10',
                        duration=4, intro=[.5, 2], duplicate='', bitrate=data['bitrate'],
                        audio=[dict(codec='pcm_s16le', language='fra')],
                        subtitles=[dict(codec='subrip', language='eng')])
    data['audio'].clear()
    assert engine.get(key)['audio']
    assert movie.read_bytes() == original


@pytest.mark.parametrize('title,start,end,expected', [
    ('Opening', '0', '90', [0, 90]), ('Intro', 8, 92, [8, 92]),
    ('Générique de fin', 0, 50, []), ('Introduction au film', 5, 15, []),
    ('Intro', 'nan', 30, []), ('Opening', 4, 3, []), ('Intro', 600, 800, []),
    ('Intro', 0, 600, []), ('Intro', -1, 1, []), ('Intro', 0, 9000, [])])
def test_only_safe_named_chapters_and_public_fields(title, start, end, expected):
    from nostalgiabox.inspection import _technical
    raw = {'format': {'duration': '900', 'filename': '/private', 'bit_rate': 'inf'},
           'streams': [{'codec_type': 'video', 'codec_name': 'mjpeg', 'disposition': {'attached_pic': 1}},
                       {'codec_type': 'video', 'codec_name': 'hevc', 'color_transfer': 'arib-std-b67',
                        'width': 1920, 'height': 1080},
                       {'codec_type': 'audio', 'codec_name': 'aac', 'tags': {'language': '/private'}}],
           'chapters': [{'start_time': start, 'end_time': end, 'tags': {'title': title}}]}
    data = _technical(raw, True)
    assert data['status'] == 'suspect' and data['intro'] == expected
    assert data['video'] == 'hevc' and data['hdr'] == 'HLG'
    assert '/private' not in json.dumps(data, allow_nan=False)


def test_cache_survives_restart_offline_and_tracks_source(tmp_path, movie, monkeypatch):
    from nostalgiabox import inspection
    folder = tmp_path / 'library'
    engine = inspection.Inspection(folder)
    key = sync(engine, movie)
    status(engine, 'inspect')
    assert wait(engine)['errors'] == 0
    data = engine.get(key)
    probes = []
    original = inspection._probe

    def probe(fd, stop):
        probes.append(fd)
        return original(fd, stop)

    monkeypatch.setattr(inspection, '_probe', probe)
    engine = inspection.Inspection(folder)
    root = movie.parent.parent
    signature = ':'.join(map(str, catalogue(root).identities[movie]))
    engine.sync(SimpleNamespace(root=root, paths={}, sources={key: identity(root)}, inactive={key},
                                offline_signatures={key: signature}), {})
    assert engine.get(key) == data
    sync(engine, movie)
    assert wait(engine)['done'] == 1 and engine.get(key) == data
    revision = engine.revision
    status(engine, 'inspect')
    assert wait(engine)['done'] == 1 and engine.revision == revision
    assert probes == []
    monkeypatch.setenv('NBX_SOURCE_ID', 'different disk')
    sync(engine, movie)
    assert wait(engine)['errors'] == 0 and len(probes) == 1
    assert engine.revision > revision
    movie.write_bytes(b'changed')
    sync(engine, movie)
    assert wait(engine)['errors'] == 1 and len(probes) == 2
    assert engine.get(key)['status'] == 'unreadable'
    status(engine, 'inspect_stop')
    engine = inspection.Inspection(folder)
    sync(engine, movie)
    assert engine.get(key)['status'] == 'unreadable'
    assert not status(engine)['running'] and len(probes) == 2


def test_hash_only_size_candidates_full_content_and_refresh_groups(tmp_path, movie, monkeypatch):
    from nostalgiabox import inspection
    original = movie.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    folder = tmp_path / 'library'
    engine = inspection.Inspection(folder)
    first = sync(engine, movie)
    status(engine, 'inspect')
    assert wait(engine)['done'] == 1
    assert all(digest.encode() not in p.read_bytes() for p in folder.iterdir())
    twin = movie.with_name('Twin.mkv')
    twin.write_bytes(original)
    different = movie.with_name('SameSize.mkv')
    middle = len(original) // 2
    different.write_bytes(original[:middle] + bytes([original[middle] ^ 1]) + original[middle+1:])
    keys = {path: k for k, path in catalogue(movie.parent.parent)['Films'].items()}
    sync(engine, movie)
    assert wait(engine)['done'] == 3
    group = engine.get(first)['duplicate']
    assert group and group == engine.get(keys[twin])['duplicate']
    assert not engine.get(keys[different])['duplicate']
    assert group not in digest and digest[:12] not in json.dumps(engine.get(first))
    assert any(digest.encode() in p.read_bytes() for p in folder.iterdir())
    reads = []
    monkeypatch.setattr(inspection, '_open', lambda item: reads.append(item))
    engine = inspection.Inspection(folder)
    sync(engine, movie)
    assert wait(engine)['done'] == 3 and not reads
    assert engine.get(first)['duplicate'] == group
    rev = engine.revision
    twin.unlink()
    sync(engine, movie)
    assert wait(engine)['done'] == 2 and not reads
    assert engine.get(first)['duplicate'] == '' and engine.get(keys[twin]) == {}
    assert engine.revision > rev


def test_maintenance_lock_and_stop_during_blocked_probe(tmp_path, media, monkeypatch):
    from nostalgiabox import inspection
    media.write_bytes(b'old')
    engine = inspection.Inspection(tmp_path / 'library')
    key = sync(engine, media)
    entered, release = threading.Event(), threading.Event()

    def blocked(fd, stop):
        entered.set()
        assert release.wait(3)
        return {}, False

    monkeypatch.setattr(inspection, '_probe', blocked)
    with source_access.GATE.open('wb') as gate:
        fcntl.flock(gate, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert engine.request({'op': 'inspect'})[0] == 409
        assert not status(engine)['enabled']
        fcntl.flock(gate, fcntl.LOCK_UN)
        status(engine, 'inspect')
        try:
            assert entered.wait(1) and engine.reading
            with pytest.raises(BlockingIOError):
                fcntl.flock(gate, fcntl.LOCK_EX | fcntl.LOCK_NB)
            start = time.monotonic()
            assert not status(engine, 'inspect_stop')['enabled']
            sync(engine, media)
            assert not engine.get(key) and engine.reading
            assert time.monotonic() - start < 1
        finally:
            release.set()
        assert wait(engine)['done'] == 0 and not engine.reading
        assert not engine.get(key)
        fcntl.flock(gate, fcntl.LOCK_EX | fcntl.LOCK_NB)


@pytest.mark.parametrize('replacement', ['symlink', 'parent', 'fifo', 'new', 'source'])
def test_never_probe_stale_index(tmp_path, media, monkeypatch, replacement):
    from nostalgiabox import inspection
    media.write_bytes(b'old')
    engine = inspection.Inspection(tmp_path / 'library')
    key = sync(engine, media)
    probes = []
    monkeypatch.setattr(inspection, '_probe', lambda fd, stop: probes.append(fd))
    if replacement == 'parent':
        media.parent.rename(tmp_path / 'moved')
        media.parent.symlink_to(tmp_path / 'moved')
    elif replacement == 'source':
        monkeypatch.setenv('NBX_SOURCE_ID', 'unrelated disk')
    else:
        media.rename(tmp_path / 'old')
        if replacement == 'fifo':
            os.mkfifo(media)
        elif replacement == 'symlink':
            media.symlink_to(tmp_path / 'old')
        else:
            media.write_bytes(b'new')
    status(engine, 'inspect')
    assert wait(engine)['errors'] == 1 and not probes
    assert engine.get(key)['status'] == 'unavailable'


def test_replacement_during_probe_cannot_publish_stale_data(tmp_path, movie, monkeypatch):
    from nostalgiabox import inspection
    engine = inspection.Inspection(tmp_path / 'library')
    key = sync(engine, movie)
    original = inspection._probe

    def swap(fd, stop):
        movie.rename(tmp_path / 'old')
        movie.write_bytes(b'new')
        return original(fd, stop)

    monkeypatch.setattr(inspection, '_probe', swap)
    status(engine, 'inspect')
    assert wait(engine)['errors'] == 1
    assert engine.get(key)['status'] == 'unavailable' and not engine.get(key)['intro']


def test_hash_timeout_never_groups_or_discards_valid_probe(tmp_path, movie, monkeypatch):
    from nostalgiabox import inspection
    monkeypatch.setattr(inspection, '_HASH_SECONDS', 0)
    movie.with_name('Twin.mkv').write_bytes(movie.read_bytes())
    engine = inspection.Inspection(tmp_path / 'library')
    key = sync(engine, movie)
    status(engine, 'inspect')
    assert wait(engine)['errors'] == 2
    assert not engine.get(key)['duplicate'] and engine.get(key)['width'] == 128


def test_disabled_and_unsafe_marker_cannot_activate_scan(tmp_path, media):
    from nostalgiabox.inspection import Inspection
    media.write_bytes(b'private')
    before = media.stat().st_mtime_ns
    folder = tmp_path / 'library'
    folder.mkdir()
    os.link(media, folder / 'inspection.enabled')
    engine = Inspection(folder)
    assert not status(engine)['enabled']
    assert engine.request({'op': 'inspect'})[0] == 503
    assert media.stat().st_mtime_ns == before


def test_unavailable_ffprobe_is_retried_on_rescan(tmp_path, movie, monkeypatch):
    from nostalgiabox.inspection import Inspection
    engine = Inspection(tmp_path / 'library')
    key = sync(engine, movie)
    with monkeypatch.context() as m:
        m.setenv('PATH', str(tmp_path))
        status(engine, 'inspect')
        assert wait(engine)['errors'] == 1 and engine.get(key)['status'] == 'unavailable'
    sync(engine, movie)
    assert wait(engine)['errors'] == 0 and engine.get(key)['status'] == 'ok'


def test_local_playlist_disguised_as_video_is_rejected(tmp_path, movie):
    from nostalgiabox.inspection import Inspection
    movie.rename(tmp_path / 'original.mkv')
    movie.write_text(f"ffconcat version 1.0\nfile '{tmp_path / 'original.mkv'}'\n")
    engine = Inspection(tmp_path / 'library')
    key = sync(engine, movie)
    status(engine, 'inspect')
    assert wait(engine)['errors'] == 1 and not engine.get(key)['video']


def test_blocked_subprocess_is_killed_on_stop_or_deadline(tmp_path, media, monkeypatch):
    from nostalgiabox import inspection
    # Real child with no media processing, deliberately hangs until killed.
    binary = tmp_path / 'ffprobe'
    binary.write_text('#!/bin/sh\n: > "$STARTED"\nexec /bin/sleep 15\n')
    binary.chmod(0o700)
    started = tmp_path / 'started'
    monkeypatch.setenv('STARTED', str(started))
    monkeypatch.setenv('PATH', str(tmp_path))
    media.write_bytes(b'video')
    engine = inspection.Inspection(tmp_path / 'library')
    key = sync(engine, media)
    status(engine, 'inspect')
    until = time.monotonic() + 2
    while not started.exists():
        assert time.monotonic() < until
        time.sleep(.01)
    status(engine, 'inspect_stop')
    assert wait(engine)['done'] == 0 and not engine.reading and not engine.get(key)
    monkeypatch.setattr(inspection, '_PROBE_SECONDS', .1)
    status(engine, 'inspect')
    assert wait(engine)['errors'] == 1 and engine.get(key)['status'] == 'unavailable'


def test_extra_root_is_not_opened_when_offline(tmp_path, movie, monkeypatch):
    from nostalgiabox import inspection
    root = movie.parent.parent
    extra = tmp_path / 'extra'
    extra.mkdir()
    other = extra / 'copy.mkv'
    other.write_bytes(movie.read_bytes())
    monkeypatch.setenv('NBX_STORAGE', '1')
    monkeypatch.setattr(source_access, 'roots', lambda: [('@second', extra)])
    index = catalogue(root)
    key = next(iter(index['@second']))
    main = next(iter(index['Films']))
    lib = SimpleNamespace(root=root, paths={movie: main, other: key},
                          sources={main: identity(root), key: identity(extra)}, inactive={key}, offline_signatures={})
    engine = inspection.Inspection(tmp_path / 'library')
    engine.sync(lib, index)
    status(engine, 'inspect')
    assert wait(engine)['total'] == 1 and not engine.get(key)
    lib.inactive.clear()
    engine.sync(lib, index)
    assert wait(engine)['done'] == 2
    assert engine.get(key)['duplicate'] and engine.get(main)['duplicate'] == engine.get(key)['duplicate']


def test_revoked_primary_is_not_read_after_catalogue(tmp_path, media, monkeypatch):
    from nostalgiabox import inspection
    media.write_bytes(b'old')
    engine = inspection.Inspection(tmp_path / 'library')
    key = sync(engine, media)
    monkeypatch.setenv('NBX_STORAGE', '1')
    monkeypatch.setattr(source_access, 'primary_ready', lambda root: False)
    probes = []
    monkeypatch.setattr(inspection, '_probe', lambda fd, stop: probes.append(fd))
    status(engine, 'inspect')
    assert wait(engine)['errors'] == 1 and not probes
    assert engine.get(key)['status'] == 'unavailable'


def test_latest_sync_wins_without_parallel_probes(tmp_path, movie, monkeypatch):
    from nostalgiabox import inspection
    engine = inspection.Inspection(tmp_path / 'library')
    key = sync(engine, movie)
    entered, release = threading.Event(), threading.Event()
    seen = []
    original = inspection._probe

    def blocked(fd, stop):
        seen.append(os.fstat(fd).st_size)
        if len(seen) == 1:
            entered.set()
            assert release.wait(3)
            assert stop.is_set()
        return original(fd, stop)

    monkeypatch.setattr(inspection, '_probe', blocked)
    size = movie.stat().st_size
    status(engine, 'inspect')
    try:
        assert entered.wait(1)
        movie.rename(tmp_path / 'old')
        movie.write_bytes(b'broken')
        sync(engine, movie)
        sync(engine, movie)
        assert seen == [size] and not engine.get(key)
    finally:
        release.set()
    assert wait(engine)['done'] == 1 and seen == [size, 6]
    assert engine.get(key)['status'] == 'unreadable'


def test_cooperative_cancel_during_hash_never_saves_partial(tmp_path, media, monkeypatch):
    from nostalgiabox import inspection
    media.write_bytes(b'x' * (3 * 1024 * 1024))
    media.with_name('Twin.mkv').write_bytes(media.read_bytes())
    engine = inspection.Inspection(tmp_path / 'library')
    key = sync(engine, media)
    started = threading.Event()
    original = inspection._digest

    def digest(fd, size, stop):
        started.set()
        return original(fd, size, stop)

    monkeypatch.setattr(inspection, '_digest', digest)
    status(engine, 'inspect')
    assert started.wait(2)
    assert not status(engine, 'inspect_stop')['enabled']
    assert wait(engine)['done'] == 0 and not engine.get(key)
    status(engine, 'inspect')
    assert wait(engine)['done'] == 2 and engine.get(key)['duplicate']


def test_probe_cannot_write_reports_from_environment(tmp_path, movie, monkeypatch):
    from nostalgiabox.inspection import Inspection
    report = tmp_path / 'report.log'
    monkeypatch.setenv('FFREPORT', f'file={report}:level=48')
    engine = Inspection(tmp_path / 'library')
    sync(engine, movie)
    status(engine, 'inspect')
    assert wait(engine)['errors'] == 0
    assert not report.exists()


def test_offline_restart_rejects_replaced_file_but_keeps_unchanged_one(tmp_path, movie):
    from nostalgiabox.library import Library
    root = movie.parent.parent
    other = movie.with_name('Other.mkv')
    shutil.copyfile(movie, other)
    library = Library(tmp_path, root)
    library.sync(catalogue(root))
    key, keep = library.paths[movie], library.paths[other]
    status(library.inspection, 'inspect')
    assert wait(library.inspection)['errors'] == 0
    assert library.inspection.get(keep)['duplicate']
    status(library.inspection, 'inspect_stop')
    movie.write_bytes(b'replaced without another inspection')
    library.sync(catalogue(root))
    assert not library.inspection.get(key)
    root.rename(tmp_path / 'disconnected')
    reopened = Library(tmp_path, root)
    reopened.sync({})
    assert reopened.inactive == {key, keep}
    assert not reopened.inspection.get(key)
    assert reopened.inspection.get(keep)['status'] == 'ok'
    assert not reopened.inspection.get(keep)['duplicate']


def test_invalidated_cache_does_not_reappear_offline(tmp_path, movie):
    from nostalgiabox.inspection import Inspection
    engine = Inspection(tmp_path / 'library')
    key = sync(engine, movie)
    status(engine, 'inspect')
    assert wait(engine)['errors'] == 0
    status(engine, 'inspect_stop')
    movie.write_bytes(b'changed')
    sync(engine, movie)
    assert not engine.get(key)
    root = movie.parent.parent
    engine.sync(SimpleNamespace(root=root, paths={}, sources={key: identity(root)}, inactive={key},
                                offline_signatures={}), {})
    assert not engine.get(key)
