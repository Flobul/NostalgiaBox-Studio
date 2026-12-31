"""Provider fixtures are synthetic. Never connect to a real service here."""
import base64
import gzip
import http.client
import json
from urllib.parse import parse_qs, urlsplit

import pytest
from nostalgiabox.library import valid


@pytest.fixture
def api(monkeypatch):
    import nbx_public as provider
    calls, responses = [], []

    class Connection:
        def __init__(self, host, timeout):
            assert host in ('www.wikidata.org', 'api.tvmaze.com', 'static.tvmaze.com')
            assert 0 < timeout <= 5
            self.host = host

        def request(self, method, path, headers):
            assert method == 'GET' and headers['User-Agent'].startswith('NostalgiaBox/')
            if self.host == 'www.wikidata.org':
                assert headers['Accept-Encoding'] == 'gzip'
            calls.append((self.host, path))

        def getresponse(self):
            result = responses.pop(0)
            if isinstance(result, Exception):
                raise result
            self.status = result if type(result) is int else 200
            self.body = result if isinstance(result, bytes) else json.dumps(result).encode()
            return self

        def getheader(self, name):
            assert name == 'Content-Encoding'
            return 'gzip' if self.body.startswith(b'\x1f\x8b') else None

        def read(self, n):
            assert 0 < n <= 2097153
            return self.body[:n]

        def close(self):
            pass

    monkeypatch.setattr(http.client, 'HTTPSConnection', Connection)
    provider._search.cache_clear()
    provider._series.cache_clear()
    provider._poster.cache_clear()
    return provider.resolve, calls, responses


SHOW = dict(id=45, name='Le Départ', premiered='2015-11-02', genres=['Drama'],
            image={'medium': 'https://static.tvmaze.com/uploads/images/medium_portrait/1/13.jpg'})
EP = dict(id=14, season=1, number=1, name='Partie I', runtime=42, airdate='2015-11-03',
          summary='<p>Un <i>essai</i> &amp; un autre.</p><script>bad()</script>')
JPEG = b'\xff\xd8\xfftest\xff\xd9'


def test_exact_tv_series_cached_across_episodes(api):
    resolve, calls, responses = api
    responses.extend([[{'show': SHOW}, {'show': dict(SHOW, id=99, premiered='1999-07-01')}],
                      [EP, dict(EP, number=2, id=15, name='Suite')], JPEG])
    code, result = resolve('LE-depart', '2015', 'S01E01')
    assert code == 200 and result['image'] == base64.b64encode(JPEG).decode()
    f = result['fields']
    assert valid(f) and f['title'] == 'Le Départ' and f['subtitle'] == 'Partie I'
    assert f['year'] == '2015' and f['date'] == '2015-11-03' and f['minutes'] == '42'
    assert f['overview'] == 'Un essai & un autre.' and f['genre'] == 'Drama'
    assert 'TVmaze' in f['reference'] and 'CC BY-SA' in f['reference']
    f['title'] = 'edited'
    second = resolve('Le Départ', '2015', 'S01E02')[1]['fields']
    assert second['title'] == 'Le Départ' and second['subtitle'] == 'Suite'
    assert second['episode'] == 'S01E02'
    assert resolve('Le Départ', '2015', 'S01E03') == (404, {})
    assert len(calls) == 3 and calls[0][1].startswith('/search/shows?')
    assert calls[1] == ('api.tvmaze.com', '/shows/45/episodes')
    assert calls[2] == ('static.tvmaze.com', '/uploads/images/medium_portrait/1/13.jpg')


def test_missing_year_requires_unique_exact_series_and_episode(api):
    resolve, calls, responses = api
    responses.extend([[{'show':SHOW}], [EP], JPEG])
    code, card = resolve('Le Départ', '', 'S01E01')
    assert code == 200 and card['fields']['year']=='2015'
    assert resolve('Le Départ', '', 'S01E02')[0]==404
    assert len(calls)==3


def test_undated_homonyms_are_not_guessed(api):
    resolve, calls, responses = api
    responses.append([{'show':SHOW},{'show':dict(SHOW,id=99,premiered='1999-01-01')}])
    assert resolve('Le Départ', '', 'S01E01')==(409,{}) and len(calls)==1


@pytest.mark.parametrize('bad', [('Le Départ', '20', 'S1E1'), ('a/b', '2015', ''),
                                 ('film.mkv', '2015', ''), ('', '2015', ''),
                                 ('Le Départ', '2015', 'S01E01E02'), ('Test', '2015', 'S0E0')])
def test_unsafe_or_inexact_input_stays_local(api, bad):
    resolve, calls, responses = api
    assert resolve(*bad) == (404, {}) and not calls


@pytest.mark.parametrize('shows, status', [([SHOW, dict(SHOW, id=6)], 409),
                                         ([dict(SHOW, name='Le Départ 2')], 404),
                                         ([dict(SHOW, premiered='2014-12-01')], 404)])
def test_no_first_hit_or_year_fallback(api, shows, status):
    resolve, calls, responses = api
    responses.append([{'show': show} for show in shows])
    for tag in ('S1E1', 'S1E2'):
        assert resolve('Le Départ', '2015', tag) == (status, {})
    assert len(calls) == 1


def test_duplicate_episode_refused(api):
    resolve, calls, responses = api
    responses.extend([[{'show': SHOW}], [EP, dict(EP, id=15)]])
    assert resolve('Le Départ', '2015', 'S1E1') == (409, {})


@pytest.mark.parametrize('failure', [302, 429, 503, TimeoutError(), b'invalid', {}, b' '*262145])
def test_bad_gateway_no_redirect_no_retry(api, failure):
    resolve, calls, responses = api
    responses.append(failure)
    assert resolve('Le Départ', '2015', 'S1E1') == (502, {}) and len(calls) == 1


@pytest.mark.parametrize('poster', [b'not jpg', JPEG * 10000, 302, TimeoutError(), None])
def test_poster_failure_or_external_url_preserves_bounded_metadata(api, poster):
    resolve, calls, responses = api
    show = SHOW if poster else dict(SHOW, image={'medium': 'https://static.tvmaze.com.invalid/a.jpg'})
    responses.extend([[{'show': show}], [dict(EP, summary='&lt;i&gt;\n\x00' + 'a'*2600, runtime=12345)], poster])
    code, result = resolve('Le Départ', '2015', 'S1E1')
    fields = result['fields']
    assert code == 200 and result['image'] is None and valid(fields)
    assert '<' not in fields['overview'] and len(fields['overview']) == 2500
    assert len(calls) == (3 if poster else 2)



def search(*ids):
    return {'batchcomplete': '', 'query': {'pages': {
        k: {'title': k, 'entityterms': {'label': ['L’Arrivée']}} for k in ids}}}


def claim(**value):
    return {'mainsnak': {'datavalue': {'value': value}}}


def film(year='2011', kind='Q11424', name='L’Arrivée'):
    return {'labels': {'fr': {'value': name}}, 'descriptions': {'fr': {'value': '<b>film français</b>'}},
            'claims': {'P31': [claim(id=kind)], 'P136': [claim(id='Q11')], 'P161': [claim(id='Q12')],
                       'P577': [claim(time='+2019-01-02T00:00:00Z', precision=11),
                                claim(time=f'+{year}-10-14T00:00:00Z', precision=11)],
                       'P2047': [claim(amount='+95', unit='http://www.wikidata.org/entity/Q7727')]}}


def test_film_no_year_only_when_unambiguous(api):
    resolve, calls, responses = api
    responses.extend([search('Q1', 'Q2'), {'entities': {'Q1': film('2008'), 'Q2': film()}}])
    assert resolve('L arrivée', '', '') == (409, {})
    responses.extend([search('Q2'), {'entities': {'Q2': film()}}, {'entities': {}}])
    status, card = resolve('L arrivée', '', '')
    assert status == 200 and card['fields']['year']=='2011'


def test_film_only_fr_exact_and_first_release(api):
    resolve, calls, responses = api
    responses.extend([search('Q1', 'Q2'), {'entities': {'Q1': film('2008'), 'Q2': film()}},
                      {'entities': {'Q11': {'labels': {'fr': {'value': 'comédie'}}},
                                    'Q12': {'labels': {'fr': {'value': 'Test'}}}}}])
    code, result = resolve('L arrivee', '2011', '')
    assert code == 200 and result['image'] is None
    f = result['fields']
    assert valid(f) and 'Wikidata' in f['reference'] and 'Q2' in f['reference']
    assert (f['title'], f['genre'], f['cast']) == ('L’Arrivée', 'comédie', 'Test')
    assert f['overview'] == 'film français' and f['minutes'] == '95' and f['date'] == '2011-10-14'
    assert len(calls) == 3 and all(h == 'www.wikidata.org' for h, path in calls)
    query = parse_qs(urlsplit(calls[0][1]).query)
    assert 'haswbstatement:P31=Q11424' in query['gsrsearch'][0] and query['uselang'] == ['fr']


@pytest.mark.parametrize('items, status', [({'Q1': film(), 'Q2': film()}, 409),
                                            ({'Q1': film(kind='Q7')}, 404),
                                            ({'Q1': film('2007')}, 404),
                                            ({'Q1': film(name='Arrivée')}, 404)])
def test_film_rechecks_all_claims(api, items, status):
    resolve, calls, responses = api
    responses.extend([search(*items), {'entities': items}])
    assert resolve('L arrivée', '2011', '') == (status, {}) and len(calls) == 2


@pytest.mark.parametrize('data, status', [({'batchcomplete': ''}, 404), ({'error': {'code': 'maxlag'}}, 502),
                                         (dict(search('Q1'), **{'continue': {}}), 409)])
def test_incomplete_search_never_selects_first(api, data, status):
    resolve, calls, responses = api
    responses.append(data)
    assert resolve('L arrivée', '2011', '') == (status, {})


def test_wikidata_bounds_decompressed_json(api):
    resolve, calls, responses = api
    empty = b'{"batchcomplete":""}'
    responses.extend([gzip.compress(empty), gzip.compress(empty + b' ' * 2097152)])
    assert resolve('Film', '2000', '') == (404, {})
    assert resolve('Film', '2001', '') == (502, {})


def test_episodes_retry_without_search(api):
    resolve, calls, responses = api
    responses.extend([[{'show': SHOW}], TimeoutError(), [EP], JPEG])
    assert resolve('Le départ', '2015', 'S1E1') == (502, {})
    assert resolve('Le départ', '2015', 'S1E1')[0] == 200
    assert calls[1] == calls[2]


def test_do_not_cut_off_last_label(api):
    resolve, calls, responses = api
    item = film()
    item['claims']['P136'].append(claim(id='Q13'))
    responses.extend([search('Q2'), {'entities': {'Q2': item}},
                      {'entities': {'Q11': {'labels': {'fr': {'value': 'comédie'}}},
                                    'Q13': {'labels': {'fr': {'value': 'a'*125}}}}}])
    assert resolve('L arrivée', '2011', '')[1]['fields']['genre'] == 'comédie'
