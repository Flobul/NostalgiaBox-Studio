"""Physical FLIRC edges, with an isolated state and no system power commands."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from nostalgiabox.input.keyboard import KeyboardBackend
from nostalgiabox.input.manager import InputManager
from tests.test_app import build_app


@pytest.fixture
def box(tmp_path, monkeypatch):
    monkeypatch.setenv('NBX_STATE', str(tmp_path / 'state'))
    monkeypatch.setenv('NBX_MEDIA_ROOT', str(tmp_path))
    monkeypatch.setenv('NBX_IR_POWER', '1')
    monkeypatch.setattr('nostalgiabox.ir_power.exchange', lambda *, check: True if check else pytest.fail('real off'))
    codes = SimpleNamespace(KEY={25: 'KEY_P', 116: 'KEY_POWER', 142: 'KEY_SLEEP',
                                 75: 'KEY_F4', 42: 'KEY_LEFTSHIFT', 115: 'KEY_VOLUMEUP'}, EV_KEY=1)
    dev = SimpleNamespace(name='flirc.tv flirc Keyboard', path='/dev/input/fake',
                          info=SimpleNamespace(vendor=0x20a0, product=1), capabilities=lambda: {1: [25, 116]},
                          grab=lambda: None, ungrab=lambda: None, close=lambda: None, fd=7)
    monkeypatch.setitem(sys.modules, 'evdev', SimpleNamespace(ecodes=codes, list_devices=lambda: [dev.path],
                                                           InputDevice=lambda path: dev))
    keyboard = KeyboardBackend(name_filter='flirc')
    monkeypatch.setattr(keyboard, '_isolated', lambda dev: True, raising=False)
    manager = InputManager([keyboard])
    def start():
        keyboard._queue = manager._queue
        keyboard._devices = keyboard._open_devices()
    monkeypatch.setattr(manager, 'start', start)
    import tests.test_app as factory
    monkeypatch.setattr(factory, 'InputManager', lambda _: manager)
    app, player, clock = build_app(tmp_path, tune_in='resume', transition='none', initial_volume=30)
    app.start()
    def edge(value, after=0, code=116, source=dev):
        clock.advance(after)
        keyboard._handle_key_event(SimpleNamespace(code=code, value=value), source)
        app.step()
    yield SimpleNamespace(app=app, player=player, key=edge, clock=clock, kb=keyboard, device=dev)
    app.shutdown()


def test_flirc_guide_release_cannot_resume_after_device_loss(box):
    sys.modules['evdev'].ecodes.KEY[50] = 'KEY_M'
    box.app.local.features['art_guide'] = True
    box.key(1, code=50)
    box.key(2, 3, 50)
    assert not box.app.local.tv.page and not box.player.muted
    box.kb._close()
    replacement = object()
    box.kb._devices = [replacement]
    box.key(0, .1, 50, replacement)
    assert not box.app.local.tv.page and not box.player.muted
    box.key(1, .5, 50, replacement)
    box.key(0, 3, 50, replacement)
    assert box.app.local.tv.page.kind == 'art_guide' and not box.player.muted
    box.kb._devices.clear()


def test_power_is_not_an_immediate_toggle_or_a_repeat(box):
    box.key(1)
    assert not box.app.standby
    box.key(2, 1)
    assert not box.app.standby
    box.key(0, 1.99)
    assert box.app.standby
    box.key(1, .5, 25)
    box.key(0, .1, 25)
    assert not box.app.standby

def test_hold_shows_tv_prompt_and_times_out_without_toggling(box):
    box.key(1)
    box.key(2, 3)
    assert 'POWER' in box.player.overlays.get(23, '')
    box.key(0, .1)
    assert '10 s' in box.player.overlays[23]
    box.clock.advance(10)
    box.app.step()
    assert 23 not in box.player.overlays and not box.app.standby


def arm(b):
    b.key(1)
    b.key(0, 3)
    assert 'POWER' in b.player.overlays.get(23, '')


def test_duplicate_down_cannot_be_hidden_by_debounce(box, monkeypatch):
    calls = []
    monkeypatch.setattr(box.app.local.ir_power, 'request', lambda: calls.append('OFF'))
    arm(box)
    box.key(1, .6)
    box.key(1, .04)
    box.key(0, .08)
    assert calls == []
    assert not box.app.standby and 23 not in box.player.overlays


@pytest.mark.parametrize('fault', ['null', 'no_vo', 'no_screen', 'command', 'empty', 'lost_display'])
def test_power_requires_live_output_and_rendered_confirmation(box, monkeypatch, fault):
    from nostalgiabox.player import MpvPlayer
    raw = SimpleNamespace(current_vo='null' if fault == 'null' else 'gpu',
                          vo_configured=fault != 'no_vo', osd_dimensions={'w': 1920, 'h': 1080})
    def command(name, *args, **kwargs):
        if fault == 'command':
            raise RuntimeError('no OSD')
        if fault == 'empty':
            return {}
        return {'x0': 204, 'x1': 1076, 'y0': 549, 'y1': 665}
    raw.command = command
    player = MpvPlayer.__new__(MpvPlayer)
    player._mpv = raw
    monkeypatch.setattr(player, '_screen_connected', lambda: fault != 'no_screen', raising=False)
    # Use the actual mpv adapter for prompts, keeping the playback fixture isolated.
    for name in ('power_display_ready', 'show_power_prompt'):
        monkeypatch.setattr(box.player, name, getattr(player, name))
    monkeypatch.setattr(box.app.local.ir_power, 'request', lambda: pytest.fail('blind shutdown'))
    box.key(1)
    box.key(0, 3.1)
    if fault == 'lost_display':
        assert box.app.local.ir_power.armed
        raw.current_vo = None
    else:
        assert box.app.local.ir_power.armed is None
    box.key(1, .6)
    box.key(0, .1)
    assert box.app.local.ir_power.armed is None


@pytest.mark.parametrize('fault', ['stop_failed', 'not_idle', 'standby_not_idle'])
def test_poweroff_requires_a_clean_mpv_stop(box, monkeypatch, fault):
    from nostalgiabox.player import MpvPlayer
    if fault == 'standby_not_idle':
        box.key(1)
        box.key(0, .1)
        box.clock.advance(1)
    if fault == 'stop_failed':
        def fail(name):
            assert name == 'stop'
            raise RuntimeError('mpv refused stop')
        adapter = MpvPlayer.__new__(MpvPlayer)
        adapter._mpv = SimpleNamespace(command=fail)
        adapter._suppress = False
        monkeypatch.setattr(box.player, 'stop', adapter.stop)
    else:
        monkeypatch.setattr(box.player, 'wait_stopped', lambda: False, raising=False)
    calls = []
    monkeypatch.setattr(box.app.local.ir_power, 'request', lambda: calls.append('OFF'))
    arm(box)
    box.key(1, .6)
    box.key(0, .1)
    assert calls == []
    if fault == 'stop_failed':
        assert not box.app.standby and not adapter._suppress
    assert any('NON CONFIRMÉ' in text for text in box.player.overlays.values())


def test_power_does_not_arm_behind_a_bitmap_menu(box, monkeypatch):
    box.app.local.features['art_guide'] = True
    assert box.app.local.request('tv', {'action': 'guide'})[0] == 200
    assert box.app.local.tv.page is not None
    box.key(1)
    box.key(0, 3.1)
    assert box.app.local.ir_power.armed is None or box.app.local.tv.page is None


def test_confirmation_is_physical_and_saves_before_request(box, monkeypatch):
    import json
    calls = []
    def fake():
        calls.append((box.app.standby, box.player.current, json.loads(box.app.local.file.read_text())))
        return True
    monkeypatch.setattr(box.app.local.ir_power, 'request', fake, raising=False)
    box.player.time_pos = 32
    arm(box)
    box.key(2, .4)
    box.key(1, .2)
    assert not calls
    box.key(0, .2)
    assert len(calls) == 1 and calls[0][:2] == (True, None)
    assert calls[0][2]['positions']['2'][1] == 32
    assert 23 not in box.player.overlays
    box.key(0, .2)
    assert len(calls) == 1

@pytest.mark.parametrize('other', ['unmapped', 'alias', 'bounce', 'repeat', 'disconnect', 'learn',
                                    'web', 'volume', 'sync', 'timeout', 'stale', 'second_long'])
def test_ambiguity_or_non_physical_input_cannot_confirm(box, other, monkeypatch):
    monkeypatch.setattr(box.app.local.ir_power, 'request', lambda: pytest.fail('must not power off'))
    arm(box)
    if other == 'unmapped':
        box.key(1, .5, 42)
    elif other == 'alias':
        box.key(1, .5, 25)
        box.key(0, .1, 25)
    elif other == 'bounce':
        box.key(1, .22)
        box.key(0, .1)
    elif other == 'repeat':
        box.key(2, 1)
        box.key(0, .1)
    elif other == 'disconnect':
        box.kb.power_device = None
        box.app.step()
    elif other == 'learn':
        assert box.app.local.request('ir', {'op':'learn'})[0] == 200
        box.key(1, .5)
        box.key(0, .1)
        assert box.app.local.request('ir', {})[1]['captured'] == 'KEY_POWER'
    elif other == 'web':
        assert box.app.local.request('command', {'action':'poweroff'})[0] == 400
        box.app.local.request('command', {'action':'standby'})
    elif other == 'volume':
        box.app.local.request('command', {'action':'volume','value':31})
    elif other == 'sync':
        box.kb._cancel_power(box.device)
        box.app.step()
    elif other == 'timeout':
        box.key(1, 9.9)
        box.key(0, .2)
    elif other == 'stale':
        box.kb._handle_key_event(SimpleNamespace(code=116, value=1, timestamp=lambda: 0),box.device)
        box.app.step()
    else:
        box.key(1, .5)
        box.key(0, 3)
    assert 23 not in box.player.overlays


def test_standby_long_press_never_starts_playback_even_on_failure(box, monkeypatch):
    box.key(1)
    box.key(0, .1)
    before = len(box.player.played)
    monkeypatch.setattr(box.app.local.ir_power, 'request', lambda: False)
    box.clock.advance(1)
    arm(box)
    box.key(1, .5)
    box.key(0, .1)
    assert box.app.standby and len(box.player.played) == before
    assert any('NON CONFIRMÉ' in text for text in box.player.overlays.values())


def test_volume_repeat_and_missing_release_are_safe(box, monkeypatch):
    monkeypatch.setattr(box.app.local.ir_power, 'request', lambda: pytest.fail('missing key-up'))
    box.key(1)
    box.key(2, 13)
    assert 23 not in box.player.overlays and not box.app.standby
    box.key(1, .5, 115)
    volume = box.app.volume
    box.key(2, .5, 115)
    box.key(0, .1, 115)
    assert box.app.volume == volume > 30


def test_only_scoped_grabbed_receiver_advertises_hold(box):
    result = box.app.local.request('ir', {})[1]
    assert result.get('power_hold') == {'seconds':3, 'confirm':10}
    box.kb.power_device = None
    assert box.app.local.request('ir', {})[1].get('power_hold') is None


def test_no_confirmation_if_resume_cannot_be_saved(box, monkeypatch):
    monkeypatch.setattr(box.app.local, 'save', lambda: False)
    monkeypatch.setattr(box.app.local.ir_power, 'request', lambda: pytest.fail('save failed'))
    arm(box)
    box.key(1, .5)
    box.key(0, .15)
    assert box.app.standby

def test_helper_refusal_disables_hold_but_keeps_receiver_exclusive(box, monkeypatch):
    box.kb._close()
    grabs = []
    box.device.grab = lambda: grabs.append('grab')
    monkeypatch.setattr('nostalgiabox.ir_power.exchange', lambda *, check: False)
    box.kb._devices = box.kb._open_devices()
    assert grabs == ['grab'] and box.kb.power_device is None
    box.key(1)
    assert box.app.standby


def test_exclusive_failure_closes_receiver_instead_of_listening(box):
    box.kb._close()
    closed = []
    def busy():
        raise OSError('busy')
    box.device.grab = busy
    box.device.close = lambda: closed.append(True)
    box.kb._devices = box.kb._open_devices()
    assert closed and not box.kb._devices and box.kb.power_device is None


def test_non_isolated_receiver_keeps_exclusive_standby_only(box, monkeypatch):
    box.kb._close()
    monkeypatch.setattr(box.kb, '_isolated', lambda dev: False)
    monkeypatch.setattr('nostalgiabox.ir_power.exchange', lambda **kw: pytest.fail('must not arm'))
    box.kb._devices = box.kb._open_devices()
    assert box.kb.power_device is None
    box.key(1)
    assert box.app.standby


def test_current_udev_tag_must_be_absent_and_rule_present():
    isolated = KeyboardBackend._udev_allows_hold
    # A missing Q field alone is not proof: udev 252 may send the old
    # CURRENT_TAGS to logind when the last tag is removed without replacement.
    without_current = ['G:power-switch', 'E:NBX_IR_DEDICATED=1']
    assert not isolated(without_current)
    assert not isolated([])
    assert not isolated(['Q:nbx-flirc'])
    assert not isolated([*without_current, 'G:nbx-flirc'])
    assert not isolated([*without_current, 'Q:nbx-flirc', 'Q:power-switch'])
    assert isolated([*without_current, 'Q:nbx-flirc'])


def test_flirc_rule_publishes_an_explicit_current_tag_on_the_same_device():
    rule = Path(__file__).resolve().parents[1] / 'deploy' / '99-nbx-flirc.rules'
    active = [s for s in rule.read_text().splitlines() if s and not s.startswith('#')]
    assert len(active) == 1
    for token in ('SUBSYSTEM=="input"', 'KERNEL=="event*"', 'ATTRS{idVendor}=="20a0"',
                  'ATTRS{idProduct}=="0001"', 'TAG-="power-switch"', 'TAG+="nbx-flirc"',
                  'ENV{NBX_IR_DEDICATED}="1"'):
        assert token in active[0]


def test_multiple_nodes_grabbed_but_only_keyboard_can_confirm(box, monkeypatch):
    box.kb._close()
    grabs = []
    box.device.grab = lambda: grabs.append('keyboard')
    extra = SimpleNamespace(**vars(box.device))
    extra.capabilities = lambda: {1: [115]}
    extra.grab = lambda: grabs.append('other')
    extra.fd = 8
    evdev = sys.modules['evdev']
    monkeypatch.setattr(evdev, 'list_devices', lambda: ['extra', 'kb'])
    monkeypatch.setattr(evdev, 'InputDevice', lambda path: extra if path == 'extra' else box.device)
    box.kb._devices = box.kb._open_devices()
    assert grabs == ['other', 'keyboard'] and box.kb.power_device is box.device
    arm(box)
    box.key(1, .6, 116, extra)
    box.key(0, .1, 116, extra)
    assert not box.app.local.ir_power.armed


def test_receiver_reopens_after_unplug_and_never_resumes_confirmation(box, monkeypatch):
    arm(box)
    dev = box.device
    replacement = SimpleNamespace(**vars(dev))
    replacement.fd = 9
    def gone():
        raise OSError('removed')
    dev.read = gone
    nodes = iter([dev, replacement])
    seen = []
    def select(fds, *args):
        seen.append(list(fds))
        if len(seen) == 1:
            return [dev.fd], [], []
        box.app.step()
        assert not box.app.local.ir_power.armed
        assert box.kb.power_device is replacement
        box.kb._stop.set()
        return [], [], []
    box.kb._close()
    monkeypatch.setattr(sys.modules['evdev'], 'InputDevice', lambda path: next(nodes))
    monkeypatch.setattr('nostalgiabox.input.keyboard.select.select', select)
    monkeypatch.setattr(box.kb._stop, 'wait', lambda *_: box.kb.stopping)
    box.kb._run()
    assert seen == [[dev.fd], [replacement.fd]]


def test_other_device_never_gets_shutdown_or_exclusivity(box):
    box.kb._close()
    box.device.info.vendor = 0x9999
    box.device.grab = lambda: pytest.fail('unrelated receiver')
    box.kb._devices = box.kb._open_devices()
    assert box.kb.power_device is None


def test_remap_respected_and_web_cannot_select_poweroff(box):
    remote = box.app.local.remote
    assert remote.request({'op':'bind', 'key':'KEY_F4', 'action':'poweroff', 'revision':0})[0] == 400
    assert remote.request({'op':'bind', 'key':'KEY_F4', 'action':'power', 'revision':0})[0] == 200
    box.key(1, .1, 75)
    box.key(0, 3.1, 75)
    assert 'POWER' in box.player.overlays[23]
    box.key(1, .6, 25)
    box.key(0, .1, 25)
    assert 23 not in box.player.overlays
