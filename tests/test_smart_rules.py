"""Local, cumulative filters. Rules contain no file selectors or executable expressions."""
from nostalgiabox.actions import Action
from tests.test_app import send
from tests.test_studio import edit, setup_studio


def test_rule_contract():
    from nostalgiabox import smart_rules

    assert smart_rules.validate(dict(kind='movie', genre='Comédie', tag='x' * 64, collection='A',
                                     language='fra', text='a', year_min=1880, year_max=2100,
                                     minutes_min=1, minutes_max=9999, days=3650, unseen=True))
    assert smart_rules.validate(dict(kind='episode', days=1, year_min=2000, year_max=2000))
    for invalid in (None, [], {}, {'path': 'a'}, {'kind': 'tv'}, {'kind': []}, {'unseen': False},
                    {'unseen': 1}, {'tag': ''}, {'collection': ' '}, {'genre': 'x' * 65},
                    {'text': 'a\nb'}, {'language': 123}, {'days': True}, {'days': 3651}, {'days': 0},
                    {'year_min': 1879}, {'year_max': 2101}, {'year_min': 1999.0}, {'minutes_min': 0},
                    {'minutes_max': 10000}, {'year_min': 2020, 'year_max': 2010},
                    {'minutes_min': 60, 'minutes_max': 59}):
        assert smart_rules.validate(invalid) is False, invalid

def test_cumulative_inclusive_predicate():
    from nostalgiabox.smart_rules import matches

    rule = dict(kind='episode', genre='comedie', text='ete', tag='FAMILLE', collection='Mes séries',
                year_min=2000, year_max=2000, minutes_min=30, minutes_max=30,
                days=1, unseen=True, language='FRA')
    meta = dict(episode='S01E01', title='Saison', subtitle='En été', genre='Aventure, Comédie',
                tags=['Famille'], collections=['Mes séries'], year='2000', added=100000)
    tech = dict(duration=1800, audio=[{'language': 'eng'}, {'language': 'fra'}])
    assert matches(rule, meta, tech, False, 186400)
    assert not matches(rule, meta, tech, True, 186400)
    assert not matches(rule, meta, tech, False, 186401)
    assert not matches(rule, meta, tech, False, 99999)
    for key in meta.keys() - {'title'}:
        assert not matches(rule, {k: v for k, v in meta.items() if k != key}, tech, False, 186400), key
    for change in (dict(kind='movie'), dict(tag='fam'), dict(collection='mes'), dict(language='deu'),
                   dict(year_max=1999, year_min=1980), dict(minutes_min=31, minutes_max=40)):
        assert not matches(dict(rule, **change), meta, tech, False, 186400), change
    assert matches({'kind': 'movie'}, {'episode': ''}, {}, False, 0)
    assert matches({'minutes_max': 30}, {'minutes': '30'}, {'duration': 2400}, False, 0)
    assert not matches({'minutes_max': 30}, {}, {'duration': 1801}, False, 0)
    assert not matches({'minutes_max': 30}, {}, {}, False, 0)
    assert not matches({'year_max': 2100}, {'year': ''}, {}, False, 0)
    assert not matches({'days': 2}, {}, {}, False, 0)

def test_preview_is_scoped_deduplicated_and_read_only(tmp_path, monkeypatch):
    folder = tmp_path / 'Films' / 'Nord'
    folder.mkdir(parents=True)
    movie = folder / 'Hiver.2005.mkv'
    movie.write_bytes(b'film')
    (folder / 'Hiver.S01E01.mkv').touch()
    app, player, _ = setup_studio(tmp_path, monkeypatch)
    studio = app.local.studio
    before = edit(app), list(player.played)
    body = dict(op='preview_rule', folders=['Films', 'Films/Nord'], rule={'kind': 'movie'})
    key = studio.media.paths[movie]
    assert studio.preview_rule(body) == (200, {'ids': [key], 'count': 1})
    assert studio.preview_rule(dict(body, rule={'year_min': 2006})) == (200, {'ids': [], 'count': 0})
    for invalid in (None, {}, dict(body, op='other'), dict(body, selection=[key]), dict(body, rule={}),
                    dict(body, folders=['Films', 'Films']), dict(body, folders=['../Films']),
                    dict(body, folders=['Unknown']), dict(body, folders=[]), dict(body, folders=[{}])):
        assert studio.preview_rule(invalid)[0] == 400
    assert (edit(app), player.played) == before
    assert not app.local.settings.exists() and movie.read_bytes() == b'film'
    app.shutdown()

def test_channel_rule_is_persisted_without_expanding_selection(tmp_path, monkeypatch):
    folder = tmp_path / 'Shows'
    folder.mkdir()
    for name in ('Ski.S01E01', 'Ski.S01E02', 'Ski.S02E01', 'Surf.S01E01', 'Ski.1997'):
        (folder / (name + '.mkv')).touch()
    app, player, _ = setup_studio(tmp_path, monkeypatch)
    send(app, Action.POWER)
    body = edit(app)
    rule = dict(kind='episode', text='ski')
    row = body['channels'][0]
    row.update(folder='Shows', rule=rule, exclude=['*E02*'], exclude_seasons=[2])
    expected = folder / 'Ski.S01E01.mkv'
    key = app.local.studio.media.paths[expected]
    for invalid in (dict(rule={}), dict(rule=None), dict(rule={'days': True}), dict(selection=[key]),
                    dict(folder=None), dict(folder=['Shows'])):
        bad = dict(body, channels=[dict(row, **invalid)])
        assert app.local.request('update', bad)[0] == 400
    assert not app.local.settings.exists()
    assert app.local.request('update', body)[0] == 200
    assert list(app.lineup.current.episodes) == [expected]
    assert key not in app.local.settings.read_text()
    assert app.standby and player.current is None
    app.shutdown()
    app, player, _ = setup_studio(tmp_path, monkeypatch)
    assert player.current == expected
    assert edit(app)['channels'][0] == row
    assert app.local.request('restore', {'revision': 1})[0] == 200
    assert 'rule' not in edit(app)['channels'][0]
    app.shutdown()


def test_rescan_uses_fresh_metadata_for_rules_only(tmp_path, monkeypatch):
    app, player, clock = setup_studio(tmp_path, monkeypatch)
    local = app.local
    body = edit(app)
    body['channels'][0]['rule'] = {'text': 'dragon'}
    assert local.request('update', body)[0] == 200
    before = list(player.played), local.settings.read_bytes(), local.revision
    static = list(app.lineup)[1]
    for automatic in (False, True):
        if automatic:
            local.features['auto_scan'] = True
        added = tmp_path / 'dragon' / f'Dragon.{automatic}.mkv'
        added.touch()
        ignored = tmp_path / 'dragon' / f'Other.{automatic}.mkv'
        ignored.touch()
        extra = tmp_path / 'arthur' / f'Extra.{automatic}.mkv'
        extra.touch()
        for attempt in range(2 if automatic else 1):
            clock.advance(16)
            assert local.studio.rescan(automatic=automatic)[0] == 200
            local.studio.future.result(timeout=3)
            local.studio.poll()
            if automatic and not attempt:
                assert added not in app.lineup.current.episodes
        assert added in app.lineup.current.episodes
        assert ignored not in app.lineup.current.episodes
        if not automatic:
            assert list(app.lineup)[1] is static and extra not in static.episodes
        else:
            assert extra in list(app.lineup)[1].episodes
        assert (player.played, local.settings.read_bytes(), local.revision) == before
    app.shutdown()


def test_history_refresh_waits_for_playback_and_respects_opt_out(tmp_path, monkeypatch):
    app, player, clock = setup_studio(tmp_path, monkeypatch)
    local = app.local
    station, studio = local.station, local.studio
    body = edit(app)
    body['channels'][0].update(rule={'unseen': True}, shuffle=False)
    assert local.request('update', body)[0] == 200
    assert station.request(dict(op='save', revision=0, values=dict(station.v, history=True)))[0] == 200
    before, playing = list(player.played), player.current
    key = studio.media.paths[playing]
    assert station.request(dict(op='mark', id=key, seen=True))[0] == 200
    assert studio.rule_seen(key) is True
    clock.advance(2)
    studio.poll()
    assert player.played == before and playing in app.lineup.current.episodes
    player.finish_current()
    clock.advance(2)
    app.step()
    studio.poll()
    assert player.current != playing and playing not in app.lineup.current.episodes
    assert len(player.played) == len(before) + 1 and local.revision == 1
    assert station.request(dict(op='save', revision=1, values=dict(station.v, history=False)))[0] == 200
    assert studio.rule_seen(key) is False
    clock.advance(2)
    studio.poll()
    assert playing in app.lineup.current.episodes and len(player.played) == len(before) + 1
    app.shutdown()


def test_metadata_and_inspection_changes_replace_only_matching_channels(tmp_path, monkeypatch):
    from types import SimpleNamespace

    app, player, clock = setup_studio(tmp_path, monkeypatch)
    studio = app.local.studio
    keys = list(studio.index['arthur'])
    first, second = keys[:2]
    technical = {first: {'audio': [{'language': 'fra'}]}, second: {'audio': [{'language': 'fra'}]}}
    inspection = SimpleNamespace(revision=0, get=lambda k: technical.get(k, {}))
    monkeypatch.setattr(studio.media, 'inspection', inspection, raising=False)

    def correct(key):
        rev = getattr(studio.media, 'revision', 0)
        assert studio.media.request(dict(op='save', id=key, revision=0, fields={'genre': 'Polar'}))[0] == 200
        if getattr(studio.media, 'revision', 0) == rev:
            monkeypatch.setattr(studio.media, 'revision', rev + 1, raising=False)

    correct(first)
    body = edit(app)
    body['channels'][1]['rule'] = dict(language='fra', genre='polar')
    assert app.local.request('update', body)[0] == 200
    active, before = app.lineup.current, list(player.played)
    paths = studio.index['arthur']
    assert list(app.lineup)[1].episodes == [paths[first]]
    correct(second)
    clock.advance(2)
    studio.poll()
    assert list(app.lineup)[1].episodes == [paths[first], paths[second]]
    technical.clear()
    inspection.revision += 1
    clock.advance(2)
    studio.poll()
    assert list(app.lineup)[1].is_empty
    assert app.lineup.current is active and player.played == before and app.local.revision == 1
    app.shutdown()


def test_rolling_window_expires_without_a_rescan(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from nostalgiabox import studio as module

    app, _, clock = setup_studio(tmp_path, monkeypatch)
    send(app, Action.POWER)
    studio = app.local.studio
    meta = studio.media.meta
    monkeypatch.setattr(studio.media, 'meta', lambda key: dict(meta(key), added=100000))
    monkeypatch.setattr(module, 'time', SimpleNamespace(time=lambda: 186400 + clock() - 1000))
    body = edit(app)
    body['channels'][0]['rule'] = dict(days=1)
    assert app.local.request('update', body)[0] == 200 and not app.lineup.current.is_empty
    clock.advance(61)
    studio.poll()
    assert app.lineup.current.is_empty and app.standby
    assert app.local.request('update', edit(app))[0] == 200
    app.shutdown()


def test_transfer_recomputes_unseen_with_imported_preferences_and_local_history(tmp_path, monkeypatch):
    import json
    from tests.test_portable import apply, box, export, preview

    source, _ = box(tmp_path / 'old', monkeypatch)
    body = edit(source.app)
    body['channels'][0]['rule'] = dict(unseen=True)
    assert source.request('update', body)[0] == 200
    v = dict(source.station.v, history=True)
    assert source.station.request(dict(op='save', revision=0, values=v))[0] == 200
    raw = export(source)
    source.app.shutdown()
    root = tmp_path / 'new'
    target, _ = box(root, monkeypatch)
    key, path = next(iter(target.studio.index['dragon'].items()))
    assert key not in raw and not target.station.v['history']
    target.station.record(key)['seen'] = True
    target.station.flush()
    malformed = json.loads(raw)
    malformed['channels'][0]['selection'] = [key]
    assert preview(target, json.dumps(malformed))[0] == 400
    status, info = preview(target, raw)
    assert status == 200 and not target.station.v['history']
    assert apply(target, info['token'])[0] == 200
    assert target.station.v['history'] and path not in target.app.lineup.current.episodes
    assert len(target.app.lineup.current.episodes) == 3
    target.app.shutdown()
    target, _ = box(root, monkeypatch)
    assert path not in target.app.lineup.current.episodes
    assert edit(target.app)['channels'][0]['rule'] == {'unseen': True}
    target.app.shutdown()


def test_offline_scan_does_not_empty_channels_or_erase_rules(tmp_path, monkeypatch):
    from nostalgiabox import studio as module

    app, player, clock = setup_studio(tmp_path, monkeypatch)
    send(app, Action.POWER)
    studio = app.local.studio
    body = edit(app)
    body['channels'][0].update(rule={'kind': 'movie'}, fallback='arthur')
    assert app.local.request('update', body)[0] == 200
    saved = app.local.settings.read_bytes()
    current, before = app.lineup.current, list(player.played)
    online = module.catalogue

    def offline(root):
        missing = module.Catalogue()
        missing.offline.add(None)
        return missing

    for scan in (offline, online):
        monkeypatch.setattr(module, 'catalogue', scan)
        clock.advance(16)
        assert studio.rescan()[0] == 200
        studio.future.result(timeout=3)
        studio.poll()
        assert studio.media.offline == (scan is offline)
        assert app.lineup.current is current and not current.is_empty
        assert app.local.settings.read_bytes() == saved and player.played == before
    app.shutdown()
