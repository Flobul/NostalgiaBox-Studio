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
             2: 'KEY_2', 352: 'KEY_OK', 402: 'KEY_CHANNELUP', 403: 'KEY_CHANNELDOWN'}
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
            page.fill('#pairCode', tv.issue(admin))
            page.click('#pairSubmit')
            page.wait_for_selector('#console')
            assert page.input_value('#pairCode') == ''
            assert page.evaluate('document.cookie') == ''
            assert page.evaluate('Object.keys(localStorage).filter(k=>k!=="nbx.ui.locale")') == []
            assert page.evaluate('sessionStorage.length') == 0
            return page

        try:
            remote = visitor(False, 'fr-FR')
            assert remote.is_hidden('#menusTab') and remote.is_hidden('#remotePlus')
            admin = visitor(True, 'en-US')
            admin.reload()
            admin.click('[data-shortcut="access"]')
            admin.wait_for_selector('#sessionsList button')
            assert 'Last active' in admin.inner_text('#sessionsList')
            assert '<b>Salon</b>' in admin.inner_text('#sessionsList')
            assert admin.evaluate('document.documentElement.scrollWidth <= innerWidth')
            admin.on('dialog', lambda d: d.accept())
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
            assert admin.is_hidden('#menusTab') and not errors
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