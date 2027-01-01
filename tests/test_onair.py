"""Exercise the Studio clock with the real TV loop and a synthetic player."""
from datetime import datetime, timedelta

import pytest

from nostalgiabox.actions import Action
from tests.test_app import send
from tests.test_station import api, sample, settings
from tests.test_studio import edit, setup_studio


@pytest.fixture
def box(tmp_path, monkeypatch):
    a, p, c = setup_studio(tmp_path, monkeypatch)
    a.local.studio.options['preload'] = False
    try:
        yield a, p, c
    finally:
        a.shutdown()


def slot(a, number, start, end=None, index=1, **options):
    channel = next(ch for ch in a.lineup if ch.number == number)
    path = channel.episodes[index] if index is not None else None
    row = dict(time=start, days=list(range(1, 8)), channel=number,
               episode=a.local.studio.media.paths.get(path))
    if end:
        row['end'] = end
    row.update(options)
    a.local.schedule.append(row)
    return path


def test_exception_over_midnight_and_exclusive_cut(box):
    a, p, c = box
    wall = datetime(2026, 12, 28, 23, 58)
    first = p.current
    slot(a, 3, '23:58', '00:12')
    target = slot(a, 2, '23:59', '00:04', date='2026-12-28', days=[1],
                  index=next(i for i, path in enumerate(a.lineup.current.episodes) if path != first))
    a.local.daily(wall)
    assert p.current == first
    a.local.daily(wall + timedelta(minutes=1))
    assert p.current == target
    a.local.daily(wall + timedelta(minutes=5, seconds=59))
    assert p.current == target
    a.local.daily(wall + timedelta(minutes=6))
    assert p.current == first
    a.local.daily(wall + timedelta(days=1, minutes=1))
    assert a.lineup.current.number == 3


@pytest.mark.parametrize('point', [False, True])
def test_finish_catches_next_even_after_minute_and_keeps_end(box, point):
    a, p, c = box
    a.local.sample_after = 10000
    wall = datetime(2026, 12, 28, 12)
    film = slot(a, 3, '12:00', '12:10', overrun='finish')
    slot(a, 4, '12:10', '12:11')
    following = slot(a, 2, '12:11', None if point else '12:15')
    a.local.daily(wall)
    assert p.current == film
    for minute in (10, 11, 13):
        a.local.daily(wall + timedelta(minutes=minute))
        assert p.current == film
    count = len(p.played)
    p.finish_current()
    a.step()
    assert p.current == following and len(p.played) == count + 1
    a.local.daily(wall + timedelta(minutes=15))
    assert (p.current == following) == point


def test_finish_does_not_override_bedtime_or_manual_episode(box):
    a, p, c = box
    a.local.sample_after = 10000
    wall = datetime(2026, 12, 28, 12)
    slot(a, 3, '12:00', '12:10', overrun='finish')
    slot(a, 2, '12:10', '12:30')
    a.local.daily(wall)
    a.local.daily(wall + timedelta(minutes=10))
    manual = next(ch for ch in a.lineup if ch.number == 4).episodes[0]
    assert a.local.play_path(4, manual)
    a.local.daily(wall + timedelta(minutes=12))
    assert p.current == manual
    a.local.daily(wall + timedelta(days=1))
    a.local.features['bedtime'] = True
    send(a, Action.BEDTIME)
    a.local.daily(wall + timedelta(days=1, minutes=10))
    p.finish_current()
    a.step()
    assert a.standby


def test_finish_respects_budget_grace(box):
    a, p, c = box
    wall = datetime(2026, 12, 28, 12)
    film = slot(a, 3, '12:00', '12:10', overrun='finish')
    slot(a, 2, '12:10', '12:30')
    a.local.daily(wall)
    assert settings(a, budget=True, finish=True, weekday=0, weekend=0) == 200
    a.local.daily(wall + timedelta(minutes=10))
    assert p.current == film
    p.finish_current()
    a.step()
    assert a.standby


def test_trailer_only_once_with_known_duration_before_midnight(box):
    a, p, c = box
    wall = datetime(2026, 12, 28, 23, 59, 39)
    original = p.current
    preview = next(ch for ch in a.lineup if ch.number == 3).episodes[2]
    target = slot(a, 3, '00:00', '00:30', trailer=a.local.studio.media.paths[preview])
    a.local.daily(wall)
    assert p.current == original
    a.local.studio.air_times[preview] = 20
    a.local.daily(wall)
    assert p.current == original
    a.local.daily(wall + timedelta(seconds=1))
    assert p.current == preview
    a.local.daily(wall + timedelta(seconds=2))
    assert len(p.played) == 2
    a.local.daily(wall + timedelta(seconds=21))
    assert p.current == target
    assert len(p.played) == 3


@pytest.mark.parametrize('reason', ['inactive', 'other', 'occupied', 'budget', 'standby'])
def test_trailer_skips_unavailable_or_occupied_time(box, reason):
    a, p, c = box
    wall = datetime(2026, 12, 28, 12)
    preview = next(ch for ch in a.lineup if ch.number == 3).episodes[2]
    key = a.local.studio.media.paths[preview]
    a.local.studio.air_times[preview] = 15
    if reason == 'occupied':
        slot(a, 2, '12:00', '12:10')
    if reason == 'inactive':
        a.local.studio.media.inactive.add(key)
    if reason == 'budget':
        assert settings(a, budget=True, weekday=0, weekend=0) == 200
    if reason == 'standby':
        send(a, Action.POWER)
    slot(a, 2 if reason == 'other' else 3, '12:10', trailer=key)
    a.local.daily(wall)
    count = len(p.played)
    a.local.daily(wall + timedelta(minutes=9, seconds=45))
    assert len(p.played) == count


@pytest.mark.parametrize('timeout', [False, True])
def test_fill_only_measured_clips_and_cut_directly_to_next(tmp_path, monkeypatch, timeout):
    folder = tmp_path / '_breaks'
    folder.mkdir()
    clips = [folder / f'{i}.mp4' for i in range(4)]
    for path in clips:
        path.touch()
    a, p, c = setup_studio(tmp_path, monkeypatch)
    try:
        a.local.sample_after = 10000
        a.local.studio.air_times.update(zip(clips, [10, 5, 25]))
        wall = datetime(2026, 12, 28, 12)
        slot(a, 2, '12:00', '12:02', fill=True, overrun='finish')
        target = slot(a, 3, '12:02', '12:30')
        a.local.daily(wall)
        c.advance(105)
        p.finish_current()
        a.step()
        assert a.local.tv.in_break and p.current == clips[0]
        if not timeout:
            c.advance(10)
            p.finish_current()
            a.step()
            assert p.current == clips[1]
            c.advance(5)
            p.finish_current()
        else:
            c.advance(16)
        count = len(p.played)
        a.step()
        assert p.current == target and not a.local.tv.in_break
        assert len(p.played) == count + 1
    finally:
        a.shutdown()


def test_early_eof_keeps_slot_deadline_after_regular_advance(box):
    a, p, c = box
    a.local.sample_after = 10000
    wall = datetime(2026, 12, 28, 12)
    slot(a, 2, '12:00', '12:10', overrun='finish', fill=True)
    following = slot(a, 3, '12:10', '12:20')
    a.local.daily(wall)
    p.finish_current()
    a.step()
    second = p.current
    a.local.daily(wall + timedelta(minutes=10))
    assert p.current == second
    p.finish_current()
    a.step()
    assert p.current == following


def test_air_log_requires_actual_progress_and_is_purged_with_history(tmp_path, monkeypatch):
    a, p, c = setup_studio(tmp_path, monkeypatch)
    empty = dict(items=[], replaying=False, enabled=False)
    try:
        assert api(a, 'replays') == (200, empty)
        sample(a, p, c, 0, 7)
        assert settings(a, history=True) == 200
        key = a.local.studio.media.paths[p.current]
        marked = a.local.studio.media.paths[a.lineup.current.episodes[-1]]
        assert api(a, 'mark', id=marked, seen=True)[0] == 200
        p.paused = True
        sample(a, p, c, 7, 7)
        assert api(a, 'replays') == (200, dict(empty, enabled=True))
        p.paused = False
        sample(a, p, c, 14, 8)
        code, result = api(a, 'replays')
        assert code == 200 and result['enabled'] and not result['replaying']
        row, = result['items']
        assert set(row) == {'id', 'channel', 'title', 'date'}
        assert row['id'] == key and row['channel'] == 2 and row['date'] > 0
        assert row['title'] == a.local.studio.media.label(p.current)
        assert api(a, 'mark', id=key, seen=True)[0] == 200
        assert api(a, 'replays')[1] == result
    finally:
        a.shutdown()
    b, _, _ = setup_studio(tmp_path, monkeypatch)
    try:
        assert api(b, 'replays')[1] == result
        b.local.studio.media.inactive.add(key)
        assert not api(b, 'replays')[1]['items']
        b.local.studio.media.inactive.remove(key)
        assert settings(b, history=False) == 200
        assert api(b, 'replays') == (200, empty)
        assert api(b, 'purge', confirm=True) == (200, {})
        assert settings(b, history=True) == 200
        assert api(b, 'replays') == (200, dict(empty, enabled=True))
        assert key not in b.local.station.usage.read_text()
    finally:
        b.shutdown()


def recorded(a, p, c):
    assert settings(a, history=True) == 200
    sample(a, p, c, 0, 7)
    return dict(id=a.local.studio.media.paths[p.current], channel=a.lineup.current.number)


def test_bedtime_on_replay_keeps_both_bookmarks(box):
    a, p, c = box
    item = recorded(a, p, c)
    original = a.lineup.current
    send(a, Action.CHANNEL_UP)
    c.advance(1)
    a.step()
    p.time_pos = 37
    live = p.current
    assert api(a, 'replay', **item) == (200, {})
    bookmark = (original._resume_path, original._resume_position)
    a.local.features['bedtime'] = True
    send(a, Action.BEDTIME)
    p.finish_current()
    a.step()
    assert a.standby and not a.local.onair.replaying
    assert (original._resume_path, original._resume_position) == bookmark
    send(a, Action.POWER)
    assert a.lineup.current.number == 3 and p.current == live and p.time_pos == 37


def test_finish_channel_slot_advances_instead_of_resuming_credits(box):
    a, p, c = box
    a.local.sample_after = 10000
    wall = datetime(2026, 12, 28, 12)
    slot(a, 2, '12:00', '12:10', index=None, overrun='finish')
    a.local.daily(wall)
    p.time_pos = 615
    a.local.save()
    following = a.local.peek(a.lineup.current)
    assert following and following != p.current
    a.local.daily(wall + timedelta(minutes=11))
    count = len(p.played)
    p.finish_current()
    a.step()
    assert p.current == following and p.time_pos == 0 and len(p.played) == count + 1
    assert a.local.onair.active is None


def test_exact_replay_requests_and_restrictions(box, monkeypatch):
    a, p, c = box
    item = recorded(a, p, c)
    for op in ('replays', 'live', 'replay'):
        assert api(a, op, **item, path='https://invalid') == (400, {})
    for data in ({}, dict(item, channel=True), dict(item, id=[]), dict(item, id='../film')):
        assert api(a, 'replay', **data) == (400, {})
    for data in (dict(item, channel=3), dict(item, id='a' * 20)):
        assert api(a, 'replay', **data)[0] in (400, 409)
    assert api(a, 'live') == (409, {})
    assert settings(a, history=False) == 200
    assert api(a, 'replay', **item) == (409, {})
    assert settings(a, history=True, budget=True, weekday=0, weekend=0) == 200
    assert api(a, 'replay', **item) == (409, {})
    assert settings(a, budget=False) == 200
    with monkeypatch.context() as m:
        m.setattr('nostalgiabox.source_access.locked', lambda: True)
        assert api(a, 'replay', **item) == (409, {})
    send(a, Action.CHANNEL_UP)
    assert api(a, 'replay', **item) == (409, {})
    send(a, Action.POWER)
    assert api(a, 'replay', **item) == (409, {}) and a.standby


@pytest.mark.parametrize('eof', [False, True])
def test_replay_preserves_live_cursor_and_returns_ahead(box, eof):
    a, p, c = box
    item = recorded(a, p, c)
    aired = p.current
    send(a, Action.CHANNEL_UP)
    c.advance(1)
    a.step()
    sample(a, p, c, 10, 8)
    live = p.current
    table = api(a, 'replays')[1]['items']
    assert [r['channel'] for r in table] == [3, 2]
    assert api(a, 'replay', **item) == (200, {})
    assert p.current == aired and p.time_pos == 0
    sample(a, p, c, 0, 7)
    a.local.save()
    assert api(a, 'replays') == (200, dict(enabled=True, replaying=True, items=table))
    assert a.lineup.current._resume_position == 6
    if eof:
        p.finish_current()
        a.step()
    else:
        assert api(a, 'live') == (200, {})
    assert p.current == live and p.time_pos == 24 and a.lineup.current.number == 3
    assert not api(a, 'replays')[1]['replaying']


def test_broadcast_replay_never_reanchors_epoch(box, monkeypatch):
    a, p, c = box
    send(a, Action.POWER)
    d = edit(a)
    d['options']['tune_in'] = 'broadcast'
    d['channels'][0]['shuffle'] = False
    assert a.local.request('update', d)[0] == 200
    monkeypatch.setattr('time.time', lambda: 1700000000 + c())
    send(a, Action.POWER)
    ch = a.lineup.current
    item = recorded(a, p, c)
    second = ch.episodes[1]
    assert a.local.play_path(ch.number, second)
    old = ch._broadcast._epoch
    assert api(a, 'replay', **item) == (200, {})
    assert ch._broadcast._epoch == old and ch._on_air == second
    c.advance(23)
    assert api(a, 'live') == (200, {})
    assert p.current == second and p.time_pos == pytest.approx(23)
    assert ch._broadcast._epoch == old


@pytest.mark.parametrize('point', [False, True])
def test_live_skips_elapsed_slots_and_joins_current_slot_in_progress(box, point):
    a, p, c = box
    item = recorded(a, p, c)
    a.local.sample_after = 10000
    wall = datetime(2026, 12, 28, 23, 55)
    slot(a, 2, '23:55', '23:58', overrun='finish')
    slot(a, 3, '23:58', '00:00')
    following = slot(a, 4, '00:00', None if point else '00:04')
    a.local.studio.air_times[following] = 300
    a.local.daily(wall)
    assert api(a, 'replay', **item) == (200, {})
    count = len(p.played)
    a.local.daily(wall + timedelta(minutes=3))
    a.local.daily(wall + timedelta(minutes=6, seconds=17))
    assert len(p.played) == count
    assert api(a, 'live') == (200, {})
    assert p.current == following and p.time_pos == 77
    assert a.lineup.current.number == 4
    a.local.daily(wall + timedelta(minutes=9))
    assert (p.current == following) == point


def test_live_resumes_interrupted_slot_without_losing_its_end(box):
    a, p, c = box
    item = recorded(a, p, c)
    wall = datetime(2026, 12, 28, 12)
    scheduled = slot(a, 3, '12:00', '12:05', index=3)
    a.local.daily(wall)
    p.time_pos = 10
    assert api(a, 'replay', **item) == (200, {})
    c.advance(12)
    assert api(a, 'replay', **item) == (200, {})
    c.advance(7)
    assert api(a, 'live') == (200, {})
    assert p.current == scheduled and p.time_pos == 29
    count = len(p.played)
    a.local.daily(wall + timedelta(minutes=5))
    assert len(p.played) == count + 1 and a.lineup.current.number == 3


def test_live_respects_preloaded_successor_and_duration(box):
    a, p, c = box
    item = recorded(a, p, c)
    ch = a.lineup.current
    a.local.studio.air_times.update(dict.fromkeys(ch.episodes, 10))
    following = ch.advance()
    a.local.upcoming[ch.number] = following
    assert api(a, 'replay', **item) == (200, {})
    c.advance(8)
    assert api(a, 'live') == (200, {})
    assert p.current == following.path and p.time_pos == 4
    assert ch.number not in a.local.upcoming


def test_manual_change_during_replay_cancels_missed_start(box):
    a, p, c = box
    item = recorded(a, p, c)
    wall = datetime(2026, 12, 28, 12)
    slot(a, 4, '12:01', '12:20')
    a.local.daily(wall)
    assert api(a, 'replay', **item) == (200, {})
    a.local.daily(wall + timedelta(minutes=1))
    send(a, Action.CHANNEL_UP)
    c.advance(1)
    a._maybe_commit_switch(c())
    a.local.daily(wall + timedelta(minutes=2))
    assert a.lineup.current.number == 3
    assert api(a, 'live') == (409, {})
