from pathlib import Path
import json
from nostalgiabox.library import Library
from nostalgiabox.studio import catalogue


def movies(tmp_path):
    root = tmp_path / 'media'
    folder = root / 'Private folder'
    folder.mkdir(parents=True)
    for name in ['Moon.2009.mkv', 'Clip.sample.mkv', 'Local.1998.mkv', 'Serie.S01E02.mkv']:
        (folder/name).touch()
    lib = Library(tmp_path / 'state', root)
    lib.sync(catalogue(root))
    key = next(k for k in lib.entries if lib.meta(k)['title'] == 'Local')
    assert lib.request(dict(op='save', id=key, revision=0, fields={'title':'Local'}))[0] == 200
    return lib


def test_numbered_episode_in_season_folder():
    from nostalgiabox.library import infer
    for leaf in ('02 - Le départ', 'S01E02 - Le départ'):
        info = infer(Path('Séries/Sherlock (2010)/Saison 1') / (leaf+'.mp4'))
        assert (info['title'], info['year'], info['episode']) == ('Sherlock','2010','S01E02')
    assert not infer(Path('Archives/Collection/02 - Le départ.mp4'))['episode']
    info = infer(Path('Sherlock/Saison 1/02 - sample.1080p.mp4'))
    assert info['sample'] and info['quality']=='1080p'


def test_minimal_queue_and_racing_edit(tmp_path):
    lib = movies(tmp_path)
    status, page = lib.enrichment({'offset':0})
    assert status == 200 and page['next'] is None
    assert {i['title'] for i in page['jobs']} == {'Moon','Serie'}
    assert 'Private' not in json.dumps(page) and '.mkv' not in json.dumps(page)
    job = next(i for i in page['jobs'] if i['title']=='Moon')
    assert lib.request(dict(op='save', id=job['id'], revision=0,fields={'title':'Moi'}))[0]==200
    assert lib.enrichment(dict(job=job,fields={'title':'Auto'},image=None))[0]==409
    assert lib.meta(job['id'])['title']=='Moi'


def test_automatic_saved_once_and_manual_override(tmp_path):
    lib = movies(tmp_path)
    job = next(i for i in lib.enrichment({'offset':0})[1]['jobs'] if i['title']=='Serie')
    fields = dict(title='Série', reference='TVmaze 12', episode='S01E02', overview='Résumé', genre='SF')
    payload = dict(job=job, fields=fields, image=None)
    assert lib.enrichment(dict(payload, job=dict(job,source='other')))[0]==409
    assert lib.enrichment(dict(payload, fields=dict(fields,episode='S02E02')))[0]==400
    assert lib.enrichment(payload)[0]==200
    lib.sync(catalogue(lib.root))
    key=job['id']
    assert lib.meta(key)['complete'] and not lib.meta(key)['manual']
    assert lib.enrichment(payload)[0]==409
    assert lib.request(dict(op='save',id=key,revision=1,fields={'title':'Édition'}))[0]==200
    assert lib.meta(key)['manual'] and not lib.meta(key).get('automatic')


def test_automatic_service(tmp_path, monkeypatch):
    import nbxweb
    lib = movies(tmp_path)
    calls=[]
    def rpc(route, body):
        assert route=='enrichment'
        return lib.enrichment(body)
    def resolve(title, year, episode):
        calls.append((title,year,episode))
        if episode:return 409, {}
        return 200, dict(fields=dict(title=title,year=year,reference='Source',overview='Le film',genre='SF'), image=None)
    monkeypatch.setenv('STATE_DIRECTORY',str(tmp_path))
    service = nbxweb.Metadata(rpc,resolve,delay=0)
    service.cycle()
    assert calls==[]
    assert service.request({'enabled':1})[0]==400
    assert service.request({'enabled':True})[0]==200
    service = nbxweb.Metadata(rpc,resolve,delay=0)
    service.cycle()
    assert set(calls)=={('Moon','2009',''),('Serie','','S01E02')}
    report=service.request({'op':'status'})[1]
    assert report['enabled'] and report['saved']==1 and report['unmatched']==1
    service.cycle()
    assert len(calls)==2
    (lib.root/'Private folder'/'Nouvelle.2001.mkv').touch()
    lib.sync(catalogue(lib.root))
    service.cycle()
    assert calls[-1]==('Nouvelle','2001','') and len(calls)==3
    assert service.request({'enabled':False})[0]==200
    assert not nbxweb.Metadata(rpc,resolve).request({'op':'status'})[1]['enabled']


def test_disabling_discards_result(tmp_path,monkeypatch):
    import nbxweb
    lib=movies(tmp_path)
    monkeypatch.setenv('STATE_DIRECTORY',str(tmp_path))
    def resolve(title,year,episode):
        service.request({'enabled':False})
        return 200,dict(fields=dict(title=title,reference='Source',episode=episode),image=None)
    service=nbxweb.Metadata(lambda route,body:lib.enrichment(body),resolve,delay=0)
    service.request({'enabled':True})
    service.cycle()
    assert len(lib.enrichment({'offset':0})[1]['jobs'])==2

def test_match_no_paths_no_guess_and_cache(monkeypatch):
    import nbxweb
    calls=[]
    public=[]
    def fake(path):
        calls.append(path)
        if 'search' in path:
            return {'results':[dict(id=12,name='Série',first_air_date='2000-05-01'),
                               dict(id=14,name='Serie',first_air_date='2020-05-01')]}
        if '/season/' in path:
            return {'name':'Début','air_date':'2000-02-01','overview':'Résumé'}
        return {'name':'Série','genres':[{'name':'Fiction'}],'first_air_date':'2000-05-01'}
    monkeypatch.setattr(nbxweb,'_tmdb_token',lambda:'offline')
    monkeypatch.setattr(nbxweb,'_tmdb_api',fake)
    resolver=nbxweb.auto_resolver(lambda *args:public.append(args) or (404,{}))
    assert resolver('../path','','')[0]==400 and not calls and not public
    assert resolver('Serie','','S01E01')[0]==409 and not public
    for ep in ('S01E01','S01E02'):
        code, result=resolver('Serie','2000',ep)
        assert code==200 and result['fields']['episode']==ep
    assert sum('search' in x for x in calls)==2
    assert sum(x.startswith('tv/12?') for x in calls)==1
    monkeypatch.setattr(nbxweb,'_tmdb_token',lambda:'')
    assert resolver('Serie','','S03E10')[0]==404 and public==[('Serie','','S03E10')]

def test_available_source_not_blocked_by_offline_disk(tmp_path,monkeypatch):
    from nostalgiabox import source_access
    lib=movies(tmp_path)
    other=tmp_path/'second'
    other.mkdir()
    (other/'Hidden.2003.mkv').touch()
    monkeypatch.setenv('NBX_STORAGE','1')
    monkeypatch.setattr(source_access,'roots',lambda:[('@disk',other)])
    lib.sync(catalogue(lib.root))
    oldjob=next(j for j in lib.enrichment({'offset':0})[1]['jobs'] if j['title']=='Hidden')
    monkeypatch.setattr(source_access,'roots',lambda:[('@disk',None)])
    lib.sync(catalogue(lib.root))
    status,page=lib.enrichment({'offset':0})
    assert status==200 and {j['title'] for j in page['jobs']}=={'Moon','Serie'}
    assert lib.enrichment(dict(job=oldjob,fields={'title':'Hidden','reference':'Source'},image=None))[0]==409


def test_no_repeated_failures_starving_other_titles(tmp_path,monkeypatch):
    import nbxweb
    monkeypatch.setenv('STATE_DIRECTORY',str(tmp_path))
    calls=[]
    def rpc(route,body):
        return 200,{'jobs':[dict(title=t,year='',episode='') for t in ['Asia','Zulu','Test','Other']], 'next':None}
    def resolve(title,year,episode):
        calls.append(title)
        return 502,{}
    service=nbxweb.Metadata(rpc,resolve,delay=0)
    service.request({'enabled':True})
    service.cycle()
    assert len(calls)==3
    service.cycle()
    assert calls[-1]=='Other' and len(calls)==4

def test_real_worker_and_paged_restart(tmp_path,monkeypatch):
    import nbxweb,threading
    monkeypatch.setenv('STATE_DIRECTORY',str(tmp_path))
    lib=movies(tmp_path)
    for i in range(129):
        (lib.root/'Private folder'/f'Clip{i}.sample.mkv').touch()
    lib.sync(catalogue(lib.root))
    assert lib.enrichment({'offset':0})[1]['next']==128
    stopped=threading.Event()
    seen=[]
    def rpc(route,body):
        status, result=lib.enrichment(body)
        if 'job' in body and status==200:
            seen.append(body['job']['id'])
            if len(seen)==2:stopped.set()
        return status,result
    def resolve(title,year,episode):
        return 200,{'fields':dict(title=title,episode=episode,reference='Source',overview='Un test',genre='Film'), 'image':'invalid'}
    service=nbxweb.Metadata(rpc,resolve,delay=0)
    thread=threading.Thread(target=service.run,daemon=True)
    thread.start()
    try:
        assert service.request({'enabled':True})[0]==200
        assert stopped.wait(2)
        assert service.request({'enabled':False})[0]==200
        assert sum(lib.meta(k)['automatic'] for k in lib.entries)==2
    finally:
        service.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_sensitive_inputs_do_not_leave_gateway(tmp_path,monkeypatch):
    import nbxweb
    monkeypatch.setenv('STATE_DIRECTORY',str(tmp_path))
    service=nbxweb.Metadata(None,None)
    assert service.request({'enabled':True,'title':'Private'})[0]==400
    tmp_path.chmod(0o755)
    assert service.request({'enabled':True})[0]==503
    tmp_path.chmod(0o700)
    (tmp_path/'flag').write_bytes(b'on\n')
    (tmp_path/'metadata.enabled').symlink_to(tmp_path/'flag')
    assert not nbxweb.Metadata(None,None).enabled
