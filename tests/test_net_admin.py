import importlib.util
import json
from pathlib import Path

import pytest


SAMPLE = """source /etc/network/interfaces.d/*
auto lo
iface lo inet loopback
allow-hotplug eth0
iface eth0 inet dhcp

auto wlan0
iface wlan0 inet dhcp
    wpa-ssid local
    wpa-psk not-disclosed
"""


def admin():
    assert importlib.util.find_spec('nbx_net_admin'), 'Missing ifupdown service'
    import nbx_net_admin
    return nbx_net_admin


def test_parse_only_simple_physical_profiles(tmp_path):
    m = admin()
    conf = tmp_path / 'interfaces'
    conf.write_text(SAMPLE)
    profiles = m.config(conf, ['eth0', 'wlan0', 'usb0'])
    assert set(profiles) == {'eth0', 'wlan0'}
    assert profiles['wlan0']['mode'] == 'dhcp'
    assert 'not-disclosed' not in json.dumps(profiles)
    for extra in ('iface eth0 inet static', 'iface eth0 inet6 auto', '    up custom'):
        conf.write_text(SAMPLE.replace('auto wlan0', extra + '\nauto wlan0'))
        assert 'eth0' not in m.config(conf, ['eth0'])
    conf.write_text(SAMPLE)
    (tmp_path / 'interfaces.d').mkdir()
    (tmp_path / 'interfaces.d' / 'other').write_text('iface eth0 inet static')
    assert not m.config(conf, ['eth0'])

def payload(text=SAMPLE, **changes):
    obj = dict(action='apply', name='wlan0', mode='static', address='10.1.2.3',
               mask='255.255.255.0', gateway='10.1.2.1', dns=['1.1.1.1', '10.1.2.1'],
               metric='100', confirm=True, revision=admin().revision(text))
    return dict(obj, **changes)


def test_render_and_roundtrip(tmp_path):
    m = admin()
    path = tmp_path / 'interfaces'
    proposal = m.render(path, SAMPLE, payload())
    assert proposal.startswith(SAMPLE.split('iface wlan0')[0]) and proposal.endswith('    wpa-psk not-disclosed\n')
    path.write_text(proposal)
    row = m.config(path, ['wlan0'])['wlan0']
    for key in ('mode', 'address', 'mask', 'gateway', 'dns', 'metric'):
        assert row[key] == payload()[key]
    dhcp = payload(proposal, mode='dhcp', address='', mask='', gateway='', dns=[], metric='')
    assert m.render(path, proposal, dhcp) == SAMPLE


@pytest.mark.parametrize('bad', [dict(name='../eth0'), dict(name='-a'), dict(name=[]),
    dict(mode='manual'), dict(confirm=1), dict(extra=True), dict(mask='24'),
    dict(mask='0.0.0.255'), dict(mask='255.255.1.0'), dict(mask='255.255.255.255'),
    dict(address='10.1.2.0'), dict(address='10.1.2.255'), dict(address='8.8.8.8'),
    dict(gateway='10.1.3.1'), dict(gateway='10.1.2.3'), dict(gateway='10.1.2.255'),
    dict(dns=['0.0.0.0']), dict(dns=['1.1.1.1']*3), dict(dns=[1]), dict(mode='dhcp'),
    dict(metric='10\n up ls'), dict(metric=0), dict(metric='65536')])
def test_bad_changes(bad, tmp_path):
    with pytest.raises(ValueError):
        admin().render(tmp_path/'interfaces', SAMPLE, payload(**bad))

@pytest.fixture
def rig(tmp_path):
    m = admin()
    root = tmp_path / 'run'
    root.mkdir(mode=0o700)
    path = tmp_path / 'interfaces'
    path.write_text(SAMPLE)
    path.chmod(0o600)
    events = []
    live = {'wlan0': dict(address='192.168.1.7', mask='255.255.255.0', gateway='192.168.1.1'),
            'eth0': dict(address='10.1.2.4', mask='255.255.255.0', gateway='')}
    def change(cmd, file, name):
        events.append((cmd, file, name))
        if cmd == 'ifup':
            row = m.config(file, [name])[name]
            if row['mode'] == 'static':
                live[name].update({k: row[k] for k in ('address','mask','gateway','metric')})
    api = m.Manager(path, root, lambda: live, change, dns=True)
    return api, path, live, events


def test_trial_not_written_before_confirmation(rig):
    api, path, live, events = rig
    assert api.request({})[1]['profiles'][0]['address'] == '10.1.2.4'
    status, state = api.request(payload())
    p = state['pending']
    assert status == 200 and not p['ready'] and 118 <= p['seconds'] <= 120
    confirm = dict(action='confirm', token=p['token'])
    assert api.request(confirm)[0] == api.request(payload())[0] == 409
    api.tick()
    assert api.request({})[1]['pending']['ready']
    assert path.read_text() == SAMPLE
    assert [(a,c) for a,b,c in events] == [('ifquery','wlan0'), ('ifdown','wlan0'), ('ifup','wlan0')]
    assert api.request(dict(confirm, token='bad'))[0] == 409
    assert api.request(confirm)[1]['pending'] is None
    assert 'address 10.1.2.3' in path.read_text() and path.stat().st_mode & 0o777 == 0o600
    assert api.request(confirm)[0] == 409
    assert api.request(payload())[0] == 409


@pytest.mark.parametrize('why', ['timeout','cancel','restart','failure','changed'])
def test_restore_trial(rig, why):
    api, path, live, events = rig
    token = api.request(payload())[1]['pending']['token']
    change = api.change
    if why == 'failure':
        def fail(cmd, file, name):
            change(cmd, file, name)
            if cmd == 'ifup' and file != path:
                raise OSError
        api.change = fail
    api.tick()
    if why == 'restart':
        api = admin().Manager(path, api.root, lambda: live, change, dns=True)
        api.recover()
    elif why == 'cancel':
        assert api.request(dict(action='rollback', token=token))[0] == 200
    elif why != 'failure':
        if why == 'changed':
            path.write_text(SAMPLE + '# local\n')
            assert api.request(dict(action='confirm', token=token))[0] == 409
        api.deadline = 0
        api.tick()
    assert api.request({})[1]['pending'] is None
    assert events[-1] == ('ifup', path, 'wlan0')
    assert path.read_text() == SAMPLE + ('# local\n' if why == 'changed' else '')


def test_reject_unsafe_and_conflicting_trials(rig):
    api, path, live, events = rig
    assert api.request(payload(address='10.1.2.4'))[0] == 409
    assert api.request(payload(name='lo'))[0] == 400
    assert api.request(payload(name='usb0'))[0] == 400
    assert api.request(payload(revision='old'))[0] == 409
    api.dns = False
    assert api.request(payload())[0] == 409
    assert events == []

def test_local_socket_to_network_page(rig, monkeypatch, tmp_path):
    import nbx_network as net
    import socket
    import threading
    from types import SimpleNamespace
    api, path, live, events = rig
    m = admin()
    service = socket.socket(socket.AF_UNIX)
    # AF_UNIX length limit also applies to long macOS scratch directories.
    monkeypatch.chdir(tmp_path)
    service.bind('admin.sock')
    service.listen()
    service.settimeout(2)
    monkeypatch.setattr(net, 'ADMIN_SOCKET', 'admin.sock')
    monkeypatch.setattr(net, 'interfaces', lambda: [dict(name=k, address=v['address'], up=True) for k,v in live.items()])
    web = net.Network(SimpleNamespace(server_address=('10.1.2.4', 8443)), tmp_path/'missing')
    def respond():
        for _ in range(3):
            sock, _ = service.accept()
            with sock:
                m.serve_one(sock, api)
    t = threading.Thread(target=respond, daemon=True)
    t.start()
    try:
        current = '10.1.2.4'
        profiles = web.request(current)[1]['ipv4']['profiles']
        assert not profiles[0]['editable'] and profiles[1]['editable']
        assert web.request(current, payload(name='eth0'))[0] == 403
        assert web.request(current, {})[0] == 400
        assert web.request(current, payload())[1]['ipv4']['pending']['name'] == 'wlan0'
        api.tick()
        assert web.request(current)[1]['ipv4']['pending']['ready']
        t.join(3)
        assert not t.is_alive()
    finally:
        service.close()
    assert web.request(current, payload())[0] == 503
    assert not web.request(current)[1]['ipv4']['available']

def test_inventory_keeps_unconfigured_ethernet(monkeypatch, tmp_path):
    m = admin()
    for name in ['eth0','wlan0']:
        (tmp_path/name/'device').mkdir(parents=True)
        (tmp_path/name/'type').write_text('1')
    monkeypatch.setattr(m, 'Path', lambda p: tmp_path)
    def ip(cmd, **kwargs):
        if 'route' in cmd:
            return json.dumps([dict(dev='wlan0', gateway='10.1.1.1',metric=200)])
        assert '-4' not in cmd
        return json.dumps([dict(ifname='eth0', addr_info=[]),dict(ifname='wlan0', addr_info=[
            dict(family='inet6', local='::1', prefixlen=128),
            dict(family='inet',local='10.1.1.3',prefixlen=24)])])
    monkeypatch.setattr(m.subprocess, 'check_output', ip)
    live = m.inventory()
    assert live['eth0']['address'] == '' and live['wlan0']['mask'] == '255.255.255.0'
    assert live['wlan0']['gateway'] == '10.1.1.1' and live['wlan0']['metric'] == '200'


def test_no_confirmation_on_wrong_metric(rig):
    api, path, live, events = rig
    api.request(payload())
    api.tick()
    live['wlan0']['metric'] = '120'
    assert not api.request({})[1]['pending']['ready']


def test_no_partial_data_on_invalid_ifupdown(rig):
    api, path, live, events = rig
    path.write_text(SAMPLE + 'rename eth0=x\n')
    assert not api.request({})[1]['profiles']


def test_units_use_systemd_file_checks():
    unit = (Path(__file__).resolve().parents[1]/'deploy/nbx-net-admin.service').read_text()
    for tool in ('ifquery', 'ifup', 'ifdown', 'ip'):
        assert 'ConditionFileIsExecutable=/usr/sbin/' + tool + '\n' in unit

def test_rollback_after_partial_failure_does_not_repeat_ifup(rig):
    api, path, live, events = rig
    call = api.change
    def partial(cmd, file, name):
        call(cmd, file, name)
        if file != path and cmd != 'ifquery':
            raise OSError('partial trial')
    api.change = partial
    api.request(payload())
    api.tick()
    api.recover()
    assert api.request({})[1]['pending'] is None
    assert events.count(('ifup',path,'wlan0')) == 1


def test_rollback_after_lost_reply_and_rejected_command(rig):
    api, path, live, events = rig
    def reject(*args):
        raise OSError
    api.change = reject
    assert api.request(payload())[0] == 503
    assert not api.marker.exists() and not api.trial.exists()
    assert path.read_text() == SAMPLE


def test_ifupdown_invocation(monkeypatch, tmp_path):
    m = admin()
    invoked = []
    def checked(cmd, **kwargs):
        assert not kwargs.get('shell') and kwargs['timeout'] <= 35
        assert kwargs['stderr'] == kwargs['stdout'] == m.subprocess.DEVNULL
        invoked.append(cmd)
    monkeypatch.setattr(m.subprocess, 'run', checked)
    for cmd in ('ifquery','ifdown','ifup'):
        m.change(cmd, tmp_path/'trial', 'enp2s0')
        assert invoked[-1][0] == '/usr/sbin/'+cmd and invoked[-1][-1] == 'enp2s0'
        assert invoked[-1][2:4] == ['-i', str(tmp_path/'trial')]
    for name in ('-a','*','lo','eth0;bad'):
        with pytest.raises(ValueError):
            m.change('ifup', tmp_path/'trial', name)
    assert len(invoked) == 3

def test_control_read_deadlines_allow_ifupdown(monkeypatch):
    import nbx_network as net
    import socket
    observed = []
    class Probe(socket.socket):
        def connect(self, address):
            pass
        def makefile(self, mode):
            observed.append(self.gettimeout())
            raise OSError('end of probe')
        def sendall(self, data):
            pass
    monkeypatch.setattr(net.socket, 'socket', Probe)
    for request in ({}, {'action': 'confirm'}, payload(), {'action': 'rollback'}):
        assert net.ipv4_request(request)[0] == 503
    read, confirm, apply, undo = observed
    assert read <= 5 and 8 < confirm < 15 and 18 < apply < 25 and 53 < undo < 65
