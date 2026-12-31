"""The real request dispatcher/worker and a private in-memory socket pair."""
import json
from pathlib import Path
import socket
import threading
import time
import unittest
from unittest.mock import Mock, patch

from maintenance import server
from maintenance.policy import Error, validate
from tests.test_maintenance import PROFILE, SMB, USB

GIT_PLAN = dict(local_branch='local', count=2, current='a' * 40, target='b' * 40)


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.cfg = validate({'git': [PROFILE], 'apt': True, 'mounts': [SMB, USB]})
        self.storage = Mock()
        self.storage.list.return_value = []
        self.storage.change.return_value = {'message': 'ok'}
        self.loader = Mock(return_value=self.cfg)
        self.api = server.Controller(self.cfg, (123, 456), self.storage, self.loader)

    def send(self, action='status', **args):
        return self.api.dispatch(dict(action=action, **args))

    def complete(self):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            code, status = self.send()
            self.assertEqual(200, code)
            if not status['busy']:
                return status['job']
            time.sleep(.005)
        self.fail('worker hung')

    def test_strict_body(self):
        for body in [None, [], {}, {'action': []}, {'action': 'status', 'args': []},
                     {'action': 'terminal'}, {'action': 'git_preview', 'id': '../../'},
                     {'action': 'git_preview', 'id': 'studio', 'path': '/'},
                     {'action': 'apt_preview', 'packages': ['x']},
                     {'action': 'mount', 'id': 'films', 'confirm': 1},
                     {'action': 'mount', 'id': 'films', 'confirm': True, 'source': '/dev/x'},
                     {'action': 'reconnect', 'id': 'nas', 'enabled': True, 'confirm': True},
                     {'action': 'reconnect', 'id': 'films', 'enabled': 1, 'confirm': True},
                     {'action': 'apply', 'token': 'x', 'confirm': True}, {'action': 'apply'}]:
            with self.subTest(body=body):
                code, error = self.api.dispatch(body)
                self.assertIn(code, (400, 403, 409))
                self.assertIsInstance(error['error'], str)
        self.assertIsNone(self.send()[1]['job'])
        self.assertEqual(403, server.Controller(validate({}), (1, 1), self.storage,
                                               self.loader).dispatch({'action': 'apt_preview'})[0])

    @patch('maintenance.server.updates.git_apply', return_value={'message': 'ok'})
    @patch('maintenance.server.updates.git_preview')
    def test_exclusion_then_explicit_single_use_confirmation(self, preview, apply):
        busy = threading.Event()
        release = threading.Event()

        def check(*args):
            busy.set()
            release.wait(2)
            return GIT_PLAN
        preview.side_effect = check
        code, reply = self.send('git_preview', id='studio')
        self.assertEqual(202, code)
        self.assertTrue(busy.wait(1))
        try:
            self.assertTrue(self.send()[1]['busy'])
            self.assertEqual(409, self.send('apt_preview')[0])
            self.api.tick()
            self.storage.auto.assert_not_called()
        finally:
            release.set()
        finished = self.complete()
        self.assertEqual(reply['job']['id'], finished['id'])
        self.assertEqual('done', finished['state'])
        token = finished['token']
        self.assertEqual(400, self.send('apply', token=token, confirm=1)[0])
        self.assertEqual(409, self.send('apply', token='wrong', confirm=True)[0])
        apply.assert_not_called()
        self.assertEqual(202, self.send('apply', token=token, confirm=True)[0])
        self.assertEqual('done', self.complete()['state'])
        apply.assert_called_once_with(PROFILE, (123, 456), GIT_PLAN)
        self.assertEqual(409, self.send('apply', token=token, confirm=True)[0])
        self.api.tick()
        self.storage.auto.assert_called_once_with()

    @patch('maintenance.server.updates.apt_apply')
    @patch('maintenance.server.updates.apt_preview')
    def test_expiry_nothing_to_do_and_revocation(self, preview, apply):
        preview.return_value = dict(count=1, packages=['test'], digest='private')
        self.send('apt_preview')
        job = self.complete()
        self.assertNotIn('private', json.dumps(job))
        with patch.object(server, 'clock', return_value=time.monotonic() + 601):
            self.assertNotIn('token', self.send()[1]['job'])
            self.assertEqual(409, self.send('apply', confirm=True, token=job['token'])[0])
        preview.return_value = {'count': 0, 'packages': []}
        self.send('apt_preview')
        self.assertNotIn('token', self.complete())
        preview.return_value = {'count': 1, 'packages': ['test']}
        self.send('apt_preview')
        token = self.complete()['token']
        self.loader.return_value = validate({})
        self.send('apply', confirm=True, token=token)
        self.assertEqual('failed', self.complete()['state'])
        apply.assert_not_called()

    def test_errors_redacted_and_storage_profile_exact(self):
        self.storage.change.side_effect = [OSError('private'), Error('Support absent'), {'message': 'ok'}]
        with self.assertLogs(level='ERROR') as logs:
            for _ in range(2):
                self.assertEqual(202, self.send('mount', id='nas', confirm=True)[0])
                job = self.complete()
                self.assertEqual('failed', job['state'])
                self.assertNotIn('private', json.dumps(job))
                self.assertNotIn('salon', json.dumps(job))
        self.assertNotIn('private', str(logs.output))
        self.assertEqual('Support absent', job['error'])
        self.send('reconnect', id='films', enabled=False, confirm=True)
        self.assertEqual('done', self.complete()['state'])
        self.storage.change.assert_called_with('reconnect', USB, False)

    def test_unix_line_protocol(self):
        good = b'["maintenance", {"action":"status"}]\n'
        for data, expected in [(good, 200), (b'{}\n', 400), (b'["other",{}]\n', 400),
                               (b'not-json\n', 400), (b'\xff\n', 400), (good[:-1], 400),
                               (b' ' * 4097 + good, 400),
                               (b'["maintenance",{"action":"mount","action":"status"}]\n', 400)]:
            with self.subTest(data=data[:45]):
                client, peer = socket.socketpair()
                with client, peer:
                    client.settimeout(1)
                    client.sendall(data)
                    client.shutdown(socket.SHUT_WR)
                    server.exchange(peer, self.api)
                    raw = client.recv(65536)
                    self.assertTrue(raw.endswith(b'\n'))
                    code, response = json.loads(raw)
                    self.assertEqual(expected, code)
                    self.assertNotIn('salon', raw.decode())
                    if code == 400:
                        self.assertIn('error', response)

    def test_linux_peer_check(self):
        import struct
        peer = Mock()
        with patch.object(socket, 'SO_PEERCRED', 17, create=True):
            for uid in (0, 100, 999):
                peer.getsockopt.return_value = struct.pack('3i', 11, uid, 101)
                self.assertEqual(uid in (0, 100), server.authorized(peer, 100))

    def test_unit_is_independent_of_reader(self):
        unit = (Path(server.__file__).parent / 'nbx-maint.service').read_text()
        self.assertIn('ExecStart=/usr/bin/python3 -I -S -B /usr/local/lib/nbx-maint/', unit)
        for setting in ('RuntimeDirectory=nbx-maint', 'StateDirectory=nbx-maint', 'NoNewPrivileges=yes'):
            self.assertIn(setting, unit)
        for setting in ('PrivateTmp=yes', 'ProtectSystem=', 'PrivateMounts=yes', '/opt/nostalgiabox'):
            self.assertNotIn(setting, unit)
