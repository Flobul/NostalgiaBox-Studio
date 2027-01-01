import json
from types import SimpleNamespace
import pytest


def test_sampling_resets_and_no_titles_in_export(tmp_path):
    from nbx_health import Health
    proc = tmp_path / 'proc'; (proc/'net').mkdir(parents=True)
    now = [1]
    h = Health(proc, lambda: now[0])
    def sample(cpu, idle, rx):
        (proc/'stat').write_text(f'cpu  {cpu} 0 0 {idle} 0 0 0 0 0 0\nbtime 1700000000\n')
        (proc/'net/dev').write_text(f'eth7: {rx} 0 0 0 0 0 0 0 400 0\n')
        return h.sample(dict(ram=100,available=40,total=10,free=2,temperature=41,board='private'))
    assert sample(100,50,45)['cpu'] is None
    now[0]+=5
    current=sample(125,125,1045)
    assert current['cpu']==25 and current['interfaces']=={'eth7':[200,0]}
    assert current['memory']==60 and current['disk']==80 and current['boot']==1700000000
    assert 'private' not in json.dumps(current)
    now[0]+=5
    reset=sample(40,0,10)
    assert reset['cpu'] is None and not reset['interfaces']
    assert Health(tmp_path).sample({})['cpu'] is None


def test_maintenance_minimises_journal_and_devices(monkeypatch, tmp_path):
    from maintenance import care
    def run(argv, *args, **kwargs):
        if 'journalctl' in argv[0]:
            value = dict(_SYSTEMD_UNIT='nbxweb.service', PRIORITY='3', __REALTIME_TIMESTAMP='1700000000000000', MESSAGE='Bearer secret /home/private')
        elif 'smartctl' in argv[0]:
            value = dict(serial_number='private', smart_status={'passed':True},temperature={'current':37})
        else:
            raise AssertionError(argv)
        return SimpleNamespace(returncode=0,stdout=json.dumps(value).encode())
    monkeypatch.setattr(care.subprocess,'run',run)
    assert care.journal('nbxweb',4)==[dict(unit='nbxweb',priority=3,time=1700000000)]
    assert care.journal('nostalgiabox',4)==[]
    assert care.smart('sda')=={'passed':True,'temperature':37}
    with pytest.raises(ValueError):
        care.smart('../../dev/sda')
    with pytest.raises(ValueError):
        care.journal('ssh',3)


def test_no_unapproved_or_busy_restart(monkeypatch):
    from maintenance import care
    import threading
    api = SimpleNamespace(busy=False,pending=None,lock=threading.Lock())
    monkeypatch.delenv('NBX_SERVICE_RESTART',raising=False)
    body=dict(action='care',op='restart',unit='nbxweb',confirm=True)
    assert care.dispatch(api,body)[0]==403
    monkeypatch.setenv('NBX_SERVICE_RESTART','1')
    for unit in ('ssh','dbus','nbxweb.service','../../nbxweb',None):
        assert care.dispatch(api,dict(body,unit=unit))[0]==400
    assert care.dispatch(api,dict(body,confirm=1))[0]==400
    from maintenance.server import Controller
    from maintenance.policy import validate
    ctl=Controller(validate({}),(1001,1001),None)
    monkeypatch.setattr(care,'overview',lambda:{'disks':[], 'services':{}})
    assert ctl.dispatch(dict(action='care',op='overview')) == (200,{'disks':[], 'services':{}})
    api.busy=True
    assert care.dispatch(api,body)[0]==409


def test_network_rollback_guard_cannot_be_restarted_from_ui(monkeypatch):
    from maintenance import care
    monkeypatch.setenv('NBX_SERVICE_RESTART', '1')
    api=SimpleNamespace(busy=True, pending=None, lock=__import__('threading').Lock())
    body=dict(action='care',op='restart',unit='nbx-net-admin',confirm=True)
    assert care.dispatch(api,body)[0] == 403


def test_smart_unavailable_is_distinct_from_failed_health(monkeypatch):
    from maintenance import care
    def missing(*args, **kwargs):
        raise FileNotFoundError()
    monkeypatch.setattr(care, '_call', missing)
    assert care.smart('sda')['reason'] == 'missing'
    monkeypatch.setattr(care, '_call', lambda *args, **kwargs: '{}')
    assert care.smart('sda')['reason'] == 'unavailable'
    monkeypatch.setattr(care, '_call', lambda *args, **kwargs: '{"smart_status":{"passed":false}}')
    assert care.smart('sda') == dict(passed=False, temperature=None)
