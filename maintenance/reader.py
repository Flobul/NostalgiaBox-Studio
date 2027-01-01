"""Handshake with the running player; never infer its namespace from the host."""
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import socket
import struct

from .policy import Error, decode, require, trusted_dir
from .storage import parse_mounts

GATE = Path('/run/nbx-maint/storage.lock')
BUSY = 'Lecteur occupé ou indisponible : passez en veille et attendez la fin de l’analyse.'
INVISIBLE = 'Montage non vérifié en lecture seule dans le lecteur.'


def mounts(pid):
    return parse_mounts(Path(f'/proc/{pid}/mountinfo').read_text(encoding='ascii', errors='replace'))


class Reader:
    def __init__(self, uid, gate=GATE):
        self.uid, self.gate = uid, gate

    def _rpc(self, body, route='storage'):
        limit = 4194304 if route == 'information' else 2048
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
                conn.settimeout(5)
                conn.connect('/run/nbx-control/remote.sock')
                cred = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize('3i'))
                pid, uid, _ = struct.unpack('3i', cred)
                require(pid > 1 and uid == self.uid, BUSY)
                conn.sendall(json.dumps([route, body]).encode() + b'\n')
                with conn.makefile('rb') as file:
                    line = file.readline(limit + 1)
                require(len(line) <= limit and line.endswith(b'\n'), BUSY)
                code, result = decode(line)
                require(code == 200 and type(result) is dict, BUSY)
                return pid, result
        except (OSError, ValueError, TypeError, Error):
            raise Error(INVISIBLE if 'probe' in body else BUSY) from None

    def standby(self, pid, version):
        owner, info = self._rpc({}, 'information')
        require(owner == pid and info.get('standby') is True and info.get('installation') == 'git'
                and info.get('version') == version and type(info.get('channel')) is int
                and type(info.get('muted')) is bool and type(info.get('volume')) is int
                and 0 <= info['volume'] <= 100, BUSY)
        return {key: info[key] for key in ('channel', 'volume', 'muted')}

    def ready(self, root):
        pid, info = self._rpc({})
        require(info.get('root') == root, BUSY)
        return pid

    def refresh(self, pid):
        require(self._rpc({'refresh': True})[0] == pid, BUSY)

    @contextmanager
    def hold(self, root, *, extra=True):
        trusted_dir(self.gate.parent)
        fd = os.open(self.gate, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o644)
        try:
            os.fchmod(fd, 0o644)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.pid, info = self._rpc({})
            require(info.get('root') == root and (not extra or info.get('extra') is True), BUSY)
            self.demand = (self.pid, info['demand']) if info.get('demand') else None
            self.changed = False
            yield self
            if self.changed:
                require(self._rpc({'refresh': True})[0] == self.pid, BUSY)
        finally:
            os.close(fd)

    def verify(self, path, host, *, probe=True):
        rows = [r for r in mounts(self.pid) if r.target == path and r.kind != 'autofs']
        if host is None:
            require(not rows, INVISIBLE)
            return
        require(len(rows) == 1, INVISIBLE)
        row = rows[0]
        require('ro' in row.flags and row.kind == host.kind and row.source == host.source
                and row.root == host.root and row.device == host.device, INVISIBLE)
        if probe:  # A previously identified but unplugged USB device cannot be read.
            require(self._rpc({'probe': path})[0] == self.pid, INVISIBLE)