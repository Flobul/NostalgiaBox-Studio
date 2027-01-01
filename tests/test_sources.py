"""Root policy and storage jobs. No host files, processes, sockets or volumes."""
import json
from pathlib import Path

import pytest

from maintenance import policy
from tests.test_maintenance import NFS, SMB, USB

PRIMARY = dict(id='primary', type='smb', source='//nas.lan/Main', fstab=True)
DRIVE = {k: v for k, v in USB.items() if k != 'reconnect'}
ROOT = '/media/nostalgiabox'
BASE = '/srv/nostalgiabox/sources'


def config():
    return policy.validate(dict(media_root=ROOT, sources=[PRIMARY, SMB, NFS, DRIVE]))


def test_sources_are_opt_in_exact_and_disjoint():
    assert 'sources' not in policy.validate({})
    assert config()['sources'][0] == PRIMARY
    for bad in [dict(sources=[USB]), dict(sources=[PRIMARY, dict(PRIMARY, id='b')]),
                dict(sources=[PRIMARY, SMB], mounts=[NFS]), dict(sources=[DRIVE, dict(DRIVE, id='b')]),
                dict(sources=[dict(SMB, password='anything')]), dict(sources=[dict(SMB, options='rw')]),
                dict(sources=[dict(NFS, source='nas:/bad,rw')]), dict(sources=[dict(DRIVE, id='../x')]),
                dict(sources=[dict(PRIMARY, fstab=1)]), dict(sources=[dict(PRIMARY, credentials='secret')]),
                dict(sources=[NFS], media_root='/srv/nostalgiabox'), dict(sources=[NFS], media_root=BASE+'/a'),
                dict(sources=[SMB, dict(SMB, id='two')]), dict(sources=[NFS, dict(SMB, id='tv')])]:
        with pytest.raises(policy.Error):
            policy.validate(bad)

from contextlib import contextmanager
import time
from unittest.mock import Mock

from maintenance import server, storage
from maintenance.commands import MOUNT, UMOUNT
from tests.test_maintenance_storage import row


class FakeReader:
    def __init__(self):
        self.busy = False
        self.visible = True
        self.access = True
        self.demand = 0
        self.probes = []
        self.held = False

    @contextmanager
    def hold(self, root):
        assert root == ROOT and not self.held
        policy.require(not self.busy, 'Lecteur occupé.')
        self.held = True
        try:
            yield self
        finally:
            self.held = False

    def verify(self, path, mounted):
        assert self.held
        self.probes.append((path, bool(mounted)))
        policy.require(self.visible and (not mounted or self.access), 'Lecture impossible.')


@pytest.fixture
def rig(tmp_path, monkeypatch):
    from maintenance import sources
    reader = FakeReader()
    table = []
    events = []
    cfg = config()
    def invoke(argv, *args, **kwargs):
        assert reader.held and argv[0] in (MOUNT, UMOUNT)
        events.append(argv)
        path = argv[-1]
        if argv[0] == MOUNT:
            assert not table and path.startswith(BASE + '/')
            profile = next(p for p in cfg['sources'] if path == BASE + '/' + p['id'])
            table.extend(storage.parse_mounts(row(profile).replace(policy.MEDIA_ROOT, BASE)))
        else:
            assert [r.target for r in table] == [path]
            table.clear()
    monkeypatch.setattr(storage, 'run', invoke)
    monkeypatch.setattr(storage, 'read_mounts', lambda: list(table))
    monkeypatch.setattr(storage, 'usb_device', lambda p: ('8:1', 42))
    monkeypatch.setattr(storage, 'prepare_target', Mock())
    for module in (storage, sources):
        monkeypatch.setattr(module, 'trusted_file', lambda p: p.stat() if p.parent == tmp_path else None)
        monkeypatch.setattr(module, 'trusted_dir', lambda p: None)
    fstab = Mock()
    fstab.inspect.return_value = 'demand'
    def boot():
        return sources.Sources(cfg, (123,456), reader, tmp_path/'saved', tmp_path/'published', fstab)
    manager = boot()
    ctl = server.Controller(cfg, (123,456), manager, loader=lambda: cfg)
    def send(action, ident='nas', **fields):
        body = dict(action='source_'+action, id=ident, confirm=True, **fields)
        code, reply = ctl.dispatch(body)
        if code != 202:
            return code
        for _ in range(500):
            state = ctl.status()[1]
            assert 'salon' not in json.dumps(state)
            if not state['busy']:
                return state['job']['state']
            time.sleep(.002)
        pytest.fail('worker hung')
    return Mock(**locals())


def test_exact_rpc_test_add_edit_remove_and_persistence(rig):
    r = rig
    for body in [dict(action='source_test', id='nas'),dict(action='source_adopt', id='primary',confirm=1),
                 dict(action='source_test', id='other', confirm=True), dict(action='mount', id='nas',confirm=True),
                 dict(action='source_add', id='nas',confirm=True,label='x',mode='auto'),
                 dict(action='source_edit',id='nas',confirm=True,label='../bad',mode='manual'),
                 *[dict(action='source_test',id='nas',confirm=True,**{k:'x'})
                   for k in ('credentials','command','source','target','options','password','uuid')]]:
        assert r.ctl.dispatch(body)[0] in (400,403)
    assert r.send('add', label='Films', mode='manual') == 'failed'  # no successful test
    assert not r.events
    assert r.send('test') == 'done'
    assert [v[0] for v in r.events] == [MOUNT, UMOUNT]
    assert r.reader.probes == [(BASE+'/nas', True), (BASE+'/nas', False)]
    assert r.send('add', label='Films', mode='manual') == 'done'
    assert r.send('mount') == 'done'
    assert r.send('remove') == 'failed' and len(r.table) == 1
    assert r.send('edit', label='Cinéma', mode='startup') == 'done'
    item = r.boot().list()[1]
    assert item['mode']=='startup' and item['label']=='Cinéma' and item['managed']
    assert (r.tmp_path/'saved').stat().st_mode & 0o777 == 0o600
    assert json.loads((r.tmp_path/'published').read_text()) == ['nas']
    assert r.send('unmount') == 'done'
    assert r.send('remove') == 'done'
    assert not r.boot().list()[1]['managed'] and not r.table
    assert r.send('mount') == 'failed'
    assert r.send('add', label='Films', mode='manual') == 'failed'  # no replay


def primary_rows(flags='rw'):
    return storage.parse_mounts(f'10 1 0:7 / {ROOT} rw - autofs systemd-1 rw\n'
                                f'11 10 0:9 / {ROOT} {flags} - cifs //nas.lan/Main rw\n')


def test_adoption_is_confirmation_only_no_mount_no_fstab_write(rig):
    r = rig
    r.table.extend(primary_rows())
    assert r.send('mount', 'primary') == 'failed'
    assert r.send('test', 'primary') == 'failed'
    assert r.send('adopt', 'nas') == 'failed'
    r.reader.busy = True
    assert r.send('adopt', 'primary') == 'failed'
    r.reader.busy = False
    r.reader.visible = False
    assert r.send('adopt', 'primary') == 'failed'
    r.reader.visible = True
    assert r.send('adopt', 'primary') == 'done'
    status = r.boot().list()[0]
    assert status['target'] == ROOT and status['managed'] and status['mode']=='demand'
    assert status['host_ro'] is False
    assert r.send('edit','primary',mode='manual',label='Test') == 'failed'
    assert r.send('adopt','primary') == 'failed'
    assert r.send('remove','primary') == 'done'  # give management back, not a volume operation
    assert not r.events and r.table == primary_rows()
    r.fstab.switch.assert_not_called()


@pytest.mark.parametrize('ident', ['tv', 'films', 'nas'])
def test_test_is_reversible_and_never_accepted_on_failure(rig, ident):
    r = rig
    r.reader.busy = True
    assert r.send('test', ident) == 'failed' and not r.events
    r.reader.busy = False
    r.reader.access = False
    assert r.send('test', ident) == 'failed' and not r.table
    assert r.send('add', ident, mode='manual', label='Media') == 'failed'
    r.reader.access = True
    assert r.send('test', ident) == 'done' and not r.table
    assert r.send('add', ident, mode='manual', label='Media') == 'done'
    r.reader.visible = False
    assert r.send('mount', ident) == 'failed'
    assert not r.table  # roll back only the mount we created


def test_modes_wait_for_idle_explicit_scan_and_never_loop(rig):
    r = rig
    assert r.send('test', 'tv') == 'done'
    assert r.send('add', 'tv', mode='demand', label='Series') == 'done'
    r.ctl.tick()
    assert not r.table
    r.reader.demand = 1
    r.reader.busy = True
    r.ctl.tick()
    assert not r.table
    r.reader.busy = False
    r.ctl.tick()
    assert len(r.table) == 1
    assert r.send('unmount', 'tv') == 'done'
    r.ctl.tick()
    assert not r.table
    assert r.send('edit', 'tv', mode='startup', label='Series') == 'done'
    r.ctl.tick()
    assert not r.table
    restarted = r.boot()
    restarted.auto()
    assert len(r.table) == 1
    assert r.send('unmount', 'tv') == 'done'
    restarted.auto()
    assert not r.table
    r.cfg['sources'][2] = dict(NFS, source='nas.lan:/other')
    assert not r.boot().list()[2]['managed']


def test_fstab_unique_generated_units_only_never_executes_an_option(monkeypatch):
    from maintenance import fstab
    rules = fstab.Fstab()
    entry = '//nas.lan/Main ' + ROOT + ' cifs ro,nodev,nosuid,noexec,x-systemd.automount,credentials=/private 0 0'
    table = primary_rows('ro,nodev,nosuid,noexec')
    monkeypatch.setattr(fstab, 'trusted_dir', lambda path: None)
    monkeypatch.setattr(fstab, '_entries', lambda: [entry.split()])
    monkeypatch.setattr(storage, 'read_mounts', lambda: list(table))
    commands = []
    def run_fake(args, *rest, **kwargs):
        assert args[0] == '/usr/bin/systemctl' and '/private' not in str(args)
        assert kwargs['timeout'] <= 60
        if 'show' in args:
            unit = args[-1]
            return (f'SourcePath=/etc/fstab\nFragmentPath=/run/systemd/generator/{unit}\n'
                    f'Where={ROOT}\nWhat=//nas.lan/Main\nDropInPaths=\nNeedDaemonReload=no\n'
                    'ForceUnmount=no\nLazyUnmount=no\nRequiredBy=\nBoundBy=\nConsistsOf=\nPropagatesStopTo=\n')
        commands.append(args)
        table.clear()
    monkeypatch.setattr(fstab, 'run', run_fake)
    assert rules.inspect(PRIMARY, ROOT, table) == 'demand'
    assert not commands
    for bad in [[], [entry,entry], [entry.replace('nas.lan','other')], [entry.replace('cifs','ext4')],
                [entry.replace('x-systemd.automount','defaults')]]:
        with monkeypatch.context() as mp:
            mp.setattr(fstab, '_entries', lambda:[s.split() for s in bad])
            with pytest.raises(policy.Error):
                rules.switch(PRIMARY,ROOT,False)
    for key in ['RequiredBy=nostalgiabox.service', 'DropInPaths=/opt/x', 'LazyUnmount=yes',
                'ForceUnmount=yes', 'NeedDaemonReload=yes', 'Where=/etc', 'What=//foreign/x']:
        with monkeypatch.context() as mp:
            prop = key.split('=')[0] + '='
            mp.setattr(fstab, 'run', lambda *args,**kw: run_fake(*args,**kw).replace(prop, key))
            with pytest.raises(policy.Error):
                rules.switch(PRIMARY, ROOT, False)
    assert not commands
    rules.switch(PRIMARY,ROOT,False)
    assert len(commands) == 1 and 'stop' in commands[0]
    assert set(commands[0][-2:]) == {'media-nostalgiabox.mount','media-nostalgiabox.automount'}
    table.extend(primary_rows()[:1])
    rules.switch(PRIMARY,ROOT,True)
    assert 'start' in commands[1] and 'media-nostalgiabox.mount' in commands[1]
    monkeypatch.setattr(fstab, '_entries', lambda:[entry.replace('ro,','rw,').split()])
    with pytest.raises(policy.Error):
        rules.switch(PRIMARY,ROOT,True)
    assert len(commands) == 2


def test_deny_shadowed_or_foreign_targets_before_access(rig):
    r = rig
    for path in (BASE, '/srv/nostalgiabox', BASE+'/nas/nested'):
        r.table[:] = storage.parse_mounts(f'77 1 0:7 / {path} rw - cifs //unexpected/share rw')
        assert r.send('test') == 'failed' and not r.events
        storage.prepare_target.assert_not_called()


def test_reader_lock_identity_ro_probe_and_unmount_visibility(tmp_path, monkeypatch):
    from maintenance import reader
    from nostalgiabox import source_access
    lock = tmp_path/'gate'
    monkeypatch.setattr(source_access, 'GATE', lock)
    client = reader.Reader(321, lock)
    called = []
    def rpc(body):
        assert source_access.locked()
        called.append(body)
        return 234, dict(root=ROOT, demand=2, extra=True)
    monkeypatch.setattr(client, '_rpc', rpc)
    monkeypatch.setattr(reader, 'trusted_dir', lambda path: None)
    table = primary_rows('rw')
    monkeypatch.setattr(reader, 'mounts', lambda pid: list(table))
    with client.hold(ROOT) as guard:
        host = table[-1]
        with pytest.raises(policy.Error):
            guard.verify(ROOT, host)
        table[-1] = host._replace(flags={'ro'}, source='//other/vol')
        with pytest.raises(policy.Error):
            guard.verify(ROOT, host)
        table[-1] = host._replace(flags={'ro'})
        guard.verify(ROOT, host)
        assert called.count({'probe':ROOT}) == 1
        with pytest.raises(policy.Error):
            guard.verify(ROOT, None)
        table.clear()
        guard.verify(ROOT, None)
        guard.changed = True
    assert not source_access.locked() and called[-1] == {'refresh': True}
    with pytest.raises(policy.Error), client.hold('/media/wrong'):
        pytest.fail('root mismatch')
    assert not source_access.locked()


def test_player_stays_in_standby_and_refuses_scans_during_maintenance(tmp_path, monkeypatch):
    from nostalgiabox import source_access
    from nostalgiabox.actions import Action
    from tests.test_studio import setup_studio
    from tests.test_app import send
    app, _, clock = setup_studio(tmp_path, monkeypatch)
    local = app.local
    monkeypatch.setattr(source_access, 'locked', lambda:True)
    try:
        assert local.request('storage', {})[0] == 409
        send(app, Action.POWER)
        assert local.request('storage', {})[1]['root'] == str(tmp_path)
        marker=local.folder/'standby.once'
        assert local.request('storage', {'standby_once':1})[0] == 400
        assert local.request('storage', {'standby_once':True})[0] == 200
        import json
        assert json.loads(marker.read_text()) == {k:local.state()[k] for k in ('channel','volume','muted')}
        assert local.request('storage', {'standby_once':True})[0] == 409
        marker.unlink()
        assert local.request('storage', {'probe':'/etc'})[0] == 400
        assert local.request('storage', {'probe':str(tmp_path/'../escape')})[0] == 400
        assert local.request('rescan', {})[0] == 409
        local.features['auto_scan'] = True
        clock.advance(80)
        local.studio.poll()
        assert not local.studio.scanning
        send(app, Action.POWER)
        assert app.standby
        local.studio.scanning = True
        assert local.request('storage', {})[0] == 409
        local.studio.scanning = False
        monkeypatch.setattr(source_access, 'locked', lambda:False)
        assert local.request('storage', {})[0] == 409
        send(app, Action.POWER)
        assert not app.standby
    finally:
        app.shutdown()


def test_extra_mount_has_independent_paths_selection_and_offline_index(tmp_path, monkeypatch):
    from nostalgiabox import source_access, station_info
    from nostalgiabox.actions import Action
    from tests.test_app import send
    from tests.test_studio import setup_studio, edit
    from nostalgiabox.studio import catalogue
    from tests.helpers import make_show
    root = tmp_path/'main'
    root.mkdir()
    extra = tmp_path/'extra'
    (extra/'nas').mkdir(parents=True)
    make_show(extra/'nas','dragon',2)
    app, player, clock = setup_studio(root,monkeypatch)
    try:
        send(app, Action.POWER)
        local = app.local
        original = local.studio.view()['library']['dragon']
        monkeypatch.setattr(source_access, 'BASE', extra)
        manifest = tmp_path/'published'
        monkeypatch.setattr(source_access, 'PUBLISHED', manifest)
        manifest.write_text('["nas"]')
        monkeypatch.setenv('NBX_STORAGE','1')
        monkeypatch.setenv('NBX_REQUIRE_MOUNT','1')
        rows = [f'1 2 0:7 / {root} ro - cifs //private/main rw',
                f'2 1 0:9 / {extra}/nas ro,nosuid,nodev,noexec - cifs //private/share ro']
        read = station_info._text
        monkeypatch.setattr(station_info,'_text',lambda path:'\n'.join(rows) if path=='/proc/self/mountinfo' else read(path))
        def rescan():
            clock.advance(16)
            assert local.request('rescan',{})[0] == 200
            local.studio.future.result(timeout=3)
            local.studio.poll()
            return local.studio.view()
        view = rescan()
        assert view['library']['dragon'] == original and local.studio.demand == 1
        assert '@nas/dragon' in view['directories']
        assert len(local.request('information',{})[1]['media_mounts']) == 2
        other = view['library']['@nas']
        assert len(other) == 2 and other[0]['title'].startswith('dragon/')
        assert not {v['id'] for v in original} & {v['id'] for v in other}
        opts = edit(app)
        opts['channels'][0].update(folder='@nas/dragon', selection=[other[0]['id']])
        assert local.request('update',opts)[0] == 200
        assert app.lineup.current.episodes[0].is_relative_to(extra/'nas')
        assert not (root/'@nas').exists() and not (root/'nas').exists()
        rows[0] = f'1 2 0:7 / {root} rw - autofs systemd-1 rw'
        assert 'dragon' not in catalogue(root)  # no access to dormant primary
        assert rescan()['library']['dragon'] == original
        rows[1] = rows[1].replace('ro,nosuid','rw,nosuid')
        assert '@nas' not in catalogue(root)
        assert rescan()['library']['@nas'] == other
    finally:
        app.shutdown()


def test_service_selects_sources_and_starts_watcher_only_on_opt_in(monkeypatch):
    manager = Mock()
    factory = Mock(return_value=manager)
    reader = Mock()
    monkeypatch.setattr(server.sources, 'Sources', factory)
    monkeypatch.setattr(server, 'Reader', lambda uid: reader if uid == 123 else None)
    cfg = config()
    assert server.storage_backend(cfg, (123,456)) == (manager, True)
    factory.assert_called_once_with(cfg, (123,456), reader)
    legacy = Mock(auto_flags={})
    monkeypatch.setattr(server, 'Storage', Mock(return_value=legacy))
    assert server.storage_backend(policy.validate({}), (123,456)) == (legacy, False)


def test_host_rw_never_switched_and_no_implicit_adoption(rig):
    r = rig
    r.table.extend(primary_rows())
    assert r.send('adopt', 'primary') == 'done'
    assert r.boot().list()[0]['switchable'] is False
    assert r.send('unmount', 'primary') == 'failed'
    r.fstab.switch.assert_not_called()


def test_unmount_must_check_player_identity_before_stopping(rig):
    r = rig
    assert r.send('test') == 'done'
    assert r.send('add', mode='manual', label='Media') == 'done'
    assert r.send('mount') == 'done'
    r.reader.visible = False
    assert r.send('unmount') == 'failed' and len(r.table) == 1
    r.reader.visible = True
    r.reader.busy = True
    assert r.send('unmount') == 'failed' and len(r.table) == 1


def legacy_backend(rig, monkeypatch, profile):
    class LegacyReader(FakeReader):
        def hold(self, root, *, extra):
            assert not extra
            return super().hold(root)

    reader = LegacyReader()
    monkeypatch.setattr(server, 'Reader', lambda uid: reader)
    monkeypatch.setattr(server, 'Fstab', lambda: rig.fstab)
    legacy, _ = server.storage_backend(policy.validate(dict(media_root=ROOT, mounts=[profile])), (123, 456))
    return legacy, reader


def test_legacy_backend_uses_interlock_too(rig, monkeypatch):
    r = rig
    legacy, legacy_reader = legacy_backend(r, monkeypatch, SMB)
    legacy_reader.busy = True
    with pytest.raises(policy.Error):
        legacy.change('mount', SMB)
    storage.prepare_target.assert_not_called()
    monkeypatch.setattr(storage, 'run', lambda *args,**kw:r.table.extend(storage.parse_mounts(row(SMB).replace(policy.MEDIA_ROOT, ROOT))))
    legacy_reader.busy = False
    assert legacy.change('mount', SMB)['message']=='Montage vérifié.'
    assert legacy_reader.probes == [(ROOT+'/nas', True)]
    legacy_reader.busy = True
    with pytest.raises(policy.Error):
        legacy.change('unmount', SMB)
    assert len(r.table)==1


@pytest.mark.parametrize('demand', [True, False])
def test_approved_fstab_can_switch_without_saving_a_preference(rig, monkeypatch, tmp_path, demand):
    from maintenance import fstab
    r = rig
    r.manager.fstab = fstab.Fstab()
    entry = ['//nas.lan/Main', ROOT, 'cifs', 'ro,nodev,nosuid,noexec,noauto,nofail']
    if demand:
        entry[3] += ',x-systemd.automount'
        r.table.extend(primary_rows()[:1])
    monkeypatch.setattr(fstab, '_entries', lambda: [entry])
    monkeypatch.setattr(fstab, 'trusted_dir', lambda path: None)
    monkeypatch.setattr(fstab, '_checked', Mock())
    def run(args, *rest, **kwargs):
        assert r.reader.held
        r.events.append(args)
        assert args[5:] == ['media-nostalgiabox.mount'] + (['media-nostalgiabox.automount'] if demand else [])
        if args[4] == 'start':
            r.table[:] = primary_rows('ro,nodev,nosuid,noexec')[0 if demand else 1:]
        else:
            assert args[4] == 'stop'
            r.table.clear()
    monkeypatch.setattr(fstab, 'run', run)
    def empty(path):
        assert not r.table and str(path) == ROOT  # no touch of dormant automount
        return iter(())
    monkeypatch.setattr(Path, 'iterdir', empty)
    assert r.manager.list()[0]['switchable'] and r.manager.list()[0]['direct']
    for params in [dict(confirm=False), dict(confirm=True, target='/etc'), dict(confirm=True, force=True)]:
        assert r.ctl.dispatch(dict(action='source_mount', id='primary', **params))[0] == 400
    r.reader.busy = True
    assert r.send('mount', 'primary') == 'failed' and not r.events
    r.reader.busy = False
    assert r.send('mount', 'primary') == 'done'
    assert r.manager.list()[0]['mounted'] and not r.manager.list()[0]['managed']
    assert r.reader.probes[-1] == (ROOT, True)
    r.reader.visible = False
    assert r.send('unmount', 'primary') == 'failed' and len(r.events) == 1
    r.reader.visible = True
    assert r.send('unmount', 'primary') == 'done'
    assert not r.table and r.reader.probes[-1] == (ROOT, False)
    assert not (tmp_path/'saved').exists()
    assert r.send('mount', 'primary') == 'done'
    assert [cmd[4] for cmd in r.events] == ['start', 'stop', 'start']


def test_replaced_source_after_player_probe_is_not_unmounted(rig, monkeypatch):
    r = rig
    r.fstab.switchable.return_value = True
    r.table.extend(primary_rows('ro,nodev,nosuid,noexec'))
    def replace(path, host):
        r.table[-1] = host._replace(ident='777')
    monkeypatch.setattr(r.reader, 'verify', replace)
    assert r.send('unmount', 'primary') == 'failed'
    r.fstab.switch.assert_not_called()


def test_fstab_refuses_nested_mount_appearing_while_checking_units(rig, monkeypatch):
    from maintenance import fstab
    rules = fstab.Fstab()
    entry = ['//nas.lan/Main', ROOT, 'cifs', 'ro,nodev,nosuid,noexec,x-systemd.automount']
    rig.table.extend(primary_rows('ro,nodev,nosuid,noexec'))
    monkeypatch.setattr(fstab, '_entries', lambda: [entry])
    monkeypatch.setattr(fstab, 'trusted_dir', lambda path: None)
    def add_nested(unit, profile, path):
        rig.table.append(rig.table[-1]._replace(target=path+'/other'))
    monkeypatch.setattr(fstab, '_checked', add_nested)
    command = Mock()
    monkeypatch.setattr(fstab, 'run', command)
    with pytest.raises(policy.Error):
        rules.switch(PRIMARY, ROOT, False)
    command.assert_not_called()


def test_usb_attach_verifies_live_read_before_manual_enrolment(rig):
    r = rig
    key = DRIVE['id']
    for params in [dict(confirm=False), dict(confirm=True, uuid=DRIVE['uuid']), dict(confirm=True, mode='startup')]:
        assert r.ctl.dispatch(dict(action='source_attach', id=key, **params))[0] == 400
    assert r.manager.list()[-1]['direct'] and not r.manager.list()[1]['direct']
    assert r.send('attach', 'nas') == 'failed'
    assert r.send('attach', 'primary') == 'failed'
    assert not r.events
    r.reader.access = False
    assert r.send('attach', key) == 'failed'
    assert [cmd[0] for cmd in r.events] == [MOUNT, UMOUNT]
    assert not r.table and not r.manager.list()[-1]['managed']
    r.reader.access = True
    assert r.send('attach', key) == 'done'
    assert json.loads((r.tmp_path/'published').read_text()) == [key]
    item = r.boot().list()[-1]
    assert item['mounted'] and item['managed'] and item['mode'] == 'manual'
    assert r.send('attach', key) == 'failed'
    assert r.send('unmount', key) == 'done'
    assert r.send('mount', key) == 'done'
    assert [cmd[0] for cmd in r.events] == [MOUNT, UMOUNT, MOUNT, UMOUNT, MOUNT]


def test_approved_unmanaged_usb_unmount_requires_matching_device_and_reader(rig, monkeypatch):
    r = rig
    r.table.extend(storage.parse_mounts(row(DRIVE).replace(policy.MEDIA_ROOT, BASE)))
    key = DRIVE['id']
    with monkeypatch.context() as mp:
        mp.setattr(storage, 'usb_device', lambda p: ('8:42', 42))
        assert r.send('unmount', key) == 'failed'
    r.reader.visible = False
    assert r.send('unmount', key) == 'failed' and not r.events
    r.reader.visible = True
    assert r.send('unmount', key) == 'done'
    assert not r.table and not (r.tmp_path/'saved').exists()


def test_legacy_rejects_fstab_and_checks_live_reader_before_unmount(rig, monkeypatch):
    r = rig
    legacy, reader = legacy_backend(r, monkeypatch, USB)
    r.table.extend(storage.parse_mounts(row(USB).replace(policy.MEDIA_ROOT, ROOT)))
    cmd = Mock(side_effect=lambda *a, **k: r.table.clear())
    monkeypatch.setattr(storage, 'run', cmd)
    r.fstab.independent.side_effect = policy.Error('Conflit')
    assert legacy.list()[0]['conflict']
    with pytest.raises(policy.Error):
        legacy.change('unmount', USB)
    r.fstab.independent.side_effect = None
    reader.visible = False
    with pytest.raises(policy.Error):
        legacy.change('unmount', USB)
    cmd.assert_not_called()
    reader.visible = True
    legacy.change('unmount', USB)
    assert reader.probes[-2:] == [(ROOT+'/films', True), (ROOT+'/films', False)]
    assert not r.table and cmd.call_count == 1


def test_legacy_reader_rejection_reverts_only_its_own_mount(rig, monkeypatch):
    r = rig
    legacy, reader = legacy_backend(r, monkeypatch, USB)
    reader.access = False
    def run(args, *rest, **kwargs):
        assert reader.held
        r.events.append(args[0])
        if args[0] == MOUNT:
            r.table.extend(storage.parse_mounts(row(USB).replace(policy.MEDIA_ROOT, ROOT)))
        else:
            r.table.clear()
    monkeypatch.setattr(storage, 'run', run)
    with pytest.raises(policy.Error):
        legacy.change('mount', USB)
    assert r.events == [MOUNT, UMOUNT] and not r.table
    def replace(path, host):
        r.table[-1] = host._replace(ident='451')
        raise policy.Error('Remplacé')
    monkeypatch.setattr(reader, 'verify', replace)
    with pytest.raises(policy.Error):
        legacy.change('mount', USB)
    assert r.events == [MOUNT, UMOUNT, MOUNT] and r.table[-1].ident == '451'


def test_disconnected_but_known_usb_can_be_detached_without_reading_it(rig, monkeypatch):
    r = rig
    key = DRIVE['id']
    assert r.send('attach', key) == 'done'
    monkeypatch.setattr(storage, 'usb_device', lambda p: None)
    assert r.manager.list()[-1]['stale']
    verify = Mock()
    monkeypatch.setattr(r.reader, 'verify', verify)
    mounted = r.table[0]
    assert r.send('unmount', key) == 'done' and not r.table
    verify.assert_any_call(BASE+'/'+key, mounted, probe=False)
    verify.assert_called_with(BASE+'/'+key, None)


def test_system_disk_mounted_twice_and_bound_subfolder_are_not_eligible(rig, monkeypatch):
    r = rig
    media = storage.parse_mounts(row(DRIVE).replace(policy.MEDIA_ROOT, BASE))[0]
    r.table[:] = [media, media._replace(target='/', ident='1')]
    assert r.manager.list()[-1]['conflict']
    assert r.send('unmount', DRIVE['id']) == 'failed' and not r.events
    from maintenance import fstab
    volume = primary_rows('ro,nodev,nosuid,noexec')[-1]
    with monkeypatch.context() as mp:
        mp.setattr(fstab, '_entries', lambda: [[PRIMARY['source'], ROOT, 'cifs', 'noauto,ro,nodev,nosuid,noexec']])
        with pytest.raises(policy.Error):
            fstab.Fstab().inspect(PRIMARY, ROOT, [volume._replace(root='/other')])


def test_usb_reconnect_once_per_insertion_only_when_idle(rig, monkeypatch):
    r, key = rig, DRIVE['id']
    assert r.send('edit', 'tv', mode='insert', label='Media') == 400
    assert r.send('attach', key) == 'done'
    assert r.send('edit', key, mode='insert', label='Media') == 'done'
    assert r.send('unmount', key) == 'done'
    r.ctl.tick()
    assert not r.table  # manual unmount respected
    monkeypatch.setattr(storage, 'usb_device', lambda p: None)
    r.ctl.tick()
    r.reader.busy = True
    monkeypatch.setattr(storage, 'usb_device', lambda p: ('8:1', 43))
    r.ctl.tick()
    assert not r.table
    r.reader.busy = False
    r.ctl.tick()
    assert len(r.table) == 1
    r.reader.access = False
    monkeypatch.setattr(storage, 'usb_device', lambda p: None)
    r.ctl.tick()
    assert len(r.table) == 1  # never evict a stale mount automatically
    assert r.events[-1][0] == MOUNT