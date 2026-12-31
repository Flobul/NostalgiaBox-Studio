"""Exercise the full socket protocol; the only executor here is a recorder."""
import importlib.util
import socket
import threading
from pathlib import Path
from types import SimpleNamespace
import pytest
from nostalgiabox import ir_power

ROOT = Path(__file__).resolve().parents[1]


def helper():
    path = ROOT / 'deploy' / 'nbx-power.py'
    assert path.is_file(), 'missing socket helper'
    spec = importlib.util.spec_from_file_location('power_helper', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize('packet,ok', [(b'CHECK\n', True), (b'OFF\n', True), (b'OFF', False),
                                       (b'OFF\nextra', False), (b'REBOOT\n', False), (b'', False)])
def test_exact_protocol_and_command(packet, ok, monkeypatch):
    mod = helper()
    commands = []
    def run(argv, **kwargs):
        commands.append(argv)
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(mod, 'subprocess', SimpleNamespace(run=run, DEVNULL=-3))
    a, b = socket.socketpair()
    with a, b:
        a.sendall(packet)
        a.shutdown(socket.SHUT_WR)
        assert mod.serve(b, 127, 1000, 1000, 127) is ok
        if ok:
            assert a.recv(4) == b'OK\n'
    command = ['/usr/bin/systemctl', '--no-ask-password', '--no-block', 'poweroff']
    assert commands == ([command] if packet == b'OFF\n' else [])


@pytest.mark.parametrize('pid,uid', [(127, 102), (128, 1000), (0, 1000), (127, 0)])
def test_wrong_uid_or_process_cannot_execute_anything(pid, uid, monkeypatch):
    mod = helper()
    monkeypatch.setattr(mod, 'subprocess', SimpleNamespace(run=lambda *a, **k: pytest.fail('must deny')))
    a, b = socket.socketpair()
    with a, b:
        a.sendall(b'OFF\n')
        a.shutdown(socket.SHUT_WR)
        assert not mod.serve(b, pid, uid, 1000, 127)


def test_client_only_talks_to_private_test_socket(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(ir_power, 'SOCKET', 'test.sock', raising=False)
    received = []
    with socket.socket(socket.AF_UNIX) as s:
        s.bind('test.sock')
        s.listen(2)
        s.settimeout(2)
        def record():
            for i in range(2):
                c, _ = s.accept()
                with c:
                    # Like the real helper, wait for the client's shutdown(SHUT_WR)
                    # before replying. Closing earlier races shutdown on macOS.
                    c.settimeout(2)
                    data = bytearray()
                    while len(data) < 16:
                        chunk = c.recv(16 - len(data))
                        if not chunk:
                            break
                        data.extend(chunk)
                    received.append(bytes(data))
                    c.sendall(b'OK\n' if not i else b'NO\n')
        assert hasattr(ir_power, 'exchange')
        t = threading.Thread(target=record)
        t.start()
        assert ir_power.exchange(check=True)
        assert not ir_power.exchange(check=False)
        t.join(3)
    assert received == [b'CHECK\n', b'OFF\n']
    assert not ir_power.exchange(check=True)
