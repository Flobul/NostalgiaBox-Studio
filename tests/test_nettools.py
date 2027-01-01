"""No live network: every probe, interface and admin socket is replaced."""
import json
from types import SimpleNamespace

import pytest

import nbx_network as net


@pytest.fixture
def panel(monkeypatch, tmp_path):
    monkeypatch.setenv('STATE_DIRECTORY', str(tmp_path))
    monkeypatch.setattr(net, 'interfaces', lambda: [
        dict(name='eth0', kind='ethernet', address='10.1.1.2', up=True),
        dict(name='wlan0', kind='wifi', address='10.1.1.3', up=True)])
    monkeypatch.setattr(net, 'ipv4_request', lambda obj: (503, {}))
    monkeypatch.setattr(net.socket, 'gethostname', lambda: 'receiver')
    monkeypatch.delenv('NBX_SPEED_HOST', raising=False)
    return net.Network(SimpleNamespace(server_address=('10.1.1.2', 8443)), tmp_path/'missing')


def test_local_identity_and_certificate_leaf_only(panel, monkeypatch, tmp_path):
    leaf = '-----BEGIN CERTIFICATE-----\nYWJj\n-----END CERTIFICATE-----\n'
    cert = tmp_path/'cert'
    cert.write_text(leaf + '-----BEGIN PRIVATE KEY-----\nnot-for-web\n')
    monkeypatch.setattr(net.ssl._ssl, '_test_decode_cert', lambda _: {
        'notAfter': 'Jan  1 00:00:00 2030 GMT', 'subjectAltName': [('DNS', 'receiver'),
        ('IP Address', '10.1.1.2')]})
    service = net.Network(SimpleNamespace(server_address=('10.1.1.2', 8443), public_cert=leaf.encode()), cert)
    info = service.request('10.1.1.2')[1]['tools']
    assert info['hostname'] == 'receiver' and info['tls']['hostnameCovered']
    assert info['tls']['expires'] == 'Jan  1 00:00:00 2030 GMT'
    assert info['tls']['sha256'] == net.hashlib.sha256(b'abc').hexdigest()
    assert 'not-for-web' not in json.dumps(info) and 'CERTIFICATE' not in json.dumps(info)
    assert panel.request('10.1.1.2')[1]['tools']['tls'] == {}
    assert service.request('10.1.1.2', {'action': 'certificate'}) == (200, {'pem': leaf})
    assert service.request('10.1.1.2', {'action': 'certificate', 'path': 'key'}) == (400, {})
    assert panel.request('10.1.1.2', {'action': 'certificate'}) == (503, {})

@pytest.fixture
def probes(monkeypatch):
    import subprocess
    calls = []
    def run(argv, **kwargs):
        assert not kwargs.get('shell') and kwargs['timeout'] <= 5
        assert kwargs['stderr'] == subprocess.DEVNULL and kwargs['env'] == {'LC_ALL': 'C'}
        calls.append(argv)
        if argv[0] == '/usr/bin/ping':
            return SimpleNamespace(returncode=1, stdout='')
        if argv[0] == '/usr/bin/getent':
            return SimpleNamespace(returncode=0, stdout='93.184.216.34 STREAM example.com')
        assert argv[:2] == ['/usr/bin/curl', '-q']
        assert '--resolve' in argv and '--location' not in argv and '--insecure' not in argv
        assert '--noproxy' in argv and '--max-time' in argv
        return SimpleNamespace(returncode=0, stdout='200 1048576 0.500')
    monkeypatch.setattr(subprocess, 'run', run)
    monkeypatch.setattr(net, 'text', lambda p: 'Iface Destination Gateway Flags RefCnt Use Metric Mask\n'
                        'eth0 00000000 0101010A 0003 0 0 100 00000000\n'
                        'wlan0 00000000 0201010A 0003 0 0 300 00000000')
    return calls


def test_explicit_diagnostics_only(panel, probes):
    assert panel.request('10.1.1.2')[0] == 200 and not probes
    assert panel.request('10.1.1.2', dict(action='diagnose', url='http://localhost'))[0] == 400
    assert not probes
    code, data = panel.request('10.1.1.2', dict(action='diagnose'))
    assert code == 200 and data == dict(gateway='10.1.1.1', ping=False, dns=True, internet=True)
    assert probes[0][-1] == '10.1.1.1' and probes[1][-1] == 'example.com'
    assert probes[2][-1] == 'https://example.com/' and 'example.com:443:93.184.216.34' in probes[2]
    assert '--head' in probes[2]


def test_no_private_dns_or_diagnostic_error_disclosure(panel, probes, monkeypatch):
    def reject(argv, **kwargs):
        assert 'curl' not in argv[0]
        if 'ping' in argv[0]:
            raise OSError('private')
        return SimpleNamespace(returncode=0, stdout='127.0.0.1 STREAM example.com')
    import subprocess
    monkeypatch.setattr(subprocess, 'run', reject)
    assert panel.request('10.1.1.2', dict(action='diagnose')) == (
        200, dict(gateway='10.1.1.1', ping=None, dns=False, internet=None))

@pytest.mark.parametrize('bad', ['', 'localhost', '1.2.3.4', 'host:1234', 'example.com/a',
                                 'https://test.net', 'a@b.com', 'x.test\n', '--foo.test'])
def test_invalid_speed_policy(panel, probes, monkeypatch, bad):
    monkeypatch.setenv('NBX_SPEED_HOST', bad)
    assert panel.request('10.1.1.2', dict(action='speed')) == (403, {})
    assert not probes


def test_speed_pins_only_the_configured_host(panel, probes, monkeypatch):
    monkeypatch.setenv('NBX_SPEED_HOST', 'measure.example.org')
    assert panel.request('10.1.1.2')[1]['tools']['speedHost'] == 'measure.example.org'
    assert panel.request('10.1.1.2', dict(action='speed', host='other.net'))[0] == 400
    assert panel.request('10.1.1.2', dict(action='speed')) == (200, {'mbps': 16.78})
    assert probes[0][-1] == 'measure.example.org'
    cmd = probes[1]
    assert cmd[-1] == 'https://measure.example.org/nbx-speed.bin'
    assert '--max-filesize' in cmd and '--limit-rate' in cmd and '--head' not in cmd
    for failure in ('302 1048576 1', '200 40 1', '200 1048576 0', '200 99999999 1'):
        monkeypatch.setattr(net, 'https_probe', lambda *_: SimpleNamespace(returncode=0, stdout=failure))
        assert panel.request('10.1.1.2', dict(action='speed')) == (503, {})

def test_network_routes_guarded_tools_through_fixed_socket(panel, monkeypatch):
    sent = []
    def helper(data):
        sent.append(data)
        if data.get('action') in ('wol', 'scan'):
            return 200, {'networks': []}
        return 200, dict(available=True, profiles=[], pending=None)
    monkeypatch.setattr(net, 'ipv4_request', helper)
    body = dict(action='apply', name='wlan0', tool='wifi', ssid='Cafe', password='fixture-only',
                revision='test', confirm=True)
    for addr in ('10.1.1.3', '10.1.1.99'):
        assert panel.request(addr, body)[0] == 403
    assert panel.request('10.1.1.2', dict(body, name='eth0'))[0] == 403
    assert not sent
    assert 'fixture-only' not in json.dumps(panel.request('10.1.1.2', body))
    assert sent == [body]
    for cmd in (dict(action='scan', name='wlan0'), dict(action='wol', name='eth0')):
        assert panel.request('10.1.1.2', cmd) == (200, {'networks': []})
        assert sent[-1] == cmd
