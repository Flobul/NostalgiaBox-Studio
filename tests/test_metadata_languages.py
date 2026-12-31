from urllib.parse import parse_qs, urlsplit

import nbxweb


def test_tmdb_language_persists_and_reaches_every_request(tmp_path,monkeypatch):
    monkeypatch.setenv('STATE_DIRECTORY',str(tmp_path))
    monkeypatch.setattr(nbxweb,'_tmdb_token',lambda:'offline')
    calls=[]
    def fake(path):
        calls.append(parse_qs(urlsplit(path).query)['language'][0])
        if 'search/' in path:
            return {'results':[dict(id=8,name='Demo',first_air_date='2020')]}
        return {'name':'Demo','first_air_date':'2020','overview':calls[-1]}
    monkeypatch.setattr(nbxweb,'_tmdb_api',fake)
    resolver=nbxweb.auto_resolver(lambda *args:(404,{}))
    worker=nbxweb.Metadata(None,resolver)
    assert worker.request({'op':'status'})[1]['tmdb_language']=='fr'
    for key,tag in zip(('fr','de','es','en','nl','it','pt'),('fr-FR','de-DE','es-ES','en-US','nl-NL','it-IT','pt-PT')):
        assert worker.request({'tmdb_language':key})[0]==200
        assert nbxweb.Metadata(None,resolver).request({'op':'status'})[1]['tmdb_language']==key
        calls.clear()
        assert nbxweb.lookup(dict(op='search',kind='movie',title='Demo'))[0]==200
        assert nbxweb.lookup(dict(op='details',kind='movie',id=8))[0]==200
        assert resolver('Demo','2020','S01E01')[1]['fields']['overview']==tag
        assert calls==[tag]*5
    assert not worker.enabled
    for bad in (None,1,{},'xx','es&extra=1','fr-FR'):
        assert worker.request({'tmdb_language':bad})[0]==400
    assert worker.request({'op':'status'})[1]['tmdb_language']=='pt'
