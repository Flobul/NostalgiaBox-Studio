import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from nostalgiabox.actions import Action
from tests.test_app import send
from tests.test_portable import apply, box, export, preview
from tests.test_station import api, settings, setup_studio


def change(a, **opts):
    n = str(a.lineup.current.number)
    return settings(a, channels={n: dict(api(a)[1]['defaults'], **opts)})


def test_legacy_file_and_transfer(tmp_path, monkeypatch):
    s, _ = box(tmp_path / 'old', monkeypatch)
    assert change(s.app, badge=True) == 200
    doc = json.loads(export(s))
    del doc['features']['mosaic'], doc['features']['teletext'], doc['pages']
    doc['features']['art_guide'] = True
    rule = doc['station']['channels']['2']
    for key in 'theme face motion accent clock banner announce seasonal effect startup idle caption'.split():
        del rule[key]
    path = s.folder
    s.app.shutdown()
    for k in ('station', 'features'):
        (path / (k + '.json')).write_text(json.dumps(dict(values=doc[k], revision=8)))
    b, _ = box(tmp_path / 'old', monkeypatch)
    assert b.feature_rev == b.station.rev == 8
    assert b.features['art_guide'] and not b.features['mosaic'] and not b.features['teletext']
    assert api(b.app)[1]['values']['channels']['2']['theme'] == 'off'
    assert b.station.rule(b.app.lineup.current)['badge']
    b.app.shutdown()
    dest, _ = box(tmp_path / 'new', monkeypatch)
    code, info = preview(dest, json.dumps(doc))
    assert code == 200 and apply(dest, info['token'])[0] == 200
    assert dest.features['art_guide'] and not dest.features['mosaic'] and not dest.features['teletext']
    assert dest.station.rule(dest.app.lineup.current)['badge']
    dest.app.shutdown()


@pytest.mark.parametrize('guide,retro', [(True, True), (True, False), (False, True)])
def test_legacy_retro_switch_preserves_visible_views(tmp_path, monkeypatch, guide, retro):
    root = tmp_path / 'old'
    src, _ = box(root, monkeypatch)
    doc = json.loads(export(src))
    doc.pop('pages', None)
    flags = doc['features']
    flags.pop('mosaic')
    flags.pop('teletext')
    flags.update(art_guide=guide, retro_pages=retro)
    path = src.feature_file
    src.app.shutdown()
    path.write_text(json.dumps(dict(values=flags, revision=5)))
    old, _ = box(root, monkeypatch)
    assert old.feature_rev == 5
    assert old.features['art_guide'] is guide
    assert old.features['mosaic'] is old.features['teletext'] is (guide and retro)
    old.app.shutdown()
    dest, _ = box(tmp_path / 'new', monkeypatch)
    code, info = preview(dest, json.dumps(doc))
    assert code == 200 and apply(dest, info['token'])[0] == 200
    assert dest.features == old.features and dest.pages == old.pages
    flags['retro_pages'] = 1
    assert preview(dest, json.dumps(doc))[0] == 400
    dest.app.shutdown()


def test_portable_startup_and_validation(tmp_path, monkeypatch):
    src, _ = box(tmp_path / 'one', monkeypatch)
    for k, v in [('theme','bad'), ('caption','a'*49), ('caption','a\nb'), ('clock',1),
                 ('effect', 'bad'), ('idle', 'unknown'), ('face', 'url'), ('accent','#0F0'),
                 ('startup','/etc/passwd'), ('startup', 'b'*20)]:
        assert change(src.app, **{k:v}) == 400
    clip = next(iter(src.station.clips))
    assert change(src.app, theme='vhs', startup=clip) == 200
    raw = export(src)
    assert clip not in raw and 'intro.mp4' in raw
    src.app.shutdown()
    dest, _ = box(tmp_path / 'two', monkeypatch)
    code, info = preview(dest, raw)
    assert code == 200 and apply(dest, info['token'])[0] == 200
    assert dest.station.v['channels']['2']['startup'] == next(iter(dest.station.clips)) != clip
    dest.app.shutdown()


@pytest.mark.parametrize('theme', ['vintage','vhs','tv90','satellite','modern','custom'])
def test_tv_overlay_lifecycle(tmp_path,monkeypatch,theme):
    a,p,c = setup_studio(tmp_path,monkeypatch)
    assert 83 not in p.overlays
    assert change(a,theme=theme,accent='#123456',face='serif',clock=True,banner=True,
                  announce=True,effect='tuning',badge=True,motion=True) == 200
    send(a,Action.INFO)
    a.step()
    assert 'Dragon Tales' in p.overlays[83] and 'DejaVu Serif' in p.overlays[83]
    if theme == 'custom':
        assert '563412' in p.overlays[83]
    logo = p.overlays[82]
    c.advance(1); a.step()
    assert logo != p.overlays[82]
    c.advance(6); a.step()
    assert 'Dragon Tales' not in p.overlays[83] and ':' in p.overlays[83]
    a.local.studio.air_times[p.current]=100
    p.time_pos=80
    c.advance(2); a.step()
    assert a.local.tv._menu.label(a.local.peek(a.lineup.current)) in p.overlays[83]
    send(a,Action.POWER)
    a.step()
    assert not {82,83}.intersection(p.overlays)
    a.shutdown()


@pytest.mark.parametrize('screen', ['pattern','closed'])
def test_mire_and_no_ass_injection(tmp_path,monkeypatch,screen):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    assert change(a,theme='tv90',idle=screen,caption=r'MIRE{\p1}\N')==200
    a._show_no_signal(a.lineup.current);a.step()
    assert 'MIRE(' in p.overlays[83] and r'\N' not in p.overlays[83]
    a.tune_current(show_static=False);a.step()
    assert 83 not in p.overlays
    a.shutdown()


@pytest.mark.parametrize('exit_by',['end','timeout','cancel'])
def test_wake_clip_once_and_resume(tmp_path,monkeypatch,exit_by):
    local,c=box(tmp_path,monkeypatch)
    a=local.app; p=a.player
    clip,path=next(iter(local.station.clips.items()))
    assert change(a,theme='vhs',startup=clip,banner=True,effect='wipe')==200
    send(a,Action.POWER)
    assert local.tv.in_break and p.current==path
    pending=local.tv.pending_path
    if exit_by=='end':
        p.finish_current()
    elif exit_by=='cancel':
        send(a,Action.CHANNEL_UP);c.advance(1)
    else:
        c.advance(16)
    a.step()
    assert not local.tv.in_break
    if exit_by=='cancel':
        assert p.current!=pending and p.current in a.lineup.current.episodes
    else:
        assert p.current==pending and 83 in p.overlays
    a.shutdown()


def test_audio_opening_is_opt_in_and_never_part_of_video_breaks(tmp_path, monkeypatch):
    root = tmp_path / 'one'
    for folder in (root, tmp_path / 'two'):
        sounds = folder / '_breaks' / 'Sound'
        sounds.mkdir(parents=True)
        (sounds / 'tone.wav').touch()
        (sounds / 'link.wav').symlink_to(sounds / 'tone.wav')
        (sounds / 'stream.m3u').touch()
        (folder / 'Music').mkdir()
        (folder / 'Music' / 'song.mp3').touch()
    local, _ = box(root, monkeypatch)
    a = local.app
    view = api(a)[1]
    assert [row['name'] for row in view.get('sounds', [])] == ['_breaks/Sound/tone.wav']
    assert [p.name for p in local.break_clips] == ['intro.mp4']
    assert len(view['clips']) == len(local.station.clips) == 1
    sound = view['sounds'][0]['id']
    assert change(a, startup=sound) == 200
    send(a, Action.POWER)
    assert not local.tv.in_break
    assert change(a, theme='modern', startup=sound) == 200
    raw = export(local)
    assert sound not in raw and '_breaks/Sound/tone.wav' in raw
    a.shutdown()
    dest, _ = box(tmp_path / 'two', monkeypatch)
    code, info = preview(dest, raw)
    assert code == 200 and apply(dest, info['token'])[0] == 200
    send(dest.app, Action.POWER)
    assert dest.tv.in_break and dest.app.player.current == tmp_path / 'two/_breaks/Sound/tone.wav'
    pending = dest.tv.pending_path
    dest.app.player.finish_current()
    dest.app.step()
    assert not dest.tv.in_break and dest.app.player.current == pending
    dest.app.shutdown()


def test_seasons_and_animation(tmp_path,monkeypatch):
    from nostalgiabox.identity import palette
    a,p,c=setup_studio(tmp_path,monkeypatch)
    assert change(a,theme='vhs',seasonal=True,effect='tuning')==200
    r=a.local.station.rule(a.lineup.current)
    assert len({palette(r,n) for n in range(1,13)})==4
    a.tune_current(show_static=False);a.step()
    assert 'MHz' in p.overlays[83]
    frame=p.overlays[83];c.advance(.3);a.step()
    assert p.overlays[83]!=frame
    c.advance(2);a.step()
    assert 83 not in p.overlays
    a.shutdown()
