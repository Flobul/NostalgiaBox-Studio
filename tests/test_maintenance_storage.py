"""Synthetic mount tables and devices only. Never invoke a mount utility."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from maintenance import storage
from maintenance.commands import MOUNT, UMOUNT
from maintenance.policy import Error, validate
from tests.test_maintenance import NFS, SMB, USB

PLAYER = (123, 456)
ROOT = '/srv/nostalgiabox/media'
FLAGS = 'ro,nodev,noexec,nosuid,relatime'


def row(profile, source=None, dev='8:1', flags=FLAGS, ident=50):
    kind = {'smb': 'cifs', 'nfs': 'nfs4', 'usb': 'exfat'}[profile['type']]
    path = ROOT + '/' + profile['id']
    src = source or profile.get('source', '/dev/sda1')
    return f'{ident} 30 {dev} / {path} {flags} shared:5 - {kind} {src} ro\n'


class StorageTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.state = Path(sandbox.name) / 'auto.json'
        self.cfg = validate({'mounts': [USB, SMB, NFS]})
        self.table = ''
        self.device = ('8:1', 42)
        self.run = self.mock('run')
        self.mock('read_mounts').side_effect = lambda: storage.parse_mounts(self.table)
        self.mock('usb_device').side_effect = lambda p: self.device
        self.private = self.mock('trusted_file')
        self.mock('trusted_dir')
        self.mock('prepare_target')
        self.storage = storage.Storage(self.cfg, PLAYER, self.state)

    def mock(self, name):
        mock = patch.object(storage, name)
        self.addCleanup(mock.stop)
        return mock.start()

    def mount_effect(self, profile):
        def change(argv, *args, **kwargs):
            self.table = row(profile, dev=self.device[0] if self.device else '8:1') if argv[0] == MOUNT else ''
        self.run.side_effect = change

    def test_smb_nfs_and_usb_args_and_readback(self):
        self.assertNotIn('salon', json.dumps(self.storage.list()))
        for profile in (SMB, NFS, USB):
            self.mount_effect(profile)
            self.storage.change('mount', profile)
            argv = self.run.call_args.args[0]
            self.assertEqual(MOUNT, argv[0])
            self.assertEqual(ROOT + '/' + profile['id'], argv[-1])
            options = argv[argv.index('-o') + 1].split(',')
            self.assertTrue({'ro', 'nodev', 'nosuid', 'noexec'} <= set(options))
            if profile == SMB:
                self.assertIn('credentials=/etc/nbx-maint/credentials/salon', options)
                self.private.assert_called_with(Path('/etc/nbx-maint/credentials/salon'))
                self.assertIn('uid=123', options)
            if profile == NFS:
                self.assertIn('vers=4', options)
            if profile == USB:
                self.assertIn('/dev/disk/by-uuid/ABCD-1234', argv)
                self.assertIn('exfat', argv)
                self.assertIn('gid=456', options)
            self.storage.change('unmount', profile)
            self.assertEqual([UMOUNT, '--no-canonicalize', '--internal-only', '--', argv[-1]],
                             self.run.call_args.args[0])
        self.run.side_effect = None
        with self.assertRaises(Error):
            self.storage.change('mount', NFS)  # command returning 0 is not proof

    def test_refuse_foreign_stacked_insecure_or_unknown(self):
        for table in (row(SMB, '//other/share'), row(SMB) + row(SMB), row(SMB, flags='rw'),
                      row(SMB).replace('media/nas ', 'media/nas/more ')):
            self.table = table
            for action in ('mount', 'unmount'):
                with self.assertRaises(Error):
                    self.storage.change(action, SMB)
        self.device = None
        self.table = row(USB)
        with self.assertRaises(Error):
            self.storage.change('unmount', USB)
        self.table = ''
        with self.assertRaises(Error):
            self.storage.change('mount', USB)
        self.device = ('8:1', 42)
        self.table = row(USB).replace(ROOT + '/films', '/')
        with self.assertRaises(Error):
            self.storage.change('mount', USB)
        self.run.assert_not_called()

    def test_persistent_reconnect_and_stale_device(self):
        self.mount_effect(USB)
        self.storage.change('reconnect', USB, True)
        self.assertEqual(0o600, self.state.stat().st_mode & 0o777)
        self.storage = storage.Storage(self.cfg, PLAYER, self.state)
        self.assertTrue(self.storage.list()[0]['reconnect'])
        self.storage.auto()
        self.assertTrue(self.storage.list()[0]['mounted'])
        with self.assertRaises(Error):
            self.storage.change('unmount', USB)
        self.device = None
        self.storage.auto()
        self.assertFalse(self.storage.list()[0]['mounted'])
        self.device = ('8:2', 54)
        self.storage.auto()
        self.assertTrue(self.storage.list()[0]['mounted'])
        # Even if the kernel reuses a device number between two scans.
        self.device = ('8:2', 76)
        self.storage.auto()
        self.storage.change('reconnect', USB, False)
        self.storage.change('unmount', USB)
        self.storage.auto()
        self.assertEqual([MOUNT, UMOUNT, MOUNT, UMOUNT, MOUNT, UMOUNT],
                         [c.args[0][0] for c in self.run.call_args_list])

    def test_reconnect_only_when_approved_and_same_uuid(self):
        self.storage.change('reconnect', USB, True)
        changed = validate({'mounts': [dict(USB, uuid='1234-ABCD')]})
        self.assertFalse(storage.Storage(changed, PLAYER, self.state).list()[0]['reconnect'])
        for profile in (SMB, NFS, {k: v for k, v in USB.items() if k != 'reconnect'}):
            with self.assertRaises(Error):
                self.storage.change('reconnect', profile, True)

    def test_auto_errors_visible_and_isolated(self):
        self.storage.change('reconnect', USB, True)
        self.run.side_effect = Error('Périphérique occupé.')
        self.storage.auto()
        self.assertEqual('Périphérique occupé.', self.storage.list()[0]['issue'])
        self.mount_effect(USB)
        self.storage.auto()
        self.assertFalse(self.storage.list()[0].get('issue'))


class TargetTests(unittest.TestCase):
    def test_only_verified_usb_block_devices(self):
        import stat
        from types import SimpleNamespace
        info = SimpleNamespace(st_mode=stat.S_IFBLK, st_rdev=0, st_ino=12, st_ctime_ns=20)
        with patch.object(storage.os, 'stat', return_value=info) as lookup, \
                patch.object(storage.os.path, 'realpath') as resolve:
            resolve.return_value = '/sys/devices/pci/usb1/1-2/host/block/sda/sda1'
            self.assertEqual(storage.usb_device(USB), ('0:0', (12, 20)))
            lookup.assert_called_once_with('/dev/disk/by-uuid/ABCD-1234')
            info.st_mode = stat.S_IFREG
            self.assertIsNone(storage.usb_device(USB))
            info.st_mode = stat.S_IFBLK
            resolve.return_value = '/sys/devices/pci/nvme/nvme0n1'
            self.assertIsNone(storage.usb_device(USB))
            lookup.side_effect = FileNotFoundError
            self.assertIsNone(storage.usb_device(USB))

    def test_unmounted_target_is_scannable_under_service_umask(self):
        import os
        import stat
        with tempfile.TemporaryDirectory() as tmp, patch.object(storage, 'trusted_dir'):
            path = Path(tmp) / 'archives'
            old_mask = os.umask(0o077)  # nbx-maint.service
            try:
                storage.prepare_target(path)
            finally:
                os.umask(old_mask)
            # After failure or unmount the root-owned placeholder must not
            # block the non-root player's scan of unrelated media.
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o755)
            path.chmod(0o700)
            storage.prepare_target(path)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700)

    def test_only_empty_directories(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(storage, 'trusted_dir') as check:
            path = Path(tmp) / 'id'
            storage.prepare_target(path)
            check.assert_called_with(path)
            (path / 'file').touch()
            with self.assertRaises(Error):
                storage.prepare_target(path)
