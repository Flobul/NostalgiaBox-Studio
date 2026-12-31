import json
from datetime import datetime

from nostalgiabox.actions import Action
from tests.test_app import send
from tests.test_local_tv import boot


def test_information_is_read_only_and_respects_standby(tmp_path, monkeypatch):
    a, p, _c = boot(tmp_path, monkeypatch)
    code, info = a.local.request("information", {})
    assert code == 200
    assert info["version"] and info["episodes"] == 12 and info["revision"] == 0
    assert info["current"] == p.current.stem and str(tmp_path) not in json.dumps(info)
    assert not {"power_off_command", "input", "path", "token"}.intersection(info)
    assert len(info["channels"]) == 3 and info["channels"][0]["count"] == 4
    assert a.local.request("information", {"path": "/etc"})[0] == 400
    send(a, Action.POWER)
    count = len(p.played)
    info = a.local.request("information", {})[1]
    assert info["standby"] and info["current"] is None and info["position"] is None
    assert len(p.played) == count and a.standby
    a.shutdown()


def setup_studio(tmp_path, monkeypatch):
    monkeypatch.setenv("NBX_MEDIA_ROOT", str(tmp_path))
    return boot(tmp_path, monkeypatch)


def edit(a):
    status, payload = a.local.request("studio", {})
    assert status == 200
    return {k: payload[k] for k in ("revision", "channels", "schedule", "options")}


def test_catalogue_safe_channels_and_replay(tmp_path, monkeypatch):
    from tests.helpers import make_show

    make_show(tmp_path, "special", 3)
    (tmp_path / "special" / "shortcut.mp4").symlink_to(
        tmp_path / "special" / "special_ep01.mp4"
    )
    (tmp_path / "link").symlink_to(tmp_path / "special", target_is_directory=True)
    a, _p, _c = setup_studio(tmp_path, monkeypatch)
    status, data = a.local.request("studio", {})
    assert status == 200
    assert set(data["library"]) == {"arthur", "dragon", "rugrats", "special"}
    assert len(data["library"]["special"]) == 3 and str(tmp_path) not in json.dumps(
        data
    )
    assert (
        data["options"]["tune_in"] == "resume"
        and "power_off_command" not in data["options"]
    )
    assert data["channels"][0]["folder"] == "dragon"
    assert data["channels"][0]["selection"] == []
    a.shutdown()


def test_channel_edit_order_resume_shutdown_and_revert(tmp_path, monkeypatch):
    a, p, _c = setup_studio(tmp_path, monkeypatch)
    opts = edit(a)
    lib = a.local.studio.view()["library"]
    send(a, Action.POWER)
    count = len(p.played)
    first, last = lib["dragon"][0], lib["dragon"][-1]
    row = opts["channels"][0]
    row.update(name="Soir cinéma", shuffle=False, selection=[last["id"], first["id"]])
    opts["channels"].append(dict(row, number=7, name="Bis"))
    opts["channels"].pop(1)
    code, state = a.local.request("update", opts)
    assert code == 200 and state["revision"] == 1 and a.lineup.numbers == [2, 4, 7]
    assert a.standby and count == len(p.played)
    assert a.local.request("update", opts)[0] == 409
    send(a, Action.POWER)
    assert p.current.name == last["title"]
    p.finish_current()
    a.step()
    assert p.current.name == first["title"]
    p.time_pos = 6
    a.shutdown()
    b, p, _clock = setup_studio(tmp_path, monkeypatch)
    assert b.lineup.numbers == [2, 4, 7] and b.lineup.current.name == "Soir cinéma"
    assert p.current.name == first["title"] and p.time_pos == 6
    p.finish_current()
    b.step()
    assert p.current.name == last["title"]
    assert b.local.request("restore", {"revision": 0})[0] == 409
    assert b.local.request("restore", {"revision": 1})[0] == 200
    assert b.lineup.numbers == [2, 3, 4] and b.local.revision == 2
    b.shutdown()


def test_refuse_arbitrary_files_options_and_empty_program(tmp_path, monkeypatch):
    a, _p, _c = setup_studio(tmp_path, monkeypatch)
    from copy import deepcopy

    base = edit(a)
    for key, v in [
        ("folder", "../"),
        ("folder", "/root"),
        ("number", True),
        ("number", 3),
        ("name", r"{\pos}"),
        ("shuffle", 1),
        ("selection", ["/etc/passwd"]),
        ("exclude", ["*.mp4"]),
        ("exclude_seasons", [False]),
    ]:
        d = deepcopy(base)
        d["channels"][0][key] = v
        assert a.local.request("update", d)[0] == 400, key
    for k, v in [
        ("power_off_command", "test"),
        ("assets_dir", "/tmp"),
        ("input", {}),
        ("transition", "foo"),
        ("ui_font", "{a}"),
        ("crt_curvature", float("nan")),
        ("initial_volume", 104),
        ("video_extensions", [".sh"]),
        ("cache_mib", 2048),
        ("audio_device", "unknown"),
        ("tune_in", []),
        ("volume_step", True),
        ("ui_color", "red"),
    ]:
        d = deepcopy(base)
        d["options"][k] = v
        assert a.local.request("update", d)[0] == 400, k
    assert a.local.revision == 0 and not a.local.settings.exists()
    assert edit(a) == base
    a.shutdown()


def test_modify_week_schedule_pick_episode_and_respect_ir(tmp_path, monkeypatch):
    a, p, c = setup_studio(tmp_path, monkeypatch)
    d = edit(a)
    ep = a.local.studio.view()["library"]["arthur"][1]
    d["schedule"] = [
        {"time": "12:34", "channel": 3, "days": [1, 3], "episode": ep["id"]},
        {"time": "12:34", "channel": 2, "days": [2], "episode": None},
    ]
    assert a.local.request("update", d)[0] == 200
    a.local.daily(datetime(2026, 12, 27, 12, 34))
    assert a.lineup.current.number == 2
    a.local.daily(datetime(2026, 12, 28, 12, 34))
    assert a.lineup.current.number == 3 and p.current.name == ep["title"]
    send(a, Action.CHANNEL_DOWN)
    a.local.daily(datetime(2026, 12, 28, 12, 34, 10))
    assert a.lineup.current.number == 2
    c.advance(1)
    a.step()
    d = edit(a)
    d["schedule"][1]["days"] = [1]
    assert a.local.request("update", d)[0] == 400
    send(a, Action.POWER)
    a.local.daily(datetime(2026, 12, 30, 12, 34))
    assert a.standby and a.lineup.current.number == 2
    a.shutdown()


def test_effect_configuration_real_player_commands_and_rollback(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from nostalgiabox.player import MpvPlayer

    a, p, _c = setup_studio(tmp_path, monkeypatch)
    send(a, Action.POWER)
    commands = []
    player = object.__new__(MpvPlayer)
    player._mpv = SimpleNamespace(command=lambda *args: commands.append(args))
    assert hasattr(player, "configure_tv")
    p.configure_tv = player.configure_tv
    d = edit(a)
    o = d["options"]
    o.update(
        transition="static",
        crt_curvature=0.15,
        crt_noise=0.03,
        crt_glow=0.1,
        crt_phosphor_mask=True,
        crt_chromatic_aberration=0.002,
        crt_blur=0.5,
        brightness=8,
        cache_mib=96,
        force_4_3=True,
        language="en",
        subtitles="fr",
        ui_color="#FF02AA",
        volume_step=12,
        save_interval=10,
        watchdog=20,
        preload=False,
    )
    assert a.local.request("update", d)[0] == 200
    assert a.config.transition_effect == "static" and a.overlay._ui.color == "#FF02AA"
    assert ("set", "brightness", "8") in commands and ("set", "alang", "en") in commands
    assert ("set", "demuxer-max-bytes", str(96 * 1024**2)) in commands
    assert any("scale=960" in str(r) for r in commands)
    assert ("set", "slang", "fr") in commands
    shaders = list((tmp_path / "state").glob("*.glsl"))
    assert len(shaders) == 1
    shader = shaders[0].read_text()
    assert "0.15000" in shader and "0.03000" in shader and "0.00200" in shader
    assert any(str(shaders[0]) in str(row) for row in commands)
    d = edit(a)
    d["options"]["crt_enabled"] = False
    assert a.local.request("update", d)[0] == 200
    assert any("glsl-shaders" in row and "clr" in row for row in commands)
    before = a.local.settings.read_bytes()

    def refused(*args):
        raise OSError("refused")

    p.configure_tv = refused
    d = edit(a)
    d["options"]["contrast"] = 50
    assert a.local.request("update", d)[0] == 503
    assert (
        before == a.local.settings.read_bytes() and edit(a)["options"]["contrast"] == 0
    )
    a.shutdown()


def test_activation_in_standby_no_video_and_cache_options(tmp_path, monkeypatch):
    state = tmp_path / "state"
    state.mkdir()
    flag = state / "standby.once"
    flag.touch()
    a, p, c = setup_studio(tmp_path, monkeypatch)
    assert a.standby and not p.played and not flag.exists()
    o = edit(a)
    o["options"].update(
        watchdog=15,
        preload=False,
        remember_last=False,
        start_channel=3,
        initial_volume=34,
    )
    assert a.local.request("update", o)[0] == 200 and not p.played
    send(a, Action.POWER)
    p.time_pos = 3
    c.advance(4)
    a.step()
    assert not a.local.warm
    c.advance(16)
    a.step()
    assert len(p.played) == 2
    a.shutdown()
    b, p, _ = setup_studio(tmp_path, monkeypatch)
    assert not b.standby and b.lineup.current.number == 3 and b.volume == 34
    b.shutdown()


def test_rescan_is_async_and_refreshes_index_without_interrupt(tmp_path, monkeypatch):
    import time
    from threading import Event

    from nostalgiabox import studio
    from tests.helpers import make_show

    a, p, _c = setup_studio(tmp_path, monkeypatch)
    before = p.current
    count = len(p.played)
    make_show(tmp_path, "Extras", 3)
    fresh = studio.catalogue(tmp_path)
    start = Event()
    ready = Event()

    def scan(path):
        start.set()
        ready.wait(1)
        return fresh

    monkeypatch.setattr(studio, "catalogue", scan)
    assert a.local.request("rescan", {})[0] == 200
    assert start.wait(1) and a.local.studio.view()["scanning"]
    assert a.local.request("rescan", {})[0] == 409
    assert a.local.request("command", {"action": "info"})[0] == 200
    ready.set()
    for _ in range(50):
        a.step()
        if not a.local.studio.scanning:
            break
        time.sleep(0.01)
    data = a.local.studio.view()
    assert (
        not data["scanning"]
        and data["generation"] == 1
        and len(data["library"]["Extras"]) == 3
    )
    assert before == p.current and len(p.played) == count
    d = edit(a)
    d["channels"][0]["folder"] = "Extras"
    assert a.local.request("update", d)[0] == 200
    assert p.current.parent.name == "Extras"
    a.shutdown()


def test_broadcast_order_and_no_probe_on_input_thread(tmp_path, monkeypatch):
    import threading

    from nostalgiabox import channel

    a, p, _c = setup_studio(tmp_path, monkeypatch)
    status = []

    def probe(*args, **kwargs):
        status.append(threading.current_thread() is threading.main_thread())
        return 600

    monkeypatch.setattr(channel, "probe_duration", probe)
    send(a, Action.POWER)
    d = edit(a)
    d["options"]["tune_in"] = "broadcast"
    d["channels"][0]["shuffle"] = False
    assert a.local.request("update", d)[0] == 200
    send(a, Action.POWER)
    assert True not in status and p.current == a.lineup.current.episodes[0]
    p.finish_current()
    a.step()
    assert p.current == a.lineup.current.episodes[1]
    a.shutdown()


def test_preserve_programming_when_only_effects_change(tmp_path, monkeypatch):
    a, p, c = setup_studio(tmp_path, monkeypatch)
    p.time_pos = 6
    c.advance(4)
    a.step()
    upcoming = a.local.upcoming[2].path
    old = p.current
    d = edit(a)
    d["options"]["brightness"] = 6
    assert a.local.request("update", d)[0] == 200
    assert a.local.upcoming[2].path == upcoming and old == p.current and p.time_pos == 6
    assert a.local.studio.view()["defaults"]["brightness"] == 0
    assert a.local.request("episode", {"channel": 2, "episode": "/etc"})[0] == 400
    a.shutdown()


def test_maintenance_standby_keeps_exact_channel_and_sound(tmp_path, monkeypatch):
    state = tmp_path / "state"
    state.mkdir()
    flag = state / "standby.once"
    flag.write_text(json.dumps({"channel": 4, "muted": True, "volume": 12}))
    a, p, _c = setup_studio(tmp_path, monkeypatch)
    assert (
        a.standby
        and a.lineup.current.number == 4
        and not p.played
        and not flag.exists()
    )
    assert a.muted and a.volume == 12
    send(a, Action.POWER)
    assert a.lineup.current.number == 4 and len(p.played) == 1
    a.shutdown()


def test_archive_missing_goes_off_air_without_losing_ir(tmp_path, monkeypatch):
    from nostalgiabox import studio

    def absent(root):
        raise OSError("media offline")

    monkeypatch.setattr(studio, "catalogue", absent)
    a, _p, _c = setup_studio(tmp_path, monkeypatch)
    assert a.local.request("information", {})[0] == 200
    assert a.local.studio.view()["scan_error"]
    send(a, Action.POWER)
    assert a.standby
    a.shutdown()


def test_configuration_cannot_silently_discard_when_file_missing(tmp_path, monkeypatch):
    a, _p, _c = setup_studio(tmp_path, monkeypatch)
    send(a, Action.POWER)
    d = edit(a)
    group = a.local.studio.index["dragon"]
    first = next(iter(group))
    d["channels"][0].update(name="Prioritaire", selection=[first, list(group)[1]])
    assert a.local.request("update", d)[0] == 200
    a.shutdown()
    from nostalgiabox import studio

    original = studio.catalogue

    def without_first(root):
        data = original(root)
        data["dragon"].pop(first)
        return data

    monkeypatch.setattr(studio, "catalogue", without_first)
    b, _p, _ = setup_studio(tmp_path, monkeypatch)
    assert (
        b.lineup.current.name == "Prioritaire" and len(b.lineup.current.episodes) == 1
    )
    assert b.local.revision == 1 and b.local.studio.view()["missing"]
    assert b.local.request("update", edit(b))[0] == 400
    b.shutdown()


def test_failed_write_preserves_previous_and_foreground(tmp_path, monkeypatch):
    from nostalgiabox import studio

    a, p, _c = setup_studio(tmp_path, monkeypatch)
    opts = edit(a)
    opts["options"]["gamma"] = 1
    assert a.local.request("update", opts)[0] == 200
    before = a.local.settings.read_bytes()
    prev = a.local.folder / "settings.previous.json"
    saved = prev.read_bytes()
    now = p.current
    writer = studio.atomic

    def no_write(path, raw):
        if path == a.local.settings:
            raise OSError("full")
        writer(path, raw)

    monkeypatch.setattr(studio, "atomic", no_write)
    opts = edit(a)
    opts["options"]["gamma"] = 4
    assert a.local.request("update", opts)[0] == 503
    assert (
        before == a.local.settings.read_bytes()
        and prev.read_bytes() == saved
        and p.current == now
    )
    assert a.local.revision == 1 and edit(a)["options"]["gamma"] == 1
    monkeypatch.setattr(studio, "atomic", writer)
    assert a.local.request("restore", {"revision": 1})[0] == 200
    assert edit(a)["options"]["gamma"] == 0
    a.shutdown()


def test_power_discards_half_entered_channel(tmp_path, monkeypatch):
    a, p, clock = setup_studio(tmp_path, monkeypatch)
    count = len(p.played)
    send(a, Action.DIGIT, 3)
    send(a, Action.POWER)
    for _ in range(4):
        clock.advance(1.05)
        a.step()
    assert a.standby and a.lineup.current.number == 2 and len(p.played) == count
    send(a, Action.POWER)
    assert len(p.played) == count + 1 and a.lineup.current.number == 2
    a.shutdown()


def test_reordered_sleeping_playlist_forgets_stale_resume(tmp_path, monkeypatch):
    a, p, _clock = setup_studio(tmp_path, monkeypatch)
    one, two = a.local.studio.view()["library"]["dragon"][:2]
    assert a.local.request("episode", {"channel": 2, "episode": one["id"]})[0] == 200
    p.time_pos = 123
    send(a, Action.POWER)
    a.local.save()
    path = a.local.file
    old = path.read_bytes()
    assert json.loads(old)["positions"]["2"][1] == 123
    plan = edit(a)
    plan["channels"][0].update(shuffle=False, selection=[two["id"], one["id"]])
    assert a.local.request("update", plan)[0] == 200
    assert a.standby and "2" not in json.loads(path.read_bytes())["positions"]
    a.shutdown()
    # Even loss of the latest resume write must not revive the old order.
    path.write_bytes(old)
    b, player, _clock = setup_studio(tmp_path, monkeypatch)
    assert player.current.name == two["title"] and player.time_pos == 0
    b.shutdown()


def test_schedule_after_bridge_only_once_and_never_after_standby(tmp_path, monkeypatch):
    a, p, clock = setup_studio(tmp_path, monkeypatch)
    a.local.sample_after = 10000  # use only the explicit schedule clock below
    ep = a.local.studio.view()["library"]["rugrats"][1]
    plan = edit(a)
    plan["schedule"] = [{"channel": 4, "time": "18:03", "days": [1, 2], "episode": ep["id"]}]
    assert a.local.request("update", plan)[0] == 200
    send(a, Action.CHANNEL_UP)
    assert a._switch_deadline is not None
    a.local.daily(datetime(2026, 12, 28, 18, 3, 59))
    assert a.lineup.current.number == 3
    clock.advance(1)
    a.step()
    a.local.daily(datetime(2026, 12, 28, 18, 4))
    assert a.lineup.current.number == 4 and p.current.name == ep["title"]
    count = len(p.played)
    a.local.daily(datetime(2026, 12, 28, 18, 3, 59))
    assert len(p.played) == count
    send(a, Action.CHANNEL_DOWN)
    a.local.daily(datetime(2026, 12, 29, 18, 3))
    send(a, Action.POWER)
    send(a, Action.POWER)
    clock.advance(1)
    a.step()
    a.local.daily(datetime(2026, 12, 29, 18, 3, 1))
    assert a.lineup.current.number == 3
    a.shutdown()


def test_undo_restored_even_if_source_renamed_and_deleted_number(tmp_path, monkeypatch):
    a, _p, _c = setup_studio(tmp_path, monkeypatch)
    send(a, Action.POWER)
    d = edit(a)
    d["channels"] = d["channels"][1:]
    d["options"]["start_channel"] = 4
    assert a.local.request("update", d)[0] == 200
    assert a.standby and a.lineup.current.number == 4
    assert a.local.request("restore", {"revision": 1})[0] == 200
    assert a.standby and a.lineup.numbers == [2, 3, 4]
    a.shutdown()


def test_preloading_does_not_skip_episode_if_disabled_after_preview(
    tmp_path, monkeypatch
):
    a, p, c = setup_studio(tmp_path, monkeypatch)
    d = edit(a)
    d["channels"][0]["shuffle"] = False
    assert a.local.request("update", d)[0] == 200
    first = a.local.studio.view()["library"]["dragon"][0]["id"]
    assert a.local.request("episode", {"channel": 2, "episode": first})[0] == 200
    p.time_pos = 3
    c.advance(4)
    a.step()
    nxt = a.local.upcoming[2].path
    d = edit(a)
    d["options"]["preload"] = False
    assert a.local.request("update", d)[0] == 200
    assert a.local.upcoming[2].path == nxt
    p.finish_current()
    a.step()
    assert p.current == nxt
    a.shutdown()


def test_installation_observes_player_not_cwd(tmp_path, monkeypatch):
    from nostalgiabox import station_info

    a, _, _ = setup_studio(tmp_path, monkeypatch)
    try:
        code = tmp_path / 'installed' / 'nostalgiabox'
        code.mkdir(parents=True)
        monkeypatch.setattr(station_info, '__file__', str(code / 'station_info.py'))
        def mode():
            return a.local.request('information', {})[1]['installation']
        assert mode() == 'copy'
        marker = code.parent / '.git'
        marker.mkdir()
        assert mode() == 'git'
        marker.rmdir()
        marker.write_text('gitdir: /unread/worktrees/studio')
        assert mode() == 'git'
        marker.unlink()
        marker.symlink_to(tmp_path / 'not-a-checkout')
        assert mode() == 'unknown'
    finally:
        a.shutdown()


def test_ir_reports_volume_floor_without_exposing_system_command(tmp_path, monkeypatch):
    from dataclasses import replace
    a, _, _ = setup_studio(tmp_path, monkeypatch)
    try:
        for mode, enabled, command, expected in (
            ('pi', True, (), 'standby'), ('pi', False, (), 'disabled'),
            ('pi', True, ('private-command',), 'local_command'),
            ('tv', True, ('private-command',), 'tv'),
        ):
            a.config = replace(a.config, power_off_command=command, power_off_on_min_volume=enabled)
            a.volume_mode = mode
            code, info = a.local.request('ir', {})
            assert code == 200 and info['volume_floor'] == expected
            assert 'private-command' not in str(info)
        assert not a.powered_off and not a.standby
    finally:
        a.shutdown()


def test_system_automount_alone_is_not_media_mount(tmp_path, monkeypatch):
    from nostalgiabox import station_info

    a, _p, _c = setup_studio(tmp_path, monkeypatch)
    read = station_info._text
    base = f"1 2 0:71 / {tmp_path} rw - autofs systemd-1 rw"
    monkeypatch.setattr(
        station_info,
        "_text",
        lambda f: base if f == "/proc/self/mountinfo" else read(f),
    )
    assert not a.local.request("information", {})[1]["mounted"]
    base += f"\n2 1 0:72 / {tmp_path} ro - cifs example ro"
    assert a.local.request("information", {})[1]["mounted"]
    a.shutdown()


def test_information_tracks_actual_media_tree(tmp_path, monkeypatch):
    from nostalgiabox import station_info

    root = tmp_path / 'Ma TV'
    root.mkdir()
    a, _, _ = setup_studio(root, monkeypatch)
    try:
        encoded = str(root).replace(' ', r'\040')
        mounts = [f'1 2 0:72 / {encoded}-old/films ro - cifs example ro']
        read = station_info._text
        monkeypatch.setattr(station_info, '_text', lambda f: '\n'.join(mounts) if f == '/proc/self/mountinfo' else read(f))
        first = a.local.request('information', {})[1]
        assert not first['mounted'] and first['media_mounts'] == []
        mounts.append(f'2 1 0:73 / {encoded}/archives ro - exfat /dev/sda1 ro')
        mounts.append(f'3 1 0:74 / {encoded} rw - autofs systemd-1 rw')
        mounts.append(f'4 3 0:75 / {encoded} ro,nosuid - cifs //hidden/secret rw,username=never')
        mounts.append(f'5 1 0:76 / {encoded}/Autre rw - nfs4 hidden:/films rw')
        info = a.local.request('information', {})[1]
        assert info['mounted'] and info['media_mounts'] == [
            {'target': str(root), 'fs': 'cifs', 'read_only': True},
            {'target': str(root / 'Autre'), 'fs': 'nfs4', 'read_only': False},
            {'target': str(root / 'archives'), 'fs': 'exfat', 'read_only': True},
        ]
        assert all(x not in json.dumps(info) for x in ('hidden','secret','never','/dev/sda1'))
        mounts.clear()
        missing = a.local.request('information', {})[1]
        assert not missing['mounted'] and missing['media_mounts'] is None
    finally:
        a.shutdown()


def test_information_on_device_tree_board(monkeypatch):
    from pathlib import Path
    from nostalgiabox import station_info

    values = {'/proc/device-tree/model': 'Raspberry Pi\x00', '/proc/uptime': '123 88',
              '/sys/class/thermal/thermal_zone0/type': 'cpu-thermal',
              '/sys/class/thermal/thermal_zone0/temp': '48700'}
    monkeypatch.setattr(station_info, '_text', lambda f: values.get(str(f), ''))
    monkeypatch.setattr(Path, 'glob', lambda p, pattern: [p / 'thermal_zone0'])
    monkeypatch.setattr(station_info.platform, 'system', lambda: 'Linux')
    status = station_info._system()
    assert status['board'] == 'Raspberry Pi' and status['temperature'] == 48.7
    monkeypatch.setattr(station_info.platform, 'system', lambda: 'Darwin')
    assert station_info._system().get('kernel') is None  # Never label Darwin as Linux.
