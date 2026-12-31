"""Local-only contract tests for the optional Linux helper. No real privileged calls."""
import json
import os
import stat
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from maintenance import policy


PROFILE = dict(id='studio', path='/opt/nostalgiabox', repo='https://git.example.org/me/fork.git',
               branch='studio')
USB = dict(id='films', type='usb', uuid='ABCD-1234', fs='exfat', reconnect=False)
SMB = dict(id='nas', type='smb', source='//nas.lan/Films', credentials='salon')
NFS = dict(id='tv', type='nfs', source='nas.lan:/exports/tv')


class PolicyTests(unittest.TestCase):
    def test_examples_are_opt_in(self):
        path = Path(__file__).resolve().parents[1] / 'maintenance' / 'policy.example.json'
        cfg = policy.validate(json.loads(path.read_text()))
        self.assertFalse(cfg['apt'])
        self.assertEqual({'usb', 'nfs', 'smb'}, {m['type'] for m in cfg['mounts']})
        self.assertEqual(policy.validate({}), dict(media_root='/srv/nostalgiabox/media',
                                                   apt=False, git=[], mounts=[]))

    def test_strict_schema(self):
        bad = [{'apt': 1}, {'exec': 'shell'}, {'git': {}}, {'mounts': [None]},
               {'media_root': '/etc'}, {'media_root': '/srv/../etc'}, {'media_root': '/srv//data'},
               {'mounts': [USB, USB]}, {'git': [PROFILE, PROFILE]},
               {'git': [dict(PROFILE, path='/srv/nostalgiabox/media/fork')]}]
        for field, values in [('repo', ['https://u:pass@host/a', 'file:///local', 'https://nas/x\n',
                                        'https://nas/a?token=bad', 'https://nas/../x', 'ssh://host/x']),
                              ('path', ['/opt/../etc', 'relative', '/']),
                              ('branch', ['-x', 'ref..bad', 'x.lock', 'HEAD', 'a:cmd', 'x y', 'a//b'])]:
            bad.extend({'git': [dict(PROFILE, **{field: v})]} for v in values)
        for row in [dict(USB, id='../etc'), dict(USB, fs='auto'), dict(USB, uuid='../../../sda'),
                    dict(USB, reconnect=1), dict(SMB, credentials='../secret'),
                    dict(SMB, source='//user:pw@nas/share'), dict(SMB, options='suid'),
                    dict(NFS, source='nas:/bad,rw'), dict(NFS, source='nas:/../root')]:
            bad.append({'mounts': [row]})
        for cfg in bad:
            with self.subTest(cfg=cfg), self.assertRaises(policy.Error):
                policy.validate(cfg)
        with self.assertRaises(policy.Error):
            policy.decode('{"apt":false,"apt":true}')

    def test_file_and_ancestor_must_be_trusted(self):
        valid = SimpleNamespace(st_uid=0, st_mode=stat.S_IFDIR | 0o755)
        for mode, uid in [(stat.S_IFLNK | 0o600, 0), (stat.S_IFREG | 0o600, 20),
                          (stat.S_IFREG | 0o640, 0), (stat.S_IFIFO | 0o600, 0)]:
            with patch.object(Path, 'lstat', return_value=SimpleNamespace(st_mode=mode, st_uid=uid)), \
                    self.assertRaises(policy.Error):
                policy.trusted_file(Path('/config'))
        unsafe = SimpleNamespace(st_uid=0, st_mode=stat.S_IFDIR | 0o775)
        with patch.object(Path, 'lstat', side_effect=[valid, unsafe]), self.assertRaises(policy.Error):
            policy.trusted_dir(Path('/srv/data'))
