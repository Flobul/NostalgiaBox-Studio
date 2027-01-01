"""Exercise the bundled Studio page offline. All browser requests are intercepted."""
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

import nbxweb


@pytest.fixture(scope='module')
def browser():
    playwright = pytest.importorskip('playwright.sync_api')
    with playwright.sync_playwright() as pw:
        exe = os.environ.get('CHROME') or pw.chromium.executable_path
        if not Path(exe).exists():
            pytest.skip('Requires a local Chromium executable')
        chromium = pw.chromium.launch(executable_path=exe)
        yield chromium
        chromium.close()


@pytest.fixture
def studio(browser):
    ui = SimpleNamespace(admin=True, calls=[], errors=[], response=200)
    ui.network = dict(primary='192.0.2.1', current='192.0.2.1', port=8443,
                      secondary=None, editable=True, interfaces=[
        dict(name='wlan0', address='192.0.2.1', kind='wifi', up=True,
             speed=None, eligible=False, covered=True),
        dict(name='eth0', address='192.0.2.2', kind='ethernet', up=True,
             speed=1000, eligible=True, covered=False),
        dict(name='<b>usb0</b>', address='', kind='other', up=False,
             speed=None, eligible=False, covered=False),
    ], shares=[
        dict(peer='192.0.2.200', source='192.0.2.1', interface='wlan0', route='eth0', protocol='SMB'),
        dict(peer='192.0.2.201', source='192.0.2.2', interface='eth0', route='', protocol='NFS'),
    ])
    origin = 'https://studio.invalid/'
    bundle = nbxweb.panel()

    def intercept(route):
        req = route.request
        path = req.url.removeprefix(origin)
        if not path:
            return route.fulfill(body=bundle, content_type='text/html; charset=utf-8')
        if req.method == 'GET':
            if path == 'api/session':
                return route.fulfill(json={'id': 'test-session'})
            if path == 'api/state':
                return route.fulfill(json=dict(studio_access=ui.admin, status='playing', revision=1,
                                               channels=[], volume=25, channel=1))
            if path == 'api/sessions':
                return route.fulfill(json={'sessions': []})
        if path == 'api/station' and req.post_data_json == {'op': 'read'}:
            return route.fulfill(json={'values': {'history': False}})
        if path == 'api/network' and req.headers.get('x-nbx-studio') == 'test-session':
            ui.calls.append((req.method, req.post_data_json))
            if ui.response is None:
                return route.abort('connectionreset')
            if req.method == 'POST' and ui.response == 200:
                change = req.post_data_json
                if set(change) == {'secondary'}:
                    selected = change['secondary']
                    ui.network['secondary'] = dict(selected, active=True) if selected else None
                elif change.get('action') == 'apply':
                    ui.network['ipv4']['pending'] = dict(name=change['name'], address=change['address'],
                                                        ready=True, seconds=100, token='test-pending')
                elif change.get('action') in ('confirm', 'rollback'):
                    ui.network['ipv4']['pending'] = None
                else:
                    ui.errors.append(change)
            return route.fulfill(status=ui.response, json=ui.network if ui.response == 200 else {})
        ui.errors.append((req.method, path))
        route.abort()

    def visit(lang='fr'):
        page = browser.new_page(locale=lang, viewport={'width': 320, 'height': 800})
        # Allow cold Chromium startup on busy hosts; API budgets are tested separately.
        page.set_default_timeout(10000)
        page.on('pageerror', lambda e: ui.errors.append(str(e)))
        page.route('**/*', intercept)
        page.goto(origin)
        page.wait_for_selector('#remote')
        return page

    ui.visit = visit
    yield ui
    for context in browser.contexts:
        context.close()
    assert not ui.errors


def open_network(studio, lang='fr'):
    page = studio.visit(lang)
    page.select_option('#categorySelect', 'system')
    assert not studio.calls
    page.click('#networkTab')
    page.wait_for_selector('#network')
    page.set_default_timeout(3000)
    return page


def test_diagnostics_ignore_legacy_shares_and_work_without_ipv4_service(studio):
    studio.network.update(waitEnabled=True, waitPeer='192.0.2.200')
    page = open_network(studio)
    panel = page.locator('#network')
    panel.locator('#networkSecondary').wait_for()
    assert studio.calls == [('GET', None)]
    for value in ('192.0.2.1', '8443', '192.0.2.2', 'wlan0', 'Wi-Fi', 'eth0', 'Ethernet',
                  'Mb/s', '<b>usb0</b>', 'Sans adresse IP', 'nbx-net-admin'):
        assert value in panel.inner_text()
    for retired in ('NAS', 'SMB', 'NFS', '192.0.2.200', '192.0.2.201', 'networkWaitPeer', 'saveWaitPeer'):
        assert retired not in panel.inner_html()
    assert not panel.locator('a,form').count()
    del studio.network['shares']
    studio.network.update(interfaces=[], ipv4={'available': False, 'profiles': [], 'pending': None})
    panel.get_by_role('button', name='Actualiser').click()
    panel.get_by_text('Aucune interface détectée.').wait_for()
    assert 'nbx-net-admin' in panel.inner_text()
    assert studio.calls == [('GET', None)] * 2


def test_add_remove_https_only_after_confirmation(studio):
    page = open_network(studio)
    panel = page.locator('#network')
    panel.get_by_text('Interfaces réseau', exact=True).wait_for()
    choice = panel.locator('#networkSecondary')
    save = panel.locator('#saveSecondary')
    assert choice.count() == 1 and save.is_disabled()
    assert choice.locator('option').count() == 2
    assert 'eth0' in choice.locator('option').last.inner_text()
    choice.select_option(index=1)
    assert 'certificat' in panel.inner_text() and 'DHCP' in panel.inner_text()
    assert not panel.locator('a').count() and 'https://' not in panel.inner_text()
    page.once('dialog', lambda d: d.dismiss())
    save.click()
    assert studio.calls == [('GET', None)]
    page.on('dialog', lambda d: d.accept())
    save.click()
    panel.get_by_text('Accès supplémentaire actif').wait_for()
    feedback = panel.get_by_text('Accès HTTPS mis à jour.')
    assert feedback.evaluate('p => p.getBoundingClientRect().top >= 0 && p.getBoundingClientRect().bottom <= innerHeight')
    assert studio.calls[-1] == ('POST', {'secondary': {'name': 'eth0', 'address': '192.0.2.2'}})
    assert 'certificat' in panel.inner_text() and 'https://' not in panel.inner_text()
    assert save.is_disabled()
    choice.select_option('')
    save.click()
    panel.get_by_text('Aucun accès supplémentaire').wait_for()
    assert studio.calls[-1] == ('POST', {'secondary': None}) and len(studio.calls) == 3
    assert page.url == 'https://studio.invalid/'


def test_read_only_and_inactive_address(studio):
    studio.network.update(editable=False, current='192.0.2.2', waitEnabled=True, waitPeer='192.0.2.200',
                          secondary=dict(name='eth0', address='192.0.2.2', active=True))
    studio.network['interfaces'][1]['covered'] = True
    page = open_network(studio)
    panel = page.locator('#network')
    panel.get_by_text('Interfaces réseau', exact=True).wait_for()
    assert 'Lecture seule' in panel.inner_text() and 'https://192.0.2.2:8443' in panel.inner_text()
    assert panel.locator('select').count() == 0
    studio.network.update(current='192.0.2.1', secondary=dict(name='en1', address='192.0.2.9', active=False))
    panel.get_by_role('button', name='Actualiser').click()
    panel.get_by_text('Accès supplémentaire inactif').wait_for()
    assert '192.0.2.9' in panel.inner_text() and 'https://' not in panel.inner_text()
    assert panel.locator('select').count() == 0
    assert studio.calls == [('GET', None)] * 2


@pytest.mark.parametrize(('response', 'message'), [
    (400, 'Sélection indisponible'), (403, 'Modification non autorisée'),
    (409, 'Adresse ou port indisponible'), (503, 'Modification non confirmée'),
])
def test_failed_write_requires_refresh_without_retry(studio, response, message):
    page = open_network(studio)
    panel = page.locator('#network')
    panel.get_by_text('Interfaces réseau', exact=True).wait_for()
    page.on('dialog', lambda d: d.accept())
    studio.response = response
    panel.locator('#networkSecondary').select_option(index=1)
    panel.locator('#saveSecondary').click()
    panel.get_by_role('status').filter(has_text=message).wait_for()
    assert panel.locator('select:enabled').count() == 0
    studio.response = 200
    panel.get_by_role('button', name='Actualiser').click()
    panel.locator('#networkSecondary').wait_for()
    assert [method for method, _ in studio.calls] == ['GET', 'POST', 'GET']


def test_network_admin_only(studio):
    studio.admin = False
    remote = studio.visit()
    assert remote.is_hidden('#networkTab') and remote.is_hidden('#toolbar')
    remote.eval_on_selector('#networkTab', 'b => b.click()')
    assert remote.is_visible('#remote') and remote.is_hidden('#network')
    assert studio.calls == []


@pytest.fixture
def ipv4(studio):
    profile = dict(name='eth0', editable=True, mode='dhcp', address='192.168.10.2',
                   mask='255.255.255.0', gateway='192.168.10.1', dns=['192.168.10.1'],
                   metric='90', revision='rev-eth')
    studio.network['ipv4'] = dict(available=True, pending=None, profiles=[
        profile, dict(profile, name='wlan0', mode='static', revision='rev-wlan'),
        dict(profile, name='<b>usb0</b>', mode='unknown', editable=False),
    ])
    return studio.network['ipv4']


def test_static_apply_requires_confirmation_then_fresh_ready_read(studio, ipv4):
    studio.network.update(editable=False)
    page = open_network(studio)
    panel = page.locator('#network')
    panel.get_by_text('Interfaces réseau', exact=True).wait_for()
    assert panel.locator('form').count() == 2 and not panel.locator('#networkSecondary').count()
    form = panel.get_by_role('form', name='eth0')
    assert form.locator('[name=address]').is_hidden()
    form.locator('[name=mode]').select_option('static')
    assert form.locator('[name=address]').input_value() == '192.168.10.2'
    assert form.locator('[name=mask]').input_value() == '255.255.255.0'
    form.locator('[name=address]').fill('192.168.10.44')
    form.locator('[name=dns2]').fill('1.1.1.1')
    form.locator('[name=metric]').fill('65535')
    prompts = []
    page.once('dialog', lambda d: (prompts.append(d.message), d.dismiss()))
    form.get_by_role('button').click()
    assert all(word in prompts[0] for word in ('eth0', '192.168.10.44', '120', 'certificat'))
    assert studio.calls == [('GET', None)]
    page.on('dialog', lambda d: d.accept())
    form.get_by_role('button').click()
    confirm = panel.locator('#networkConfirm')
    confirm.wait_for()
    assert confirm.is_disabled() and not panel.locator('form').count()
    assert 'test-pending' not in panel.inner_html() and 'rev-eth' not in panel.inner_html()
    assert '192.168.10.44' in panel.inner_text() and 'https://' not in panel.inner_text()
    assert studio.calls[-1] == ('POST', dict(action='apply', name='eth0', revision='rev-eth',
                                            mode='static', address='192.168.10.44', mask='255.255.255.0',
                                            gateway='192.168.10.1', dns=['192.168.10.1', '1.1.1.1'],
                                            metric='65535', confirm=True))
    ipv4['pending'].update(ready=False, seconds=82)
    panel.locator('#networkCheck').click()
    panel.get_by_text('82 s', exact=False).wait_for()
    assert confirm.is_disabled()
    ipv4['pending'].update(ready=True, seconds=70)
    panel.locator('#networkCheck').click()
    panel.locator('#networkConfirm:enabled').wait_for()
    confirm.click()
    form.wait_for()
    assert studio.calls[-1] == ('POST', {'action': 'confirm', 'token': 'test-pending'})
    assert [m for m, _ in studio.calls] == ['GET', 'POST', 'GET', 'GET', 'POST']
    assert page.url == 'https://studio.invalid/'


def test_dhcp_clears_static_fields_and_can_roll_back(studio, ipv4):
    page = open_network(studio)
    page.on('dialog', lambda d: d.accept())
    form = page.get_by_role('form', name='wlan0')
    form.locator('[name=mode]').select_option('dhcp')
    assert form.locator('input:visible').count() == 1
    form.locator('[name=metric]').fill('0')
    page.evaluate("""() => {
      const schedule = window.setTimeout;
      window.budgets = [];
      window.setTimeout = (fn, delay, ...args) => {
        if (String(fn).includes('abort(')) window.budgets.push(delay);
        return schedule(fn, delay, ...args);
      };
    }""")
    form.get_by_role('button').click()
    page.locator('#networkRollback').click()
    form.wait_for()
    budgets = page.evaluate('window.budgets')
    assert any(25000 <= ms <= 30000 for ms in budgets)
    assert any(65000 <= ms <= 70000 for ms in budgets)
    assert studio.calls[1:] == [
        ('POST', dict(action='apply', name='wlan0', revision='rev-wlan', mode='dhcp',
                      address='', mask='', gateway='', dns=[], metric='0', confirm=True)),
        ('POST', {'action': 'rollback', 'token': 'test-pending'}),
    ]


def test_static_without_resolvconf_and_fixed_primary(studio, ipv4):
    ipv4['dnsSupported'] = False
    ipv4['profiles'][1]['editable'] = False
    page = open_network(studio)
    page.on('dialog', lambda d: d.accept())
    form = page.get_by_role('form', name='eth0')
    form.locator('[name=mode]').select_option('static')
    assert page.locator('#network form').count() == 1
    primary = page.locator('#network .sheet').filter(has_text='NBX_BIND=auto')
    assert '255.255.255.0' in primary.inner_text() and '192.168.10.1' in primary.inner_text()
    assert not primary.locator('form').count()
    assert 'resolvconf' in form.inner_text()
    assert form.locator('input[name^=dns]:disabled').count() == 2
    form.locator('[name=gateway]').fill('')
    form.locator('[name=metric]').fill('')
    form.get_by_role('button').click()
    page.locator('#networkCheck').wait_for()
    assert studio.calls[-1] == ('POST', dict(action='apply', name='eth0', revision='rev-eth', mode='static',
                                            address='192.168.10.2', mask='255.255.255.0', gateway='',
                                            dns=[], metric='', confirm=True))


def test_disabled_service_cannot_apply_even_if_profile_is_editable(studio, ipv4):
    ipv4['available'] = False
    page = open_network(studio)
    page.locator('#networkSecondary').wait_for()
    assert 'nbx-net-admin' in page.inner_text('#network')
    assert not page.locator('#network form').count()


def test_invalid_ipv4_fields_are_focused_before_confirmation(studio, ipv4):
    page = open_network(studio)
    page.on('dialog', lambda d: (studio.errors.append('unexpected confirmation'), d.dismiss()))
    form = page.get_by_role('form', name='wlan0')
    for key, value in [('address', '203.0.113.8'), ('address', '192.168.10.0'),
                       ('mask', '24'), ('mask', '255.0.255.0'), ('gateway', '192.168.12.1'),
                       ('dns1', '999.0.0.2'), ('dns2', '1.2.3'), ('metric', '-1'), ('metric', '65536')]:
        field = form.locator(f'[name={key}]')
        previous = field.input_value()
        field.fill(value)
        form.get_by_role('button').click()
        assert field.evaluate('el => !el.validity.valid && document.activeElement === el'), key
        field.fill(previous)
    assert studio.calls == [('GET', None)]


@pytest.mark.parametrize(('response', 'message'), [
    (400, 'Saisie IPv4 invalide'), (403, 'Modification IPv4 non autorisée'),
    (409, 'Conflit IPv4'), (503, 'Service IPv4 indisponible'), (None, 'Connexion interrompue'),
])
def test_ipv4_errors_do_not_retry_post(studio, ipv4, response, message):
    page = open_network(studio)
    panel = page.locator('#network')
    form = panel.get_by_role('form', name='eth0')
    form.locator('[name=metric]').fill('44')
    studio.response = response
    page.on('dialog', lambda d: d.accept())
    form.get_by_role('button').click()
    status = panel.get_by_role('status').filter(has_text=message)
    status.wait_for()
    if response == 400:
        assert form.locator('[name=metric]').input_value() == '44'
    else:
        assert not panel.locator('form').count()
    if not response:
        assert '120 s' in status.inner_text() and 'certificat' in status.inner_text()
    studio.response = 200
    panel.get_by_role('button', name='Actualiser').click()
    panel.get_by_role('status').filter(has_text=message).wait_for(state='hidden')
    form.wait_for()
    assert [method for method, _ in studio.calls] == ['GET', 'POST', 'GET']


def test_lost_check_requires_a_new_read_before_confirmation(studio, ipv4):
    ipv4['pending'] = dict(name='eth0', address='192.168.10.3', ready=True, seconds=100, token='test-pending')
    page = open_network(studio)
    panel = page.locator('#network')
    panel.locator('#networkConfirm:enabled').wait_for()
    studio.response = None
    panel.locator('#networkCheck').click()
    panel.get_by_role('status').filter(has_text='Connexion interrompue').wait_for()
    assert not panel.locator('#networkConfirm, #networkRollback, form').count()
    studio.response = 200
    ipv4['pending'].update(token='new-test-pending', ready=False)
    panel.get_by_role('button', name='Actualiser').click()
    panel.locator('#networkConfirm:disabled').wait_for()
    panel.locator('#networkRollback').click()
    panel.get_by_role('form', name='eth0').wait_for()
    assert studio.calls == [('GET', None)] * 3 + [('POST', {'action': 'rollback', 'token': 'new-test-pending'})]


def test_pending_on_reconnect_expires_without_another_request(studio, ipv4):
    ipv4['pending'] = dict(name='eth0', address='192.168.10.3', ready=True, seconds=1, token='test-pending')
    page = open_network(studio)
    panel = page.locator('#network')
    panel.locator('#networkConfirm:enabled').wait_for()
    assert not panel.locator('form').count()
    panel.get_by_text('Délai écoulé', exact=False).wait_for()
    assert panel.locator('#networkConfirm').is_disabled() and panel.locator('#networkRollback').is_disabled()
    assert studio.calls == [('GET', None)]
    ipv4['pending'] = None
    panel.locator('#networkCheck').click()
    panel.get_by_role('form', name='eth0').wait_for()
    assert studio.calls == [('GET', None)] * 2


@pytest.mark.parametrize('lang', ['fr', 'en', 'de', 'es', 'it', 'nl', 'pt'])
def test_localized_network_layout(studio, ipv4, lang):
    web = Path(__file__).resolve().parents[1] / 'web'
    catalog = {} if lang == 'fr' else json.loads((web / f'studio.{lang}.json').read_text(encoding='utf-8'))
    studio.network.update(waitEnabled=True, waitPeer='192.0.2.200')
    page = open_network(studio, lang)
    panel = page.locator('#network')
    panel.locator('#networkSecondary').select_option(index=1)
    assert page.inner_text('#networkTab') == catalog.get('Réseau', 'Réseau')
    for key in ('Interfaces réseau', 'Accès HTTPS supplémentaire', 'Masque de sous-réseau',
                'IPv4 privée', 'DNS principal', 'DNS secondaire', 'Appliquer à {name}',
                'Le certificat ne couvre pas cette adresse. Faites mettre à jour le certificat avant de l’utiliser.'):
        assert (catalog[key] if lang != 'fr' else key).format(name='eth0') in panel.inner_text()

    def check_layout(width):
        page.set_viewport_size({'width': width, 'height': 800})
        assert page.evaluate('document.documentElement.scrollWidth === innerWidth'), (lang, width)
        assert panel.evaluate("""node => [...node.querySelectorAll('.sheet,button,select,input')]
            .filter(el => el.offsetWidth).every(el => el.scrollWidth <= el.clientWidth + 1 &&
                (!el.matches('button,select,input') || el.offsetHeight >= 44))"""), (lang, width)

    for width in (320, 360, 820, 1220):
        check_layout(width)
    ipv4['pending'] = dict(name='eth0', address='192.168.10.3', ready=False, seconds=90, token='test-pending')
    panel.locator('.bar button').click()
    panel.locator('#networkConfirm:disabled').wait_for()
    for key in ('Vérifier la connexion', 'Confirmer les réglages', 'Rétablir les réglages précédents'):
        assert catalog.get(key, key) in panel.inner_text()
    check_layout(320)
    assert studio.calls == [('GET', None)] * 2


def test_auto_access_is_not_tied_to_wifi(studio):
    studio.network.update(automatic=True, primary=None, current='192.0.2.2', waitEnabled=True)
    for i in studio.network['interfaces']:
        i['listening'] = i['up']
    page = open_network(studio)
    panel = page.locator('#network')
    panel.get_by_text('Accès HTTPS automatique').wait_for()
    assert not page.locator('#networkSecondary').count()
    assert not page.locator('#networkWaitPeer').count()
    assert 'https://192.0.2.1:8443' in panel.inner_text()
    assert 'https://192.0.2.2' not in panel.inner_text()
    assert 'Le certificat ne couvre pas' in panel.inner_text()
