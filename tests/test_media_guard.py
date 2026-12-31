import sys
from types import SimpleNamespace
from tests.test_local_tv import boot
from tests.test_app import send
from nostalgiabox.actions import Action
from nostalgiabox.player import MpvPlayer


def test_cache_local_and_keep_existing_settings(tmp_path, monkeypatch):
    seen = {}

    def make(**opts):
        seen.update(opts)
        return SimpleNamespace(
            property_observer=lambda k: lambda f: f,
            event_callback=lambda k: lambda f: f,
        )

    monkeypatch.setitem(sys.modules, "mpv", SimpleNamespace(MPV=make))
    monkeypatch.setenv("NBX_STATE", str(tmp_path))
    MpvPlayer()
    assert seen["cache"] == "yes" and seen["cache_secs"] == 60
    assert seen["demuxer_max_bytes"] == 128 * 1024**2
    assert (
        seen["prefetch_playlist"] == "yes"
        and seen["sid"] == "no"
        and seen["alang"] == "fr"
    )


def test_prefetch_is_consumed_and_matches_following_episode(tmp_path, monkeypatch):
    a, p, c = boot(tmp_path, monkeypatch)
    try:
        c.advance(4)
        p.time_pos = 3
        a.step()
        req = a.local.preview
        assert req.path != p.current
        assert a.local.warm.result(timeout=3) > 0
        p.finish_current()
        a.step()
        assert p.current == req.path
        send(a, Action.CHANNEL_UP)
        c.advance(2)
        a.step()
        assert p.current in a.lineup.current.episodes
    finally:
        a.shutdown()


def test_guard_once_then_moves_on_not_in_standby_or_pause(tmp_path, monkeypatch):
    a, p, c = boot(tmp_path, monkeypatch)
    p.time_pos = 9
    a.step()
    file = p.current

    def tick(n):
        for _ in range(n):
            c.advance(1)
            a.step()

    tick(50)
    assert len(p.played) == 2 and p.current == file and p.time_pos == 9
    tick(50)
    assert p.current != file
    p.is_paused = lambda: True
    n = len(p.played)
    tick(65)
    assert len(p.played) == n
    send(a, Action.POWER)
    tick(70)
    assert len(p.played) == n
    a.shutdown()
