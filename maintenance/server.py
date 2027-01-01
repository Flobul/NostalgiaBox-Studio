"""One fixed local RPC. Only accepted intents can enter the serialized worker."""
import fcntl
import grp
import json
import logging
import os
from pathlib import Path
import pwd
import secrets
import socket
import socketserver
import struct
import threading
from time import monotonic as clock

from . import release, sources, updates
from .policy import Error, decode, load, require, trusted_dir
from .fstab import Fstab
from .reader import Reader
from .storage import Storage

SOCKET = Path('/run/nbx-maint/control.sock')
TTL = 600
BAD_REQUEST = (400, {'error': 'Requête de maintenance invalide.'})
DENIED = (403, {'error': 'Option ou profil non autorisé par la politique locale.'})
UNAVAILABLE = (503, {'error': 'Maintenance indisponible : vérifier le service local.'})


class Controller:
    def __init__(self, cfg, player, storage, loader=load):
        self.cfg, self.player, self.storage = cfg, player, storage
        self.loader = loader
        self.releases = [p['id'] for p in cfg['git'] if release.repository(p)]
        self.lock = threading.Lock()
        self.busy = False
        self.job = None
        self.pending = None

    def _expire(self):
        if self.pending and clock() >= self.pending['until']:
            self.pending = None

    def status(self):
        with self.lock:
            self._expire()
            job = self.job
            if self.pending:
                job = dict(job, token=self.pending['token'],
                           expires_in=max(0, int(self.pending['until'] - clock())))
            busy = self.busy
        return 200, dict(git=self.cfg['git'], apt=self.cfg['apt'], mounts=self.storage.list(),
                         busy=busy, job=job, releases=list(self.releases))

    def dispatch(self, body):
        if not isinstance(body, dict):
            return BAD_REQUEST
        if body.get('action') == 'care':
            from . import care
            return care.dispatch(self, body)
        if body == {'action': 'status'}:
            return self.status()
        with self.lock:
            if self.busy:
                return 409, {'error': 'Une opération est déjà en cours.'}
            action = body.get('action')
            profile = plan = None
            keys = body.keys()
            if action == 'apply':
                if keys != {'action', 'confirm', 'token'} or body['confirm'] is not True:
                    return BAD_REQUEST
                self._expire()
                if not self.pending or body['token'] != self.pending['token']:
                    return 409, {'error': 'Aperçu absent, remplacé ou expiré. Vérifiez à nouveau.'}
                profile, plan = self.pending['profile'], self.pending['plan']
                action = self.pending['action']
            elif action == 'apt_preview' and keys == {'action'}:
                if not self.cfg['apt']:
                    return DENIED
            elif action in sources.ACTIONS:
                if not sources.valid_request(body):
                    return BAD_REQUEST
                profile = next((p for p in self.cfg.get('sources', ()) if p['id'] == body['id']), None)
                if not profile:
                    return DENIED
                if action in ('source_edit', 'source_add'):
                    if body['mode'] == 'insert' and profile['type'] != 'usb':
                        return BAD_REQUEST
                    plan = dict(mode=body['mode'], label=body['label'])
            elif action in ('git_preview', 'release_preview', 'mount', 'unmount', 'reconnect'):
                git = action in ('git_preview', 'release_preview')
                fields = {'action', 'id'}
                if not git:
                    fields.add('confirm')
                    if body.get('confirm') is not True:
                        return BAD_REQUEST
                if action == 'reconnect':
                    fields.add('enabled')
                    if type(body.get('enabled')) is not bool:
                        return BAD_REQUEST
                if keys != fields:
                    return BAD_REQUEST
                choices = self.cfg['git' if git else 'mounts']
                profile = next((p for p in choices if p['id'] == body['id']), None)
                if action == 'release_preview' and body['id'] not in self.releases:
                    return DENIED
                if not profile or (action == 'reconnect' and 'reconnect' not in profile):
                    return DENIED
            else:
                return BAD_REQUEST
            # Consume any previous preview *before* starting a new manual task.
            self.pending = None
            self.busy = True
            self.job = dict(id=secrets.token_hex(8), action=action, state='running',
                            profile=profile['id'] if profile else None)
            worker = threading.Thread(target=self._work, args=(self.job, profile, plan, body.get('enabled')),
                                      daemon=True)
            try:
                worker.start()
            except RuntimeError:
                self.busy, self.job = False, None
                return UNAVAILABLE
            return 202, {'job': self.job}

    def _work(self, job, profile, plan, enabled):
        action = job['action']
        pending = None
        try:
            require(self.loader() == self.cfg, 'Politique modifiée : redémarrez le service de maintenance.')
            if action == 'git_preview':
                result = updates.git_preview(profile, self.player)
            elif action == 'release_preview':
                result = updates.release_preview(profile, self.player)
            elif action == 'release_apply':
                result = updates.release_apply(profile, self.player, plan, Reader(self.player[0]),
                                               self.cfg['media_root'])
            elif action == 'apt_preview':
                result = updates.apt_preview()
            elif action == 'git_apply':
                result = updates.git_apply(profile, self.player, plan)
            elif action == 'apt_apply':
                result = updates.apt_apply(plan)
            else:
                result = self.storage.change(action, profile, plan if action in sources.ACTIONS else enabled)
            if action.endswith('_preview') and result['count']:
                pending = dict(plan=result, profile=profile, action=action.removesuffix('_preview') + '_apply',
                               token=secrets.token_hex(16), until=clock() + TTL)
            public = {key: value for key, value in result.items() if key != 'digest'}
            finished = dict(job, state='done', result=public)
        except Error as exc:
            finished = dict(job, state='failed', error=str(exc))
        except Exception as exc:
            # Never reflect OS paths, subprocess output, credentials or tracebacks to the socket.
            logging.error('%s: %s', action, type(exc).__name__)
            finished = dict(job, state='failed', error='Échec local : vérifier les fichiers, droits et services.')
        logging.info('%s %s %s: %s', job['id'], action, job['profile'], finished['state'])
        with self.lock:
            self.job, self.pending, self.busy = finished, pending, False

    def tick(self):
        with self.lock:
            if self.busy:
                return
            self.busy = True
        try:
            if self.loader() == self.cfg:
                self.storage.auto()
        except Exception as exc:
            logging.error('USB: %s', type(exc).__name__)
        finally:
            with self.lock:
                self.busy = False

    def watch(self):
        stop = threading.Event()
        while True:
            self.tick()
            stop.wait(15)


def authorized(conn, web_uid):
    creds = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize('3i'))
    _, uid, _ = struct.unpack('3i', creds)
    return uid in (0, web_uid)


def exchange(conn, controller):
    """One JSON line, 4 KiB total, fixed read deadline even for a slow sender."""
    try:
        data = bytearray()
        deadline = clock() + 1
        while b'\n' not in data and len(data) < 4096:
            conn.settimeout(max(0.001, deadline - clock()))
            part = conn.recv(4096 - len(data))
            if not part or clock() >= deadline:
                break
            data.extend(part)
        require(data.endswith(b'\n') and data.count(b'\n') == 1)
        request = decode(data.decode('utf-8'))
        require(isinstance(request, list) and len(request) == 2 and request[0] == 'maintenance')
        reply = controller.dispatch(request[1])
    except (Error, UnicodeError, socket.timeout):
        reply = BAD_REQUEST
    except Exception as exc:
        logging.error('RPC: %s', type(exc).__name__)
        reply = UNAVAILABLE
    conn.settimeout(1)
    conn.sendall((json.dumps(reply, ensure_ascii=False, separators=(',', ':')) + '\n').encode())


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            if authorized(self.request, self.server.web_uid):
                exchange(self.request, self.server.controller)
        except OSError:
            pass  # peer disconnected; a started operation still owns the worker


def storage_backend(cfg, actor):
    if cfg.get('sources'):
        return sources.Sources(cfg, actor, Reader(actor[0])), True
    legacy = Storage(cfg, actor)
    if cfg['mounts']:
        legacy.reader = Reader(actor[0])
        legacy.fstab = Fstab()
    return legacy, bool(legacy.auto_flags)


def main():
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    require(os.geteuid() == 0, 'Service système requis.')
    cfg = load()
    player = pwd.getpwnam('nostalgiabox')
    actor = (player.pw_uid, player.pw_gid)
    uid, gid = pwd.getpwnam('nbxweb').pw_uid, grp.getgrnam('nbxweb').gr_gid
    require(min(*actor, uid, gid) > 0 and actor[0] != uid, 'Comptes de service non valides.')
    trusted_dir(SOCKET.parent)
    # Hold a single-instance lock for the process lifetime, before removing a stale socket.
    lock_fd = os.open(SOCKET.parent, os.O_DIRECTORY | os.O_RDONLY)
    fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    SOCKET.unlink(missing_ok=True)
    storage, watch = storage_backend(cfg, actor)
    controller = Controller(cfg, actor, storage)
    with socketserver.UnixStreamServer(str(SOCKET), Handler) as server:
        os.chown(SOCKET, 0, gid)
        os.chmod(SOCKET, 0o660)
        server.web_uid = uid
        server.controller = controller
        if watch:
            threading.Thread(target=controller.watch, daemon=True).start()
        server.serve_forever()
