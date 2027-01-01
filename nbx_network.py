"""Local IPv4 diagnostics for Studio. No shell, privilege or NAS file access."""
import fcntl
import ipaddress
import json
import tempfile
import threading
import time
import os
import re
import socket
import ssl
import struct
import sys
from pathlib import Path


LAN = tuple(map(ipaddress.ip_network, ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')))


def lan(address):
    if not isinstance(address, str):
        return False
    try:
        ip = ipaddress.IPv4Address(address)
        return any(ip in prefix for prefix in LAN)
    except ValueError:
        return False


def text(path):
    try:
        return path.read_text(encoding='ascii').strip()
    except (OSError, UnicodeError):
        return ''


def certificate_ips(cert):
    # Informational only: presence of the IP SAN does not prove client trust.
    try:
        info = ssl._ssl._test_decode_cert(os.fspath(cert))
        return {ip for kind, ip in info.get('subjectAltName', ()) if kind == 'IP Address'}
    except (AttributeError, OSError, ValueError):
        return set()


def interfaces():
    if not sys.platform.startswith('linux'):
        return []
    rows = []
    # glibc's if_nameindex needs AF_NETLINK, unavailable in the web sandbox.
    try:
        roots = sorted(Path('/sys/class/net').iterdir())
    except OSError:
        return []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        for root in roots:
            name = root.name
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,14}', name):
                continue
            if text(root / 'type') != '1' or not (root / 'device').is_dir():
                continue
            try:
                # Linux SIOCGIFADDR works even with AF_NETLINK blocked by systemd.
                data = fcntl.ioctl(sock, 0x8915, struct.pack('256s', name.encode('ascii')))
                address = socket.inet_ntoa(data[20:24])
            except OSError:
                address = ''
            kind = 'wifi' if (root / 'wireless').exists() or (root / 'phy80211').exists() else 'ethernet'
            speed = text(root / 'speed') if kind == 'ethernet' else ''
            rows.append(dict(name=name, address=address, kind=kind,
                             up=text(root / 'carrier') == '1',
                             speed=int(speed) if speed.isdigit() and 0 < int(speed) < 4294967295 else None))
    return rows


def source_for(peer):
    # A UDP connect selects a source address without sending a datagram.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect((str(ipaddress.IPv4Address(peer)), 445))
            return sock.getsockname()[0]
    except (OSError, ValueError):
        return ''


ADMIN_SOCKET = '/run/nbx-net-admin.sock'


def ipv4_request(data):
    # The optional helper is local and root-owned. The panel never runs ifup.
    try:
        with socket.socket(socket.AF_UNIX) as sock:
            sock.settimeout(4)
            sock.connect(ADMIN_SOCKET)
            sock.sendall(json.dumps(data).encode() + b'\n')
            # Keep connect and diagnostics short. Rollback may run ifdown (10s),
            # ifup (35s) and two inventory snapshots (up to 4s each).
            sock.settimeout({'apply': 22, 'confirm': 12, 'rollback': 60}.get(data.get('action'), 4))
            with sock.makefile('rb') as stream:
                code, result = json.loads(stream.readline(65537))
        if code in (200, 400, 403, 409, 503) and isinstance(result, dict):
            return code, result
    except (OSError, ValueError, TypeError, RecursionError):
        pass
    return 503, {}


def private_state():
    value = os.getenv('STATE_DIRECTORY', '')
    if not os.path.isabs(value) or ':' in value:
        return None
    root = Path(value)
    try:
        info = root.stat()
        if (root.is_dir() and not root.is_symlink() and info.st_uid == os.geteuid()
                and not info.st_mode & 0o077):
            return root
    except OSError:
        pass
    return None


def load(root):
    if root:
        try:
            with (root / 'network.json').open(encoding='ascii') as f:
                data = json.loads(f.read(1024))
            if isinstance(data, dict):
                return data
        except (ValueError, OSError, RecursionError):
            pass
    return {}


def save(root, secondary, peer):
    with tempfile.NamedTemporaryFile(dir=root, mode='w', delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(dict(secondary=secondary, waitPeer=peer), f)
            f.flush()
            os.fsync(f.fileno())
            os.replace(tmp, root / 'network.json')
        finally:
            tmp.unlink(missing_ok=True)


def valid_target(target):
    return (isinstance(target, dict) and set(target) == {'name', 'address'}
            and isinstance(target['name'], str)
            and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,14}', target['name'])
            and lan(target['address']))


def wait_for_wired(root, sleep=time.sleep):
    # Only for the optional, unprivileged dependency of the NAS .mount unit.
    # Never open the mount or reconfigure an interface. Fail open after 20s.
    peer = load(root).get('waitPeer')
    if not lan(peer):
        return
    for _ in range(20):
        source = source_for(peer)
        if source and any(c['kind'] == 'ethernet' and c['up'] and c['address'] == source
                          for c in interfaces()):
            return
        sleep(1)


class Network:
    def __init__(self, server, cert, start=None):
        self.primary, self.port = server.server_address
        self.automatic = self.primary == 'auto'
        self.listeners = {}
        self.covered = certificate_ips(cert)
        self.start = start
        self.lock = threading.Lock()
        self.root = private_state()
        saved = load(self.root)
        target = None if self.automatic else saved.get('secondary')
        self.target = target if valid_target(target) else None
        peer = saved.get('waitPeer')
        self.peer = peer if lan(peer) else None
        self.stop = None
        self.closed = False

    def _cards(self):
        cards = interfaces()
        for row in cards:
            ip = row['address']
            row.update(covered=ip in self.covered, listening=ip in self.listeners,
                       eligible=bool(self.start and row['up'] and lan(ip)
                                     and ip != self.primary and self.primary != '0.0.0.0'))
        return cards

    @staticmethod
    def _available(target, cards):
        return any(row['eligible'] and row['name'] == target['name'] and
                   row['address'] == target['address'] for row in cards)

    def refresh(self):
        # Called by the primary server periodically so late DHCP never blocks it.
        with self.lock:
            if self.closed:
                return
            if self.automatic:
                # Bind each LAN address separately. No dependency on an initial IP,
                # wildcard exposure, or shared Host/Origin between interfaces.
                try:
                    wanted = {r['address'] for r in self._cards() if r['eligible']}
                except OSError:
                    return
                for ip in self.listeners.keys() - wanted:
                    self.listeners.pop(ip)()
                for ip in sorted(wanted - self.listeners.keys()):
                    try:
                        self.listeners[ip] = self.start(ip)
                    except OSError:
                        continue  # Busy or just lost its lease: retry next cycle.
                return
            if not self.target:
                return
            try:
                available = self._available(self.target, self._cards())
                if available and not self.stop:
                    self.stop = self.start(self.target['address'])
                elif not available and self.stop:
                    self.stop()
                    self.stop = None
            except OSError:
                pass  # The configured IP may still be arriving or the port busy.

    def close(self):
        with self.lock:
            self.closed = True
            for stop in self.listeners.values():
                stop()
            self.listeners.clear()
            if self.stop:
                self.stop()
                self.stop = None

    def _change_listener(self, target, cards):
        if target is not None and (not valid_target(target) or not self._available(target, cards)):
            return 400
        if target == self.target and (self.stop or not target):
            return 200
        try:
            stop = self.start(target['address']) if target else None
        except OSError:
            return 409
        try:
            save(self.root, target, self.peer)
        except OSError:
            if stop:
                stop()
            return 503
        if self.stop:
            self.stop()
        self.stop, self.target = stop, target
        return 200

    def request(self, current, data=None):
        with self.lock:
            access = current in self.listeners if self.automatic else current == self.primary
            editable = bool(not self.closed and access and self.root
                            and self.root == private_state())
            cards = self._cards()
            protected = {c['name'] for c in cards if c['address'] == self.primary}
            action = {}
            if data is not None:
                if self.closed or (self.automatic and not access):
                    return 403, {}
                if set(data) == {'secondary'}:
                    if not editable or self.automatic:
                        return 403, {}
                    status = self._change_listener(data['secondary'], cards)
                    if status != 200:
                        return status, {}
                elif data.get('action') in ('apply', 'confirm', 'rollback'):
                    if data['action'] == 'apply':
                        if not isinstance(data.get('name'), str):
                            return 400, {}
                        if data['name'] in protected:
                            return 403, {}
                    action = data
                else:
                    return 400, {}
            secondary = dict(self.target, active=bool(self.stop)) if self.target else None
        code, ipv4 = ipv4_request(action)
        if code != 200:
            if action:
                return code, {}
            ipv4 = dict(available=False, profiles=[], pending=None)
        for profile in ipv4.get('profiles', []):
            if profile['name'] in protected:
                profile['editable'] = False
        return 200, dict(current=current, primary=None if self.automatic else self.primary,
                         automatic=self.automatic, port=self.port, interfaces=cards,
                         editable=editable, secondary=secondary, ipv4=ipv4)


if __name__ == '__main__':
    if sys.argv[1:] != ['--wait-wired'] or os.geteuid() == 0:
        sys.exit(2)
    wait_for_wired(private_state())