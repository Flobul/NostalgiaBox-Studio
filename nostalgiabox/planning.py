"""Local wall-clock schedule. Closed starts, open ends, dated exceptions first."""
from datetime import date, datetime, time, timedelta
import re

EXTRA = {'date', 'end', 'locked', 'overrun', 'label', 'trailer', 'fill'}
CLOCK = re.compile(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]')
DAY = timedelta(days=1)


def _check(ok):
    if not ok:
        raise ValueError('Configuration invalide.')


def options(row, available, loading):
    if 'date' in row:
        value = row['date']
        _check(type(value) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value))
        try:
            calendar = date.fromisoformat(value)
        except ValueError:
            raise ValueError('Configuration invalide.') from None
        _check(1970 <= calendar.year <= 9998 and row['days'] == [calendar.isoweekday()])
    if 'end' in row:
        end = row['end']
        _check(type(end) is str and CLOCK.fullmatch(end) and end != row['time'])
    else:
        _check('overrun' not in row and 'fill' not in row)
    _check(row.get('overrun', 'cut') in ('cut', 'finish'))
    _check(all(type(row[k]) is bool for k in ('locked', 'fill') if k in row))
    if 'label' in row:
        text = row['label']
        _check(type(text) is str and 0 < len(text) <= 80 and text.strip() and text.isprintable())
    if 'trailer' in row:
        key = row['trailer']
        _check(type(key) is str and re.fullmatch('[a-f0-9]{20}', key) and (loading or key in available))


def _slot(day, row):
    start = datetime.combine(day, time.fromisoformat(row['time']))
    end = None
    if 'end' in row:
        end = datetime.combine(day, time.fromisoformat(row['end']))
        if end < start:
            end += DAY
    return start, end, row


def _overlap(a, b):
    # A legacy start is a point, not an all-day reservation.
    return a[0] == b[0] or (a[0] < (b[1] or b[0]) and b[0] < (a[1] or a[0]))


def _dates(rows):
    return [_slot(date.fromisoformat(r['date']), r) for r in rows if 'date' in r]


def _repeat(rows, first, days):
    for i in range(days):
        day = first + i*DAY
        weekday = day.isoweekday()
        for row in rows:
            if 'date' not in row and weekday in row.get('days', range(1,8)):
                yield _slot(day, row)


def validate(rows):
    # Include the following Monday to catch Sunday/Monday overlaps.
    dated = _dates(rows)
    for group in (dated, list(_repeat(rows, date(2001,1,1), 8))):
        group.sort(key=lambda slot: slot[0])
        for a,b in zip(group,group[1:]):
            if _overlap(a,b):
                raise ValueError('Deux programmes se chevauchent à ' + b[2]['time'] + '.')
    _protect_repeats(rows, dated)


def _protect_repeats(rows, dated):
    locked = [r for r in rows if r.get('locked') and 'date' not in r]
    for slot in dated:
        if any(_overlap(slot, other) for other in _repeat(locked,slot[0].date()-DAY,3)):
            raise ValueError('Créneau verrouillé.')


def protect(old, new):
    _protect_repeats(old, _dates(new))
    for row in old:
        if row.get('locked') and not any(dict(item, locked=True) == row for item in new):
            raise ValueError('Créneau verrouillé.')


def occurrences(rows, first, days):
    """Return starts inside the requested dates; conflicts may cross either edge."""
    until = first + days*DAY
    exceptions = [slot for slot in _dates(rows) if first-DAY <= slot[0].date() <= until]
    result = [slot for slot in exceptions if first <= slot[0].date() < until]
    result.extend(slot for slot in _repeat(rows, first, days)
                  if not any(_overlap(slot, other) for other in exceptions))
    return sorted(result, key=lambda slot: slot[0])
