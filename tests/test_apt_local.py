"""Read-only APT report. No real package database or maintenance socket."""
import json
import subprocess
import sys
from email.message import Message
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

import nbxweb


def package(name, installed, candidate):
    return NS(name=name, get_fullname=lambda pretty: name,
              current_ver=NS(ver_str=installed) if installed else None,
              candidate=NS(ver_str=candidate) if candidate else None)


class Cache(dict):
    @property
    def packages(self):
        return self.values()


def apt(index=True):
    cache = Cache(mpv=package('mpv', '9', '10'), ffmpeg=package('ffmpeg', None, '8'),
                  held=package('held', '2', '1'), same=package('same', '1', '1'))
    cache.file_list = [NS(index_type='Debian dpkg status file', filename='/var/lib/dpkg/status')]
    if index:
        cache.file_list.append(NS(index_type='Debian Package Index', filename='/lists/Packages'))
    api = Mock(spec=['init', 'config', 'Cache', 'Policy', 'version_compare'])
    api.config.find_file.return_value = '/test/preferences'
    api.config.find_dir.return_value = '/test/preferences.d/'
    # Debian 12: apt_pkg.Policy requires explicit paths, unlike an untyped mock.
    api.Policy.return_value.read_pinfile.side_effect = lambda filename: True
    api.Policy.return_value.read_pindir.side_effect = lambda dirname: True
    api.Cache.return_value = cache
    api.Policy.return_value.get_candidate_ver.side_effect = lambda pkg: pkg.candidate
    api.version_compare.side_effect = lambda a, b: int(a) - int(b)
    return api


def test_known_candidates_follow_apt_comparison_and_never_include_downgrades(monkeypatch):
    api = apt()
    monkeypatch.setattr(nbxweb, 'os', NS(stat=lambda path: NS(st_mtime=1234.5)))
    result = nbxweb._apt_snapshot(api)
    mpv = dict(name='mpv', installed='9', candidate='10')
    assert result == dict(state='ready', index_mtime=1234, count=1, truncated=False,
                          packages=[mpv, dict(name='ffmpeg', installed=None, candidate='8')],
                          updates=[mpv])
    api.config.set.assert_any_call('Dir::Cache::pkgcache', '')
    api.config.set.assert_any_call('Dir::Cache::srcpkgcache', '')
    api.Policy.return_value.read_pinfile.assert_called_once_with('/test/preferences')
    api.Policy.return_value.read_pindir.assert_called_once_with('/test/preferences.d/')
    api.version_compare.assert_any_call('10', '9')


def test_dpkg_only_does_not_mean_up_to_date():
    result = nbxweb._apt_snapshot(apt(index=False))
    assert result['state'] == 'no_index' and result['count'] is None
    assert result['packages'][0] == dict(name='mpv', installed='9', candidate=None)
    assert result['index_mtime'] is None and not result['updates']


def test_missing_timestamp_does_not_hide_zero_or_truncated_list(monkeypatch):
    api = apt()
    cache = api.Cache.return_value
    del cache['mpv']
    monkeypatch.setattr(nbxweb, 'os', NS(stat=Mock(side_effect=OSError)))
    result = nbxweb._apt_snapshot(api)
    assert result['state'] == 'ready' and result['count'] == 0
    assert result['index_mtime'] is None and result['packages'][0]['installed'] is None
    for n in reversed(range(105)):
        name = f'pkg{n:03}:i386'
        cache[name] = package(name, '1', '2')
    result = nbxweb._apt_snapshot(api)
    assert result['count'] == 105 and result['truncated'] is True
    assert [row['name'] for row in result['updates']] == [f'pkg{n:03}:i386' for n in range(100)]


def test_isolated_helper_bounds_output_and_time_and_ignores_environment(monkeypatch):
    report = nbxweb._apt_snapshot(apt(index=False))
    original = subprocess.Popen
    program = f'print({json.dumps(report)!r})'

    def isolated(argv, **kwargs):
        assert argv == ['/usr/bin/python3', '-I', '-B', str(Path(nbxweb.__file__).resolve()), '--apt-local']
        assert kwargs['env'] == {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'}
        assert kwargs['cwd'] == '/' and not kwargs.get('shell')
        assert kwargs['stdin'] == kwargs['stderr'] == subprocess.DEVNULL
        return original([sys.executable, '-I', '-B', '-c', program], **kwargs)

    monkeypatch.setattr(nbxweb, 'sys', NS(platform='linux'))
    monkeypatch.setattr(nbxweb.os, 'geteuid', lambda: 1000, raising=False)
    monkeypatch.setattr(subprocess, 'Popen', isolated)
    assert nbxweb._read_apt_local() == report
    for program in ('raise ImportError', 'print("junk")', 'print("[]")',
                    f'print({json.dumps(report)!r} + " " * 1000000)'):
        assert nbxweb._read_apt_local() == {'state': 'unavailable'}
    monkeypatch.setattr(nbxweb, '_APT_TIMEOUT', 0.1)
    program = 'import time; time.sleep(2); print(' + repr(json.dumps(report)) + ')'
    assert nbxweb._read_apt_local() == {'state': 'unavailable'}
    monkeypatch.setattr(subprocess, 'Popen', Mock(side_effect=FileNotFoundError))
    assert nbxweb._read_apt_local() == {'state': 'unavailable'}


def request(payload, *, auth='admin', code=200):
    handler = nbxweb.Handler.__new__(nbxweb.Handler)
    handler.path = '/api/maintenance'
    handler.command = 'POST'
    handler.headers = Message()
    body = json.dumps(payload).encode()
    handler.rfile = BytesIO(body)
    for key, value in {'Host': 'box', 'Content-Length': str(len(body)), 'Content-Type': 'application/json',
                       'Authorization': auth}.items():
        handler.headers[key] = value
    handler.server = NS(host='box', admin='admin', automation='automation',
                        rpc=Mock(return_value=(code, {'apt': False})))
    handler.reply = Mock()
    handler.do_POST()
    return handler.reply.call_args.args


def test_only_successful_admin_status_starts_one_background_read_per_ttl(monkeypatch):
    clock, queued = 1, []
    monkeypatch.setattr(nbxweb, '_apt_cache', nbxweb._AptCache())
    monkeypatch.setattr(nbxweb, 'time', NS(monotonic=lambda: clock))
    monkeypatch.setattr(nbxweb, 'threading', NS(Thread=lambda target, daemon: NS(start=lambda: queued.append(target))))
    result = nbxweb._apt_snapshot(apt(index=False))
    probe = Mock(side_effect=[result, {'state': 'unavailable'}])
    monkeypatch.setattr(nbxweb, '_read_apt_local', probe)
    status = {'action': 'status'}
    assert request(status, auth='automation') == (403,)
    assert request(status, code=503) == (503, {'apt': False})
    for payload in ({'action': 'apt_preview'}, dict(status, package='other')):
        assert request(payload) == (200, {'apt': False})
    assert not queued
    for _ in range(3):
        assert request(status) == (200, {'apt': False, 'apt_local': {'state': 'loading'}})
    assert len(queued) == 1 and not probe.called
    queued.pop()()
    clock += 299
    assert request(status) == (200, {'apt': False, 'apt_local': result})
    clock += 2
    assert request(status)[1]['apt_local']['state'] == 'loading'
    queued.pop()()
    assert request(status)[1]['apt_local'] == {'state': 'unavailable'}
    assert not queued and probe.call_count == 2
