"""Release verification and activation, offline; never run a service or touch a host checkout."""
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
from unittest.mock import Mock, patch

import pytest

from maintenance import updates
from maintenance.policy import Error

PROFILE = dict(id='studio', repo='https://github.com/example/Studio.git',
               path='/opt/nostalgiabox', branch='studio')
RELEASE = 'https://github.com/example/Studio/releases/'


def metadata(payload=b'payload'):
    asset = dict(id=14, name='studio.bundle', size=len(payload), state='uploaded',
                 digest='sha256:' + hashlib.sha256(payload).hexdigest(),
                 browser_download_url=RELEASE + 'download/v1.5.0/studio.bundle')
    return dict(id=2, tag_name='v1.5.0', html_url=RELEASE + 'tag/v1.5.0',
                draft=False, prerelease=False, assets=[asset])


def test_scope_and_stable_manifest():
    from maintenance import release
    assert release.repository(PROFILE) == 'example/Studio'
    for repo in ('http://github.com/a/b', 'https://github.com.evil/a/b',
                 'https://github.com/a/b/c', 'https://github.com/a/b?url=x'):
        assert not release.repository(dict(PROFILE, repo=repo))
    assert not release.repository(dict(PROFILE, path='/opt/unrelated'))
    plan = release.manifest('example/Studio', metadata())
    assert plan['tag'] == 'v1.5.0' and plan['sha256'] == hashlib.sha256(b'payload').hexdigest()
    asset = metadata()['assets'][0]
    for change in (dict(prerelease=True), dict(draft=True), dict(prerelease=0),
                   dict(tag_name='v1.5.0-rc1', html_url=RELEASE+'tag/v1.5.0-rc1'),
                   dict(html_url='https://github.com/else/Studio/releases/tag/v1.5.0'),
                   dict(assets=[]), dict(assets=[asset, asset]),
                   *[dict(assets=[dict(asset, **kwargs)]) for kwargs in (
                       dict(size=2**31), dict(digest=None), dict(digest='sha256:123'),
                       dict(browser_download_url='https://evil/download'),
                       dict(browser_download_url=RELEASE+'download/v1.4.0/studio.bundle'))]):
        with pytest.raises(Error):
            release.manifest('example/Studio', dict(metadata(), **change))


def test_exact_https_endpoints_size_and_checksum(monkeypatch, tmp_path):
    from maintenance import release
    calls = []
    responses = {}

    def connect(host, timeout):
        conn = Mock()
        def request(method, path, headers):
            calls.append((host, path))
            status, body, location = responses[host, path]
            response = io.BytesIO(body)
            response.status = status
            response.getheader = lambda key: location if key == 'Location' else None
            conn.getresponse.return_value = response
        conn.request = request
        return conn

    monkeypatch.setattr('http.client.HTTPSConnection', connect)
    api = ('api.github.com', '/repos/example/Studio/releases/latest')
    url = ('github.com', '/example/Studio/releases/download/v1.5.0/studio.bundle')
    cdn = ('release-assets.githubusercontent.com', '/github-production-release-asset/a?test=1')
    responses[api] = 200, json.dumps(metadata()).encode(), None
    responses[url] = 302, b'', 'https://' + ''.join(cdn)
    responses[cdn] = 200, b'payload', None
    monkeypatch.setattr(release, 'RUNTIME', tmp_path)
    monkeypatch.setattr(release, 'trusted_dir', lambda path: None)
    plan = release.latest('example/Studio')
    with release.bundle(plan) as path:
        assert path.read_bytes() == b'payload' and not path.stat().st_mode & 0o022
    assert calls == [api, url, cdn] and not list(tmp_path.iterdir())
    for response in [(200, b'tamper!', None), (200, b'payload!', None), (200, b'pay', None),
                     (302, b'', 'https://evil.invalid/path'), (302, b'', 'http://' + ''.join(cdn)),
                     (302, b'', 'https://***@evil.invalid/path')]:
        responses[url] = response
        with pytest.raises(Error):
            with release.bundle(plan):
                pytest.fail('unverified bundle')
        assert not list(tmp_path.iterdir())
    responses[api] = 301, b'', 'https://api.github.com/repos/other/Studio/releases/latest'
    with pytest.raises(Error):
        release.latest('example/Studio')


@pytest.fixture
def clone(tmp_path, monkeypatch):
    from maintenance import release
    if not os.geteuid() or not shutil.which('git'):
        pytest.skip('Unprivileged Git required')
    root = tmp_path.resolve()
    remote, local = root/'remote', root/'local'
    profile = dict(PROFILE, path=str(local))
    actor = os.getuid(), os.getgid()
    env = dict(PATH=os.defpath, HOME=str(root), GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               LC_ALL='C', GIT_ALLOW_PROTOCOL='file', GIT_AUTHOR_NAME='Fixture',
               GIT_COMMITTER_NAME='Fixture', GIT_AUTHOR_EMAIL='test@example.org',
               GIT_COMMITTER_EMAIL='test@example.org')

    def git(*args):
        return subprocess.run([shutil.which('git'), *args], cwd=root, env=env, text=True,
                              capture_output=True, check=True, timeout=5).stdout.rstrip('\n')

    def advance(version, parent=None):
        package = remote/'nostalgiabox'
        package.mkdir(exist_ok=True)
        (package/'__init__.py').write_text(f'__version__ = "{version}"\n')
        git('-C', remote, 'add', '--', 'nostalgiabox')
        tree = git('-C', remote, 'write-tree')
        sha = git('-C', remote, 'commit-tree', tree, '-m', version, *(['-p', parent] if parent else []))
        git('-C', remote, 'update-ref', 'refs/heads/studio', sha)
        return sha

    def transport(argv, label, *, player, **kwargs):
        assert player == actor and argv[0] == '/usr/bin/git' and 'core.hooksPath=/dev/null' in argv
        args = [str(remote) if x == profile['repo'] else x for x in argv[1:]]
        try:
            return git(*args)
        except subprocess.CalledProcessError:
            raise Error(label) from None

    git('init', '-q', '--template=', '-b', 'studio', remote)
    initial = advance('1.4.0')
    git('clone', '--no-hardlinks', '-q', remote, local)
    target = advance('1.5.0', initial)
    git('-C', remote, 'tag', '-a', 'v1.5.0', '-m', 'stable', target)
    git('-C', remote, 'bundle', 'create', root/'studio.bundle', 'refs/heads/studio')
    payload = (root/'studio.bundle').read_bytes()
    data = metadata(payload)

    def download(host, path, output, limit, **kwargs):
        contents = json.dumps(data).encode() if host == 'api.github.com' else payload
        output.write(contents)
        return hashlib.sha256(contents).hexdigest()

    monkeypatch.setattr(updates, 'run', transport)
    monkeypatch.setattr(updates, 'trusted_dir', lambda path: None)
    monkeypatch.setattr(release, 'trusted_dir', lambda path: None)
    monkeypatch.setattr(release, 'RUNTIME', root)
    monkeypatch.setattr(release, 'APP', str(local))
    monkeypatch.setattr(release, '_get', download)
    from types import SimpleNamespace
    return SimpleNamespace(**locals())


def test_preview_verifies_tag_bundle_and_history_without_checkout(clone):
    c = clone
    plan = updates.release_preview(c.profile, c.actor)
    assert (plan['target'], plan['current'], plan['count']) == (c.target, c.initial, 1)
    assert (plan['tag'], plan['sha256']) == ('v1.5.0', hashlib.sha256(c.payload).hexdigest())
    assert c.git('-C', c.local, 'rev-parse', 'HEAD') == c.initial
    assert c.git('-C', c.local, 'status', '--porcelain') == ''
    c.git('-C', c.remote, 'tag', '-f', 'v1.5.0', c.initial)
    with pytest.raises(Error):
        updates.release_preview(c.profile, c.actor)
    c.git('-C', c.remote, 'tag', '-f', 'v1.5.0', c.target)
    c.advance('2.0.0')  # The release is no longer reachable through the approved branch.
    with pytest.raises(Error):
        updates.release_preview(c.profile, c.actor)


@pytest.fixture
def activation(clone, monkeypatch):
    from maintenance import reader, release
    c = clone
    c.state = c.root/'state'
    c.state.mkdir(mode=0o700)
    c.marker = c.state/'standby.once'
    c.version = '1.4.0'
    c.uid = 'nostalgiabox'
    c.pid = 12
    c.calls = []
    c.busy = False
    c.fail = set()
    c.saved = dict(channel=3, volume=42, muted=True)
    c.gate = c.root/'gate'

    def rpc(self, body, route='storage'):
        if c.busy or not c.pid:
            raise Error(reader.BUSY)
        if route == 'information':
            return c.pid, dict(version=c.version, standby=True, installation='git', **c.saved)
        assert route == 'storage'
        return c.pid, dict(root='/srv/media', extra=False)

    def service(argv, **kwargs):
        import fcntl
        with c.gate.open('rb') as fd, pytest.raises(BlockingIOError):
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        assert argv[0] == '/usr/bin/systemctl' and argv[-1] == 'nostalgiabox.service'
        assert kwargs['cwd'] == '/' and not kwargs.get('shell') and 'PYTHONPATH' not in kwargs['env']
        assert kwargs['timeout'] <= 120
        if 'show' in argv:
            return Mock(stdout=f'User={c.uid}\nMainPID={c.pid}\nWorkingDirectory={c.local}\nActiveState=active\n')
        if 'stop' in argv:
            c.calls.append('stop')
            c.pid = 0
        elif 'start' in argv:
            assert c.pid == 0
            assert json.loads(c.marker.read_bytes()) == c.saved
            assert c.marker.stat().st_mode & 0o777 == 0o600
            c.marker.unlink()
            c.pid = 12 + len(c.calls)
            head = c.git('-C', c.local, 'rev-parse', 'HEAD')
            c.calls.append(head)
            c.version = '1.5.0' if head == c.target else '1.4.0'
            if head in c.fail:
                c.version = '0.0.0'
        else:
            pytest.fail(argv)
        return Mock(stdout='')

    monkeypatch.setattr(reader, 'trusted_dir', lambda path: None)
    monkeypatch.setattr(reader.Reader, '_rpc', rpc)
    monkeypatch.setattr(release, 'STATE', c.state, raising=False)
    monkeypatch.setattr(release, 'systemctl_run', service, raising=False)
    c.reader = reader.Reader(c.actor[0], gate=c.gate)
    c.plan = updates.release_preview(c.profile, c.actor)
    c.apply = lambda: updates.release_apply(c.profile, c.actor, c.plan, c.reader, '/srv/media')
    return c


def test_verified_activation_only_in_standby_and_rollback(activation):
    c = activation
    c.busy = True
    with pytest.raises(Error):
        c.apply()
    c.busy = False
    c.uid = 'root'
    with pytest.raises(Error):
        c.apply()
    c.uid = 'nostalgiabox'
    c.marker.symlink_to(c.local/'nostalgiabox/__init__.py')
    with pytest.raises(Error):
        c.apply()
    assert c.marker.is_symlink()
    c.marker.unlink()
    c.data['id'] += 1
    with pytest.raises(Error):
        c.apply()
    c.data['id'] -= 1
    assert c.calls == [] and c.git('-C', c.local, 'rev-parse', 'HEAD') == c.initial
    c.fail.add(c.target)
    with pytest.raises(Error, match='restaurée'):
        c.apply()
    assert c.calls == ['stop', c.target, 'stop', c.initial]
    assert c.git('-C', c.local, 'rev-parse', 'HEAD') == c.initial and not c.marker.exists()
    c.fail.clear()
    assert c.apply()['current'] == c.target
    assert c.calls[-2:] == ['stop', c.target] and not c.marker.exists()
    assert updates.release_preview(c.profile, c.actor)['count'] == 0


def test_failed_rollback_is_not_success(activation):
    c = activation
    c.fail.update((c.target, c.initial))
    with pytest.raises(Error, match='localement'):
        c.apply()
    assert c.calls == ['stop', c.target, 'stop', c.initial]


def test_release_rpc_only_accepts_profile_then_expiring_confirmation(monkeypatch):
    import time
    from maintenance import server, policy
    cfg = policy.validate(dict(git=[PROFILE, dict(PROFILE, id='else', repo='https://git.example.org/a/b')]))
    storage = Mock()
    storage.list.return_value = []
    api = server.Controller(cfg, (123, 456), storage, lambda: cfg)
    plan = dict(tag='v1.5.0', count=1)
    preview, apply = Mock(return_value=plan), Mock(return_value={'message': 'ok'})
    monkeypatch.setattr(updates, 'release_preview', preview)
    monkeypatch.setattr(updates, 'release_apply', apply)

    def job():
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            status = api.status()[1]
            if not status['busy']:
                return status['job']
            time.sleep(.005)
        pytest.fail('worker hung')

    body = dict(action='release_preview', id='studio')
    assert api.status()[1]['releases'] == ['studio']
    for invalid in [dict(body, **{key: 'x'}) for key in ('tag','repo','path','url','confirm','sha256')]:
        assert api.dispatch(invalid)[0] == 400
    assert api.dispatch(dict(body, id='else'))[0] == 403
    assert api.dispatch(dict(body, action='release_apply'))[0] == 400
    assert api.dispatch(body)[0] == 202
    confirmation = dict(action='apply', token=job()['token'], confirm=True)
    preview.assert_called_once_with(PROFILE, (123, 456))
    with patch.object(server, 'clock', return_value=time.monotonic() + 601):
        assert api.dispatch(confirmation)[0] == 409
    assert api.dispatch(body)[0] == 202
    confirmation['token'] = job()['token']
    assert api.dispatch(dict(confirmation, confirm=1))[0] == 400
    assert api.dispatch(dict(confirmation, tag='other'))[0] == 400
    apply.assert_not_called()
    assert api.dispatch(confirmation)[0] == 202
    result = job()
    assert result['action'] == 'release_apply' and result['state'] == 'done'
    assert api.dispatch(confirmation)[0] == 409
    assert apply.call_args.args[:3] == (PROFILE, (123, 456), plan)
    assert apply.call_args.args[-1] == cfg['media_root']


def test_automatic_service_restart_during_boot_is_not_a_healthy_activation(monkeypatch, tmp_path):
    from maintenance import release
    reader = Mock()
    show = dict(User='nostalgiabox', WorkingDirectory=release.APP, ActiveState='active', MainPID='122')
    def ready(root):
        if show['MainPID'] == '122':
            show['MainPID'] = '123'
            raise Error('starting')
        return 123
    reader.ready.side_effect = ready
    monkeypatch.setattr(release, '_unit', lambda op: show.copy() if op == 'show' else None)
    monkeypatch.setattr(release.time, 'sleep', lambda delay: None)
    monkeypatch.setattr(release, 'STATE', tmp_path)
    with pytest.raises(Error):
        release._start(reader, '/srv/media', '1.5.0', 121)
    reader.refresh.assert_not_called()
