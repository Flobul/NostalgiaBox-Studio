"""Studio-to-Studio transfers. No sockets, real receivers or machine credentials."""
import json
from copy import deepcopy

import pytest

from nostalgiabox.actions import Action
from nostalgiabox.input.bindings import Bindings
from nostalgiabox.input.keyboard import KeyboardBackend
from nostalgiabox.station import CHANNEL
from tests.test_app import send
from tests.test_studio import edit, setup_studio


def box(root, monkeypatch):
    for key in ('NBX_SOCKET', 'NBX_CONFIG_BACKUP', 'NBX_STORAGE', 'NBX_IR_POWER',
                'SINRICPRO_APP_KEY', 'SINRICPRO_APP_SECRET', 'SINRICPRO_DEVICE_ID'):
        monkeypatch.delenv(key, raising=False)
    folder = root / '_breaks' / 'Pub'
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'intro.mp4').write_bytes(b'PRIVATE_VIDEO')
    app, _, clock = setup_studio(root, monkeypatch)
    local = app.local
    keyboard = KeyboardBackend(name_filter='PRIVATE_DEVICE')
    local.remote = Bindings(local.folder, [keyboard], app._clock)
    local.studio.devices.append('PRIVATE_OUTPUT')
    send(app, Action.POWER)
    return local, clock


def transfer(local, op, **args):
    return local.request('portable', dict(op=op, **args))


def export(local):
    code, data = transfer(local, 'export')
    assert code == 200, data
    return data['file']


def configured(root, monkeypatch):
    local, _ = box(root, monkeypatch)
    body = edit(local.app)
    episode = next(iter(local.studio.index['arthur']))
    body['channels'][0].update(name='Soir cinéma', additional=['arthur'], selection=[episode])
    body['options'].update(audio_device='PRIVATE_OUTPUT', language='ja', crt_noise=.04,
                           tune_in='broadcast', initial_volume=42)
    body['schedule'] = [dict(time='07:15', days=[2, 5], channel=2, episode=episode)]
    assert local.request('update', body)[0] == 200
    station = local.station
    rule = dict(CHANNEL, mode='blocks', badge=True, breaks=True, folder=next(iter(station.folders)),
                intro=next(iter(station.clips)), outro=next(iter(station.clips)))
    values = dict(station.v, channels={'2': rule}, controls=True, delay=130, budget=True, history=True)
    assert local.request('station', dict(op='save', values=values, revision=0))[0] == 200
    assert local.request('features', dict(values=dict(local.features, art_guide=True, mixed_channels=True),
                                          pages=dict(local.pages, mosaic_size=4, teletext_large=True),
                                          revision=0))[0] == 200
    assert local.request('ir', dict(op='replace', revision=0, keys={'KEY_F4': 'guide'}, pairing_hold='info'))[0] == 200
    return local


def test_export_only_portable_preferences(tmp_path, monkeypatch):
    local = configured(tmp_path, monkeypatch)
    (local.folder / 'pairing.json').write_text('PRIVATE_SESSIONS')
    local.voice.keys = ('PRIVATE_VOICE',) * 3
    local.station.items['PRIVATE_USAGE'] = {}
    raw = export(local)
    assert str(tmp_path) not in raw and 'PRIVATE' not in raw
    doc = json.loads(raw)
    assert set(doc) == {'format', 'channels', 'schedule', 'options', 'features', 'station', 'ir', 'logos', 'pages'}
    assert doc['format'] == 'nbx-studio-1'
    assert doc['options'] == {k:v for k,v in local.studio.options.items() if k != 'audio_device'}
    assert doc['features'] == local.features
    assert doc['pages'] == local.pages and doc['pages']['mosaic_size'] == 4
    assert doc['ir'] == {'keys': {'KEY_F4': 'guide'}, 'pairing_hold': 'info'}
    assert doc['station']['channels']['2']['intro'] == '_breaks/Pub/intro.mp4'
    assert 'revision' not in raw
    local.app.shutdown()

def preview(local, raw):
    return transfer(local, 'preview', file=raw, revision=local.revision)


def apply(local, token):
    return transfer(local, 'apply', token=token, confirm=True)


def test_preview_and_confirm_across_roots_and_restart(tmp_path, monkeypatch):
    source = configured(tmp_path / 'old', monkeypatch)
    raw = export(source)
    source.app.shutdown()
    root = tmp_path / 'fresh'
    local, _ = box(root, monkeypatch)
    local.studio.devices.append('LOCAL_OUTPUT')
    body = edit(local.app)
    body['options']['audio_device'] = 'LOCAL_OUTPUT'
    assert local.request('update', body)[0] == 200
    before = export(local)
    prior = local.folder / 'settings.previous.json'
    saved = prior.read_bytes()
    code, info = preview(local, raw)
    assert code == 200, info
    assert info['channels'][0] == {'number':2, 'name':'Soir cinéma'} and info['schedule'] == 1
    assert info['keys'] == 1 and 'art_guide' in info['features']
    assert export(local) == before and not (local.folder / 'portable.previous.json').exists()
    token = info['token']
    assert transfer(local, 'apply', token=token, confirm=1)[0] == 400
    assert apply(local, 'not-the-token')[0] == 409
    assert export(local) == before
    assert apply(local, token) == (200, {'revision':2})
    assert apply(local, token)[0] == 409
    assert local.app.standby and prior.read_bytes() == saved
    assert local.studio.options['audio_device'] == 'LOCAL_OUTPUT'
    assert local.remote.devices[0]._lookup('KEY_F4').action == Action.GUIDE
    assert local.remote.pairing_hold == 'info'
    assert local.station.clips[local.station.v['channels']['2']['intro']] == root / '_breaks/Pub/intro.mp4'
    assert local.app.lineup.current.episodes[0].is_relative_to(root / 'arthur')
    assert json.loads(export(local)) == json.loads(raw)
    local.app.shutdown()
    local, _ = box(root, monkeypatch)
    assert json.loads(export(local)) == json.loads(raw)
    assert local.revision == 2 and local.remote.revision == local.station.rev == local.feature_rev == 1
    code, undo = transfer(local, 'undo', revision=local.revision)
    assert code == 200
    assert apply(local, undo['token']) == (200, {'revision':3})
    assert json.loads(export(local)) == json.loads(before)
    local.app.shutdown()


def test_gateway_auth_and_envelope_without_network(tmp_path, monkeypatch):
    from email.message import Message
    from io import BytesIO
    from types import SimpleNamespace
    import nbxweb

    local, _ = box(tmp_path, monkeypatch)
    calls = []

    def rpc(route, data):
        calls.append(route)
        return local.request(route, data)

    def post(role, payload, origin='https://test', path='/api/portable'):
        h = object.__new__(nbxweb.Handler)
        h.server = SimpleNamespace(host='test', admin='Bearer admin', automation='Bearer automation', rpc=rpc)
        h.command, h.path = 'POST', path
        h.headers = Message()
        for k, v in [('Host', 'test'), ('Origin', origin), ('Content-Length', str(len(payload))),
                     ('Content-Type', 'application/json')]:
            h.headers[k] = v
        if role in ('admin', 'automation'):
            h.headers['Authorization'] = 'Bearer ' + role
        elif role:
            h.headers['X-NBX-Studio'] = 'browser'
            h.browser = lambda: (200, {'role': role.split('-')[0], 'id': 'browser'})
        h.rfile = BytesIO(payload)
        replies = []
        h.reply = lambda status, data=None: replies.append((status, data))
        h.do_POST()
        return replies[0]

    raw = b'{"op":"export"}'
    assert post(None, raw)[0] == 401
    assert post('remote-browser', raw)[0] == post('automation', raw)[0] == 403
    assert post('admin', raw, origin='https://other')[0] == 403
    assert post('admin', b'x' * (4 * 1024 * 1024 + 1))[0] == 413
    assert post('admin', b'x' * 9000, path='/api/features')[0] == 413
    assert not calls
    code, data = post('admin-browser', raw)
    assert code == 200 and calls == ['portable']
    payload = dict(op='preview', revision=0, file=' ' * 135000 + data['file'])
    assert post('admin', json.dumps(payload).encode())[0] == 200
    local.app.shutdown()


def test_studio_bundle_has_portable_controls():
    import nbxweb
    page = nbxweb.panel().decode()
    for key in ('portableExport', 'portableImport', 'portableFile', 'portableApply', 'portableUndo',
                'Configuration portable', 'Portable settings'):
        assert key in page


def test_invalid_or_machine_specific_files_are_rejected_before_writes(tmp_path, monkeypatch):
    from dataclasses import replace
    local = configured(tmp_path, monkeypatch)
    raw = export(local)
    local.app.config = replace(local.app.config, power_off_command=('PRIVATE',))
    doc = json.loads(raw)
    for path, value in [
        (('format',), 'nbx-studio-2'), (('pairing',), {}), (('revision',), 0),
        (('channels', 0, 'folder'), '../dragon'), (('channels', 0, 'exclude'), ['/host/file']),
        (('channels', 0, 'selection'), ['0' * 20]), (('channels', 0, 'additional'), ['absent']),
        (('schedule', 0, 'episode'), 'a' * 20), (('schedule', 0, 'time'), '26:10'),
        (('options', 'audio_device'), 'auto'), (('options', 'power_off_on_min_volume'), 'false'),
        (('options', 'power_off_command'), []), (('options', 'gamma'), 999),
        (('options', 'gamma'), float('nan')), (('options', 'volume_step'), True),
        (('station', 'channels', '2', 'intro'), '../../secret'), (('station', 'delay'), 9000),
        (('station', 'channels', '4'), {}), (('station', 'channels', '88'), CHANNEL),
        (('features', 'google_home'), 1), (('features', 'secret'), False),
        (('pages', 'guide_size'), 5), (('pages', 'teletext_palette'), 'blue'),
        (('ir', 'keys', 'KEY_POWER'), 'enter'), (('ir', 'keys', 'KEY_F2'), 'quit'),
        (('ir', 'pairing_hold'), 'power'), (('ir', 'keys'), {'KEY_'+str(i): 'guide' for i in range(181)}),
    ]:
        bad = deepcopy(doc)
        target = bad
        for k in path[:-1]:
            target = target[k]
        target[path[-1]] = value
        assert preview(local, json.dumps(bad))[0] == 400, path
    assert preview(local, '{"format":"nbx-studio-1",' + raw[1:])[0] == 400
    assert preview(local, ' ' * (3584 * 1024) + raw)[0] == 413
    assert preview(local, '[' * 2000 + ']' * 2000)[0] == 400
    assert export(local) == raw and not (local.folder / 'portable.previous.json').exists()
    local.app.shutdown()


def test_preview_expires_and_cannot_overwrite_concurrent_edits(tmp_path, monkeypatch):
    local, clock = box(tmp_path, monkeypatch)
    raw = export(local)
    token = preview(local, raw)[1]['token']
    clock.advance(121)
    assert apply(local, token)[0] == 409
    for obj, attr in [(local, 'revision'), (local.station, 'rev'), (local.remote, 'revision'),
                      (local, 'feature_rev'), (local.studio, 'generation')]:
        token = preview(local, raw)[1]['token']
        setattr(obj, attr, getattr(obj, attr) + 1)
        assert apply(local, token)[0] == 409
    token = preview(local, raw)[1]['token']
    send(local.app, Action.POWER)
    assert apply(local, token)[0] == 409 and not local.app.standby
    send(local.app, Action.POWER)
    monkeypatch.setattr('nostalgiabox.source_access.locked', lambda: True)
    assert apply(local, token)[0] == 409
    local.remote.devices = []
    doc = json.loads(raw)
    doc['ir']['keys']['KEY_F4'] = 'guide'
    assert preview(local, json.dumps(doc))[0] == 400
    assert export(local) == raw
    local.app.shutdown()


def test_logos_move_across_roots_and_undo(tmp_path, monkeypatch):
    import base64, io
    from PIL import Image
    source = configured(tmp_path/'old', monkeypatch)
    out = io.BytesIO()
    Image.new('RGBA', (120, 55), 'blue').save(out, 'PNG')
    payload = base64.b64encode(out.getvalue()).decode()
    assert source.request('station',dict(op='logo',channel=2,png=payload))[0] == 200
    raw = export(source)
    assert json.loads(raw)['logos'].keys() == {'2'}
    source.app.shutdown()
    target, _ = box(tmp_path/'new', monkeypatch)
    for bad in [{'../x':payload}, {'2':'YWJjZA=='}, {'123':payload}, {'2':False}]:
        assert preview(target, json.dumps(dict(json.loads(raw), logos=bad)))[0] == 400
    path = target.station.logo_file(2)
    token = preview(target, raw)[1]['token']
    assert not path.exists()
    assert apply(target, token)[0] == 200
    with Image.open(path) as restored:
        assert restored.getpixel((1,1)) == (0,0,255,255)
    token = transfer(target,'undo',revision=target.revision)[1]['token']
    assert apply(target,token)[0] == 200 and not path.exists()
    target.app.shutdown()


@pytest.mark.parametrize('fault', ['settings.json', 'player', 'crash'])
def test_rollback_restores_existing_and_absent_files(tmp_path, monkeypatch, fault):
    from nostalgiabox import portable
    source = configured(tmp_path / 'old', monkeypatch)
    raw = export(source)
    source.app.shutdown()
    root = tmp_path / 'target'
    local, _ = box(root, monkeypatch)
    assert local.request('update', edit(local.app))[0] == 200
    assert local.request('features', dict(revision=0, values=local.features))[0] == 200
    from PIL import Image
    logo = local.station.logo_file(2)
    logo.parent.mkdir(exist_ok=True)
    Image.new('RGB',(26,28),'red').save(logo,'PNG')
    before = export(local)
    snapshot = lambda: {p.name:p.read_bytes() for p in [*local.folder.glob('*.json'), logo]}
    files = snapshot()
    token = preview(local, raw)[1]['token']
    atomic = portable.atomic

    def write(path, data):
        if path.name == fault:
            raise OSError('disk full')
        if fault == 'crash' and path.name == 'settings.json':
            raise SystemExit()
        atomic(path, data)

    def player(old, new, cfg):
        if fault == 'player' and new['language'] == 'ja':
            raise RuntimeError('mpv rejected settings')

    monkeypatch.setattr(portable, 'atomic', write)
    monkeypatch.setattr(local.studio, 'player_options', player)
    if fault == 'crash':
        with pytest.raises(SystemExit):
            apply(local, token)
        assert (local.folder / portable.JOURNAL).exists()
        local, _ = box(root, monkeypatch)
    else:
        assert apply(local, token)[0] == 503
    assert not (local.folder / portable.JOURNAL).exists()
    assert snapshot() == files
    assert export(local) == before
    assert local.revision == local.feature_rev == 1 and local.station.rev == local.remote.revision == 0
    local.app.shutdown()
