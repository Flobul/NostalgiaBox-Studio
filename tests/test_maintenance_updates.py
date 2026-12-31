import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from maintenance import commands, updates
from maintenance.policy import Error
from tests.test_maintenance import PROFILE

PLAYER = (123, 456)
PLAN = 'Inst player [1.0] (2.0 Debian:stable [arm64])\nConf player (2.0 Debian:stable [arm64])\n'


class CommandTests(unittest.TestCase):
    def test_require_lower_privileges_for_git_and_fixed_programs(self):
        with patch.object(subprocess, 'Popen') as spawn:
            for argv, actor in [(['/bin/sh'], None), (['git'], None), ([commands.GIT], None),
                                ([commands.GIT], (0, 100)), ([commands.GIT], (100, 0))]:
                with self.assertRaises(Error):
                    commands.run(argv, 'Test', player=actor)
            spawn.assert_not_called()
            spawn.side_effect = PermissionError('never disclose this')
            with self.assertRaisesRegex(Error, 'Test') as exc:
                commands.run([commands.GIT, 'status'], 'Test', player=PLAYER)
            self.assertNotIn('never disclose', str(exc.exception))
            kwargs = spawn.call_args.kwargs
            self.assertEqual((123, 456, []), (kwargs['user'], kwargs['group'], kwargs['extra_groups']))
            self.assertEqual('/', kwargs['cwd'])
            self.assertFalse(kwargs.get('shell'))
            self.assertEqual('https', kwargs['env']['GIT_ALLOW_PROTOCOL'])
            self.assertEqual('/dev/null', kwargs['env']['GIT_CONFIG_GLOBAL'])
            self.assertNotIn('PYTHONPATH', kwargs['env'])
            self.assertEqual(subprocess.DEVNULL, kwargs['stderr'])

    @unittest.skipIf(os.geteuid() == 0, 'No real command as root')
    def test_runner_bounds_an_unprivileged_child(self):
        # Substitute only a harmless unprivileged program, never exercise APT.
        import sys
        with patch.object(commands, 'APT', sys.executable):
            run = lambda text, **kw: commands.run([sys.executable, '-I', '-B', '-c', text], 'Test', **kw)
            self.assertEqual('ok', run('print("ok")').strip())
            with self.assertRaisesRegex(Error, 'délai'):
                run('import time; time.sleep(2)', timeout=0.1)
            with self.assertRaisesRegex(Error, 'volumineuse'):
                run('print("a"*2000000)')
            with self.assertRaisesRegex(Error, 'Test') as exc:
                run('import sys; sys.exit("PRIVATE")')
            self.assertNotIn('PRIVATE', str(exc.exception))


class UpdateTests(unittest.TestCase):
    @patch('maintenance.updates.run')
    def test_apt_refresh_compare_and_no_remove(self, run):
        run.side_effect = ['', PLAN, PLAN, '']
        preview = updates.apt_preview()
        self.assertEqual(['player : 1.0 → 2.0'], preview['packages'])
        updates.apt_apply(preview)
        argv = [call.args[0] for call in run.call_args_list]
        self.assertEqual('update', argv[0][-1])
        self.assertIn('--simulate', argv[1])
        self.assertEqual(argv[1], argv[2])
        self.assertIn('--assume-yes', argv[3])
        for args in argv[1:]:
            self.assertEqual('upgrade', args[-1])
            self.assertIn('--no-remove', args)
            self.assertNotIn('player', args)

    @patch('maintenance.updates.run')
    def test_show_all_approved_packages_or_refuse(self, run):
        plan = ''.join(PLAN.replace('player', 'player' + str(i)) for i in range(125))
        run.side_effect = ['', plan, '', plan * 10, '', PLAN + 'Conf other (2.1 Debian [arm64])\n']
        result = updates.apt_preview()
        self.assertEqual(125, len(result['packages']))
        for _ in range(2):
            with self.assertRaises(Error):
                updates.apt_preview()

    @patch('maintenance.updates.run')
    def test_apt_fail_closed_on_drift_or_removal(self, run):
        for change in [PLAN.replace('2.0', '2.1'), PLAN + 'Remv x [3]\n', 'Inst invalid\n',
                       PLAN + 'Inst new (1.0 Debian [arm64])\n']:
            run.reset_mock()
            run.side_effect = ['', PLAN, change]
            with self.assertRaises(Error):
                updates.apt_apply(updates.apt_preview())
            self.assertEqual(3, run.call_count)
        run.side_effect = ['', '0 upgraded, 0 newly installed, 0 to remove and 0 not upgraded.\n']
        self.assertEqual(0, updates.apt_preview()['count'])


@unittest.skipUnless(os.geteuid() and shutil.which('git'), 'Requires non-root Git')
class TemporaryGitTests(unittest.TestCase):
    """Use isolated object stores; only the transport and UID switch are replaced."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.remote = Path(tmp.name).resolve() / 'remote'
        self.local = self.remote.parent / 'local'
        self.actor = (os.getuid(), os.getgid())
        self.profile = dict(PROFILE, path=str(self.local))
        self.env = dict(PATH=os.defpath, HOME=tmp.name, GIT_CONFIG_NOSYSTEM='1',
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL='file', LC_ALL='C')
        self.real_git = shutil.which('git')
        self.git('init', '-q', '--template=', '-b', 'studio', str(self.remote))
        self.initial = self.advance('first')
        self.git('clone', '--no-hardlinks', '-q', str(self.remote), str(self.local))
        self.next = self.advance('second', self.initial)
        for name, effect in [('run', self.transport), ('trusted_dir', lambda path: None)]:
            mock = patch.object(updates, name, side_effect=effect)
            mock.start()
            self.addCleanup(mock.stop)

    def git(self, *args, data=None):
        return subprocess.run([self.real_git, *args], input=data, capture_output=True, check=True,
                              text=True, cwd=self.remote.parent, env=self.env).stdout.strip()

    def advance(self, title, parent=None):
        base = ['-C', str(self.remote), '-c', 'user.name=Test', '-c', 'user.email=test@example.org']
        (self.remote / 'file').write_text(title)
        self.git(*base, 'add', '--', 'file')
        tree = self.git(*base, 'write-tree')
        oid = self.git(*base, 'commit-tree', tree, *(['-p', parent] if parent else []), data=title)
        self.git(*base, 'update-ref', 'refs/heads/studio', oid)
        return oid

    def transport(self, argv, message, *, player, **kwargs):
        self.assertEqual(self.actor, player)
        self.assertEqual(commands.GIT, argv[0])
        self.assertIn('core.hooksPath=/dev/null', argv)
        if 'fetch' in argv:
            self.assertIn('refs/heads/studio', argv)
            self.assertIn(PROFILE['repo'], argv)
        if 'merge' in argv:
            self.assertIn('--ff-only', argv)
            self.assertIn('--no-overwrite-ignore', argv)
        args = [str(self.remote) if a == PROFILE['repo'] else a for a in argv[1:]]
        try:
            return self.git(*args)
        except subprocess.CalledProcessError:
            raise Error(message) from None

    def preview(self):
        return updates.git_preview(self.profile, self.actor)

    def test_pinned_fast_forward(self):
        result = self.preview()
        self.assertEqual((self.initial, self.next, 1), (result['current'], result['target'], result['count']))
        self.assertEqual('first', (self.local / 'file').read_text())
        updates.git_apply(self.profile, self.actor, result)
        self.assertEqual('second', (self.local / 'file').read_text())
        self.assertEqual(0, self.preview()['count'])

    def test_reject_dirty_divergent_or_changed_head(self):
        result = self.preview()
        (self.local / 'extra').touch()
        with self.assertRaises(Error):
            updates.git_apply(self.profile, self.actor, result)
        (self.local / 'extra').unlink()
        self.advance('third', self.next)
        with self.assertRaises(Error):
            updates.git_apply(self.profile, self.actor, result)
        self.advance('unrelated')
        with self.assertRaises(Error):
            self.preview()
        self.assertEqual('first', (self.local / 'file').read_text())

    def test_disallow_local_redirects_and_symlinks(self):
        self.git('-C', str(self.local), 'config', 'url.https://elsewhere/.insteadOf', 'https://')
        with self.assertRaises(Error):
            self.preview()
        link = self.local.parent / 'link'
        link.symlink_to(self.local)
        with self.assertRaises(Error):
            updates.git_preview(dict(PROFILE, path=str(link)), self.actor)
