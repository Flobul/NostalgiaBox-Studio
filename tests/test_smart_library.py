import base64
import io
from pathlib import Path

from PIL import Image

from nostalgiabox.library import Library
from nostalgiabox.studio import catalogue


def sample(tmp_path):
    root = tmp_path / 'media'
    folder = root / 'TV'
    folder.mkdir(parents=True)
    for number in [1, 3, 5]:
        (folder / f'Mini.S01E{number:02}.mkv').write_bytes(bytes([number]))
    lib = Library(tmp_path / 'state', root)
    lib.sync(catalogue(root))
    key = next(k for k in lib.entries if lib.meta(k)['episode'] == 'S01E01')
    return lib, key


def test_organize_and_first_seen_survive_rename_and_reopen(tmp_path, monkeypatch):
    monkeypatch.setattr('time.time', lambda: 1700000000)
    lib, key = sample(tmp_path)
    fields = dict(tags='Noël, Jeunesse, NOËL', collections='Vacances, Famille')
    save = dict(op='save', id=key, revision=0, fields=fields)
    status, result = lib.request(save)
    assert status == 200
    assert result['changes'][key]['tags'] == ['Noël', 'Jeunesse']
    assert lib.request(save)[0] == 409
    assert lib.request(dict(save, revision=1, fields={'tags':'x'*65}))[0] == 400
    old = lib.root / lib.entries[key][0]
    new = old.with_name('Renamed.S01E01.mkv')
    old.rename(new)
    monkeypatch.setattr('time.time', lambda: 1800000000)
    fresh = Library(tmp_path / 'state', lib.root)
    fresh.sync(catalogue(lib.root))
    item = fresh.meta(fresh.paths[new])
    assert item['added'] == 1700000000
    assert item['collections'] == ['Vacances', 'Famille']
    assert new.read_bytes() == bytes([1])

def jpeg(color):
    out = io.BytesIO()
    Image.new('RGB', (840, 240), color).save(out, 'JPEG')
    return base64.b64encode(out.getvalue()).decode()


def test_wide_artwork_independent_of_poster(tmp_path):
    lib, key = sample(tmp_path)
    save = dict(op='save', id=key, revision=0, fields={'title':'Mini'})
    assert lib.request(dict(save, banner='../file'))[0] == 400
    images = dict(image=jpeg('red'), banner=jpeg('blue'), backdrop=jpeg('green'))
    assert lib.request(dict(save, **images))[0] == 200
    get = dict(op='get', id=key)
    assert 'banner' not in lib.request(get)[1]
    full = lib.request(dict(get, visuals=True))[1]
    assert len({full[k] for k in images}) == 3
    assert Image.open(io.BytesIO(base64.b64decode(full['banner']))).width > 320
    assert lib.request(dict(save, revision=1, banner=None))[0] == 200
    saved = lib.request(dict(get, visuals=True))[1]
    assert saved['banner'] is None and saved['backdrop'] == full['backdrop']
    assert saved['image'] == full['image']

def test_saved_filters_persist_and_validate(tmp_path):
    lib, key = sample(tmp_path)
    save = dict(op='filter_save', name='Années 90', filters={'filterYear':'1995', 'filterTag':'Été'})
    assert lib.request(save)[0] == 200
    fresh = Library(tmp_path / 'state', lib.root)
    fresh.sync(catalogue(lib.root))
    assert fresh.request({'op':'filters'}) == (200, {'items':{'Années 90':save['filters']}})
    for filters in [{'path':'x'}, {'filterTag':False}, {}, {'filterGenre':'a' * 257}]:
        assert fresh.request(dict(save, filters=filters))[0] == 400
    assert fresh.request(dict(op='filter_remove', name=save['name'])) == (200, {'items':{}})


def test_season_gaps_are_inferred_not_guessed(tmp_path):
    lib, key = sample(tmp_path)
    query = {'op':'gaps', 'offset':0}
    assert lib.request(query) == (200, {'items':[dict(title='Mini', season=1, missing='2, 4')], 'total':1})
    assert lib.request(dict(op='save', id=key, revision=0, fields={'episode':'S02E02'}))[0] == 200
    assert lib.request(query)[1]['items'][0]['missing'] == '1–2, 4'
    assert lib.request(dict(query,offset=-1))[0] == 400

def test_skip_intro_is_bound_to_current_episode_and_controls(tmp_path, monkeypatch):
    from tests.test_studio import setup_studio
    app, player, _ = setup_studio(tmp_path, monkeypatch)
    try:
        local, path = app.local, app._playing_path
        lib = local.studio.media
        key = lib.paths[path]
        local.studio.air_times[path] = 900
        player.time_pos = 17
        save = dict(op='save', id=key, revision=0)
        for fields in [dict(introEnd='0'), dict(introStart='60',introEnd='15'), dict(introEnd='nan')]:
            assert lib.request(dict(save, fields=fields))[0] == 400
        assert lib.request(dict(save, fields=dict(introStart='12',introEnd='75')))[0] == 200
        skip = dict(op='skip_intro', id=key)
        assert local.request('media', skip)[0] == 409
        local.station.v['controls'] = True
        assert local.state()['intro'] == key
        assert local.request('media', dict(skip,id='bad'))[0] != 200
        assert local.request('media', dict(skip,end=150))[0] != 200
        assert local.request('media', skip)[0] == 200
        assert player.seeks == [75]
        player.time_pos = 80
        assert 'intro' not in local.state()
        assert local.request('media', skip)[0] == 409
    finally:
        app.shutdown()

def test_maintenance_waits_for_inspection(tmp_path, monkeypatch):
    from nostalgiabox import source_access
    from nostalgiabox.actions import Action
    from tests.test_studio import setup_studio
    from tests.test_app import send
    app, _, _ = setup_studio(tmp_path, monkeypatch)
    try:
        monkeypatch.setattr(source_access, 'locked', lambda:True)
        send(app, Action.POWER)
        inspection = app.local.studio.media.inspection
        monkeypatch.setattr(type(inspection), 'reading', property(lambda self:True))
        assert app.local.request('storage', {})[0] == 409
        assert app.local.request('media', {'op':'inspect'})[0] == 409
    finally:
        app.shutdown()


def test_three_visuals_through_bus(tmp_path, monkeypatch):
    import nbxweb
    import time
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    from nostalgiabox.local_bus import Bus
    from tests.test_studio import setup_studio
    app, _, _ = setup_studio(tmp_path, monkeypatch)
    with tempfile.TemporaryDirectory() as folder:
        path = str(Path(folder) / 's')
        monkeypatch.setenv('NBX_SOCKET', path)
        bus = Bus(path, None)
        try:
            key = next(iter(app.local.studio.media.entries))
            raw = base64.b64encode(base64.b64decode(jpeg('blue')).ljust(63000,b' ')).decode()
            body = dict(op='save', id=key, revision=0, fields={}, image=raw, banner=raw, backdrop=raw)
            assert nbxweb.bridge('update', body)[0] == 413
            assert nbxweb.bridge('media', dict(body, extra=raw))[0] == 413
            with ThreadPoolExecutor(1) as pool:
                request = pool.submit(nbxweb.bridge, 'media', body)
                deadline = time.monotonic() + 4
                while not request.done() and time.monotonic() < deadline:
                    bus.dispatch(app.local)
                    time.sleep(.005)
                assert request.result()[0] == 200
        finally:
            bus.close()
            app.shutdown()


def test_report_groups_duplicates_and_problems(tmp_path, monkeypatch):
    lib, key = sample(tmp_path)
    monkeypatch.setattr(lib.inspection, 'get', lambda k: dict(status='suspect',duplicate='')
                        if k == key else dict(status='ok',duplicate='same'))
    report = dict(op='inspect_report', mode='duplicates', offset=0)
    code, rows = lib.request(report)
    assert code == 200 and rows['total'] == 2
    assert {row['group'] for row in rows['items']} == {1}
    assert lib.request(dict(report, mode='problems'))[1]['items'] == [dict(id=key,status='suspect')]
    assert lib.request(dict(report, path='/'))[0] == 400
