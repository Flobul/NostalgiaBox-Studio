"""Local media views: saved searches and gaps in numbered seasons."""
from collections import defaultdict
from contextlib import closing
import json
import re
import sqlite3


FILTERS = {'catalogueQuery', 'mediaFilter', 'filterGenre', 'filterYear', 'filterTag',
           'filterCollection', 'filterKind'}


def filters(library, body):
    op = body['op']
    name = body.get('name')
    if body != {'op':'filters'}:
        if not isinstance(name, str) or not name.strip() or len(name) > 64 or not name.isprintable():
            return 400, {}
        name = name.strip()
        if op == 'filter_save' and set(body) == {'op', 'name', 'filters'}:
            query = body['filters']
            if (not isinstance(query, dict) or not query or query.keys()-FILTERS
                    or not all(isinstance(v, str) and 0 < len(v) <= 256 and v.isprintable()
                               for v in query.values())):
                return 400, {}
        elif op != 'filter_remove' or set(body) != {'op','name'}:
            return 400, {}
    if not library.ready:
        return 503, {}
    try:
        with closing(library.connect()) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS searches (name TEXT PRIMARY KEY, query TEXT)')
            if op == 'filter_save':
                db.execute('INSERT OR REPLACE INTO searches VALUES (?,?)', (name, json.dumps(query)))
                if db.execute('SELECT count(*) FROM searches').fetchone()[0] > 50:
                    db.rollback()
                    return 409, {}
            elif op == 'filter_remove':
                db.execute('DELETE FROM searches WHERE name=?', (name,))
            return 200, {'items': {k:json.loads(v) for k,v in db.execute(
                'SELECT name,query FROM searches ORDER BY name COLLATE NOCASE')}}
    except (OSError, sqlite3.Error, ValueError):
        return 503, {}


def gaps(library, body):
    offset = body.get('offset')
    if set(body) != {'op', 'offset'} or type(offset) is not int or not 0 <= offset <= 30000:
        return 400, {}
    seasons = defaultdict(set)
    titles = {}
    for key, (_, auto, _, fields) in library.entries.items():
        if auto['sample'] or key in library.inactive:
            continue
        match = re.fullmatch(r'S([0-9]{1,3})E([0-9]{1,4})', fields.get('episode', auto['episode']))
        if not match:
            continue
        season, number = map(int, match.groups())
        if not season or not number:
            continue
        title = fields.get('title', auto['title'])
        group = (title.casefold(), season)
        titles[group] = title
        seasons[group].add(number)
    items, total = [], 0
    for group, numbers in sorted(seasons.items()):
        if max(numbers) == len(numbers):
            continue
        total += 1
        if total <= offset or len(items) >= 50:
            continue
        # Gaps are ranges: never allocate 9999 entries from a single filename.
        expected, missing = 1, []
        for number in sorted(numbers):
            if number > expected:
                missing.append(str(expected) if number == expected+1 else f'{expected}–{number-1}')
            expected = number + 1
        items.append(dict(title=titles[group], season=group[1], missing=', '.join(missing)))
    return 200, dict(items=items, total=total)

def report(library, body):
    mode, offset = body.get('mode'), body.get('offset')
    if (set(body) != {'op','mode','offset'} or mode not in ('problems', 'duplicates')
            or type(offset) is not int or not 0 <= offset <= 30000):
        return 400, {}
    groups, rows = defaultdict(list), []
    for key in library.entries:
        data = library.inspection.get(key)
        if mode == 'duplicates' and data.get('duplicate'):
            groups[data['duplicate']].append(key)
        elif mode == 'problems' and data.get('status') in ('suspect','unreadable','unavailable'):
            rows.append(dict(id=key, status=data['status']))
    for number, keys in enumerate(groups.values(), 1):
        rows.extend(dict(id=key, group=number) for key in keys)
    return 200, dict(total=len(rows), items=rows[offset:offset+50])
