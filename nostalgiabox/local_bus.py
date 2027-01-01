"""One short local request at a time; TV operations run only on its main loop."""

from __future__ import annotations

import grp
import json
import logging
import os
import queue
import socket
import socketserver
import struct
import threading
import time
from pathlib import Path


class Handler(socketserver.StreamRequestHandler):
    timeout = 2

    def handle(self):
        code, result = 400, {}
        try:
            raw = self.rfile.readline(131105)
            limit = 131104
            if len(raw) > limit and raw.startswith((b'["portable",', b'["media",')):
                limit = (288 * 1024 if raw.startswith(b'["media",') else 4 * 1024 * 1024) + 32
                if not raw.endswith(b"\n"):
                    raw += self.rfile.readline(limit + 1 - len(raw))
            if not raw.endswith(b"\n") or len(raw) > limit:
                raise ValueError()
            msg = json.loads(raw)
            if (
                not isinstance(msg, list)
                or len(msg) != 2
                or not isinstance(msg[0], str)
            ):
                raise ValueError()
            if msg[0] == 'storage':
                # This private route is never bridged to HTTP, even for an administrator.
                if not hasattr(socket, 'SO_PEERCRED'):
                    return
                peer = self.request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize('3i'))
                if struct.unpack('3i', peer)[1] != 0:
                    return
            answer = queue.Queue(maxsize=1)
            self.server.tasks.put_nowait((time.monotonic() + 1.5, msg, answer))
            code, result = answer.get(timeout=2)
            if msg[0] == 'storage' and code == 200 and not isinstance(result, dict):
                code, result = (200 if result.result(timeout=2) else 409), {}
        except (queue.Empty, queue.Full, TimeoutError):
            code = 503
        except (ValueError, RecursionError):
            pass
        except OSError:
            return
        try:
            payload = (
                json.dumps(
                    [code, result],
                    ensure_ascii=False,
                    separators=(",", ":"),
                    allow_nan=False,
                ).encode()
                + b"\n"
            )
            if len(payload) > 4194304:
                payload = b"[413,{}]\n"
            self.wfile.write(payload)
        except OSError:
            pass


class Bus(socketserver.UnixStreamServer):
    def __init__(self, path, group):
        self.path = Path(path)
        self.tasks = queue.Queue(maxsize=2)
        if self.path.is_socket():
            self.path.unlink()
        super().__init__(str(path), Handler, bind_and_activate=False)
        try:
            self.server_bind()
            self.path.chmod(0o600)
            if group:
                os.chown(path, -1, grp.getgrnam(group).gr_gid)
                self.path.chmod(0o660)
            self.server_activate()
            threading.Thread(
                target=self.serve_forever, args=(0.1,), daemon=True
            ).start()
        except Exception:
            self.server_close()
            raise

    def dispatch(self, controller):
        try:
            when, msg, answer = self.tasks.get_nowait()
        except queue.Empty:
            return
        if time.monotonic() < when:
            try:
                answer.put_nowait(controller.request(*msg))
            except Exception:
                logging.exception("local command rejected")
                answer.put_nowait((503, {}))

    def close(self):
        self.shutdown()
        self.server_close()
        self.path.unlink(missing_ok=True)