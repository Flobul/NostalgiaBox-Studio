"""Optional local ifupdown service. Never runs inside the HTTPS process."""
import hashlib
import ipaddress
import json
import os
import re
import secrets
import socket
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

NAME = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,14}')
FIELDS = ('address', 'netmask', 'gateway', 'dns-nameservers', 'metric')
LAN = tuple(map(ipaddress.IPv4Network, ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')))


def blocks(path, text):
    """Only a single, self-contained interfaces file. Fail closed on includes."""
    lines = text.splitlines(keepends=True)
    headers = []
    for i, line in enumerate(lines):
        words = line.split()
        if not words or words[0].startswith('#'):
            continue
        if line.rstrip().endswith('\\') or words[0] in ('mapping', 'rename'):
            return {}
        if words[0] in ('source', 'source-directory'):
            folder = path.parent / 'interfaces.d'
            if (words not in (['source', '/etc/network/interfaces.d/*'],
                              ['source-directory', '/etc/network/interfaces.d'])
                    or (folder.exists() and any(folder.iterdir()))):
                return {}
        if words[0] in ('auto', 'iface', 'source', 'source-directory') or words[0].startswith('allow-'):
            headers.append(i)
    result = {}
    for i, end in zip(headers, headers[1:] + [len(lines)]):
        words = lines[i].split()
        if words[0] != 'iface' or len(words) < 2:
            continue
        name = words[1]
        if name in result or len(words) != 4 or words[2:] not in (['inet', 'dhcp'], ['inet', 'static']):
            result[name] = None
            continue
        opts, keep = {}, []
        for line in lines[i+1:end]:
            pair = line.split(None, 1)
            if not pair or pair[0].startswith(('#', 'wpa-')):
                keep.append(line)
            elif len(pair) == 2 and pair[0] in FIELDS and pair[0] not in opts:
                opts[pair[0]] = pair[1].strip()
            else:
                result[name] = None
                break
        else:
            result[name] = (i, end, keep, words[3], opts)
    return {k: v for k, v in result.items() if v and k != 'lo' and NAME.fullmatch(k)}


def revision(text):
    return hashlib.sha256(text.encode()).hexdigest()


def config(path, names):
    text = path.read_text()
    profiles = {}
    for name, (_, _, _, mode, opts) in blocks(path, text).items():
        if name not in names:
            continue
        address, _, prefix = opts.get('address', '').partition('/')
        try:
            mask = opts.get('netmask', prefix)
            if mask:
                mask = str(ipaddress.IPv4Network('0.0.0.0/' + mask).netmask)
            if mode == 'static' and not (address and mask):
                continue
            profiles[name] = dict(name=name, mode=mode, address=address, mask=mask,
                                  gateway=opts.get('gateway', ''), metric=opts.get('metric', ''),
                                  dns=opts.get('dns-nameservers', '').split(), editable=True,
                                  revision=revision(text))
        except ValueError:
            continue
    return profiles

APPLY = {'action', 'name', 'mode', 'address', 'mask', 'gateway', 'dns', 'metric', 'confirm', 'revision'}


def render(path, text, data):
    if (set(data) != APPLY or data['action'] != 'apply' or data['confirm'] is not True
            or not all(isinstance(data[k], str) for k in APPLY - {'dns', 'confirm'})
            or not isinstance(data['dns'], list) or len(data['dns']) > 2
            or not all(isinstance(v, str) for v in data['dns'])):
        raise ValueError
    name, mode, metric = data['name'], data['mode'], data['metric']
    group = blocks(path, text).get(name)
    if not group or mode not in ('dhcp', 'static'):
        raise ValueError
    if metric and (not re.fullmatch('[0-9]{1,5}', metric) or int(metric) > 65535):
        raise ValueError
    address, mask, gateway = data['address'], data['mask'], data['gateway']
    opts = {}
    if mode == 'dhcp':
        if address or mask or gateway or data['dns']:
            raise ValueError
    else:
        ip = ipaddress.IPv4Address(address)
        net = ipaddress.IPv4Network((ip, mask), strict=False)
        if (str(net.netmask) != mask or not any(net.subnet_of(p) for p in LAN)
                or ip in (net.network_address, net.broadcast_address)):
            raise ValueError
        opts.update(address=str(ip), netmask=mask)
        if gateway:
            gw = ipaddress.IPv4Address(gateway)
            if gw not in net or gw in (ip, net.network_address, net.broadcast_address):
                raise ValueError
            opts['gateway'] = str(gw)
        if data['dns']:
            servers = list(map(ipaddress.IPv4Address, data['dns']))
            if any(d.is_unspecified or d.is_multicast or d.is_reserved for d in servers):
                raise ValueError
            opts['dns-nameservers'] = ' '.join(map(str, servers))
    if metric:
        opts['metric'] = str(int(metric))
    lines = text.splitlines(keepends=True)
    i, end, keep, _, _ = group
    lines[i:end] = [f'iface {name} inet {mode}\n', *(f'    {k} {v}\n' for k, v in opts.items()), *keep]
    return ''.join(lines)

def atomic(path, text, mode=0o600):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode='w', delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(text)
            out.flush()
            os.fchmod(out.fileno(), mode)
            os.fsync(out.fileno())
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


class Manager:
    """One trial at a time. Only confirmation writes /etc; recovery uses /run."""
    def __init__(self, path, root, inventory, change, dns=False):
        self.path, self.root = path, root
        self.inventory, self.change, self.dns = inventory, change, dns
        self.trial, self.marker = root / 'trial', root / 'active'
        self.pending = None
        self.deadline = 0
        self.phase = 'idle'

    def recover(self):
        if self.marker.exists():
            name = self.marker.read_text()
            if not NAME.fullmatch(name) or name == 'lo':
                raise ValueError
            self.restore(name)
        else:
            self.clear()

    def clear(self):
        self.marker.unlink(missing_ok=True)
        self.trial.unlink(missing_ok=True)
        self.phase, self.pending = 'idle', None

    def restore(self, name):
        self.phase = 'restoring'
        try:
            self.change('ifdown', self.trial, name)
        except (OSError, subprocess.SubprocessError):
            # A failed ifup may not have installed the trial address at all.
            print('Partial trial cleanup; restoring configured interface', file=sys.stderr)
        self.change('ifup', self.path, name)
        self.clear()

    def tick(self):
        if not self.pending:
            return
        name = self.pending['name']
        if self.phase == 'restoring' or time.monotonic() >= self.deadline:
            self.restore(name)
        elif self.phase == 'queued':
            if self.pending['revision'] != revision(self.path.read_text()):
                self.clear()
                return
            atomic(self.marker, name)
            try:
                self.change('ifdown', self.path, name)
                self.change('ifup', self.trial, name)
                self.phase = 'testing'
            except (OSError, subprocess.SubprocessError):
                self.restore(name)

    def status(self, live):
        rows = config(self.path, live)
        for name, row in rows.items():
            if row['mode'] == 'dhcp':
                for key in ('address', 'mask', 'gateway'):
                    row[key] = live[name].get(key, '')
            if row['dns'] and not self.dns:
                row['editable'] = False
        state = None
        if self.pending:
            p = self.pending
            name = p['name']
            observed = live.get(name, {})
            address = observed.get('address', '')
            ready = (self.phase == 'testing' and bool(address) and time.monotonic() < self.deadline
                     and name in rows and rows[name]['revision'] == p['revision'])
            if p['mode'] == 'static':
                ready = ready and all(observed.get(k, '') == p[k] for k in ('address', 'mask', 'gateway'))
            if p['metric'] and observed.get('gateway'):
                ready = ready and observed.get('metric') == str(int(p['metric']))
            state = dict(name=name, seconds=max(0, int(self.deadline-time.monotonic()+.999)),
                         token=p['token'], ready=ready, address=p['address'] or address)
        return dict(available=True, profiles=[rows[n] for n in sorted(rows)],
                    pending=state, dnsSupported=self.dns)

    def request(self, data):
        if not isinstance(data, dict):
            return 400, {}
        live = self.inventory()
        status = self.status(live)
        if not data:
            return 200, status
        if data.get('action') == 'apply':
            if self.pending:
                return 409, {}
            text = self.path.read_text()
            try:
                proposal = render(self.path, text, data)
            except ValueError:
                return 400, {}
            name = data['name']
            if name not in live:
                return 400, {}
            if (data['revision'] != revision(text) or (data['dns'] and not self.dns)
                    or not any(r['name'] == name and r['editable'] for r in status['profiles'])
                    or any(data['address'] and data['address'] == v.get('address')
                           for n, v in live.items() if n != name)):
                return 409, {}
            atomic(self.trial, proposal)
            try:
                self.change('ifquery', self.trial, name)
            except (OSError, subprocess.SubprocessError):
                self.clear()
                return 503, {}
            self.pending = dict(data, token=secrets.token_urlsafe(24))
            self.deadline, self.phase = time.monotonic()+120, 'queued'
        elif set(data) == {'action', 'token'} and data['action'] in ('confirm', 'rollback'):
            if not self.pending or data['token'] != self.pending['token']:
                return 409, {}
            if data['action'] == 'rollback':
                if self.phase == 'queued':
                    self.clear()
                else:
                    self.restore(self.pending['name'])
            else:
                if not status['pending']['ready']:
                    return 409, {}
                old = self.path.read_text()
                if revision(old) != self.pending['revision'] or time.monotonic() >= self.deadline:
                    return 409, {}
                atomic(self.path, self.trial.read_text(), stat.S_IMODE(self.path.stat().st_mode))
                self.clear()
        else:
            return 400, {}
        return 200, self.status(self.inventory())


def inventory():
    def ip(*args):
        output = subprocess.check_output(['/usr/sbin/ip', '-j', *args],
                                         stderr=subprocess.DEVNULL, timeout=2)
        return json.loads(output)
    routes = ip('-4', 'route', 'show', 'default')
    cards = {}
    for link in ip('address', 'show'):
        name = link['ifname']
        if not NAME.fullmatch(name) or name == 'lo':
            continue
        root = Path('/sys/class/net') / name
        if not (root/'device').is_dir() or (root/'type').read_text().strip() != '1':
            continue
        addresses = [a for a in link.get('addr_info', []) if a.get('family') == 'inet']
        if len(addresses) > 1:
            continue
        row = dict(address='', mask='', gateway='')
        if addresses:
            addr = addresses[0]
            row['address'] = addr['local']
            row['mask'] = str(ipaddress.IPv4Network(('0.0.0.0', addr['prefixlen'])).netmask)
        for route in routes:
            if route.get('dev') == name:
                row['gateway'] = route.get('gateway', '')
                row['metric'] = str(route.get('metric', 0))
                break
        cards[name] = row
    return cards


def change(command, path, name):
    if command not in ('ifquery', 'ifup', 'ifdown') or not NAME.fullmatch(name) or name == 'lo':
        raise ValueError
    args = ['/usr/sbin/' + command, '--no-mappings', '-i', str(path)]
    if command != 'ifquery':
        args.append('--force')  # partial trials may lack an ifstate entry
    subprocess.run([*args, name], check=True, timeout=35 if command == 'ifup' else 10,
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   env={'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C'})


def serve_one(sock, api):
    sock.settimeout(1)
    try:
        with sock.makefile('rb') as stream:
            raw = stream.readline(4097)
        if not raw.endswith(b'\n') or len(raw) > 4096:
            raise ValueError
        result = api.request(json.loads(raw))
    except (ValueError, RecursionError):
        result = 400, {}
    except (OSError, subprocess.SubprocessError):
        result = 503, {}
    sock.sendall(json.dumps(result).encode() + b'\n')


def main():
    import pwd
    import struct
    if (os.geteuid() != 0 or os.getenv('LISTEN_FDS') != '1'
            or os.getenv('LISTEN_PID') != str(os.getpid())):
        sys.exit(2)
    listener = socket.socket(fileno=3)
    listener.settimeout(.5)
    uid = pwd.getpwnam('nbxweb').pw_uid
    path, root = Path('/etc/network/interfaces'), Path('/run/nbx-net-admin')
    for item in (path.parent, path, root):
        info = item.lstat()
        if info.st_uid or info.st_mode & 0o022 or item.is_symlink():
            sys.exit(2)
    if not path.is_file() or path.stat().st_nlink != 1 or path.stat().st_gid != 0:
        sys.exit(2)
    dns = (os.access('/etc/network/if-up.d/000resolvconf', os.X_OK)
           and Path('/etc/resolv.conf').resolve().parent == Path('/run/resolvconf'))
    api = Manager(path, root, inventory, change, dns)
    api.recover()
    while True:
        try:
            conn, _ = listener.accept()
            with conn:
                peer = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
                if struct.unpack('3i', peer)[1] == uid:
                    serve_one(conn, api)
        except OSError:
            pass
        api.tick()


if __name__ == '__main__':
    main()