"""Studio: regression checks for the shared preview and the runtime order."""
from pathlib import Path
import json
from nostalgiabox.config import UiConfig
from nostalgiabox.overlay import _volume_ass, _hex_to_ass
from tests.test_rotation import station, configure, draw
from tests.test_station import api, settings
from tests.test_studio import setup_studio


def test_maintenance_and_catalogue_texts():
    import nbxweb
    ui = nbxweb.panel().decode()
    assert 'Envoyer à TMDB uniquement ces critères' not in ui
    assert 'Remplir la fiche avec ce résultat' not in ui
    assert 'id="informationTab" aria-controls="information" hidden data-i18n>Informations<' in ui
    assert 'Ordre chronologique' in ui


def test_dim_color_reaches_actual_volume_dots():
    ui = UiConfig(color='#ffffff', dim_color='#112233')
    ass = _volume_ass(65, False, ui)
    assert ass.count(_hex_to_ass(ui.dim_color)) == 7
    assert _hex_to_ass(ui.dim_color) not in _volume_ass(100, False, ui)


def test_in_sequence_finishes_a_series_before_next_even_if_seen():
    paths = ['B/S01E01.mp4', 'A/S02E01.mp4', 'A/S01E10.mp4', 'A/S01E02.mp4']
    ch = station(paths)
    configure(ch, 'sequential', seen={Path(paths[-1])})
    assert draw(ch, 8) == list(map(Path, paths[::-1])) * 2


def test_unsaved_preview_is_bounded_and_read_only(tmp_path, monkeypatch):
    a, _, _ = setup_studio(tmp_path, monkeypatch)
    try:
        d = api(a)[1]
        ch = a.lineup.current
        start = (ch._rotation_key, ch._rng.getstate(), ch._cursor)
        arg = dict(channel=ch.number, mode='sequential', block=2, avoid=1, unseen=False)
        for mode in ('legacy', 'renew', 'balanced', 'blocks', 'chronological', 'antirepeat', 'sequential'):
            status, sample = api(a, 'sample', **{**arg, 'mode':mode})
            assert status == 200 and len(sample['items']) == len(ch.episodes)
            assert sorted(i['number'] for i in sample['items']) == list(range(1,5))
            assert str(tmp_path) not in json.dumps(sample)
        assert (ch._rotation_key, ch._rng.getstate(), ch._cursor) == start
        assert api(a)[1] == d
        for bad in (dict(channel=True), dict(mode=[]), dict(avoid=-1), dict(block=False), dict(path='x')):
            assert api(a, 'sample', **{**arg, **bad})[0] == 400
        assert settings(a, channels={str(ch.number):dict(d['defaults'], mode='sequential')}) == 200
    finally:
        a.shutdown()
