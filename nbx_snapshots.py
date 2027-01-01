"""Private rolling Studio exports. Only the player can validate or restore them."""
import hashlib
import json
import os
import re
import stat
import tempfile
import threading
import time
from pathlib import Path


LIMIT = 3584 * 1024
ID = re.compile(r'[0-9]{19}-[a-f0-9]{64}')


def valid(days, keep):
    return type(days) is int and days in (0, 1, 7) and type(keep) is int and 1 <= keep <= 30


def atomic(path, raw):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        try:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def read(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError()
        return f.read(LIMIT+1)


class Snapshots:
    def __init__(self, state, rpc, clock=time.time):
        self.folder = Path(state) / 'snapshots' if state else None
        self.rpc, self.clock = rpc, clock
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.failed = False
        self.retry_after = 0

    def _items(self):
        items = []
        for p in self.folder.glob('*.json'):
            if ID.fullmatch(p.stem) and stat.S_ISREG(p.lstat().st_mode):
                items.append(dict(id=p.stem, time=int(p.stem[:19])//1000000000, size=p.stat().st_size))
        return sorted(items, key=lambda x: x['id'], reverse=True)

    def _save(self, keep):
        code, data = self.rpc('portable', {'op':'export'})
        if code != 200 or not isinstance(data.get('file'), str):
            raise ValueError()
        raw = data['file'].encode()
        if len(raw) > LIMIT or json.loads(raw).get('format') != 'nbx-studio-1':
            raise ValueError()
        stamp = int(self.clock()*1000000000)
        key = f'{stamp:019d}-' + hashlib.sha256(raw).hexdigest()
        path = self.folder / (key+'.json')
        atomic(path, raw)
        if read(path) != raw:
            raise ValueError()
        others = [x for x in self._items() if x['id'] != key]
        for item in others[keep-1:]:
            (self.folder / (item['id']+'.json')).unlink()
        self.failed = False
        self.retry_after = 0

    def _request(self, body, automatic):
        self.folder.mkdir(mode=0o700, exist_ok=True)
        st = self.folder.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.geteuid() or st.st_mode & 0o077:
            raise ValueError()
        policy = self.folder / 'policy.json'
        try:
            days, keep = json.loads(read(policy))
        except FileNotFoundError:
            days, keep = 0, 7
        if not valid(days, keep):
            raise ValueError()
        op = body.get('op')
        if automatic:
            if not days or self.clock() < self.retry_after:
                return
            items = self._items()
            if items and 0 <= self.clock()-items[0]['time'] < days*86400:
                return
            self._save(keep)
            return
        if op == 'policy' and set(body)=={'op','days','keep'} and valid(body['days'], body['keep']):
            days, keep = body['days'], body['keep']
            atomic(policy, json.dumps([days, keep]).encode())
        elif body == {'op':'save'}:
            self._save(keep)
        elif op in ('download', 'preview'):
            key = body.get('id')
            if not isinstance(key, str) or not ID.fullmatch(key):
                return 400, {}
            raw = read(self.folder / (key+'.json'))
            if len(raw)>LIMIT or hashlib.sha256(raw).hexdigest() != key[20:]:
                return 409, {}
            if op == 'download' and set(body)=={'op','id'}:
                return 200, {'file':raw.decode()}
            if op == 'preview' and set(body)=={'op','id','revision'} and type(body['revision']) is int:
                return self.rpc('portable', dict(op='preview', revision=body['revision'], file=raw.decode()))
            return 400, {}
        elif body != {'op':'list'}:
            return 400, {}
        return 200, dict(days=days, keep=keep, items=self._items(), failed=self.failed)

    def request(self, body, automatic=False):
        if not self.folder:
            return 503, {}
        with self.lock:
            try:
                return self._request(body, automatic)
            except (OSError, ValueError, TypeError, RecursionError, AttributeError):
                if automatic or body == {'op':'save'}:
                    self.failed = True
                    self.retry_after = self.clock()+3600
                return 503, {}

    def tick(self):
        self.request({}, automatic=True)

    def run(self):
        while not self.stop.wait(60):
            self.tick()
