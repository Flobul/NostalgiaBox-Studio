"""Local-only TV pairing. Synthetic evdev events; never invoke a system power action."""
import json
import re
import sys
from types import SimpleNamespace

import pytest

from nostalgiabox.actions import Action, InputEvent
from nostalgiabox.input.keyboard import KeyboardBackend
from nostalgiabox.input.manager import InputManager
from tests.test_app import build_app


@pytest.fixture
def tv(tmp_path, monkeypatch):
    monkeypatch.setenv('NBX_STATE', str(tmp_path / 'state'))
    monkeypatch.setenv('NBX_MEDIA_ROOT', str(tmp_path))
    for key in ('NBX_SOCKET', 'NBX_GROUP', 'NBX_CONFIG_BACKUP', 'NBX_IR_POWER'):
        monkeypatch.delenv(key, raising=False)
    names = {28: 'KEY_ENTER', 103: 'KEY_UP', 108: 'KEY_DOWN', 158: 'KEY_BACK',
             50: 'KEY_M', 113: 'KEY_MUTE', 2: 'KEY_2', 352: 'KEY_OK',
             62: 'KEY_F4', 102: 'KEY_HOME', 358: 'KEY_INFO', 402: 'KEY_CHANNELUP', 403: 'KEY_CHANNELDOWN'}
    monkeypatch.setitem(sys.modules, 'evdev', SimpleNamespace(ecodes=SimpleNamespace(KEY=names)))
    device = object()
    keyboard = KeyboardBackend(name_filter='receiver')
    manager = InputManager([keyboard])
    monkeypatch.setattr(manager, 'start', lambda: None)
    monkeypatch.setattr('tests.test_app.InputManager', lambda _: manager)
    keyboard._queue = manager._queue
    keyboard._devices = [device]
    app, player, clock = build_app(tmp_path, tune_in='resume', transition='none')
    app.start()

    def press(code=28, value=1, source=device, after=.5):
        clock.advance(after)
        keyboard._handle_key_event(SimpleNamespace(code=code, value=value), source)
        app.step()

    def screen():
        return player.overlays.get(24, '')

    def issue(admin=False):
        press()
        if admin:
            press(403)
        press(352)
        return re.search(r'\b[0-9]{6}\b', screen()).group()

    yield SimpleNamespace(app=app, player=player, clock=clock, press=press, screen=screen,
                          issue=issue, kb=keyboard, device=device, local=app.local)
    app.shutdown()


def exchange(tv, code, ip='192.0.2.1', name='Salon'):
    return tv.local.request('pair', {'ip': ip, 'code': code, 'name': name})


def test_pairing_shortcut_persists_without_remapping_flirc(tv):
    from nostalgiabox.input.bindings import Bindings

    def ir(**body):
        return tv.local.request('ir', body)

    keys = {'KEY_F4': 'enter', 'KEY_M': 'mute', 'KEY_F5': 'power'}
    assert ir(op='replace', keys=keys, revision=0)[0] == 200
    assert ir()[1]['pairing_hold'] == 'mute'
    assert ir(op='replace', keys=keys, pairing_hold='info', revision=1)[0] == 200
    assert ir(op='replace', keys={}, pairing_hold='none', revision=1)[0] == 409
    for invalid in ('power', 'volume_down', 'enter', 'quit', [], None, False):
        assert ir(op='replace', keys={}, pairing_hold=invalid, revision=2)[0] == 400
    for key in ('KEY_POWER', 'KEY_P', 'KEY_SLEEP', 'KEY_F5'):
        assert ir(op='bind', key=key, action='enter', revision=2)[0] == 400
        assert ir(op='replace', keys={key: 'info'}, revision=2)[0] == 400
    assert ir(op='bind', key='KEY_F6', action='info', revision=2)[0] == 200
    saved = Bindings(tv.local.folder, [tv.kb], tv.clock).request({})[1]
    assert saved['keys'] == {**keys, 'KEY_F6': 'info'}
    assert saved['pairing_hold'] == 'info' and saved['revision'] == 3
    assert tv.kb._lookup('KEY_F5').action == Action.POWER


def set_shortcut(tv, hold, **keys):
    remote = tv.local.remote
    assert tv.local.request('ir', {'op': 'replace', 'keys': keys, 'revision': remote.revision,
                                   'pairing_hold': hold})[0] == 200


def test_info_shortcut_uses_effective_mapping_for_guide_and_confirm(tv, monkeypatch):
    tv.local.features['art_guide'] = True
    set_shortcut(tv, 'info', KEY_F4='info')
    shown = []
    monkeypatch.setattr(tv.app, '_show_info', lambda: shown.append(True))
    tv.press(50)  # Mute no longer waits for release.
    assert tv.player.muted
    tv.press(50, value=0, after=3.1)
    tv.press(62)
    tv.press(62, value=2, after=.2)
    assert not shown and not tv.screen()
    tv.press(62, value=0, after=.1)
    assert shown == [True]
    tv.press(62)
    tv.press(62, value=2, after=3.1)
    assert not tv.screen()
    tv.press(62, value=0, after=.1)
    assert not tv.screen() and tv.local.tv.page.kind == 'art_guide'
    tv.press(158)
    tv.press()
    assert 'OK ou Info 3 s' in tv.screen() and 'Muet 3 s' not in tv.screen()
    tv.press(108)
    tv.app.handle_event(InputEvent(Action.INFO))
    tv.press(62, value=2, after=4)
    tv.press(62, value=0)
    assert not tv.local.pairing.code
    hold_button(tv, 62)
    assert exchange(tv, tv.local.pairing.code)[1]['role'] == 'admin'
    assert shown == [True] and tv.player.muted


def test_disabled_shortcut_keeps_explicit_ok_and_normal_actions(tv, monkeypatch):
    set_shortcut(tv, 'none', KEY_F4='enter')
    shown = []
    monkeypatch.setattr(tv.app, '_show_info', lambda: shown.append(True))
    hold_button(tv)
    hold_button(tv, 358)
    assert tv.player.muted and shown == [True] and not tv.screen()
    tv.press(62)
    assert 'Valider : OK' in tv.screen() and '3 s' not in tv.screen()
    tv.press(62, value=2, after=4)
    assert not tv.local.pairing.code
    tv.press(62)
    assert exchange(tv, tv.local.pairing.code)[1]['role'] == 'remote'


@pytest.mark.parametrize('fault', ['change', 'menu', 'learn', 'duplicate', 'other_key'])
def test_info_hold_invalidated_before_release(tv, fault):
    set_shortcut(tv, 'info')
    if fault == 'menu':
        tv.local.features['art_guide'] = True
        assert tv.local.request('tv', {'action': 'guide'})[0] == 200
    tv.press(358)
    if fault == 'change':
        set_shortcut(tv, 'none')
        set_shortcut(tv, 'info')
    elif fault == 'learn':
        assert tv.local.request('ir', {'op': 'learn'})[0] == 200
    elif fault == 'duplicate':
        tv.press(358, after=.05)
    elif fault == 'other_key':
        tv.press(62)
    tv.press(358, value=0, after=3.2)
    assert not tv.screen()


def hold_button(tv, code=50, **start):
    tv.press(code, **start)
    tv.press(code, value=0, after=3.1, source=start.get('source', tv.device))


@pytest.mark.parametrize('key', [50, 113])
def test_hold_mute_opens_web_guide_only_on_release_and_confirms_only_after_ok(tv, key, monkeypatch):
    monkeypatch.setattr(tv.app, '_toggle_mute', lambda: pytest.fail('unexpected mute'))
    tv.local.features['art_guide'] = True
    assert tv.local.request('tv', {'action': 'guide'})[0] == 200
    guide = tv.local.tv.page.kind
    assert guide == 'art_guide'
    tv.press(158)
    tv.press(key)
    tv.press(key, value=2, after=3)
    assert not tv.screen() and not tv.local.tv.page
    tv.press(key, value=0, after=.1)
    assert not tv.screen() and tv.local.tv.page.kind == guide
    tv.press(key, value=0)  # stray UP cannot toggle the guide
    assert tv.local.tv.page.kind == guide
    tv.press(158)
    tv.press()  # only physical OK opens the pairing prompt
    assert 'Télécommande' in tv.screen() and 'Administration' in tv.screen()
    tv.press(108)  # P− on the six-button FLIRC layout
    tv.press(key, value=2, after=3)
    tv.press(key, value=0)
    assert not re.search(r'\b[0-9]{6}\b', tv.screen())
    hold_button(tv, key)
    code = re.search(r'\b[0-9]{6}\b', tv.screen()).group()
    assert exchange(tv, code)[1]['role'] == 'admin'
    assert exchange(tv, code)[0] == 401


def test_mute_taps_or_held_repeats_are_not_a_pairing_gesture(tv):
    for muted in (True, False):
        tv.press(50, after=.3)
        tv.press(50, value=2, after=.1)
        tv.press(50, value=0, after=.1)
        assert tv.player.muted is muted and not tv.screen()
    tv.press(50)
    tv.press(50, value=2, after=4)
    tv.press(50, value=0, after=8)  # missing UP for too long
    assert not tv.screen() and not tv.player.muted


def test_short_mute_cancels_and_a_hold_across_timeout_cannot_reopen(tv):
    tv.local.features['art_guide'] = True
    tv.press()
    tv.press(50)
    tv.press(50, value=0, after=.2)
    assert not tv.screen() and not tv.player.muted
    tv.press()
    assert 'Administration' in tv.screen()
    hold_button(tv, after=59)
    assert not tv.screen() and not tv.player.muted and not tv.local.tv.page


@pytest.mark.parametrize('fault', ['bounce', 'duplicate', 'alias', 'receiver', 'stale', 'unplug', 'standby'])
def test_ambiguous_mute_edges_never_confirm(tv, fault):
    tv.press()
    other = object()
    tv.kb._devices.append(other)
    tv.press(50)
    if fault in ('bounce', 'duplicate'):
        tv.press(50, after=.04 if fault == 'bounce' else .5)
    elif fault == 'unplug':
        tv.kb._devices.remove(tv.device)
    elif fault == 'standby':
        tv.local.request('command', {'action': 'standby'})
        tv.local.request('command', {'action': 'standby'})
    if fault == 'stale':
        tv.clock.advance(4)
        tv.kb._handle_key_event(SimpleNamespace(code=50, value=0, timestamp=lambda: 0), tv.device)
        tv.app.step()
    else:
        tv.press(113 if fault == 'alias' else 50, value=0, after=3.2,
                 source=other if fault == 'receiver' else tv.device)
    assert not re.search(r'\b[0-9]{6}\b', tv.screen())
    if fault in ('unplug', 'standby'):
        assert not tv.screen()


def test_mute_needs_a_new_physical_hold_after_the_prompt_on_the_same_receiver(tv):
    def web_mute():
        assert tv.local.request('command', {'action': 'mute'})[0] == 200
        tv.clock.advance(4)
        assert tv.local.request('command', {'action': 'mute'})[0] == 200
        assert tv.local.request('command', {'action': 'mute', 'held': 3})[0] == 400
        assert tv.local.request('tv', {'action': 'enter'})[0] != 200

    web_mute()
    hold_button(tv, source=object())
    assert not tv.screen()
    tv.press()
    hold_button(tv, after=.05)  # DOWN too early, even though UP is after the prompt
    other = object()
    tv.kb._devices.append(other)
    hold_button(tv, source=other)
    web_mute()
    assert 'Administration' in tv.screen() and not tv.local.pairing.code
    hold_button(tv)
    code = tv.local.pairing.code
    assert code
    tv.press(50)  # Like any other key, immediately hides a displayed code.
    assert not tv.screen() and exchange(tv, code)[0] == 401
    tv.press(50, value=0, after=3.1)
    assert not tv.screen()


@pytest.mark.parametrize(('shortcut', 'key'), [('mute', 113), ('info', 358)])
def test_standby_hold_opens_roles_then_separate_hold_shows_private_code(tv, shortcut, key, caplog):
    set_shortcut(tv, shortcut, KEY_HOME='guide', KEY_MUTE='mute')
    tv.local.features.update(art_guide=True, live_guide=True, now_next=True,
                             episode_browser=True, crt_remote=True)
    tv.press(102)  # HOME remains the mosaic even with both guides enabled.
    tv.press(102, value=2)
    assert tv.local.tv.page.kind == 'art_guide'
    tv.local.request('command', {'action': 'standby'})
    assert not tv.local.tv.page and 22 not in tv.player.overlays
    played = list(tv.player.played)
    tv.press(key)
    tv.press(key, value=2, after=3)
    assert not tv.screen()
    tv.press(key, value=0, after=.1)
    assert 'Télécommande' in tv.screen() and not tv.local.pairing.code
    tv.press(403)  # P− selects Administration, not a channel change.
    assert '> Administration' in tv.screen()
    assert tv.local.request('tv', {'action': 'enter'})[0] == 409
    assert not tv.local.pairing.code
    hold_button(tv, key)
    code = tv.local.pairing.code
    assert code and re.fullmatch('[0-9]{6}', code) and code in tv.screen()
    assert tv.local.request('capture', {})[0] == 409
    assert code not in caplog.text
    for route in ('state', 'studio', 'features', 'ir'):
        assert code not in json.dumps(tv.local.request(route, {}))
    assert exchange(tv, code)[1]['role'] == 'admin'
    assert exchange(tv, code)[0] == 401
    assert not tv.screen() and 3 in tv.player.overlays and not tv.local.tv.page
    assert tv.app.standby and tv.player.played == played and not tv.player.muted


def test_standby_ok_requires_live_receiver_and_cancels_on_wake(tv, monkeypatch):
    tv.local.request('command', {'action': 'standby'})
    tv.app.handle_event(InputEvent(Action.ENTER))
    tv.press(source=object())
    tv.press(113)
    tv.press(113, value=0, after=.1)
    assert not tv.screen() and not tv.player.muted
    tv.press()
    assert 'Télécommande' in tv.screen()
    tv.press()
    code = tv.local.pairing.code
    assert code and tv.app.standby
    tv.local.request('command', {'action': 'standby'})
    assert not tv.app.standby and not tv.screen() and exchange(tv, code)[0] == 401
    tv.local.request('command', {'action': 'standby'})
    monkeypatch.setattr(tv.player, 'power_display_ready', lambda: False)
    hold_button(tv, 113)
    assert not tv.screen() and not tv.local.pairing.active


def test_mute_does_not_open_from_guide_digit_entry_or_transition(tv, monkeypatch):
    monkeypatch.setattr(tv.app, '_toggle_mute', lambda: pytest.fail('unexpected mute'))
    tv.local.features['art_guide'] = True
    assert tv.local.request('tv', {'action': 'guide'})[0] == 200
    hold_button(tv)
    assert tv.local.tv.page and not tv.screen()
    tv.press(158)
    tv.press(2)
    tv.press(50, after=.1)
    assert tv.app._digit_buffer == '2'
    tv.press(50, value=0, after=3.1)  # digit entry expires before release
    assert not tv.screen() and not tv.local.tv.page
    tv.app._switch_deadline = tv.clock() + 2
    hold_button(tv)
    assert not tv.screen() and not tv.local.tv.page


@pytest.mark.parametrize('fault', ['disabled', 'duplicate', 'stale_down', 'lost', 'remap', 'learn', 'alias'])
def test_guide_hold_drops_invalid_edges_without_sound_or_pairing(tv, fault):
    tv.local.features['art_guide'] = fault != 'disabled'
    if fault == 'stale_down':
        tv.kb._handle_key_event(SimpleNamespace(code=50, value=1, timestamp=lambda: 0), tv.device)
        tv.app.step()
    else:
        tv.press(50)
    if fault == 'duplicate':
        tv.press(50, after=.04)
    elif fault == 'lost':
        tv.kb._devices.clear()
    elif fault == 'remap':
        set_shortcut(tv, 'info')
    elif fault == 'learn':
        assert tv.local.request('ir', {'op': 'learn'})[0] == 200
    tv.press(113 if fault == 'alias' else 50, value=0, after=3.1)
    assert not tv.player.muted and not tv.local.tv.page and not tv.screen()


def test_revoke_with_mute_still_requires_explicit_second_selection_and_hold(tv):
    grant = exchange(tv, tv.issue(True))[1]
    tv.press()
    tv.press(103)
    hold_button(tv)
    assert '> Annuler' in tv.screen()
    hold_button(tv)
    assert not tv.screen() and auth(tv, grant)[0] == 200
    tv.press()
    tv.press(103)
    hold_button(tv)
    tv.press(108)
    tv.press(50, value=2, after=3.1)
    assert tv.local.request('command', {'action': 'mute'})[0] == 200
    assert auth(tv, grant)[0] == 200
    hold_button(tv)
    assert not tv.screen() and auth(tv, grant)[0] == 401


def test_pairing_instructions_cover_both_gestures_and_free_label_in_both_languages(tv):
    import nbxweb
    page = nbxweb.panel().decode()
    catalog, _ = json.JSONDecoder().raw_decode(page.split('const messages=', 1)[1])
    form = page.split('<form id="pairForm"', 1)[1].split('</form>', 1)[0]
    strings = re.findall(r'data-i18n>([^<>]+)<', form)
    fr = ' '.join(strings)
    en = ' '.join(catalog['en'][s] for s in strings)
    assert 'appuyez sur OK pour ouvrir' in fr and 'press OK to open' in en
    assert 'Guide TV' in fr and 'TV guide' in en
    assert 'Appui long pour le Guide TV' in page
    assert catalog['en']['Appui long pour le Guide TV'] == 'Long press for the TV guide'
    assert all(t in fr for t in ('OK', 'Muet', 'Info', '3 secondes', 'relâchez', 'même télécommande',
                                 'libellé libre', 'pas un identifiant'))
    assert all(t in en for t in ('OK', 'Mute', 'Info', '3 seconds', 'release', 'same remote',
                                 'label you choose', 'not a login'))
    tv.press()
    assert 'OK ou Muet 3 s' in tv.screen() and 'relâcher' in tv.screen()


def test_only_live_receiver_opens_menu_and_confirms_role(tv, caplog):
    for action in ('guide', 'enter', 'nav_down', 'enter'):
        tv.local.request('tv', {'action': action})
    tv.app.handle_event(InputEvent(Action.ENTER))
    tv.press(source=object())
    tv.press(value=2)
    assert not tv.screen()
    tv.press(2)
    tv.press()
    assert not tv.screen()  # OK still confirms a typed channel
    tv.press()
    assert 'Télécommande' in tv.screen() and 'Administration' in tv.screen()
    assert not re.search(r'\b[0-9]{6}\b', tv.screen())
    for action in ('nav_down', 'enter'):
        assert tv.local.request('tv', {'action': action})[0] != 200
    tv.app.handle_event(InputEvent(Action.ENTER))
    tv.press(source=object())
    assert not re.search(r'\b[0-9]{6}\b', tv.screen())
    tv.press()
    code = re.search(r'\b[0-9]{6}\b', tv.screen()).group()
    assert code not in caplog.text
    for route in ('state', 'studio', 'features', 'ir'):
        assert code not in json.dumps(tv.local.request(route, {}))
    status, grant = exchange(tv, code)
    assert status == 200 and grant['role'] == 'remote'
    assert code not in tv.screen() and exchange(tv, code)[0] == 401
    assert exchange(tv, tv.issue(admin=True))[1]['role'] == 'admin'


@pytest.mark.parametrize('fault', ['expiry', 'fifth', 'standby', 'cancel', 'unplug', 'screen'])
def test_invalidates_on_first_boundary_even_before_tick(tv, fault, monkeypatch):
    code = tv.issue()
    if fault == 'expiry':
        tv.clock.advance(120)
    elif fault == 'fifth':
        wrong = f'{(int(code)+1)%1_000_000:06d}'
        for i in range(5):
            assert exchange(tv, wrong, '192.0.2.' + str(i+1))[0] == 401
            assert (code in tv.screen()) is (i < 4)
    elif fault == 'standby':
        tv.local.request('command', {'action': 'standby'})
    elif fault == 'cancel':
        tv.press(158)
    elif fault == 'unplug':
        tv.kb._devices = []
    else:
        monkeypatch.setattr(tv.player, 'power_display_ready', lambda: False)
    assert exchange(tv, code, '192.0.2.20')[0] == 401
    assert not tv.screen()


def test_global_and_per_ip_limits_cover_inactive_and_new_codes(tv):
    for i in range(5):
        assert exchange(tv, '000000')[0] == 401
    code = tv.issue()
    assert exchange(tv, code)[0] == 429
    assert exchange(tv, code, '192.0.2.2')[0] == 200
    for i in range(14):
        assert exchange(tv, '000000', f'192.0.2.{10+i}')[0] == 401
    code = tv.issue()
    assert exchange(tv, code, '192.0.2.100')[0] == 429
    tv.clock.advance(60)
    assert exchange(tv, code)[0] == 200


def test_six_ascii_digits_only_role_is_not_an_input(tv, monkeypatch):
    monkeypatch.setattr('secrets.randbelow', lambda n: 9)
    code = tv.issue()
    assert code == '000009'
    for invalid in [9, '9', '０００００９', code+'\n']:
        assert exchange(tv, invalid)[0] != 200
    assert tv.local.request('pair', {'ip':'192.0.2.2', 'code':code, 'name':'A', 'role':'admin'})[0] == 400
    assert exchange(tv, code, '192.0.2.3')[1]['role'] == 'remote'


def test_no_capture_during_or_immediately_after_prompt(tv, monkeypatch):
    Image = pytest.importorskip('PIL.Image')
    modes = []
    def shot(mode):
        modes.append(mode)
        return Image.new('RGB', (32, 32))
    tv.player._mpv = SimpleNamespace(screenshot_raw=shot)
    code = tv.issue()
    assert tv.local.request('capture', {})[0] == 409 and not modes
    assert exchange(tv, code)[0] == 200
    tv.local.request('capture', {})
    assert 'window' not in modes
    tv.clock.advance(5)
    assert tv.local.request('capture', {})[0] == 200 and 'window' in modes
    modes.clear()
    code = tv.issue()
    monkeypatch.setattr(tv.player, 'clear_overlay', lambda slot: False)
    assert exchange(tv, code)[0] == 200
    tv.clock.advance(60)
    tv.local.request('capture', {})
    assert 'window' not in modes


def test_failed_render_with_sensitive_exception_does_not_log_or_authorize(tv, monkeypatch, caplog):
    from nostalgiabox.player import MpvPlayer
    raw = MpvPlayer.__new__(MpvPlayer)
    raw.power_display_ready = lambda: True
    def fail(name, **kwargs):
        raise RuntimeError(kwargs['data'])
    raw._mpv = SimpleNamespace(command=fail)
    tv.press()
    monkeypatch.setattr('secrets.randbelow', lambda n: 123456)
    monkeypatch.setattr(tv.player, 'show_private_prompt', raw.show_private_prompt)
    tv.press()
    assert not tv.screen() and '123456' not in caplog.text
    assert exchange(tv, '123456')[0] != 200


def auth(tv, grant):
    return tv.local.request('authenticate', {'token': grant['token']})


def test_sessions_survive_restart_as_private_hashes_and_revoke_individually(tv, monkeypatch):
    import hashlib
    import stat
    from nostalgiabox.pairing import Pairing
    wall = [1_800_000_000]
    monkeypatch.setattr('nostalgiabox.pairing.time', lambda: wall[0], raising=False)
    code = tv.issue()
    first = exchange(tv, code)[1]
    second = exchange(tv, tv.issue(True), name='Bureau')[1]
    assert first['id'] != second['id'] and first['token'] != second['token']
    path = tv.local.folder / 'pairing.json'
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    saved = path.read_text()
    assert first['token'] not in saved and second['token'] not in saved and '"code"' not in saved
    assert hashlib.sha256(first['token'].encode()).hexdigest() in saved
    pending = tv.issue()
    tv.local.pairing = Pairing(tv.local)
    assert exchange(tv, pending)[0] == 401
    wall[0] += 90
    assert auth(tv, first) == (200, {'id': first['id'], 'role': 'remote'})
    assert auth(tv, second)[1]['role'] == 'admin'
    assert auth(tv, {'token':first['id']})[0] == 401
    assert auth(tv, {'token':hashlib.sha256(first['token'].encode()).hexdigest()})[0] == 401
    status, listed = tv.local.request('sessions', {})
    assert status == 200 and 'token' not in json.dumps(listed) and 'digest' not in json.dumps(listed)
    assert {row['name'] for row in listed['sessions']} == {'Bureau', 'Salon'}
    assert all(row['last_seen'] == wall[0] for row in listed['sessions'])
    assert tv.local.request('revoke', {'id':first['id']})[0] == 200
    tv.local.pairing = Pairing(tv.local)
    assert auth(tv, first)[0] == 401 and auth(tv, second)[0] == 200
    wall[0] += second['max_age']
    assert auth(tv, second)[0] == 401
    assert tv.local.request('sessions', {}) == (200, {'sessions': []})


def test_recovery_requires_second_physical_confirmation_and_does_not_restore_sessions(tv):
    grant = exchange(tv, tv.issue(True))[1]
    tv.press()
    tv.press(103)
    tv.press()
    assert 'Annuler' in tv.screen()
    tv.local.request('tv', {'action': 'nav_down'})
    tv.press()  # cancel is the safe default
    assert auth(tv, grant)[0] == 200
    tv.press()
    tv.press(103)
    tv.press()
    tv.press(108)
    tv.local.request('tv', {'action':'enter'})
    assert auth(tv, grant)[0] == 200
    tv.press()
    assert auth(tv, grant)[0] == 401
    assert exchange(tv, tv.issue(True))[1]['role'] == 'admin'


def test_bad_labels_and_failed_storage_never_create_session(tv, monkeypatch):
    code = tv.issue()
    for name in ('', ' ', 'a\nb', 'a'*41):
        assert exchange(tv, code, name=name)[0] == 400
    def no_space(*args):
        raise OSError('disk full')
    monkeypatch.setattr('nostalgiabox.local_tv.atomic', no_space)
    assert exchange(tv, code) == (503, {})
    assert exchange(tv, code, ip='192.0.2.2')[0] == 401
    assert tv.local.request('sessions', {}) == (200, {'sessions': []})


@pytest.fixture
def https(tv, tmp_path, monkeypatch):
    import http.client
    import secrets
    import ssl
    import subprocess
    import threading
    import nbxweb
    from nostalgiabox.local_bus import Bus

    monkeypatch.chdir(tmp_path)  # short relative AF_UNIX name, also on macOS
    monkeypatch.setenv('NBX_SOCKET', 'pair.sock')
    monkeypatch.setenv('NBX_MAINT_SOCKET', 'no-maintenance.sock')
    key, cert = tmp_path / 'key', tmp_path / 'cert'
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                    '-subj', '/CN=localhost', '-addext', 'subjectAltName=IP:127.0.0.1',
                    '-keyout', str(key), '-out', str(cert)], capture_output=True, check=True)
    admin, automation = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    server = nbxweb.create(('127.0.0.1', 0), cert, key, admin, automation, nbxweb.panel(),
                           nbxweb.bridge, ['127.0.0.1/32'])
    bus = Bus('pair.sock', None)
    halt = threading.Event()
    def dispatch():
        while not halt.wait(.002):
            bus.dispatch(tv.local)
    worker = threading.Thread(target=dispatch, daemon=True)
    thread = threading.Thread(target=server.serve_forever, args=(.05,), daemon=True)
    worker.start()
    thread.start()
    url = 'https://' + server.host
    context = ssl.create_default_context(cafile=str(cert))

    def request(route, data=None, browser=None, bearer=None, **extra):
        headers = {'Origin':url}
        if data is not None:
            headers['Content-Type'] = 'application/json'
        if route in ('pair', 'session'):
            headers['X-NBX-Studio'] = route
        if browser:
            headers['Cookie'], headers['X-NBX-Studio'] = browser
        if bearer:
            headers['Authorization'] = 'Bearer ' + bearer
        headers.update(extra)
        conn = http.client.HTTPSConnection('127.0.0.1', server.server_port, context=context, timeout=4)
        try:
            conn.request('GET' if data is None else 'POST', '/api/' + route,
                         body=None if data is None else json.dumps(data),
                         headers={k:v for k,v in headers.items() if v is not None})
            resp = conn.getresponse()
            payload = resp.read()
            assert admin.encode() not in payload and automation.encode() not in payload
            return resp.status, json.loads(payload), resp.headers
        finally:
            conn.close()

    def associate(admin=False):
        code = tv.issue(admin)
        status, body, headers = request('pair', {'name':'Tablette', 'code':code})
        assert status == 200 and set(body) == {'id'}
        cookie = headers['Set-Cookie']
        assert cookie.startswith('__Host-nbx=') and 'Domain=' not in cookie
        for attr in ('HttpOnly', 'Secure', 'Path=/', 'SameSite=Strict', 'Max-Age=7776000'):
            assert attr in cookie
        assert headers['Cache-Control'] == 'no-store'
        assert request('pair', {'name':'Tablette', 'code':code})[0] == 401
        return cookie.split(';')[0], body['id']

    try:
        yield SimpleNamespace(req=request, associate=associate, admin=admin,
                              automation=automation, url=url)
    finally:
        server.shutdown()
        server.server_close()
        halt.set()
        worker.join(2)
        thread.join(2)
        bus.close()


def test_https_browser_authority_and_legacy_keys(https, caplog):
    req = https.req
    assert req('session')[:2] == (200, {})
    remote = https.associate()
    admin = https.associate(True)
    assert req('session', Cookie=admin[0])[:2] == (200, {'id': admin[1]})
    assert req('state', browser=remote)[1]['studio_access'] is False
    assert req('state', browser=admin)[1]['studio_access'] is True
    assert req('jeedom-kit', browser=admin)[0] == 200
    assert req('jeedom-kit', browser=remote)[0] == 403
    assert req('jeedom-kit', browser=admin, bearer=https.automation)[0] == 403
    assert req('command', {'action':'info'}, remote)[0] == 200
    for route in ['maintenance','revoke','capture','tv','ir','features','restore','settings',
                  'episode','mix','update','rescan','information','studio','sessions']:
        data = None if route in ('information','studio','sessions') else {}
        assert req(route, data, remote)[0] == 403
        assert req(route, data, admin, https.automation)[0] == 403
    assert req('studio', browser=admin, bearer='invalid')[0] == 401
    assert req('studio', browser=admin)[0] == 200
    assert req('sessions', bearer=https.admin)[0] == 200
    sessions = req('sessions', browser=admin)[1]['sessions']
    assert {row['id'] for row in sessions} == {remote[1], admin[1]}
    for cookie, handle in (admin, remote):
        assert cookie.split('=')[1] not in json.dumps(sessions) + caplog.text
    assert req('revoke', {'id':remote[1]}, admin)[0] == 200
    assert req('state', browser=remote)[0] == 401
    assert req('state', browser=admin)[0] == 200
    status, _, headers = req('logout', {}, admin)
    assert status == 200 and 'Max-Age=0' in headers['Set-Cookie']
    assert req('state', browser=admin)[0] == 401
    assert req('sessions', bearer=https.admin)[1]['sessions'] == []
    assert req('state', bearer=https.automation)[0] == 200


def test_pairing_is_same_origin_post_only_and_ignores_forwarded_ip(tv, https):
    req = https.req
    code = tv.issue(True)
    body = {'code':code, 'name':'Téléphone'}
    assert req('pair')[0] == 404
    for extra in ({'Origin':None}, {'Origin':'null'}, {'Origin':'https://elsewhere.invalid'},
                  {'X-NBX-Studio':None}, {'Host':'elsewhere.invalid'}):
        assert req('pair', body, **extra)[0] == 403
    for key in ('ip', 'role', 'token', 'physical'):
        assert req('pair', dict(body, **{key:'admin'}))[0] == 400
    assert req('pair', body, bearer=https.automation)[0] == 403
    for i in range(5):
        wrong = f'{(int(code)+1)%1_000_000:06d}'
        assert req('pair', dict(body, code=wrong), **{'X-Forwarded-For':f'192.0.2.{i}'})[0] == 401
    assert req('pair', dict(body, code=tv.issue()), **{'X-Forwarded-For':'192.0.2.240'})[0] == 429


def test_cookie_requires_matching_browser_and_origin(https):
    admin = https.associate(True)
    for extra in ({'Origin':None}, {'Origin':'https://127.0.0.1:1234'},
                  {'X-NBX-Studio':None}, {'X-NBX-Studio':'wrong'},
                  {'Cookie':admin[0]+'; '+admin[0]}):
        assert https.req('logout', {}, admin, **extra)[0] in (401, 403)
    assert https.req('state', browser=admin)[0] == 200


def test_concurrent_redemption_has_one_winner(https, tv):
    from concurrent.futures import ThreadPoolExecutor
    data = {'name':'Bureau', 'code':tv.issue()}
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: https.req('pair', data), range(2)))
    assert sorted(status for status, *_ in results) == [200,401]
    assert sum('Set-Cookie' in headers for _, _, headers in results) == 1


def test_browser_pair_reload_revoke_and_logout(tv, https):
    import os
    from pathlib import Path
    playwright = pytest.importorskip('playwright.sync_api')
    with playwright.sync_playwright() as pw:
        exe = os.environ.get('CHROME') or pw.chromium.executable_path
        if not Path(exe).exists():
            pytest.skip('Requires a local Chromium executable')
        chromium = pw.chromium.launch(executable_path=exe)
        errors = []

        def visitor(admin, locale):
            page = chromium.new_page(ignore_https_errors=True, locale=locale,
                                     viewport={'width': 360, 'height': 820})
            page.set_default_timeout(4000)
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(https.url)
            page.wait_for_selector('#pairCode:enabled')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.fill('#pairName', '<b>Salon</b>' if not admin else 'Bureau')
            if admin:
                assert page.inner_text('#showCode') == 'Show code on TV'
                assert page.input_value('#pairRole') == 'admin'
                with page.expect_response('**/api/display-code') as prompted:
                    page.click('#showCode')
                assert prompted.value.status == 200 and prompted.value.json() == {}
                code = tv.local.pairing.code
                assert code in tv.screen() and code not in page.content()
                tv.clock.advance(6); tv.app.step()
                assert not tv.screen()
            else:
                assert page.inner_text('#showCode') == 'Afficher le code sur la TV'
                code = tv.issue(False)
            page.fill('#pairCode', code)
            page.click('#pairSubmit')
            page.wait_for_selector('#console')
            assert page.input_value('#pairCode') == ''
            assert page.evaluate('document.cookie') == ''
            assert page.evaluate('Object.keys(localStorage).filter(k=>k!=="nbx.ui.locale")') == []
            assert page.evaluate('sessionStorage.length') == 0
            return page

        try:
            remote = visitor(False, 'fr-FR')
            assert remote.is_hidden('#quick') and remote.is_hidden('#jump') and remote.is_hidden('#remotePlus')
            admin = visitor(True, 'en-US')
            admin.reload()
            admin.select_option('#categorySelect','player');admin.click('#infraTab')
            assert admin.locator('#irAction option[value=enter]').inner_text() == 'OK / Confirm'
            assert admin.input_value('#irPairHold') == 'mute'
            admin.select_option('#irPairHold', 'info')
            admin.click('#irPairSave')
            admin.wait_for_selector('#irPairSave:disabled')
            admin.reload()
            admin.select_option('#categorySelect','player');admin.click('#infraTab')
            assert admin.input_value('#irPairHold') == 'info'
            assert 'KEY_INFO' in admin.inner_text('#irPairing')
            assert admin.evaluate('document.documentElement.scrollWidth <= innerWidth')
            with admin.expect_response(lambda res: res.url.endswith('/api/ir') and res.request.post_data_json=={'op':'learn'}):
                admin.click('#irLearn')
            tv.press(62)
            playwright.expect(admin.locator('#irKey')).to_have_value('KEY_F4')
            assert admin.locator('.irLine:visible').filter(has_text='KEY_F4').count() == 1
            assert 'No matching code' not in admin.inner_text('#infraContent')
            assert 'KEY_F4' not in tv.local.remote.mapping
            admin.select_option('#irAction', 'enter')
            admin.click('#irSave')
            admin.locator('.irLine').filter(has_text='KEY_F4').wait_for()
            with admin.expect_download() as download:
                admin.click('#irExport')
            backup = download.value.path()
            assert json.loads(backup.read_bytes()) == {
                'format': 'nbx-ir-2', 'keys': {'KEY_F4': 'enter'}, 'pairing_hold': 'info'}
            admin.on('dialog', lambda d: d.accept())
            admin.select_option('#irPairHold', 'none')
            admin.click('#irPairSave')
            admin.wait_for_selector('#irPairSave:disabled')
            assert tv.local.remote.pairing_hold == 'none'
            admin.set_input_files('#irFile', backup)
            admin.wait_for_selector('#irPairHold option[value=info]:checked', state='attached')
            assert tv.local.remote.pairing_hold == 'info'
            assert tv.local.remote.mapping == {'KEY_F4': 'enter'}
            admin.select_option('#categorySelect','system')
            admin.wait_for_selector('#sessionsList button')
            assert 'Last active' in admin.inner_text('#sessionsList')
            assert '<b>Salon</b>' in admin.inner_text('#sessionsList')
            assert admin.evaluate('document.documentElement.scrollWidth <= innerWidth')
            admin.locator('#sessionsList button').click()
            admin.locator('#sessionsList button').wait_for(state='detached')
            admin.locator('#sessionsList strong').wait_for()
            remote.reload()
            remote.wait_for_selector('#pairCode:enabled')
            admin.click('#endSession')
            admin.wait_for_selector('#entry')
            admin.reload()
            admin.wait_for_selector('#pairCode:enabled')
            admin.fill('#key', https.automation)
            admin.click('#connect')
            admin.wait_for_selector('#remote')
            assert admin.is_hidden('#quick') and admin.is_hidden('#jump') and not errors
            assert tv.local.request('sessions', {})[1]['sessions'] == []
        finally:
            chromium.close()


def test_only_fresh_physical_confirmation_after_prompt_on_same_device(tv):
    import time
    stale = SimpleNamespace(code=28, value=1, timestamp=lambda: time.time()-2)
    tv.kb._handle_key_event(stale, tv.device)
    tv.app.step()
    assert not tv.screen()
    tv.press()
    other = object()
    tv.kb._devices.append(other)
    tv.press(352, after=.05)
    tv.press(352, source=other)
    tv.press(352, value=2)
    assert 'Administration' in tv.screen() and not re.search(r'\b[0-9]{6}\b', tv.screen())
    tv.press(352)
    assert re.search(r'\b[0-9]{6}\b', tv.screen())
    tv.clock.advance(120)
    tv.app.step()
    assert not tv.screen()


def test_unsafe_state_is_not_loaded_or_followed(tv, tmp_path):
    from nostalgiabox.pairing import Pairing
    grant = exchange(tv, tv.issue(True))[1]
    path = tv.local.folder / 'pairing.json'
    path.chmod(0o644)
    tv.local.pairing = Pairing(tv.local)
    assert auth(tv, grant)[0] == 401
    path.chmod(0o600)
    dest = path.rename(tmp_path / 'old-state')
    before = dest.read_bytes()
    path.symlink_to(dest)
    tv.local.pairing = Pairing(tv.local)
    assert auth(tv, grant)[0] == 401
    assert exchange(tv, tv.issue())[0] == 200
    assert dest.read_bytes() == before and not path.is_symlink()


def test_session_capacity_and_failed_revocation_do_not_evict_or_report_success(tv, monkeypatch):
    monkeypatch.setattr('nostalgiabox.pairing.MAX_SESSIONS', 1)
    first = exchange(tv, tv.issue())[1]
    assert exchange(tv, tv.issue())[0] == 409
    def no_space(*args):
        raise OSError('disk full')
    monkeypatch.setattr('nostalgiabox.local_tv.atomic', no_space)
    assert tv.local.request('revoke', {'id':first['id']})[0] == 503
    assert auth(tv, first)[0] == 200


def test_no_echo_if_browser_label_contains_code(tv):
    code = tv.issue()
    assert exchange(tv, code, name='Salon ' + code)[0] == 400
    assert code not in json.dumps(tv.local.request('sessions', {}))
    assert exchange(tv, code)[0] == 401


def test_display_pairing_request_private_five_seconds(tv, https, caplog):
    tv.kb._devices.clear()
    tv.local.request('command', {'action': 'standby'})
    req = https.req
    hdr = {'X-NBX-Studio': 'display-code'}
    show = lambda **headers: req('display-code', {'role': 'admin'}, **{**hdr, **headers})
    assert show(Origin=None)[0] == 403
    assert show(Origin='https://invalid.example')[0] == 403
    assert show(bearer=https.automation)[0] == 403
    assert req('display-code', {'role':'admin'})[0] == 403
    assert req('display-code', {'role':'admin', 'ip':'127.0.0.1'}, **hdr)[0] == 400
    assert req('display-code', {'role':'root'}, **hdr)[0] == 400
    assert not tv.screen()
    status, payload, headers = show()
    assert (status, payload) == (200, {}) and not headers.get('Set-Cookie')
    code = re.search(r'\b[0-9]{6}\b', tv.screen()).group()
    assert 'Administration' in tv.screen() and code not in caplog.text
    assert tv.local.request('capture', {})[0] == 409
    assert show()[0] == 429
    assert exchange(tv, code)[0] == 401  # different client
    tv.clock.advance(4.99); tv.app.step()
    assert code in tv.screen()
    tv.clock.advance(.01); tv.app.step()
    assert tv.app.standby and not tv.screen() and not tv.local.pairing.active
    tv.clock.advance(114)
    data = {'name':'Salon','code':code}
    assert req('pair', data)[0] == 200
    assert req('pair', data)[0] == 401


def test_display_code_respects_physical_menu_and_expires(tv, monkeypatch):
    show = lambda: tv.local.request('display-code', {'ip':'192.0.2.1', 'role':'remote'})
    tv.press()
    assert show()[0] == 409 and 'Administration' in tv.screen()
    tv.press(158)
    assert show() == (200, {})
    assert 'Télécommande' in tv.screen()
    code = tv.local.pairing.code
    tv.clock.advance(120)
    assert exchange(tv, code)[0] == 401 and not tv.screen()
    monkeypatch.setattr(tv.player, 'show_private_prompt', lambda *args: False)
    assert show()[0] == 503 and not tv.local.pairing.code


def test_early_hold_does_not_close_admin_picker(tv):
    tv.local.request('command', {'action': 'standby'})
    hold_button(tv)
    tv.press(403)
    tv.press(50)
    tv.press(50, value=0, after=2.95)
    assert '> Administration' in tv.screen() and not tv.local.pairing.code
    hold_button(tv)
    assert tv.local.pairing.code in tv.screen()


def test_learn_unmapped_receiver_button_and_use_as_ok(tv):
    ecodes = sys.modules['evdev'].ecodes
    ecodes.keys = {**ecodes.KEY, 304: ('BTN_SOUTH', 'BTN_A')}
    remote = tv.local.remote
    assert remote.request({'op':'learn'})[1]['learning']
    tv.press(304)
    status = remote.request({})[1]
    assert status['captured'] == 'BTN_SOUTH' and not status['learning']
    assert not tv.screen() and not remote.mapping
    assert remote.request({'op':'bind', 'key':status['captured'], 'action':'enter', 'revision':0})[0] == 200
    tv.press(304, value=0)
    tv.press(304)
    assert 'Administration' in tv.screen()


def test_learn_flags_unidentified_input_only_during_listening(tv):
    remote = tv.local.remote
    tv.press(710)
    assert not remote.request({'op':'learn'})[1].get('unrecognized')
    tv.press(710)
    assert remote.request({})[1].get('unrecognized') is True
    tv.press(62)
    assert remote.request({})[1]['captured'] == 'KEY_F4'
    assert not remote.request({'op':'cancel'})[1]['unrecognized']



def test_web_code_is_void_if_hide_fails_and_cleanup_retries(tv, monkeypatch):
    assert tv.local.request('display-code', {'ip':'192.0.2.1', 'role':'admin'})[0] == 200
    code = tv.local.pairing.code
    clear = tv.player.clear_overlay
    monkeypatch.setattr(tv.player, 'clear_overlay', lambda slot: False)
    tv.clock.advance(5); tv.app.step()
    assert not tv.local.pairing.code
    assert exchange(tv, code)[0] == 401
    monkeypatch.setattr(tv.player, 'clear_overlay', clear)
    tv.clock.advance(1); tv.app.step()
    assert not tv.screen()


def test_redisplay_replaces_hidden_code_and_limits_requests(tv, monkeypatch):
    numbers = iter([123450, 123451, 123452, 123453])
    monkeypatch.setattr('secrets.randbelow', lambda n: next(numbers))
    def show():
        return tv.local.request('display-code', {'ip':'192.0.2.1', 'role':'remote'})[0]
    for _ in range(3):
        assert show() == 200
        tv.clock.advance(5); tv.app.step()
    assert exchange(tv, '123450')[0] == 401
    assert show() == 429
    assert exchange(tv, '123452')[0] == 200
    tv.clock.advance(45)
    assert show() == 200
