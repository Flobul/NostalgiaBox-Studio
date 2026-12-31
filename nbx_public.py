"""Opt-in public metadata. No credentials, filesystem, redirects or playback calls.

For shared results credit TVmaze, link the source and CC BY-SA 4.0
(https://creativecommons.org/licenses/by-sa/4.0/), indicate text cleanup,
and share adaptations alike. Wikidata structured data is CC0.
"""
import base64
import gzip
import http.client
import io
import zlib
import json
import re
import time
import unicodedata
from datetime import date
from functools import lru_cache
from html.parser import HTMLParser
from urllib.parse import urlencode

_TV = 'api.tvmaze.com'
_CDN = 'static.tvmaze.com'
_WD = 'www.wikidata.org'
_UA = 'NostalgiaBox/1.2 (https://github.com/landonbtw/NostalgiaBox; metadata)'


def _get(host, path, limit=1048576):
    if host not in (_TV, _CDN, _WD):
        raise ValueError('host')
    conn = http.client.HTTPSConnection(host, timeout=3)
    try:
        headers = {'User-Agent': _UA}
        if host == _WD:
            headers['Accept-Encoding'] = 'gzip'
        conn.request('GET', path, headers=headers)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError('HTTP status')
        data = response.read(limit + 1)
        if host == _WD and len(data) <= limit and response.getheader('Content-Encoding') == 'gzip':
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as decoded:
                data = decoded.read(limit + 1)
        if len(data) > limit:
            raise ValueError('response too large')
        return data if host == _CDN else json.loads(data)
    finally:
        conn.close()


def _key(title):
    text = unicodedata.normalize('NFKD', title.casefold())
    text = ''.join(c for c in text if not unicodedata.combining(c))
    return ' '.join(re.findall(r'[^\W_]+', text))


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        if self.cdata_elem not in ('script', 'style'):
            self.parts.append(data)


def _plain(value, limit):
    parser = _Text()
    parser.feed(value or '')
    parser.close()
    text = ''.join(c if c.isprintable() and c not in '<>' else ' '
                   for c in ' '.join(parser.parts))
    return ' '.join(text.split())[:limit]


def _date(value):
    if value and re.fullmatch(r'[12][0-9]{3}-[0-9]{2}-[0-9]{2}', value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            pass
    return ''


@lru_cache(maxsize=16)
def _poster(url):
    match = re.fullmatch(r'https://static\.tvmaze\.com(/uploads/images/medium_portrait/[0-9]{1,9}/[0-9]{1,12}\.jpg)', url)
    if match:
        try:
            data = _get(_CDN, match[1], 65536)
            if data.startswith(b'\xff\xd8\xff') and data.endswith(b'\xff\xd9'):
                return base64.b64encode(data).decode('ascii')
        except (ValueError, OSError, http.client.HTTPException):
            pass
    return None


@lru_cache(maxsize=16)
def _search(key, hour):
    rows = _get(_TV, '/search/shows?' + urlencode({'q': key}), 262144)
    if not isinstance(rows, list) or len(rows) > 50:
        raise ValueError('show list')
    return [r['show'] for r in rows if _key(r['show']['name']) == key]


@lru_cache(maxsize=8)
def _series(key, year, hour):
    shows = [s for s in _search(key, hour) if not year or _date(s.get('premiered'))[:4] == year]
    if len(shows) != 1:
        return (409 if shows else 404), {}, ''
    show = shows[0]
    sid = show['id']
    if type(sid) is not int or not 0 < sid < 2**31:
        raise ValueError('series id')
    episodes = _get(_TV, f'/shows/{sid}/episodes')
    if not isinstance(episodes, list) or len(episodes) > 4000:
        raise ValueError('episode list')
    index = {}
    for row in episodes:
        pair = row['season'], row['number']
        if not all(type(n) is int and n > 0 for n in pair):
            continue
        index[pair] = None if pair in index else {
            k: row.get(k) for k in ('id', 'name', 'airdate', 'runtime', 'summary')}
    common = dict(title=_plain(show['name'], 160), year=_date(show.get('premiered'))[:4],
                  genre=_plain(', '.join(show.get('genres') or []), 128))
    return 200, index, (common, (show.get('image') or {}).get('medium') or '')


def _episode(key, year, tag):
    code, index, info = _series(key, year, int(time.monotonic() // 3600))
    if code != 200:
        return code, {}
    pair = tuple(map(int, tag[1:].split('E')))
    if pair not in index:
        return 404, {}
    row = index[pair]
    if row is None:
        return 409, {}
    eid, runtime = row['id'], row['runtime']
    if type(eid) is not int or not 0 < eid < 2**31:
        raise ValueError('episode id')
    common, poster = info
    fields = dict(common, episode=tag, subtitle=_plain(row['name'], 160),
                  overview=_plain(row['summary'], 2500), date=_date(row['airdate']),
                  minutes=str(runtime) if type(runtime) is int and 0 < runtime < 10000 else '',
                  reference=f'TVmaze CC BY-SA 4.0 https://www.tvmaze.com/episodes/{eid}')
    return 200, dict(fields={k: v for k, v in fields.items() if v}, image=_poster(poster))


def _wiki(action, **params):
    query = urlencode(dict(action=action, **params, format='json', maxlag=5))
    reply = _get(_WD, '/w/api.php?' + query, 2097152)
    if not isinstance(reply, dict) or 'error' in reply or 'warnings' in reply:
        raise ValueError('Wikidata API')
    return reply


def _entities(ids, props='labels'):
    if not ids:
        return {}
    if not all(re.fullmatch(r'Q[1-9][0-9]{0,11}', qid) for qid in ids):
        raise ValueError('entity id')
    return _wiki('wbgetentities', ids='|'.join(ids), languages='fr', props=props)['entities']


def _fr(item, prop='labels'):
    return item.get(prop, {}).get('fr', {}).get('value', '')


def _claims(item, prop):
    for statement in item['claims'].get(prop, []):
        if statement.get('rank') != 'deprecated':
            value = statement['mainsnak'].get('datavalue', {}).get('value')
            if isinstance(value, dict):
                yield value


def _release(item):
    dates = [v['time'][1:11] for v in _claims(item, 'P577') if v.get('precision', 0) >= 9
             and re.match(r'^\+[12][0-9]{3}-[0-9]{2}-[0-9]{2}T', v['time'])]
    year = min(dates, default='')[:4]
    return year, min((d for d in dates if d.startswith(year) and _date(d)), default='')


def _film(key, year):
    # Only film entities; do not treat an alias or a search score as a match.
    data = _wiki('query', generator='search', gsrsearch=f'haswbstatement:P31=Q11424 inlabel:"{key}@fr"',
                 gsrlimit=50, prop='entityterms', wbetterms='label', uselang='fr')
    if 'continue' in data:
        return 409, {}
    if 'batchcomplete' not in data:
        raise ValueError('incomplete search')
    pages = data.get('query', {}).get('pages', {})
    ids = [p['title'] for p in pages.values()
           if any(_key(label) == key for label in p.get('entityterms', {}).get('label', []))]
    if len(ids) > 8:
        return 409, {}
    entities = _entities(ids, 'labels|descriptions|claims')
    matches = []
    for qid in ids:
        item = entities[qid]
        if _key(_fr(item)) != key or not any(c.get('id') == 'Q11424' for c in _claims(item, 'P31')):
            continue
        first_year, released = _release(item)
        if not year or first_year == year:
            matches.append((qid, item, first_year, released))
    if len(matches) != 1:
        return (409 if matches else 404), {}
    qid, item, year, released = matches[0]
    genres = [v['id'] for v in _claims(item, 'P136')][:6]
    actors = [v['id'] for v in _claims(item, 'P161')][:8]
    names = _entities(list(dict.fromkeys(genres + actors)))

    def labels(keys, limit):
        result = ''
        for k in keys:
            label = _plain(_fr(names.get(k, {})), limit + 1)
            joined = f'{result}, {label}' if result else label
            if label and len(joined) <= limit:
                result = joined
        return result

    minutes = next((v['amount'][1:] for v in _claims(item, 'P2047')
                    if v.get('unit') == 'http://www.wikidata.org/entity/Q7727'
                    and re.fullmatch(r'\+[1-9][0-9]{0,3}', v['amount'])), '')
    fields = dict(title=_plain(_fr(item), 160), year=year, date=released, minutes=minutes,
                  genre=labels(genres, 128), cast=labels(actors, 400),
                  overview=_plain(_fr(item, 'descriptions'), 2500),
                  reference=f'Wikidata CC0 https://www.wikidata.org/wiki/{qid}')
    return 200, dict(fields={k: v for k, v in fields.items() if v}, image=None)


def resolve(title: str, year: str, episode: str) -> tuple[int, dict]:
    """Use series premiere year (not airdate) for SxxExx; empty tag selects film."""
    if (not all(isinstance(s, str) for s in (title, year, episode))
            or not title.isprintable() or len(title) > 160
            or re.search(r'[/\\@]|\.\.|\.[A-Za-z0-9]{2,5}$', title.strip())
            or (year and not re.fullmatch(r'[12][0-9]{3}', year))
            or (episode and (not re.fullmatch(r'S[0-9]{1,3}E[0-9]{1,4}', episode)
                             or not all(map(int, episode[1:].split('E')))))):
        return 404, {}
    key = _key(title)
    if not key:
        return 404, {}
    try:
        return _episode(key, year, episode) if episode else _film(key, year)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, http.client.HTTPException,
            RecursionError, EOFError, zlib.error):
        return 502, {}
