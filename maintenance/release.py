"""Stable releases of the approved Studio player. Never execute release installers."""
from contextlib import contextmanager
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import re
import stat
from subprocess import DEVNULL, PIPE, run as systemctl_run
import tempfile
import time
from urllib.parse import urlsplit

from .policy import Error, decode, require, trusted_dir

RUNTIME = Path('/run/nbx-maint')
STATE = Path('/var/lib/nostalgiabox')
APP = '/opt/nostalgiabox'
LIMIT = 128 * 1024 * 1024
INVALID = 'Release stable ou bundle SHA-256 non vérifiable.'
VERSION = r'(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){2}'


def repository(profile):
    if profile['path'] == APP:
        match = re.fullmatch(r'https://github\.com/([a-zA-Z0-9][a-zA-Z0-9-]{0,38}/[\w-][\w.-]{0,99})',
                             profile['repo'].removesuffix('.git'), re.ASCII)
        if match and '..' not in match[1]:
            return match[1]
    return None


def manifest(repo, data):
    require(isinstance(data, dict) and data.get('draft') is False and data.get('prerelease') is False
            and type(data.get('id')) is int and isinstance(data.get('assets'), list), INVALID)
    tag = data.get('tag_name')
    base = f'https://github.com/{repo}/releases/'
    require(isinstance(tag, str) and re.fullmatch('v?' + VERSION, tag)
            and data.get('html_url') == base + 'tag/' + tag, INVALID)
    bundles = [a for a in data['assets'] if isinstance(a, dict) and isinstance(a.get('name'), str)
               and a['name'].endswith('.bundle')]
    require(len(bundles) == 1, INVALID)
    asset = bundles[0]
    name, digest, size = asset['name'], asset.get('digest'), asset.get('size')
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,119}\.bundle', name)
            and asset.get('browser_download_url') == base + f'download/{tag}/{name}'
            and asset.get('state') == 'uploaded' and type(asset.get('id')) is int
            and type(size) is int and 0 < size <= LIMIT
            and isinstance(digest, str) and re.fullmatch('sha256:[0-9a-f]{64}', digest), INVALID)
    return dict(repository=repo, tag=tag, release_id=data['id'], asset_id=asset['id'],
                asset=name, size=size, sha256=digest[7:])


def _get(host, path, output, limit, *, redirect=False):
    deadline = time.monotonic() + 120
    for _ in range(2):
        conn = http.client.HTTPSConnection(host, timeout=12)
        try:
            conn.request('GET', path, headers={'User-Agent': 'NostalgiaBox-Studio'})
            response = conn.getresponse()
            if redirect and response.status in (302, 307):
                url = urlsplit(response.getheader('Location') or '')
                require(url.scheme == 'https' and url.netloc == 'release-assets.githubusercontent.com'
                        and url.path.startswith('/github-production-release-asset/') and not url.fragment, INVALID)
                host, path, redirect = url.netloc, url.path + '?' + url.query, False
                continue
            require(response.status == 200, INVALID)
            digest = hashlib.sha256()
            while True:
                chunk = response.read1(min(65536, limit + 1))
                limit -= len(chunk)
                require(limit >= 0 and time.monotonic() < deadline, INVALID)
                if not chunk:
                    return digest.hexdigest()
                output.write(chunk)
                digest.update(chunk)
        except (OSError, ValueError, http.client.HTTPException):
            raise Error(INVALID) from None
        finally:
            conn.close()
    raise Error(INVALID)


def latest(repo):
    data = io.BytesIO()
    _get('api.github.com', f'/repos/{repo}/releases/latest', data, 1024 * 1024)
    return manifest(repo, decode(data.getvalue()))


@contextmanager
def bundle(plan):
    trusted_dir(RUNTIME)
    url = '/{repository}/releases/download/{tag}/{asset}'.format(**plan)
    # The public asset is readable by Git but cannot be replaced by the player.
    with tempfile.NamedTemporaryFile(dir=RUNTIME) as output:
        digest = _get('github.com', url, output, plan['size'], redirect=True)
        require(output.tell() == plan['size'] and digest == plan['sha256'], INVALID)
        output.flush()
        os.fchmod(output.fileno(), 0o644)
        yield Path(output.name)


def _unit(action):
    # Dedicated exception to the storage-only systemctl boundary, never a request field.
    args = {'show': ['show', '--property=User,WorkingDirectory,MainPID,ActiveState'],
            'stop': ['--job-mode=fail', 'stop'], 'start': ['--job-mode=fail', 'start']}[action]
    result = systemctl_run(['/usr/bin/systemctl', '--no-pager', '--no-ask-password', *args,
                            'nostalgiabox.service'], check=True, timeout=110,
                           stdin=DEVNULL, stdout=PIPE, stderr=DEVNULL, cwd='/', text=True,
                           env={'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C'})
    return dict(line.split('=', 1) for line in result.stdout.splitlines()) if action == 'show' else None


def _running():
    info = _unit('show')
    require(info.get('User') == 'nostalgiabox' and info.get('WorkingDirectory') == APP
            and info.get('ActiveState') == 'active' and info.get('MainPID', '').isdigit(), INVALID)
    pid = int(info['MainPID'])
    require(pid > 1, INVALID)
    return pid


def _arm(player, saved, previous=None):
    trusted_dir(STATE.parent)
    info = STATE.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == player[0] and not info.st_mode & 0o077, INVALID)
    marker = STATE / 'standby.once'
    try:
        fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        # Only reuse an unconsumed marker from this very activation.
        require(previous and os.path.samestat(previous, marker.lstat()), INVALID)
        return previous
    with os.fdopen(fd, 'wb') as out:
        out.write(json.dumps(saved).encode('ascii'))
        out.flush()
        os.fchown(fd, *player)
        return os.fstat(fd)


def _start(reader, root, version, old_pid):
    _unit('start')
    pid = _running()
    require(pid != old_pid, INVALID)
    deadline = time.monotonic() + 60
    while True:
        try:
            owner = reader.ready(root)
            break
        except Error:
            require(time.monotonic() < deadline and _running() == pid, INVALID)
            time.sleep(0.5)
    require(owner == pid and _running() == pid, INVALID)
    reader.standby(pid, version)
    require(not os.path.lexists(STATE / 'standby.once'), INVALID)
    reader.refresh(pid)


def activate(reader, root, player, plan, switch, restore):
    with reader.hold(root, extra=False):
        require(_running() == reader.pid, INVALID)
        saved = reader.standby(reader.pid, plan['previous'])
        marker = _arm(player, saved)
        try:
            _unit('stop')
            switch()
            _start(reader, root, plan['version'], reader.pid)
        except Exception:
            try:
                _unit('stop')
                restore()
                _arm(player, saved, marker)
                _start(reader, root, plan['previous'], reader.pid)
            except Exception:
                raise Error('Restauration non vérifiée. Contrôlez le lecteur localement.') from None
            raise Error('Activation impossible. Version précédente restaurée.') from None
