import json
from pathlib import Path
from tests.test_app import build_app, send
from nostalgiabox.actions import Action


def boot(root, monkeypatch):
    monkeypatch.setenv("NBX_STATE", str(root / "state"))
    a, p, c = build_app(root, tune_in="resume", transition="none", bridge_seconds=0.8)
    a.start()
    return a, p, c


def test_box_resumes_across_restart_and_after_ir(tmp_path, monkeypatch):
    a, p, c = boot(tmp_path, monkeypatch)
    first = p.current
    p.time_pos = 123.25
    send(a, Action.CHANNEL_UP)
    c.advance(1)
    a.step()
    second = p.current
    p.time_pos = 44.5
    c.advance(17)
    a.step()
    a.shutdown()
    b, p, clock = boot(tmp_path, monkeypatch)
    assert b.lineup.current.number == 3 and p.current == second and p.time_pos == 44.5
    send(b, Action.CHANNEL_DOWN)
    clock.advance(1)
    b.step()
    assert p.current == first and p.time_pos == 123.25
    b.shutdown()


def test_invalid_resume_is_not_a_file_selector(tmp_path, monkeypatch):
    state = tmp_path / "state"
    state.mkdir()
    f = state / "resume.json"
    f.write_text(json.dumps({"last": 3, "positions": {"3": ["/etc/passwd", 22]}}))
    a, p, c = boot(tmp_path, monkeypatch)
    assert p.current in a.lineup.current.episodes and p.time_pos == 0
    a.shutdown()
    f.write_text("{invalid")
    b, p, _ = boot(tmp_path, monkeypatch)
    assert p.current in b.lineup.current.episodes
    b.shutdown()


def prefs(app):
    s = app.local.request("state", {})[1]
    return dict(
        channels=s["channels"],
        revision=s["revision"],
        schedule=[{"time": "19:22", "channel": 3}],
    )


def test_rename_schedule_backup_keep_ir_and_pause(tmp_path, monkeypatch):
    from datetime import datetime

    a, p, c = boot(tmp_path, monkeypatch)
    opts = prefs(a)
    opts["channels"][0]["name"] = "Ma chaîne"
    status, state = a.local.request("settings", opts)
    assert (
        status == 200
        and state["revision"] == 1
        and a.lineup.current.name == "Ma chaîne"
    )
    assert a.local.request("settings", opts)[0] == 409
    a.local.daily(datetime(2026, 1, 1, 19, 22))
    assert a.lineup.current.number == 3
    send(a, Action.CHANNEL_DOWN)
    a.local.daily(datetime(2026, 1, 1, 19, 22, 32))
    assert a.lineup.current.number == 2
    send(a, Action.POWER)
    a.local.daily(datetime(2026, 1, 2, 19, 22))
    assert a.standby and a.lineup.current.number == 2
    opts = prefs(a)
    opts["channels"][0]["name"] = "Deux"
    assert a.local.request("settings", opts)[0] == 200
    assert (
        json.loads((tmp_path / "state/settings.previous.json").read_text())["revision"]
        == 1
    )
    a.shutdown()
    b, _, _ = boot(tmp_path, monkeypatch)
    assert (
        b.lineup.current.name == "Deux"
        and b.local.request("state", {})[1]["schedule"] == opts["schedule"]
    )
    b.shutdown()


def test_settings_rejected_atomically(tmp_path, monkeypatch):
    a, p, c = boot(tmp_path, monkeypatch)
    for key, bad in [
        ("schedule", [{"time": "24:00", "channel": 2}]),
        ("channels", []),
        ("revision", True),
        ("channels", [{"number": 2, "name": "B", "path": "/root"}]),
        ("schedule", [{"time": "11:30", "channel": 2}] * 2),
    ]:
        opts = prefs(a)
        opts[key] = bad
        assert a.local.request("settings", opts)[0] in (400, 409)
    for name in ["BAD{}", "x\\z", "", "A" * 37, "x\nA"]:
        opts = prefs(a)
        opts["channels"][0]["name"] = name
        assert a.local.request("settings", opts)[0] == 400
    assert prefs(a)["revision"] == 0
    a.shutdown()


def test_no_poweroff_or_arbitrary_remote_input(tmp_path, monkeypatch):
    a, p, c = boot(tmp_path, monkeypatch)
    for action, value in [
        ("quit", None),
        ("poweroff", None),
        ("volume", True),
        ("volume", 101),
        ("channel", 42),
        ([], None),
        ("channel", "3"),
        ("volume", -1),
    ]:
        assert a.local.request("command", {"action": action, "value": value})[0] == 400
    assert (
        a.local.request("command", {"action": "volume", "value": 0})[0] == 200
        and p.volume == 0
        and not a.powered_off
    )
    assert a.local.request("command", {"action": "channel", "value": 3})[0] == 200
    c.advance(1)
    a.step()
    assert a.lineup.current.number == 3
    assert a.local.request("command", {"action": "mute"})[1]["muted"]
    send(a, Action.CHANNEL_UP)
    assert a.lineup.current.number == 4
    a.shutdown()


def test_bridge_no_direct_mutations(tmp_path, monkeypatch):
    import socket, time, tempfile

    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as d:
        f = Path(d) / "bus"
        monkeypatch.setenv("NBX_SOCKET", str(f))
        a, p, c = boot(tmp_path, monkeypatch)
        assert f.is_socket()
        assert f.stat().st_mode & 0o007 == 0
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.settimeout(2)
                s.connect(str(f))
                s.sendall(b'["command",{"action":"volume","value":16}]\n')
                time.sleep(0.04)
                assert a.volume != 16
                for _ in range(20):
                    a.step()
                    if a.volume == 16:
                        break
                    time.sleep(0.01)
                result = json.loads(s.makefile("rb").readline(8192))
                assert result[0] == 200 and result[1]["volume"] == 16 and p.volume == 16
        finally:
            a.shutdown()
        assert not f.exists()


def test_configuration_backup_on_change_bounded(tmp_path, monkeypatch):
    cfg = tmp_path / "config.yaml"
    monkeypatch.setenv("NBX_CONFIG_BACKUP", str(cfg))
    cfg.write_text("initial")
    a, p, c = boot(tmp_path, monkeypatch)
    store = tmp_path / "state" / "backups"
    assert [f.read_text() for f in store.glob("*.yaml")] == ["initial"]
    for i in range(8):
        cfg.write_text("changed " + str(i))
        c.advance(61)
        a.step()
    assert len(list(store.glob("*.yaml"))) == 5
    assert "changed 7" in {f.read_text() for f in store.glob("*.yaml")}
    assert all(f.stat().st_mode & 0o077 == 0 for f in store.glob("*.yaml"))
    a.shutdown()
