from tests.test_studio import setup_studio
from tests.test_app import send
from nostalgiabox.actions import Action


def api(a, op='read', **d):
    return a.local.request('station', dict(op=op, **d))


def settings(a, **values):
    code, data = api(a)
    assert code == 200
    return api(a, 'save', revision=data['revision'], values={**data['values'], **values})[0]


def test_defaults_revision_and_reload(tmp_path, monkeypatch):
    a, p, c = setup_studio(tmp_path, monkeypatch)
    code, data = api(a)
    assert code == 200
    assert not any(data['values'][k] for k in ('controls','budget','history'))
    assert not data['values']['channels']
    assert settings(a, controls=1) == 400
    assert settings(a, jump=-1) == 400
    assert settings(a, controls=True, delay=-50) == 200
    assert api(a,'save',revision=data['revision'],values=data['values'])[0] == 409
    a.shutdown()
    b, _, _ = setup_studio(tmp_path, monkeypatch)
    assert api(b)[1]['values']['delay'] == -50
    b.shutdown()

def test_controls_and_ir(tmp_path, monkeypatch):
    a,p,c = setup_studio(tmp_path,monkeypatch)
    assert api(a,'control',action='pause')[0]==409
    assert settings(a,controls=True,jump=30,delay=200)==200
    assert api(a,'control',action='pause')[0]==200 and p.paused
    send(a,Action.SKIP_FORWARD)
    assert p.time_pos==30 and p.paused
    send(a,Action.PAUSE)
    assert not p.paused
    first=p.current
    send(a,Action.NEXT_EPISODE)
    assert p.current!=first
    send(a,Action.PREVIOUS_EPISODE)
    assert first==p.current
    send(a,Action.POWER)
    assert api(a,'control',action='pause')[0]==409
    a.shutdown()

def sample(a,p,c,start,count):
    for i in range(count):
        p.time_pos=start+i
        c.advance(1)
        a.step()


def test_local_history_resume_and_purge(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    assert settings(a,history=True)==200
    first=p.current
    a.local.studio.air_times[first]=100
    sample(a,p,c,20,12)
    a.shutdown()
    b,p,c=setup_studio(tmp_path,monkeypatch)
    rows=api(b,'history')[1]['items']
    assert len(rows)==1 and rows[0]['position']==31 and not rows[0]['seen']
    key=rows[0]['id']
    b._advance_current()
    assert api(b,'resume',id=key)[0]==200 and p.current==first and p.time_pos==31
    assert api(b,'mark',id=key,seen=True)[0]==200
    assert api(b,'history')[1]['items'][0]['seen']
    assert api(b,'purge',confirm=True)[0]==200
    assert not api(b,'history')[1]['items']
    b.shutdown()


def test_daily_gate(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    assert settings(a,weekdays='24:05-29:40')==400
    assert settings(a,budget=True,weekday=1,weekend=1)==200
    sample(a,p,c,0,15)
    p.paused=True
    sample(a,p,c,15,62)
    assert not a.standby
    p.paused=False
    sample(a,p,c,78,50)
    assert a.standby
    send(a,Action.POWER)
    assert a.standby
    assert api(a,'extra',minutes=10)[0]==200
    send(a,Action.POWER)
    assert not a.standby
    a.shutdown()

def rule(a,**kw):
    n = str(a.lineup.current.number)
    return settings(a,channels={n:dict(api(a)[1]['defaults'],**kw)})


def test_breaks_are_opt_in_bounded_and_resume_once(tmp_path,monkeypatch):
    folder = tmp_path/'_breaks'/'ads'
    folder.mkdir(parents=True)
    for i in range(3): (folder/f'{i}.mp4').touch()
    a,p,c=setup_studio(tmp_path,monkeypatch)
    assert rule(a,minimum=50,maximum=30)==400
    clips=api(a)[1]['clips']
    assert len(clips)==3
    assert rule(a,breaks=True,every=2,intro=clips[0]['id'],outro=clips[2]['id'],
                maximum=10,badge=True)==200
    p.finish_current();a.step()
    assert not a.local.tv.in_break and 82 in p.overlays
    p.finish_current();a.step()
    pending=a.local.tv.pending_path
    assert p.current.name=='0.mp4'
    p.finish_current();a.step();assert p.current.name=='1.mp4'
    p.finish_current();a.step();assert p.current.name=='2.mp4'
    c.advance(11);a.step()
    assert p.current==pending and not a.local.tv.in_break
    a.shutdown()

def test_search_and_duration_cache(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    code,d=api(a,'search',q='EP01 drágon')
    assert code==200 and d['media'] and str(tmp_path) not in str(d)
    assert api(a,'search',q=str(a.lineup.current.number))[1]['channels']
    first=p.current
    a.local.station.measure(first,73.5)
    a.shutdown()
    monkeypatch.setattr('tests.test_app.make_show', lambda *args: None)
    b,p,c=setup_studio(tmp_path,monkeypatch)
    assert b.local.studio.air_times[first]==73.5
    b.shutdown()
    first.write_bytes(b'changed')
    b,p,c=setup_studio(tmp_path,monkeypatch)
    assert first not in b.local.studio.air_times
    b.shutdown()


def test_grille_prevision_et_rotation(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    assert rule(a,mode='renew')==200
    assert a.lineup.current._rotation
    p.time_pos=45
    a.local.station.measure(p.current,120)
    code,d=api(a,'guide',offset=0)
    assert code==200 and len(d['rows'])==3
    items=d['rows'][0]['items']
    assert items[0]['id']==a.local.studio.media.paths[p.current]
    assert items[0]['start']==d['now']-45 and not items[0]['estimated']
    assert items[1]['estimated']
    a._advance_current()
    assert a.local.studio.media.paths[p.current]==items[1]['id']
    assert api(a,'guide',offset=999999)[0]==400
    a.shutdown()

def test_broadcast_anchor_survives_restart(tmp_path,monkeypatch):
    from tests.test_studio import edit
    a,p,c=setup_studio(tmp_path,monkeypatch)
    send(a,Action.POWER)
    d=edit(a)
    d['options']['tune_in']='broadcast'
    d['channels'][0]['shuffle']=False
    assert a.local.request('update',d)[0]==200
    assert rule(a,mode='renew')==200
    send(a,Action.POWER)
    ch=a.lineup.current
    target=ch.episodes[2]
    assert a.local.studio.play(ch.number,a.local.studio.media.paths[target],18)==200
    assert p.current==target
    expected=api(a,'guide')[1]['rows'][0]['items'][:3]
    a.shutdown()
    b,p,c=setup_studio(tmp_path,monkeypatch)
    try:
        assert p.current==target and 17<=p.time_pos<30
        actual=api(b,'guide')[1]['rows'][0]['items'][:3]
        assert [x['id'] for x in actual]==[x['id'] for x in expected]
    finally:b.shutdown()


def test_invalid_samples_and_grace(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    try:
        assert settings(a,history=True,budget=True,weekday=1,weekend=1,finish=True)==200
        p.time_pos='unavailable'
        a.local.station.sample(c())
        sample(a,p,c,0,65)
        assert not a.standby
        p.finish_current();a.step()
        assert a.standby
    finally:
        p.time_pos=0
        a.shutdown()


def test_logo_png_and_rejected_images(tmp_path,monkeypatch):
    import io,base64
    from PIL import Image
    a,p,c=setup_studio(tmp_path,monkeypatch)
    try:
        n=a.lineup.current.number
        assert api(a,'logo',channel=n,png='not a png')[0]==400
        for width,code in [(641,400),(80,200)]:
            buf=io.BytesIO();Image.new('RGBA',(width,50),'red').save(buf,'PNG')
            assert api(a,'logo',channel=n,png=base64.b64encode(buf.getvalue()).decode())[0]==code
        assert api(a)[1]['channels'][0]['logo']
        code, result = api(a,'logo',channel=n)
        assert code==200 and base64.b64decode(result['png']).startswith(b'\x89PNG')
        assert api(a,'logo',channel=n,png=None)[0]==200
        assert not api(a)[1]['channels'][0]['logo']
    finally:a.shutdown()

def test_live_status_and_timetable_invalid_position(tmp_path,monkeypatch):
    a,p,c=setup_studio(tmp_path,monkeypatch)
    try:
        assert settings(a,controls=True,budget=True,weekday=10,weekend=10)==200
        sample(a,p,c,0,9)
        assert 580<a.local.state()['remaining']<600
        send(a,Action.PAUSE)
        assert a.local.state()['paused']
        p.time_pos='unavailable'
        assert api(a,'guide')[1]['rows'][0]['items']
    finally:
        p.time_pos=0
        a.shutdown()

def test_global_intermission_can_be_suppressed_and_duration_learned(tmp_path,monkeypatch):
    folder=tmp_path/'_breaks';folder.mkdir()
    clip=folder/'first.mp4';clip.touch()
    a,p,c=setup_studio(tmp_path,monkeypatch)
    try:
        a.local.features['intermissions']=True
        assert rule(a,suppress=True)==200
        p.finish_current();a.step()
        assert not a.local.tv.in_break
        assert rule(a,breaks=True,maximum=30)==200
        p.finish_current();a.step()
        assert p.current==clip
        c.advance(8);p.finish_current();a.step()
        assert not a.local.tv.in_break
        assert a.local.studio.air_times[clip]==8
        assert rule(a,breaks=True,maximum=6)==200
        p.finish_current();a.step()
        assert not a.local.tv.in_break
    finally:a.shutdown()
