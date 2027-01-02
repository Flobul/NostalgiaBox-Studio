"""Portable Studio features: use isolated states, no input devices or network."""
import asyncio
import base64
from io import BytesIO
from types import SimpleNamespace

import pytest
from nostalgiabox.actions import Action
from nostalgiabox.input.bindings import Bindings
from nostalgiabox.input.keyboard import KeyboardBackend
from nostalgiabox.input.keymap import parse_key_overrides
from tests.test_studio import setup_studio,edit
from tests.test_app import send


def setflags(a, **opts):
    prev=a.local.request('features',{})[1]
    return a.local.request('features',{'revision':prev['revision'],'values':dict(prev['values'],**opts)})


def test_options_are_strict_durable_and_inert_by_default(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    send(a,Action.POWER)
    code,data=a.local.request('features',{})
    assert code==200 and len(data['values'])==12 and not any(data['values'].values())
    assert {'art_guide', 'mosaic', 'teletext'} <= data['values'].keys()
    for invalid in ({'foo':True},{'crt_remote':'0'},{'google_home':1}):
        assert setflags(a,**invalid)[0]==400
    assert setflags(a,art_guide=True,auto_scan=True)[0]==200
    assert a.local.request('features',{'revision':0,'values':data['values']})[0]==409
    assert a.standby and a.local.revision==0
    assert a.local.request('tv',{'action':'guide'})[0]==409
    assert a.local.request('command',{'action':'guide'})[0]==400 or a.standby
    a.shutdown()
    b,_,_=setup_studio(tmp_path,monkeypatch)
    assert b.local.features['auto_scan'] and b.local.features['art_guide']
    assert b.local.request('tv',{'action':'quit'})[0]==400
    assert b.local.request('command',{'action':'guide'})[0]==400
    b.shutdown()


def test_page_settings_are_independent_strict_and_persistent(tmp_path, monkeypatch):
    a, _, _ = setup_studio(tmp_path, monkeypatch)
    request = a.local.request
    data = request('features', {})[1]
    assert data['pages'] == dict(guide_size=6, guide_summary=True, mosaic_size=6,
                                 mosaic_labels='channel', teletext_palette='classic', teletext_large=False)
    flags = dict(data['values'], teletext=True)
    pages = dict(guide_size=4, guide_summary=False, mosaic_size=6,
                 mosaic_labels='program', teletext_palette='amber', teletext_large=True)
    for wrong in [None, {}, dict(pages, guide_size=True), dict(pages, mosaic_size=4.0),
                  dict(pages, teletext_large=1), dict(pages, guide_summary=0),
                  dict(pages, mosaic_labels=[]), dict(pages, teletext_palette='custom'),
                  dict(pages, extra=False)]:
        assert request('features', dict(revision=0, values=flags, pages=wrong))[0] == 400
    body = dict(revision=0, values=flags, pages=pages)
    assert request('features', body)[0] == 200
    assert request('features', body)[0] == 409
    assert setflags(a, mosaic=True)[0] == 200  # A flags-only update must not reset styles.
    a.shutdown()
    b, _, _ = setup_studio(tmp_path, monkeypatch)
    saved = b.local.request('features', {})[1]
    assert saved['pages'] == pages and saved['values'] == dict(flags, mosaic=True)
    b.shutdown()


def test_ir_defaults_are_read_only_without_a_receiver(tmp_path):
    remote = Bindings(tmp_path, [], lambda: 10)
    code, data = remote.request({})
    assert code == 200 and not data['available'] and not data['opened']
    assert data['keys'] == data['yaml'] == {} and data['revision'] == 0
    assert data['defaults']['KEY_POWER'] == 'power'
    assert data['defaults']['KEY_ESC'] == data['defaults']['KEY_Q'] == 'quit'
    assert 'quit' not in data['actions']
    for i in range(10):
        assert data['defaults'][f'KEY_{i}'] == data['defaults'][f'KEY_KP{i}'] == str(i)
    data['defaults'].clear()
    assert remote.request({})[1]['defaults']['KEY_OK'] == 'enter'
    assert remote.request({'op': 'learn'})[0] == 409
    assert not remote.path.exists()


def test_ir_unscoped_keyboard_shows_yaml_without_granting_control(tmp_path):
    k = KeyboardBackend(overrides=parse_key_overrides({'F8': 'last'}))
    remote = Bindings(tmp_path, [k], lambda: 10)
    code, data = remote.request({})
    assert code == 200 and not data['available'] and not data['learning']
    assert data['yaml'] == {'KEY_F8': 'last_channel'}
    assert remote.request({'op': 'learn'})[0] == 409
    assert remote.request({'op': 'bind', 'key': 'KEY_F8', 'action': 'none', 'revision': 0})[0] == 409
    assert k.bindings is None and k._lookup('KEY_F8').action == Action.LAST_CHANNEL
    assert not remote.path.exists()


def test_ir_yaml_and_defaults_survive_studio_bind_and_forget(tmp_path):
    overrides = parse_key_overrides({'power': 'ok', 'key_esc': 'none', 'F4': 'digit_0',
                                     'F5': 'quit', 'bad code': 'info'})
    k = KeyboardBackend(name_filter='private-receiver', overrides=overrides)
    remote = Bindings(tmp_path, [k], lambda: 10)
    code, data = remote.request({})
    assert code == 200 and not data['learning'] and data['captured'] is None
    assert data['keys'] == {} and not remote.path.exists()
    assert data['yaml'] == {'KEY_POWER': 'enter', 'KEY_ESC': 'none', 'KEY_F4': '0', 'KEY_F5': 'quit'}
    assert 'private-receiver' not in str(data) and 'quit' not in data['actions']
    assert k._lookup('KEY_ESC') is None and k._lookup('KEY_F4').value == 0
    assert k._lookup('KEY_F5').action == Action.QUIT
    assert k._lookup('KEY_POWER').action == Action.ENTER

    data['yaml'].clear()
    code, bound = remote.request({'op': 'bind', 'key': 'KEY_POWER', 'action': 'none', 'revision': 0})
    assert code == 200 and bound['keys'] == {'KEY_POWER': 'none'}
    assert bound['yaml']['KEY_POWER'] == 'enter' and bound['defaults']['KEY_POWER'] == 'power'
    assert k._lookup('KEY_POWER') is None
    code, reset = remote.request({'op': 'forget', 'key': 'KEY_POWER', 'revision': 1})
    assert code == 200 and reset['keys'] == {} and reset['yaml'] == bound['yaml']
    assert k._lookup('KEY_POWER').action == Action.ENTER


def test_ir_learn_is_one_shot_scoped_and_expiring(tmp_path):
    t=[10]; k=KeyboardBackend(name_filter='flirc'); other=KeyboardBackend()
    remote=Bindings(tmp_path,[k,other],lambda:t[0]); arm={'op':'learn'}
    assert remote.request(arm)[0]==200
    assert remote.request({})[1]['learning']
    assert not remote.capture(other,'KEY_A',1)
    assert remote.capture(k,'KEY_F4',1)
    for _ in range(2):
        assert remote.request({})[1]['captured']=='KEY_F4'
    assert not remote.path.exists()
    assert remote.capture(k,'KEY_F4',2)
    assert not remote.capture(k,'KEY_F5',1)
    for code, action in [('KEY_B','quit'),('KEY_C','invalid'),('../foo','power')]:
        assert remote.request({'op':'bind','key':code,'action':action,'revision':0})[0]==400
    entry={'op':'bind','key':'KEY_F4','action':'guide','revision':0}
    assert remote.request(entry)[0]==200 and k._lookup('KEY_F4').action==Action.GUIDE
    assert remote.request(entry)[0]==409
    k2=KeyboardBackend(name_filter='ir'); again=Bindings(tmp_path,[k2],lambda:t[0]); assert k2._lookup('KEY_F4').action==Action.GUIDE
    assert again.request(arm)[0]==200; t[0]+=30
    assert not again.capture(k2,'KEY_POWER',1) and again.request({})[1]['captured'] is None
    assert again.request({'op':'forget','key':'KEY_F4','revision':1})[0]==200 and k2._lookup('KEY_F4') is None
    assert Bindings(tmp_path,[other],lambda:0).request(arm)[0]==409


def test_capture_is_private_bounded_and_never_wakes(tmp_path,monkeypatch):
    Image=pytest.importorskip('PIL.Image')
    a,p,c=setup_studio(tmp_path,monkeypatch)
    assert a.local.request('capture',{'path':'/etc'})[0]==400
    calls=[]
    def shot(mode):
        calls.append(mode)
        if mode=='window':raise SystemError()
        return Image.new('RGB',(1920,1080),'orange')
    p._mpv=SimpleNamespace(screenshot_raw=shot)
    code,data=a.local.request('capture',{})
    assert code==200 and data['mode']=='video' and len(calls)==2
    img=Image.open(BytesIO(base64.b64decode(data['jpeg'])))
    assert img.format=='JPEG' and img.width<=1280
    send(a,Action.POWER)
    assert a.local.request('capture',{})[0]==409 and len(calls)==2 and a.standby
    a.shutdown()


def test_nested_folders_multi_order_safety_and_reload(tmp_path,monkeypatch):
    from tests.helpers import make_show
    make_show(tmp_path/'Archives'/'Series','Films',3);make_show(tmp_path/'Archives','Autre',2)
    (tmp_path/'Archives'/'Vide').mkdir();(tmp_path/'Archives'/'Secret').symlink_to(tmp_path/'Archives'/'Autre',target_is_directory=True)
    make_show(tmp_path,'_breaks',1)
    a,p,_=setup_studio(tmp_path,monkeypatch)
    data=a.local.studio.view();assert 'Archives/Vide' in data['directories'] and 'Archives/Secret' not in data['directories']
    assert '_breaks' not in data['library'] and len(a.local.break_clips)==1
    d=edit(a);row=d['channels'][0];row.update(folder='Archives/Series/Films', additional=['arthur'],shuffle=False)
    for path in ('/etc','Archives/Secret','Archives/../arthur','Archives//Autre','_breaks','./arthur','Archives/Series/Films','not-here'):
        row['additional']=[path]; assert a.local.request('update',d)[0]==400,path
    row['additional']=['arthur']; t=data['library']['arthur'][1]['id']
    assert a.local.request('update',d)[0]==200 and len(a.lineup.current.episodes)==7
    assert a.local.request('episode',{'channel':2,'episode':t})[0]==200 and p.current.parent.name=='arthur'
    assert a.local.request('episode',{'channel':2,'episode':data['library']['rugrats'][1]['id']})[0]==400
    a.shutdown(); b,p,_=setup_studio(tmp_path,monkeypatch)
    assert len(b.lineup.current.episodes)==7 and p.current.parent.name=='arthur'; b.shutdown()


def test_restricted_usb_folder_does_not_hide_other_media(tmp_path, monkeypatch):
    from nostalgiabox import studio
    from tests.helpers import make_show
    make_show(tmp_path/'disque','Voyages',2)
    locked=tmp_path/'disque'/'lost+found'
    locked.mkdir()
    private=tmp_path/'privé'
    private.mkdir()
    original=studio.os.scandir
    def scan(path):
        if path in (locked,private):
            raise PermissionError('Répertoire réservé')
        return original(path)
    with monkeypatch.context() as m:
        m.setattr(studio.os,'scandir',scan)
        library=studio.catalogue(tmp_path)
        assert len(library['disque'])==2
        assert library.directories==['disque','disque/Voyages']
        assert 'privé' not in library
        # Path.iterdir uses listdir or scandir depending on Python version.
        def denied_root(path):
            raise PermissionError('Racine inaccessible')
        m.setattr(studio.Path,'iterdir',denied_root)
        with pytest.raises(PermissionError):
            studio.catalogue(private)


def test_mix_previews_only_no_duplicate_files(tmp_path,monkeypatch):
    a,p,_=setup_studio(tmp_path,monkeypatch)
    body={'folders':['arthur','dragon'],'count':3,'prefix':'Mix'}
    assert a.local.request('mix',body)[0]==409
    setflags(a,mixed_channels=True)
    for x in ({'folders':['../']},{'count':30},{'count':False},{'prefix':'{z}'}):
        assert a.local.request('mix',dict(body,**x))[0]==400
    code,d=a.local.request('mix',body);assert code==200
    rows=d['channels']; assert len(rows)==3 and a.local.revision==0
    assert sorted(len(c['selection']) for c in rows)==[2,3,3] and len(set(i for c in rows for i in c['selection']))==8
    new=edit(a);new['channels']+=rows
    assert a.local.request('update',new)[0]==200 and len(a.lineup.numbers)==6
    a.shutdown()


def test_auto_scan_two_stable_snapshots_no_implicit_save(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch);send(a,Action.POWER)
    assert setflags(a,auto_scan=True)[0]==200
    original=list(p.played); new=tmp_path/'dragon'/'extra.mkv';new.write_bytes(b'1')
    for i in range(3):
        if i==1:new.write_bytes(b'22')
        c.advance(65);a.step();s=a.local.studio;assert s.future;s.future.result(timeout=3);a.step()
        assert (new in a.lineup.current.episodes)==(i==2)
    assert a.standby and p.played==original and a.local.revision==0
    a.shutdown()


def test_peek_is_non_consuming(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    ch=a.lineup.current; pos=a.local.peek(ch)
    assert all(a.local.peek(ch)==pos for i in range(3));p.finish_current();a.step();assert p.current==pos
    assert a.local.play_path(ch.number,tmp_path/'other') is False
    a.shutdown()


def test_voice_allowlist_and_no_implicit_power(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch);v=a.local.voice
    assert not v.execute('power',False)
    assert setflags(a,google_home=True)[0]==200
    assert v.status()=='unconfigured'
    assert v.execute('power',False) and a.standby and v.execute('power',False) and a.standby
    assert not v.execute('channel',3) and not v.execute('quit',True)
    assert v.execute('power',True) and not a.standby
    assert not v.execute('volume',True) and not v.execute('volume',150)
    assert v.execute('volume',32) and a.volume==32
    assert v.execute('channel',3) and a.lineup.current.number==3
    assert setflags(a,google_home=False)[0]==200 and not v.execute('power',False)
    a.shutdown()

def test_sdk_callbacks_through_queue(tmp_path,monkeypatch):
    sdk=pytest.importorskip('sinricpro')
    a,p,c=setup_studio(tmp_path,monkeypatch)
    setflags(a,google_home=True)
    v=a.local.voice
    from sinricpro.capabilities.channel_controller import ChannelInfo
    tv=sdk.SinricProTV('0'*24)
    funcs={}
    for key in ('change_channel','power_state','skip_channels','adjust_volume','volume','mute'):
        monkeypatch.setattr(tv,'on_'+key,lambda cb,k=key:funcs.update({k:cb}))
    v._attach(tv)
    async def execute():
        task=asyncio.create_task(funcs['change_channel'](ChannelInfo(number='4',name='')))
        await asyncio.sleep(.01);a.step()
        assert await task
        assert a.lineup.current.number==4
        task=asyncio.create_task(funcs['power_state'](False));await asyncio.sleep(.01)
        setflags(a,google_home=False);a.step();assert not await task and not a.standby
    asyncio.run(execute());a.shutdown()

def test_reload_after_moving_to_other_audio_hardware(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    d=edit(a);d['channels'][0]['name']='Chaîne personnalisée'
    a.local.studio.devices.append('alsa/old')
    d['options']['audio_device']='alsa/old'
    assert a.local.request('update',d)[0]==200
    a.shutdown()
    b,_,_=setup_studio(tmp_path,monkeypatch)
    assert b.lineup.current.name=='Chaîne personnalisée' and b.local.studio.options['audio_device']=='auto'
    assert b.local.request('update',dict(d,revision=1))[0]==400
    b.shutdown()


def test_manual_rescan_does_not_mask_auto_adoption(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    setflags(a,auto_scan=True)
    new=tmp_path/'dragon'/'tardif.mkv';new.write_bytes(b'123')
    assert a.local.request('rescan',{})[0]==200
    s=a.local.studio;s.future.result(timeout=3);a.step()
    assert new not in a.lineup.current.episodes
    for _ in range(2):
        c.advance(65);a.step();s.future.result(timeout=3);a.step()
    assert new in a.lineup.current.episodes
    a.shutdown()

def test_channel_saved_in_subfolder_outside_first_root_remains_playable(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    d=edit(a);d['channels'][0].update(folder='dragon',additional=['arthur'],shuffle=False)
    assert a.local.request('update',d)[0]==200
    episode=a.local.studio.view()['library']['arthur'][1]['id']
    assert a.local.request('episode',{'channel':2,'episode':episode})[0]==200
    a.local.save();p.finish_current();a.step()
    assert p.current.parent.name=='arthur'
    a.shutdown()


def test_no_exit_on_volume_floor_when_os_shutdown_not_configured(tmp_path,monkeypatch):
    from dataclasses import replace
    a,p,c=setup_studio(tmp_path,monkeypatch)
    a.config=replace(a.config,power_off_command=(),power_off_on_min_volume=True)
    a._set_volume(0);send(a,Action.VOLUME_DOWN)
    assert a.standby and not a.powered_off and a.local.request('state',{})[0]==200
    a.shutdown()
