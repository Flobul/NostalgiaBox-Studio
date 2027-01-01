"""Dynamic lineups must survive playback and asynchronous catalogue changes."""
import os
from types import SimpleNamespace

from tests.test_studio import edit, setup_studio


def test_last_unseen_does_not_restart_at_eof(tmp_path, monkeypatch):
    app, player, clock = setup_studio(tmp_path, monkeypatch)
    station, studio = app.local.station, app.local.studio
    body = edit(app)
    body['channels'][0].update(rule={'unseen': True}, shuffle=False)
    assert app.local.request('update', body)[0] == 200
    assert station.request(dict(op='save', revision=0, values=dict(station.v, history=True)))[0] == 200
    for path in app.lineup.current.episodes:
        assert station.request(dict(op='mark', id=studio.media.paths[path], seen=True))[0] == 200
    playing = player.current
    clock.advance(2)
    studio.poll()
    assert player.current == playing
    player.finish_current()
    app.step()
    assert app.lineup.current.is_empty and app._playing_path is None
    app.shutdown()


def test_atomic_replacement_is_detected_by_two_auto_scans(tmp_path, monkeypatch):
    app, player, clock = setup_studio(tmp_path, monkeypatch)
    studio = app.local.studio
    app.local.features['auto_scan'] = True
    # Establish a stable index after the first startup created its state folder.
    for _ in range(2):
        clock.advance(16)
        assert studio.rescan(automatic=True)[0] == 200
        studio.future.result(timeout=3)
        studio.poll()
    path = player.current
    old = path.stat()
    replacement = path.with_suffix('.tmp')
    replacement.write_bytes(path.read_bytes())
    os.utime(replacement, ns=(old.st_atime_ns, old.st_mtime_ns))
    replacement.replace(path)
    assert path.stat().st_ino != old.st_ino
    for i in range(2):
        clock.advance(16)
        assert studio.rescan(automatic=True)[0] == 200
        studio.future.result(timeout=3)
        studio.poll()
        assert studio.index.identities[path][0] == (path.stat().st_ino if i else old.st_ino)
    app.shutdown()


def test_analysis_finishing_between_plan_and_install(tmp_path, monkeypatch):
    app, _, clock = setup_studio(tmp_path, monkeypatch)
    studio = app.local.studio
    inspection = SimpleNamespace(revision=0, get=lambda k: {'audio': [{'language': 'fra'}]} if inspection.revision else {})
    monkeypatch.setattr(studio.media, 'inspection', inspection)
    install = studio.install_plan

    def finish(*args, **kwargs):
        inspection.revision += 1
        return install(*args, **kwargs)

    monkeypatch.setattr(studio, 'install_plan', finish)
    body = edit(app)
    body['channels'][1]['rule'] = dict(language='fra')
    assert app.local.request('update', body)[0] == 200
    clock.advance(2)
    studio.poll()
    assert list(app.lineup)[1].episodes
    app.shutdown()


def test_discovery_timestamp_is_not_repeated_in_bulk_view(tmp_path, monkeypatch):
    app, player, _ = setup_studio(tmp_path, monkeypatch)
    studio = app.local.studio
    assert studio.media.meta(studio.media.paths[player.current])['added'] > 0
    assert all('added' not in row['meta'] for rows in studio.view()['library'].values() for row in rows)
    app.shutdown()
