"""Playback/EPG contract. No media access or real clock required."""
import random
from pathlib import Path

import pytest

from nostalgiabox.channel import Channel, PlayRequest
from nostalgiabox.config import ChannelConfig


def station(paths=None, tune="random", order="shuffle", seed=1):
    if paths is None:
        paths = [f"Show/{i}.mp4" for i in range(8)]
    ch = Channel(ChannelConfig(5, "TV", Path("Show"), order), list(map(Path, paths)),
                 tune_in=tune, rng=random.Random(seed))
    ch.air_times = dict.fromkeys(ch.episodes, 10.0)
    return ch


def configure(ch, mode, block=2, avoid=0, seen=frozenset()):
    from nostalgiabox import rotation
    rotation.configure(ch, mode, block, avoid, seen)


def draw(ch, count):
    return [ch.tune_in().path] + [ch.advance().path for _ in range(count - 1)]


def test_renew_complete_cycles_and_reconfiguration():
    ch = station(order="in_order")
    original = list(ch.episodes)
    configure(ch, "renew")
    paths = []
    for _ in range(6):
        cycle = draw(ch, len(original))
        assert set(cycle) == set(original)
        assert not paths or (paths[-1][-1] != cycle[0] and paths[-1] != cycle)
        paths.append(cycle)
        configure(ch, "renew")
    assert ch.episodes == original
    configure(ch, "legacy")
    assert ch.tune_in().path == original[0]


@pytest.mark.parametrize("mode, groups", [("balanced", "ABABABAA"), ("blocks", "AABBAABA")])
def test_series_take_turns_without_recycling_short_series(mode, groups):
    ch = station([f"{show}/Saison {n}/E1.mp4" for show, count in [("A", 5), ("B", 3)]
                  for n in reversed(range(1, count + 1))])
    configure(ch, mode)
    files = draw(ch, 8)
    assert "".join(p.parts[0] for p in files) == groups
    assert set(files) == set(ch.episodes)
    if mode == "blocks":
        assert [p.parent.name for p in files[:2]] == ["Saison 1", "Saison 2"]


def test_chronological_interleaves_series_and_understands_episode_numbers():
    names = ["A S01E01", "B 1x01", "B 1x02", "A S01E10", "B S02E01"]
    ch = station([f"Show/{name}.mp4" for name in reversed(names)])
    configure(ch, "chronological")
    assert [p.stem for p in draw(ch, 5)] == names


@pytest.mark.parametrize("count,avoid", [(1, 50), (3, 50), (7, 4), (32, 15), (8, 0)])
def test_antirepeat_gaps_and_unseen_priority(count, avoid):
    ch = station([f"A/{i}" for i in range(count)])
    seen = set(ch.episodes[1::2])
    configure(ch, "antirepeat", avoid=avoid, seen=seen)
    files = draw(ch, count * 8)
    assert set(files[:count-len(seen)]) == set(ch.episodes) - seen
    gap = min(count - 1, max(1, avoid))
    for i, path in enumerate(files):
        assert path not in files[max(0, i-gap):i]
    for i in range(0, len(files), count):
        assert set(files[i:i+count]) == set(ch.episodes)
    if count > gap + 1:
        assert files[:count] != files[count:2*count]


def test_unseen_is_opt_in_and_does_not_remove_seen_files():
    ch = station()
    configure(ch, "renew", seen=set(ch.episodes[:-1]))
    assert ch.tune_in().path == ch.episodes[-1]
    assert set(ch.advance().path for _ in range(7)) == set(ch.episodes[:-1])


@pytest.mark.parametrize("mode,block,avoid", [("other", 1, 1), ("blocks", 0, 0),
                                               ("blocks", 11, 0), ("antirepeat", 2, 51)])
def test_invalid_policy_is_rejected(mode, block, avoid):
    with pytest.raises(ValueError):
        configure(station(), mode, block, avoid)


def slots(ch, start=100, end=160, now=100, current=None, position=0, limit=120):
    from nostalgiabox import rotation
    return rotation.slots(ch, start, end, now, current, position, limit=limit)


@pytest.mark.parametrize("mode", ["legacy", "renew", "blocks", "balanced", "chronological", "antirepeat"])
def test_preview_does_not_consume_tune_or_advance(mode):
    ch = station(tune="resume")
    configure(ch, mode)
    before = ch._rng.getstate()
    plan = slots(ch, end=310)
    assert plan == slots(ch, end=310)
    assert ch._rng.getstate() == before and ch._resume_path is None
    assert len(plan) == 21
    assert draw(ch, 21) == [p for p, *_ in plan]


def test_resume_from_manual_selection_and_preloaded_next():
    ch = station(tune="resume")
    configure(ch, "chronological")
    current = ch.episodes[6]
    ch.remember(current, 4.5)
    assert ch.tune_in() == PlayRequest(current, 4.5)
    pending = ch.advance()  # LocalTV.monitor has already preloaded the next item
    assert pending.path == ch.episodes[7]
    plan = slots(ch, end=125.5, current=current, position=4.5)
    assert plan == [(current, 95.5, 105.5, False), (pending.path, 105.5, 115.5, False),
                    (ch.episodes[0], 115.5, 125.5, False)]
    ch.mark_playing(pending.path)
    assert ch.advance().path == ch.episodes[0]


def test_legacy_shuffle_offsets_and_missing_durations(monkeypatch):
    ch = station()
    ch.start_offset_min, ch.start_offset_max = 1, 4
    ch.air_times = {}
    monkeypatch.setattr("nostalgiabox.channel.probe_duration", lambda p: pytest.fail("I/O"))
    plan = slots(ch, end=1000000, limit=16)
    assert len(plan) == 16
    t = 100
    for p, start, end, estimated in plan:
        req = ch.tune_in()
        assert p == req.path and estimated
        assert start == t and end == pytest.approx(t + 1320 - req.start)
        t = end


def test_empty_and_clipped_windows():
    assert not slots(station([]))
    ch = station(range(0))
    configure(ch, "renew")
    assert not slots(ch) and ch.tune_in() is None
    ch = station(order="in_order")
    assert not slots(ch, end=100) and not slots(ch, limit=0)
    assert slots(ch, start=120, end=130) == [(ch.episodes[2], 120, 130, False)]


@pytest.mark.parametrize("mode", ["renew", "blocks", "balanced", "chronological", "antirepeat"])
def test_station_clock_is_independent_of_first_tune_and_rng(mode, monkeypatch):
    ch = station(tune="broadcast")
    configure(ch, mode, avoid=4)
    t = 1712345678.5
    plan = slots(ch, start=t-40, end=t+200, now=t)
    assert ch._broadcast is None and ch.broadcast_epoch is None
    assert plan[0][1] <= t-40 < plan[0][2]
    assert plan[-1][2] >= t+200
    for p, begin, stop, estimated in plan:
        assert ch.tune_in(now=begin) == PlayRequest(p)
        assert ch.tune_in(now=stop-0.25) == PlayRequest(p, 9.75)
        assert not estimated
    again = station(tune="broadcast", seed=275)
    configure(again, mode, avoid=4)
    assert again.tune_in(now=t) == ch.tune_in(now=t)
    current = ch.tune_in(now=t)
    ch.mark_playing(current.path)
    expected = slots(ch, start=t, end=t+125, now=t, current=current.path, position=current.start)
    for path, begin, stop, _ in expected[1:]:
        monkeypatch.setattr("nostalgiabox.channel.time.time", lambda: begin)
        assert ch.advance() == PlayRequest(path) == again.tune_in(now=begin)
        ch.mark_playing(path)


def test_studio_duration_observation_and_manual_anchor(monkeypatch):
    from types import SimpleNamespace
    from nostalgiabox.studio import Studio
    ch = station(tune="broadcast")
    ch.air_times.clear()
    configure(ch, "renew")
    t = 1700000000.0
    ch.tune_in(now=t)
    manual = ch.episodes[-1]
    ch.remember(manual, 0)
    ch._ensure_broadcast(epoch=t).anchor(manual, t)
    assert ch.tune_in(now=t+3) == PlayRequest(manual, 3)
    player = SimpleNamespace(_mpv=SimpleNamespace(duration=15.5))
    studio = SimpleNamespace(app=SimpleNamespace(player=player), air_times=ch.air_times)
    Studio.observe(studio, ch, manual)
    plan = slots(ch, start=t, end=t+100, now=t+3, current=manual, position=3)
    assert plan[0] == (manual, t, t+15.5, False)
    assert plan[1][1] == t+15.5 and plan[1][3]
    monkeypatch.setattr("nostalgiabox.channel.time.time", lambda: t+15.5)
    assert ch.advance() == PlayRequest(plan[1][0])
    assert ch.tune_in(now=t+16) == PlayRequest(plan[1][0], 0.5)


def test_legacy_broadcast_slots_follow_existing_schedule_without_reanchoring():
    ch = station(tune="broadcast", order="in_order")
    first = ch.tune_in(now=55)
    assert first.path == ch.episodes[0]
    plan = slots(ch, start=80, end=111, now=100)
    assert plan[0] == (ch.episodes[2], 75, 85, False)
    assert plan[-1] == (ch.episodes[5], 105, 115, False)
    assert ch.tune_in(now=100) == PlayRequest(ch.episodes[4], 5)


def test_large_channel_far_future_bounded_and_no_io(monkeypatch):
    monkeypatch.setattr("nostalgiabox.channel.probe_duration", lambda p: pytest.fail("I/O"))
    ch = station([f"A/{i}.mp4" for i in range(12000)], tune="broadcast")
    configure(ch, "renew")
    t = 1900000000.5
    plan = slots(ch, start=t, end=t+50000, now=0, limit=60)
    assert len(plan) == 60 and len({row[0] for row in plan}) == 60
    assert ch._broadcast is None
    assert ch.tune_in(now=t) == PlayRequest(plan[0][0], t - plan[0][1])


def test_fractional_boundaries_use_the_same_episode_as_forecast():
    ch = station(tune="broadcast")
    ch.air_times = {p: 9.125 + i * 0.1 for i, p in enumerate(ch.episodes)}
    configure(ch, "renew")
    t = 1734567890.7
    plan = slots(ch, start=t, end=t+500, now=t)
    for path, begin, _, _ in plan:
        req = ch.tune_in(now=begin)
        assert req.path == path and req.start == pytest.approx(0, abs=1e-5)


@pytest.mark.parametrize("tune", ["broadcast", "resume"])
def test_unknown_duration_does_not_hide_long_running_current(tune):
    ch = station(tune=tune)
    ch.air_times.clear()
    configure(ch, "blocks")
    current = ch.tune_in(now=0).path
    plan = slots(ch, start=1800, end=2000, now=1800, current=current, position=1800)
    assert plan[0][0] == current and plan[0][1] == 0 and plan[0][2] > 1800 and plan[0][3]


def test_cache_update_after_first_tune_is_used_without_mutation():
    ch = station(tune="broadcast")
    configure(ch, "chronological")
    first = ch.tune_in(now=0)
    ch.air_times[first.path] = 15
    plan = slots(ch, start=0, end=18, now=0)
    assert plan[0] == (first.path, 0, 15, False)
    assert ch.tune_in(now=12) == PlayRequest(first.path, 12)


def test_legacy_preloaded_in_order_item_only_appears_once():
    ch = station(tune="resume", order="in_order")
    configure(ch, "legacy")
    current = ch.tune_in().path
    ch.mark_playing(current)
    pending = ch.advance()
    ch.remember(current, 4)
    plan = slots(ch, current=current, position=4)
    assert plan[1][0] == pending.path
    assert plan[2][0] == ch.episodes[2]


def test_live_switch_to_renew_continues_after_current(monkeypatch):
    ch = station(tune="broadcast", order="in_order")
    now = 1700000010
    current = ch.tune_in(now=now).path
    ch.mark_playing(current)
    configure(ch, "renew")
    plan = slots(ch, start=now, end=now+20, now=now, current=current)
    monkeypatch.setattr("nostalgiabox.channel.time.time", lambda: now+10)
    assert ch.advance() == PlayRequest(plan[1][0])


def test_chronological_without_tags_uses_natural_rank_per_show():
    ch = station(["A/Story 10.mp4", "B/Story 10.mp4", "A/Story 2.mp4", "B/Story 2.mp4"])
    configure(ch, "chronological")
    assert draw(ch, 4) == [ch.episodes[i] for i in [2, 3, 0, 1]]


def test_remote_nonbroadcast_window_does_not_walk_from_the_beginning():
    ch = station(["A/1.mp4", "B/1.mp4"], tune="resume")
    configure(ch, "blocks")
    start = 100000010
    assert slots(ch, start=start, end=start+10, now=0) == [
        (ch.episodes[1], start, start+10, False)]
