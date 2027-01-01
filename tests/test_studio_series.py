import json
from datetime import date
from pathlib import Path

import pytest
import nbxweb
from nostalgiabox.input.bindings import Bindings
from nostalgiabox.input.keyboard import KeyboardBackend
from tests.test_studio import setup_studio, edit


def test_ir_replace_atomic_conflicts_and_reset(tmp_path):
    device = KeyboardBackend(name_filter='receiver')
    remote = Bindings(tmp_path, [device], lambda: 10)
    payload = dict(op='replace', revision=0, keys={'KEY_UP':'guide', 'KEY_X':'none'})
    assert remote.request(payload)[0] == 200
    assert remote.request(payload)[0] == 409
    for bad in [{'KEY_UP':'quit'}, {'/tmp':'guide'}, {'KEY_UP':[]}, {'KEY_X':'none','x':'guide'},
                {'KEY_'+str(i): 'guide' for i in range(181)}, None]:
        assert remote.request(dict(payload, keys=bad, revision=1))[0] == 400
    saved = Bindings(tmp_path, [device], lambda: 11)
    assert saved.request({})[1]['keys'] == payload['keys']
    assert saved.request(dict(payload, keys={}, revision=1))[1]['keys'] == {}
    assert saved.request({})[1]['defaults']['KEY_UP'] == 'channel_up'


def test_support_scope():
    assert nbxweb.support('debian','12','amd64',date(2026,12,30)) == ('lts','2028-06-30')
    assert nbxweb.support('debian','12','amd64',date(2028,7,1))[0] == 'ended'
    assert nbxweb.support('debian','12','amd64',date(2028,6,1))[0] == 'soon'
    assert nbxweb.support('debian','12','mips64el',date(2026,12,30))[0] == 'ended'
    assert nbxweb.support('other','12','amd64',date(2026,12,30)) == ('unknown',None)


def test_release_validation_and_bounds(monkeypatch):
    calls=[]
    def respond(host, path, **kwargs):
        calls.append((host,path))
        if '/branches?' in path:
            return []
        return [{'tag_name':'draft','draft':True},{'tag_name':'v1','prerelease':True,'body':'x'*9000}]
    monkeypatch.setattr(nbxweb,'_public_json',respond)
    for value in [False,'https://github.com.evil/a/b','file:///etc/passwd','../b',
                  'x/y?x','a/b#fragment','https://***@other/a/b','a/b/../c']:
        assert nbxweb.releases({'repo':value})[0] == 400
    assert not calls
    status,payload=nbxweb.releases({'repo':'https://github.com/owner/project.git'})
    assert status==200 and calls==[
        ('api.github.com','/repos/owner/project/branches?per_page=100'),
        ('api.github.com','/repos/owner/project/releases?per_page=20')]
    assert payload['branches'] == []
    assert len(payload['items'])==1 and payload['items'][0]['pre']
    assert len(payload['items'][0]['notes']) <= 3000


def test_github_branch_without_releases(monkeypatch):
    calls = []
    def respond(host, path, **kwargs):
        assert host == 'api.github.com'
        calls.append(path)
        if '/branches?' in path:
            return [{'name': 'fix/été+1'}] + [{'name': str(i)} for i in range(120)]
        if '/commits?' in path:
            return [{'commit': {'committer': {'date': '2026-09-10T11:10:00Z'}}}]
        return []
    monkeypatch.setattr(nbxweb, '_public_json', respond)
    repo = {'repo': 'a/b'}
    for branch in [None, False, [], '', '../x', 'bad\nref', 'a' * 256]:
        assert nbxweb.releases(dict(repo, branch=branch))[0] == 400
    assert not calls
    status, data = nbxweb.releases(repo)
    assert status == 200 and data['items'] == [] and len(data['branches']) == 100
    assert len(calls) == 2
    status, commit = nbxweb.releases(dict(repo, branch=data['branches'][0]))
    assert status == 200 and commit == {'state': 'ready', 'date': '2026-09-10'}
    assert calls[2:] == ['/repos/a/b/commits?sha=fix%2F%C3%A9t%C3%A9%2B1&per_page=1']


@pytest.mark.parametrize('status, state', [(404, 'missing'), (403, 'limited'), (429, 'limited'), (500, 'unavailable')])
def test_github_errors_stop_lookup(monkeypatch, status, state):
    calls = []
    class Connection:
        def __init__(self, host, timeout):
            assert host == 'api.github.com' and timeout < 4
        def request(self, method, path, headers):
            calls.append((method, path))
        def getresponse(self):
            self.status = status
            return self
        def close(self):
            pass
    monkeypatch.setattr(nbxweb.http.client, 'HTTPSConnection', Connection)
    repo = 'Flobul/NostalgiaBox-Studio'
    assert nbxweb.releases({'repo': repo}) == (200, {'state': state})
    assert calls == [('GET', '/repos/' + repo + '/branches?per_page=100')]


def test_clean_names_without_losing_source():
    from nostalgiabox.library import infer
    m=infer(Path('Aladdin.1992.MULTi.1080p.BluRay.x264/uls-al.1080p.mkv'))
    assert m['title']=='Aladdin' and m['year']=='1992'
    s=infer(Path('Paw.Patrol.S01E02.TRUEFRENCH.1080p.WEB-DL.mkv'))
    assert s['title']=='Paw Patrol' and s['episode']=='S01E02'
    assert infer(Path('Aladdin.1992.sample.mkv'))['sample']
    assert infer(Path('2001.A.Space.Odyssey.1968.1080p.mkv'))['title']=='2001 A Space Odyssey'


def test_library_correct_rescan_restart_and_isolation(tmp_path,monkeypatch):
    folder=tmp_path/'Film'; folder.mkdir(); movie=folder/'Un.film.1998.1080p.mkv';movie.write_bytes(b'local_video_demo')
    a,_,_=setup_studio(tmp_path,monkeypatch)
    def request(body):return a.local.request('media',body)
    previous=edit(a)
    first=a.local.studio.view()['library']['Film'][0]
    assert first['meta']['title']=='Un film'
    status,card=request({'op':'get','id':first['id']})
    assert status==200 and card['fields']['title']=='Un film' and card['fields']['year']=='1998'
    assert not card['fields'].get('overview') and not card['image']
    ref={'id':first['id'],'revision':first['meta']['revision'],'op':'save','fields':{'title':'Mon titre','genre':'Polar'}}
    for bad in ({'path':'/etc/passwd'},{'title':False},{'title':'\0'},{'year':'12345'}):
        assert request(dict(ref,fields=bad))[0]==400
    assert request(ref)[0]==200
    assert request(ref)[0]==409
    assert edit(a)==previous and movie.read_bytes()==b'local_video_demo'
    a.shutdown(); movie.rename(folder/'Autre.mkv')
    a,_,_=setup_studio(tmp_path,monkeypatch)
    ep=a.local.studio.view()['library']['Film'][0]
    assert ep['meta']['title']=='Mon titre' and ep['meta']['genre']=='Polar'
    assert ep['title']=='Autre.mkv'
    assert a.local.studio.media.label(folder/'Autre.mkv')=='Mon titre'
    assert request({'op':'get','id':'../../root'})[0]==400
    a.shutdown()


def test_library_ambiguity_series_and_offline(tmp_path,monkeypatch):
    from nostalgiabox.library import Library
    from nostalgiabox.studio import catalogue
    root=tmp_path/'media'; folder=root/'Cartoons';folder.mkdir(parents=True)
    a=folder/'Paw.Patrol.S01E01.mkv'; b=folder/'Paw.Patrol.S01E02.mkv'
    a.write_bytes(b'episode');b.hardlink_to(a)
    def library(path=root):
        lib=Library(tmp_path/'state',path);lib.sync(catalogue(path) if path.exists() else {});return lib
    lib=library(); key1,key2=catalogue(root)['Cartoons']
    def update(key,fields,scope='one'):
        return lib.request(dict(op='save',id=key,revision=lib.meta(key)['revision'],fields=fields,scope=scope))[0]
    assert update(key2,{'title':'Mon épisode'})==200
    assert update(key1,{'title':'Patrouille','genre':'Animation'},'series')==200
    assert lib.meta(key2)['title']=='Mon épisode' and lib.meta(key2)['genre']=='Animation'
    assert update(key1,{'overview':'Mon résumé'})==200
    root.rename(tmp_path/'absent')
    lib=library();assert lib.request({'op':'get','id':key1})[1]['fields']['overview']=='Mon résumé'
    (tmp_path/'absent').rename(root);a.rename(folder/'Copie.mkv')
    lib=library();assert lib.label(folder/'Copie.mkv')!='Patrouille'
    assert lib.meta(key2)['title']=='Mon épisode'
    alt=tmp_path/'autre';(alt/'Cartoons').mkdir(parents=True);(alt/'Cartoons'/b.name).hardlink_to(b)
    assert library(alt).meta(key2)['title']!='Mon épisode'


def test_cache_survives_restart_and_purge_not_corrections(tmp_path,monkeypatch):
    import io,base64
    from PIL import Image
    from nostalgiabox.library import Library
    from nostalgiabox.studio import catalogue
    folder=tmp_path/'media'/'Test';folder.mkdir(parents=True);file=folder/'Nom.mkv';file.touch()
    def load():
        lib=Library(tmp_path/'state',folder.parent);lib.sync(catalogue(folder.parent));return lib
    lib=load(); key=lib.paths[file]; stream=io.BytesIO();Image.new('RGB',(32,48)).save(stream,'JPEG')
    payload=dict(op='save',id=key,revision=0,fields={'title':'Nom local'})
    assert lib.request(dict(payload,image='L2V0Yy9wYXNzd2Q='))[0]==400
    image=base64.b64encode(stream.getvalue()).decode()
    saved=lib.request(dict(payload,image=image))[1]['changes'][key]
    assert saved['art'] and saved['art_id']
    lib=load(); assert lib.request({'op':'get','id':key})[1]['image'].startswith('/9j/')
    for revision, extra in [(1,{}),(2,{'image':image})]:
        updated=lib.request(dict(payload,revision=revision,**extra))[1]['changes'][key]
        assert updated['art_id']==saved['art_id']
    assert lib.cover(file).parent==lib.images
    assert lib.request({'op':'purge'})[0]==400
    assert lib.request({'op':'purge','confirm':True})[0]==200
    assert load().label(file)=='Nom local' and not load().cover(file)


def test_provider_strict_no_paths_no_implicit_lookup(monkeypatch):
    calls=[]
    monkeypatch.delenv('CREDENTIALS_DIRECTORY',raising=False)
    assert nbxweb.lookup({'op':'search','kind':'tv','title':'Example'})[0]==503
    monkeypatch.setattr(nbxweb,'_tmdb_token',lambda:'offline')
    def fake(path):
        calls.append(path)
        if 'search' in path:return {'results':[{'id':9,'name':'Exemple','first_air_date':'2014-01-02'}]}
        if '/season/' in path:return {'name':'Début','air_date':'2014-02-01','overview':'Résumé'}
        return {'name':'Exemple','original_name':'Example','genres':[{'name':'Fiction'}]}
    monkeypatch.setattr(nbxweb,'_tmdb_api',fake)
    for value in ['../dossier','/tmp/path','secret.mkv','\\\\server','https://server','a\nb']:
        assert nbxweb.lookup(dict(op='search',kind='tv',title=value))[0]==400
    assert not calls
    assert nbxweb.lookup(dict(op='search',kind='tv',title='Un titre'))[1]['results'][0]['id']==9
    assert 'Un+titre' in calls[0]
    result=nbxweb.lookup(dict(op='details',kind='tv',id=9,episode='S01E03'))[1]
    assert result['fields']['subtitle']=='Début' and result['fields']['genre']=='Fiction'
    assert not result.get('image') and 'offline' not in str(calls)


def test_guide_uses_local_titles_without_changing_playback(tmp_path,monkeypatch):
    from nostalgiabox.tv_menu import Menu
    from types import SimpleNamespace
    a,_,_=setup_studio(tmp_path,monkeypatch)
    ch=a.lineup.current; path=ch.episodes[0]; media=a.local.studio.media
    key=media.paths[path]
    assert media.request(dict(op='save',id=key,revision=0,fields={'title':'Titre corrigé','overview':'Synopsis'}))[0]==200
    before=list(ch.episodes)
    fake=SimpleNamespace(app=a,local=a.local,in_break=False)
    menu=Menu(fake);menu._channel=ch;menu._lineup=a.lineup
    assert menu._episode(1,path).name=='Titre corrigé'
    assert ch.episodes==before
    a.shutdown()


def test_extra_library_keeps_edits_separate_on_restart_and_rename(tmp_path, monkeypatch):
    from nostalgiabox import source_access
    from nostalgiabox.library import Library
    from nostalgiabox.studio import catalogue
    main, other = tmp_path/'media', tmp_path/'second'
    for path in (main, other):
        (path/'Films').mkdir(parents=True)
        (path/'Films'/'Court.2011.mkv').write_bytes(b'sample')
    monkeypatch.setenv('NBX_STORAGE','1')
    monkeypatch.setattr(source_access,'roots',lambda: [('@second',other)])
    def load():
        idx = catalogue(main)
        db = Library(tmp_path/'state',main)
        db.sync(idx)
        return db, idx
    lib,idx = load()
    key=next(iter(idx['@second']))
    assert lib.request(dict(op='save',id=key,revision=0,fields={'title':'Second disque'}))[0]==200
    f = other/'Films'/'Court.2011.mkv'
    f.rename(f.with_name('Autre.mkv'))
    lib,idx = load()
    assert lib.label(f.with_name('Autre.mkv'))=='Second disque'
    assert lib.label(main/'Films'/f.name)=='Court'
    assert lib.cached()['@second'][0]['title']=='Films/Autre.mkv'
    monkeypatch.setattr(source_access,'roots',lambda: [('@second',None)])
    lib,idx = load()
    assert lib.cached()['@second'][0]['meta']['title']=='Second disque'
    assert not (main/'@second').exists()
