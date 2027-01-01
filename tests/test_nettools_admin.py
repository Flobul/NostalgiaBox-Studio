"""Synthetic ifupdown trials. Never invoke network utilities or the host inventory."""
import json
from types import SimpleNamespace

import pytest

import nbx_net_admin as admin


SAMPLE = """auto eth0
iface eth0 inet dhcp
    metric 200
auto wlan0
iface wlan0 inet dhcp
    metric 100
    wpa-conf /etc/wpa_supplicant/wpa_supplicant.conf
"""


@pytest.fixture
def rig(tmp_path, monkeypatch):
    root = tmp_path/'run'
    root.mkdir(mode=0o700)
    path = tmp_path/'interfaces'
    path.write_text(SAMPLE)
    path.chmod(0o600)
    events = []
    live = dict(eth0=dict(kind='ethernet', carrier=True, address='10.1.1.2', gateway='10.1.1.1', metric='200'),
                wlan0=dict(kind='wifi', address='10.1.1.3', gateway='10.1.1.1', metric='100'))
    def run(argv, **kwargs):
        assert kwargs['timeout'] <= 4 and kwargs['stderr'] == admin.subprocess.DEVNULL
        assert not kwargs.get('shell') and 'fixture' not in str(argv)
        events.append(argv)
        if argv == ['/usr/sbin/iw', 'dev', 'wlan0', 'scan']:
            return SimpleNamespace(stdout='BSS x\n\tsignal: -47.00 dBm\n\tSSID: Cafe\n\tRSN:\n'
                                   '\t\t * Authentication suites: PSK\nBSS y\n\tSSID: Open\n')
        raise AssertionError(argv)
    monkeypatch.setattr(admin.subprocess, 'run', run)
    api = admin.Manager(path, root, lambda: live, lambda *args: events.append(args))
    return api, live, events


def test_scan_only_live_wifi_and_no_raw_results(rig):
    api, live, events = rig
    body = dict(action='scan', name='wlan0')
    for bad in (dict(name='eth0'), dict(name='-a'), dict(name=[]), dict(path='/'), dict(password='x')):
        assert api.request(dict(body, **bad))[0] == 400
    assert not events
    assert api.request(body) == (200, {'networks': [dict(ssid='Cafe', signal=-47, psk=True),
                                                     dict(ssid='Open', signal=None, psk=False)]})
    assert len(events) == 1

def join(api, **changes):
    body = dict(action='apply', tool='wifi', name='wlan0', ssid='Cafe', password='fixture-only',
                revision=admin.revision(api.path.read_text()), confirm=True)
    return dict(body, **changes)


def test_wireless_secret_isolated_and_reuse_after_confirmation(rig, monkeypatch, capsys):
    api, live, events = rig
    associated = ['Wrong']
    def status(cmd, **kwargs):
        assert cmd == ['/usr/sbin/wpa_cli', '-i', 'wlan0', 'status']
        return SimpleNamespace(stdout='wpa_state=COMPLETED\nssid='+associated[0]+'\n')
    monkeypatch.setattr(admin.subprocess, 'run', status)
    code, response = api.request(join(api))
    assert code == 200 and not response['pending']['ready']
    assert 'fixture-only' not in repr((response, api.pending, events, api.trial.read_text()))
    assert api.path.read_text() == SAMPLE and not list(api.path.parent.glob('*.conf'))
    conf = next(api.root.glob('*.conf'))
    assert conf.stat().st_mode & 0o777 == 0o600 and 'fixture-only' not in conf.read_text()
    assert 'proto=RSN' in conf.read_text() and 'key_mgmt=WPA-PSK' in conf.read_text()
    commit = dict(action='confirm', token=response['pending']['token'])
    api.tick()
    assert api.request(commit)[0] == 409
    associated[0] = 'Cafe'
    assert api.request({})[1]['pending']['ready']
    code, result = api.request(commit)
    assert code == 200 and result['savedWifi'] == ['Cafe']
    assert 'fixture-only' not in repr((result, capsys.readouterr(), events))
    saved = next(api.path.parent.glob('*.conf'))
    assert str(saved) in api.path.read_text() and saved.stat().st_mode & 0o777 == 0o600
    assert saved.read_text().split('psk=')[1][:64] not in json.dumps(result)
    assert api.request(join(api))[0] == 409  # never overwrite an existing secret
    use = join(api)
    del use['password']
    assert api.request(use)[0] == 200
    assert str(saved) in api.trial.read_text()


@pytest.mark.parametrize('bad', [dict(name='eth0'), dict(ssid='x\nup x'), dict(ssid='x'*33),
                                 dict(password='short'), dict(password='-long fixture\n'),
                                 dict(revision='old'), dict(confirm=1), dict(extra=True)])
def test_reject_unsafe_connection(rig, bad):
    api, live, events = rig
    assert api.request(join(api, **bad))[0] in (400, 409)
    assert not events and not list(api.root.iterdir())


def test_wifi_recovery_and_guard(rig, monkeypatch):
    api, live, events = rig
    wired = live.pop('eth0')
    assert api.request(join(api))[0] == 409 and not events
    live['eth0'] = wired
    assert api.request(join(api))[0] == 200
    api.tick()
    assert api.marker.exists() and api.path.read_text() == SAMPLE
    restarted = admin.Manager(api.path, api.root, api.inventory, api.change)
    restarted.recover()
    assert events[-1] == ('ifup', api.path, 'wlan0') and not list(api.root.iterdir())
    assert not list(api.path.parent.glob('*.conf'))

def test_prioritize_ethernet_requires_both_routes_and_verifies_metric(rig):
    api, live, events = rig
    body = dict(action='apply', tool='priority', name='wlan0', revision=admin.revision(SAMPLE), confirm=True)
    assert api.request({})[1]['profiles'][1]['priorityMetric'] == '300'
    for change in (dict(confirm=False), dict(name='eth0'), dict(metric='100'), dict(revision='stale')):
        assert api.request(dict(body, **change))[0] in (400, 409)
    assert not events
    code, response = api.request(body)
    assert code == 200 and not response['pending']['ready']
    api.tick()
    confirm = dict(action='confirm', token=response['pending']['token'])
    assert api.request(confirm)[0] == 409
    live['wlan0']['metric'] = '300'
    live['eth0']['gateway'] = ''
    assert api.request(confirm)[0] == 409
    live['eth0']['gateway'] = '10.1.1.1'
    assert api.request(confirm)[0] == 200
    assert api.path.read_text() == SAMPLE.replace('metric 100', 'metric 300')
    assert 'priorityMetric' not in api.request({})[1]['profiles'][1]


def test_queued_wifi_rechecks_guard_before_down(rig):
    api, live, events = rig
    assert api.request(join(api))[0] == 200
    live.pop('eth0')
    api.tick()
    assert [cmd[0] for cmd in events] == ['ifquery'] and not list(api.root.iterdir())

def test_runtime_wol_requires_explicit_state_and_reverts_failed_verification(rig, monkeypatch):
    api, live, events = rig
    setting = ['d']
    def run(argv, **kwargs):
        events.append(argv)
        if argv == ['/usr/sbin/ethtool', 'eth0']:
            return SimpleNamespace(stdout='  Supports Wake-on: pg\n  Wake-on: '+setting[0]+'\n  SecureOn password: hidden')
        assert argv[:-1] == ['/usr/sbin/ethtool', '-s', 'eth0', 'wol']
        assert kwargs['timeout'] <= 2 and kwargs['stderr'] == admin.subprocess.DEVNULL
        setting[0] = argv[-1]
        return SimpleNamespace(stdout='')
    monkeypatch.setattr(admin.subprocess, 'run', run)
    body = dict(action='wol', name='eth0')
    change = dict(body, enabled=True, confirm=True, expected=False)
    assert api.request(body) == (200, {'enabled': False})
    for bad in (dict(name='wlan0'), dict(enabled=1), dict(extra=1), dict(confirm=0), dict(expected=True)):
        assert api.request(dict(change, **bad))[0] in (400, 409)
    assert not any('-s' in cmd for cmd in events)
    assert api.request(change) == (200, {'enabled': True})
    assert api.request(change)[0] == 409
    setting[0] = 'pg'
    assert api.request(change)[0] == 409
    setting[0] = 'd'
    def stuck(argv, **kwargs):
        if '-s' in argv:
            events.append(argv)
            return SimpleNamespace(stdout='')
        return run(argv, **kwargs)
    monkeypatch.setattr(admin.subprocess, 'run', stuck)
    assert api.request(change) == (503, {})
    assert [cmd[-1] for cmd in events if '-s' in cmd][-2:] == ['g', 'd']

def test_no_rollback_if_trial_expired_before_being_started(rig):
    api, live, events = rig
    assert api.request(join(api))[0] == 200
    api.deadline = 0
    api.tick()
    assert [cmd[0] for cmd in events] == ['ifquery'] and not list(api.root.iterdir())


def test_failed_commit_leaves_no_saved_credentials(rig, monkeypatch):
    api, live, events = rig
    code, response = api.request(join(api))
    assert code == 200
    api.tick()
    monkeypatch.setattr(admin, 'associated', lambda *_: True)
    atomic = admin.atomic
    def fail(path, *args):
        if path == api.path:
            raise OSError('fixture')
        atomic(path, *args)
    monkeypatch.setattr(admin, 'atomic', fail)
    with pytest.raises(OSError):
        api.request(dict(action='confirm', token=response['pending']['token']))
    assert not list(api.path.parent.glob('*.conf')) and api.path.read_text() == SAMPLE


def test_reject_invalid_legacy_metric(rig):
    api, live, events = rig
    api.path.write_text(SAMPLE.replace('metric 100', 'metric other'))
    assert api.request(join(api))[0] == 400 and not events

def test_only_connected_ethernet_counts_as_a_guard(rig):
    api, live, events = rig
    live['eth0']['carrier'] = False
    assert api.request(join(api))[0] == 409 and not events


def test_guard_rechecks_card_type_at_activation(rig):
    api, live, events = rig
    assert api.request(join(api))[0] == 200
    live['wlan0'].update(kind='ethernet', metric='350')
    api.tick()
    assert [cmd[0] for cmd in events] == ['ifquery'] and not list(api.root.iterdir())


def test_wireless_ifquery_failure_or_staging_failure_leaves_no_secret(rig, monkeypatch):
    api, live, events = rig
    atomic = admin.atomic
    def fail(path, *args):
        if path == api.trial:
            raise OSError('fixture')
        atomic(path, *args)
    monkeypatch.setattr(admin, 'atomic', fail)
    assert api.request(join(api))[0] == 503
    assert not list(api.root.iterdir()) and not events
