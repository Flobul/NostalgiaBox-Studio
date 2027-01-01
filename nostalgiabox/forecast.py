"""Bounded read-only projections of a channel and the global timer overrides."""
from copy import copy
from datetime import datetime, timedelta
from itertools import chain
from time import monotonic

from . import planning, rotation


def events(st, start, end):
    first = datetime.fromtimestamp(start).date() - timedelta(days=1)
    count = (datetime.fromtimestamp(end).date() - first).days + 1
    names = {ch.number: ch.name for ch in st.a.lineup}
    for a, b, row in planning.occurrences(st.local.schedule, first, count):
        when = a.timestamp()
        stop = b.timestamp() if b else None
        if when >= end or (when < start and (stop is None or stop <= start)):
            continue
        key = row.get('episode')
        n = row['channel']
        title = row.get('label') or st.s.media.meta(key).get('title') or names.get(n, str(n))
        yield dict(time=when, end=stop, channel=n, id=key, title=title)


def _base(st, ch, start, end, now, limit, deadline):
    current = st.a._playing_path if st.active(ch) else None
    pos = (st.a.player.get_time_pos() or 0) if current else 0
    if type(pos) not in (int, float) or not 0 <= pos < 1e12:
        pos = 0
    # break_plan changes only counters and the last clip; never draw on live state.
    sim = copy(st)
    sim.counts, sim.last_clip = st.counts.copy(), st.last_clip.copy()
    breaks = bool(st.clips and st.rule(ch)['breaks'])
    cursor = now if breaks else start
    delay = 0
    emitted = 0
    for path, begin, stop, estimated in rotation.slots(ch, cursor, end, now, current, pos,
                                                       limit=4096 if breaks else limit):
        if begin + delay >= end or emitted >= limit or monotonic() > deadline:
            break
        clips, cap = sim.break_plan(ch) if breaks else ([], 0)
        seconds = min(cap, sum(st.s.air_times.get(p, 0) for p in clips))
        estimated |= any(p not in st.s.air_times for p in clips)
        if stop + delay + seconds > start:
            yield dict(start=begin+delay, end=stop+delay, id=st.s.media.paths.get(path),
                       title=st.s.media.label(path), estimated=estimated,
                       interlude=bool(clips), break_seconds=seconds)
            emitted += 1
        delay += seconds


def project(st, ch, start, end, now, timers, limit, deadline):
    """Overlay timers on the rotation. Clip boundaries, never invent missing titles."""
    slots = []
    for item in _base(st, ch, start, end, now, limit, deadline):
        seconds = item['break_seconds']
        if item['end'] > start:
            slots.append(item)
        if seconds and item['end'] < end:
            slots.append(dict(start=item['end'], end=item['end']+seconds, id=None, title='',
                              estimated=True, interlude=True, pause=True, break_seconds=seconds))
    rows = []
    idx = 0
    reserved = start
    def emit(row, a, b):
        if a < b and len(rows) < limit:
            rows.append(dict(row, start=a, end=b))
    selected = [t for t in timers if t['channel'] == ch.number]
    for i, timer in enumerate(chain(selected, [None])):
        edge = timer['time'] if timer else end
        while idx < len(slots) and slots[idx]['start'] < edge:
            item = slots[idx]
            emit(item, max(item['start'], reserved) if reserved > start else item['start'], min(edge, item['end']))
            if item['end'] > edge:
                break
            idx += 1
        if not timer:
            break
        # A start without an end labels only the remainder of this predicted slot.
        stop = timer['end'] or (slots[idx]['end'] if idx < len(slots) else edge)
        reserved = min(end, stop, selected[i+1]['time'] if i+1 < len(selected) else end)
        emit(dict(title=timer['title'], id=timer['id'], scheduled=True, estimated=not timer['end'],
                  interlude=False, break_seconds=0), max(edge, start), reserved)
    return rows


def export(st, days, number, now):
    if type(days) is not int or days not in (7, 14) or type(number) is not int:
        return 400, {}
    ch = next((c for c in st.a.lineup if c.number == number), None)
    if ch is None:
        return 400, {}
    end = now + days * 86400
    timers = list(events(st, now, end))
    items = project(st, ch, now, end, now, timers, 4096, monotonic()+0.75)
    if items:
        items[0]['start'] = max(items[0]['start'], now)
    complete = bool(items and items[0]['start'] == now and items[-1]['end'] == end and
                    all(a['end'] == b['start'] for a,b in zip(items,items[1:])))
    return 200, dict(channel=number, name=ch.name, start=now, end=end, items=items, complete=complete)
