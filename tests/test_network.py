"""Studio: local network status, no access to the user's NAS or network settings."""
import importlib.util
import json
from types import SimpleNamespace

import pytest


def network_module():
    assert importlib.util.find_spec('nbx_network'), 'Missing network support'
    import nbx_network
    return nbx_network


def test_interfaces_without_netlink(monkeypatch, tmp_path):
    net = network_module()
    monkeypatch.setattr(net.sys, 'platform', 'linux')
    monkeypatch.setattr(net.socket, 'if_nameindex', lambda: (_ for _ in ()).throw(OSError(97, 'AF_NETLINK')))
    card = tmp_path / 'eth0'
    (card / 'device').mkdir(parents=True)
    (card / 'type').write_text('1')
    (card / 'carrier').write_text('1')
    (card / 'speed').write_text('1000')
    (tmp_path / 'lo').mkdir()
    monkeypatch.setattr(net, 'Path', lambda path: tmp_path)
    monkeypatch.setattr(net.fcntl, 'ioctl', lambda *_: bytes(20) + net.socket.inet_aton('192.168.1.8'))
    assert net.interfaces() == [dict(name='eth0', address='192.168.1.8', kind='ethernet', up=True, speed=1000)]


@pytest.fixture
def setup(monkeypatch, tmp_path):
    net = network_module()
    root = tmp_path / 'state'
    root.mkdir(mode=0o700)
    monkeypatch.setenv('STATE_DIRECTORY', str(root))
    monkeypatch.setenv('NBX_NETWORK_WAIT', '1')
    server = SimpleNamespace(server_address=('192.168.1.5', 8443))
    cards = [dict(name='eth0', address='192.168.2.5', kind='ethernet', up=True, speed=1000)]
    monkeypatch.setattr(net, 'interfaces', lambda: [card.copy() for card in cards])
    monkeypatch.setattr(net, 'ADMIN_SOCKET', str(root / 'missing.sock'), raising=False)
    return net, server, cards, root


def test_listener_is_optional_persistent_and_cannot_lock_out_admin(setup):
    net, server, cards, root = setup
    primary = server.server_address[0]
    target = dict(name='eth0', address='192.168.2.5')
    events = []

    def start(address):
        if address == '192.168.2.6':
            raise OSError('busy')
        events.append(('start', address))
        return lambda: events.append(('stop', address))

    def load():
        return net.Network(server, root / 'missing', start)

    api = load()
    assert api.request(primary)[1]['editable']
    assert api.request(primary, {'secondary': target})[0] == 200
    assert api.request(target['address'], {'secondary': None})[0] == 403
    assert not api.request(target['address'])[1]['editable']
    assert api.request(primary)[1]['secondary'] == dict(target, active=True)
    assert len(events) == 1
    for bad in [None, {}, {'name':'eth0','address':'0.0.0.0'}, dict(target, port=42),
                dict(target, name='wlan0'), dict(target,address=primary), dict(target,address='8.8.8.8')]:
        obj = {'secondary': bad} if bad is not None else {'unknown': 1}
        assert api.request(primary, obj)[0] == 400
    cards.append(dict(cards[0], address='192.168.2.6', name='eth1'))
    assert api.request(primary, {'secondary': dict(name='eth1', address='192.168.2.6')})[0] == 409
    assert api.request(primary)[1]['secondary'] == dict(target, active=True)
    api.close()
    cards[0]['up'] = False
    api = load()
    api.refresh()
    assert not api.request(primary)[1]['secondary']['active']
    cards[0]['up'] = True
    api.refresh()
    assert api.request(primary)[1]['secondary']['active']
    cards[0]['address'] = '192.168.2.7'
    api.refresh()
    assert not api.request(primary)[1]['secondary']['active']
    assert api.request(primary, {'secondary':None})[0] == 200
    assert load().request(primary)[1]['secondary'] is None
    assert [event for event, ip in events] == ['start', 'stop', 'start', 'stop']


def test_wait_only_for_selected_peer_bounded_and_opt_in(setup, monkeypatch):
    net, server, cards, root = setup
    primary = server.server_address[0]
    api = net.Network(server, root / 'missing', None)
    peer = '192.168.2.8'
    net.save(root, None, peer)  # Existing boot preference remains compatible, not exposed by Studio.
    assert api.request(primary, {'waitPeer':peer})[0] == 400
    info = api.request(primary)[1]
    assert not {'waitPeer', 'waitEnabled', 'shares'} & info.keys()
    assert not info['ipv4']['available']
    now = [0]
    def sleep(n):
        now[0] += n
    monkeypatch.setattr(net, 'source_for', lambda p: cards[0]['address'] if p == peer and now[0] >= 5 else '')
    net.wait_for_wired(root, sleep)
    assert now[0] == 5
    cards[0]['kind'] = 'wifi'
    net.wait_for_wired(root, sleep)
    assert now[0] == 25
    net.save(root, None, None)
    net.wait_for_wired(root, sleep)
    assert now[0] == 25
    root.chmod(0o755)
    assert not api.request(primary)[1]['editable']


def test_two_tls_listeners_preserve_auth_and_host_boundaries(setup, monkeypatch):
    import http.client
    import secrets
    import ssl
    import subprocess
    import threading
    import nbxweb

    net, _, cards, root = setup
    cert, key = root / 'cert', root / 'key'
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                    '-subj', '/CN=localhost', '-addext', 'subjectAltName=IP:127.0.0.1',
                    '-keyout', str(key), '-out', str(cert)], check=True, capture_output=True)
    admin, automation = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    srv = nbxweb.create(('127.0.0.1', 0), cert, key, admin, automation,
                        b'<script>void 0</script>', None, ['127.0.0.1/32'])
    assert '127.0.0.1' in srv.network.covered
    listeners = []
    real = nbxweb.listen

    def loopback(address, retries):
        # macOS has no 127.0.0.2; exercise both real servers on distinct local ports.
        assert address == ('192.168.2.5', srv.server_port) and retries == 0
        extra = real(('127.0.0.1', 0))
        listeners.append(extra)
        return extra

    monkeypatch.setattr(nbxweb, 'listen', loopback)
    thread = threading.Thread(target=srv.serve_forever, args=(.05,), daemon=True)
    thread.start()
    ctx = ssl.create_default_context(cafile=str(cert))

    def req(server, payload=None, token=admin, **headers):
        conn = http.client.HTTPSConnection('127.0.0.1', server.server_port, context=ctx, timeout=3)
        headers.update({'Content-Type':'application/json', 'Authorization':'Bearer ' + token})
        try:
            conn.request('GET' if payload is None else 'POST', '/api/network',
                         None if payload is None else json.dumps(payload), headers)
            res = conn.getresponse()
            return res.status, json.loads(res.read())
        finally:
            conn.close()

    try:
        data = dict(secondary=dict(name='eth0',address='192.168.2.5'))
        status, body = req(srv, data)
        assert status == 200 and body['secondary']['active']
        extra, = listeners
        assert extra.networks == srv.networks and extra.metadata is srv.metadata
        assert req(extra, Host=srv.host)[0] == 403
        assert req(extra, Origin='https://' + srv.host)[0] == 403
        assert req(extra, token=automation)[0] == 403
        assert req(extra)[0] == 200
        assert req(srv, dict(secondary=None))[0] == 200
        assert extra.fileno() == -1 and req(srv)[1]['secondary'] is None
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=1)


def test_auto_without_wifi_tracks_all_private_cards_and_dhcp(setup):
    net, server, cards, root = setup
    server.server_address = ('auto', 8443)
    active = set()
    def start(ip):
        if ip == '10.0.0.4':
            raise OSError('busy')
        active.add(ip)
        return lambda: active.remove(ip)
    cards.extend(dict(cards[0], name='eth'+str(n), address=ip)
                 for n, ip in enumerate(('10.0.0.4', '8.8.8.8', '172.20.1.3', '127.0.0.1'), 1))
    api = net.Network(server, root / 'missing', start)
    api.refresh()
    assert active == {'192.168.2.5', '172.20.1.3'}
    status, info = api.request('192.168.2.5')
    assert status == 200 and info['automatic'] and info['editable']
    assert {i['address'] for i in info['interfaces'] if i['listening']} == active
    assert api.request('192.168.2.5', {'secondary': None})[0] == 403
    cards[0]['address'] = '192.168.2.7'
    cards[3]['up'] = False
    api.refresh()
    assert active == {'192.168.2.7'}
    assert api.request('192.168.2.5', {'waitPeer': None})[0] == 403
    api.close()
    assert not active