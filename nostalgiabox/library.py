"""Local catalogue. No access to media files or network during TV navigation."""
from __future__ import annotations

import base64
from collections import Counter
from contextlib import closing
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import sqlite3
import time

from .local_tv import atomic

log = logging.getLogger(__name__)
EP = re.compile(r'(?i)\bS(\d{1,3})[ ._-]*E(\d{1,4})\b|\b(\d{1,2})x(\d{1,3})\b')
YEAR = re.compile(r'(?<!\d)(?:18[89]\d|19\d\d|20\d\d)(?!\d)')
TECH = re.compile(r'(?i)\b(?:MULTI|TRUEFRENCH|VFF|VOSTFR|FRENCH|VF2|BLU[ -]?RAY|BRRIP|BDRIP|REMUX|REPACK|HDTV|WEB[ .-]?(?:DL|RIP)?|DVD(?:RIP)?|UHD|4K|[XH]26[45]|HEVC|AC3|EAC3|DTS|(?:480|576|720|1080|2160)[pi]|CUSTOM|SAMPLE)\b')
LIMITS = dict(title=160,original=160,year=4,episode=10,subtitle=160,genre=128,overview=2500,
              cast=400,rating=48,certificate=64,date=10,minutes=4,reference=64,tags=256,collections=256,
              introStart=4,introEnd=4)
SHORT = ('title','year','episode','subtitle','genre','minutes')
COMMON = {'title','original','genre','certificate','reference','_art','_banner','_backdrop','tags','collections'}
ARTWORK = {'image': ('_art', (320,480)), 'banner': ('_banner', (960,320)),
           'backdrop': ('_backdrop', (960,540))}


def infer(path):
    stem = path.stem.replace('_',' ')
    parent = path.parent.name.replace('_',' ')
    episode = EP.search(stem)
    raw = parent if not episode and YEAR.search(parent) and TECH.search(parent) else stem
    season = re.fullmatch(r'(?i)(?:saison|season|s)[ .-]*(\d{1,3})', parent)
    if season and len(path.parts) >= 3:
        number = re.match(r'^(\d{1,3})(?:\s*[-–.]\s+|$)', stem)
        if not episode and number:
            episode = EP.fullmatch(f'S{season[1]}E{number[1]}')
        if episode and (number or not stem[:episode.start()].strip(' .-')):
            raw = path.parent.parent.name.replace('_',' ') + ' ' + episode[0]
    raw = re.sub(r'[.]+', ' ', raw)
    codes = TECH.search(raw)
    head = raw[:codes.start()] if codes else raw
    years = [m for m in YEAR.finditer(head) if head[:m.start()].strip(' ()[]-')]
    year = years[-1] if years else None
    if year:
        head = head[:year.start()]
    tag = ''
    if episode:
        s,e = episode.group(1,2) if episode[1] else episode.group(3,4)
        tag = f'S{int(s):02d}E{int(e):02d}'
        head = EP.split(head,1)[0].strip(' -') or path.parts[0]
    title = re.split(r'(?i)\s+AKA\s+', head)[0].strip(' -([{') or stem
    return {'title':' '.join(title.split())[:160], 'episode':tag, 'year':year[0] if year else '',
            'sample':bool(re.search(r'(?i)\bsample\b',stem)),
            'quality':next(iter(re.findall(r'(?i)\b(?:480|576|720|1080|2160)[ip]\b',stem+' '+parent)), '').lower()}


def labels(text):
    unique = {}
    for value in text.split(','):
        value = value.strip()
        if value:
            unique.setdefault(value.casefold(), value)
    return list(unique.values())


def valid(fields):
    if type(fields) is not dict or set(fields)-LIMITS.keys():
        return False
    if any(type(s) is not str or len(s)>LIMITS[k] or not s.isprintable() for k,s in fields.items()):
        return False
    if fields.get('introStart') or fields.get('introEnd'):
        start, end = fields.get('introStart') or '0', fields.get('introEnd', '')
        if (not re.fullmatch('[0-9]{1,4}', start) or not re.fullmatch('[0-9]{1,4}', end)
                or not int(start) < int(end) <= 3600):
            return False
    for field in ('tags', 'collections'):
        items = labels(fields.get(field, ''))
        if len(items) > 16 or any(len(item) > 64 for item in items):
            return False
    return all(not fields.get(k) or re.fullmatch(pattern, fields[k]) for k,pattern in
               [('year',r'[12][0-9]{3}'),('episode',r'S[0-9]{1,3}E[0-9]{1,4}'),
                ('minutes',r'[1-9][0-9]{0,3}'),('date',r'[0-9]{4}-[0-9]{2}-[0-9]{2}')])


def identity(root):
    # Hash mount identity locally: never send a network share or host to clients.
    value = os.getenv('NBX_SOURCE_ID','')
    if not value:
        try:
            for line in Path('/proc/self/mountinfo').read_text().splitlines():
                head,tail = line.split(' - ',1)
                if head.split()[4].replace(r'\040',' ') == str(root) and tail.split()[0]!='autofs':
                    value = ' '.join(tail.split()[:2])
        except (OSError,ValueError,IndexError):
            pass
    return hashlib.sha256(f'{root}\0{value}'.encode()).hexdigest()


class Library:
    def __init__(self, state, root):
        from .inspection import Inspection
        self.folder = state/'library'
        self.inspection = Inspection(self.folder)
        self.db = self.folder/'catalogue.sqlite3'
        self.images = state/'cache'/'posters'
        self.root = root
        self.entries = {}
        self.paths = {}
        self.ready = False
        self.offline = False
        self.revision = 0
        self.added = {}

    def connect(self):
        self.folder.mkdir(parents=True,mode=0o700,exist_ok=True)
        if self.folder.is_symlink() or self.db.is_symlink():
            raise OSError()
        return sqlite3.connect(self.db,timeout=.15)

    def sync(self, index):
        roots = getattr(index,'roots',{})
        missing = getattr(index,'offline',set())
        self.entries, self.paths, self.sources = {}, {}, {}
        self.added = {}
        self.revision += 1
        self.ready = True
        self.offline = not index or bool(missing)
        self.inactive = set()
        self.offline_signatures = {}
        aliases = roots.keys() | (missing - {None})
        primary = {k:p for name,group in index.items() if name not in aliases for k,p in group.items()}
        fingerprints = getattr(index,'identities',{})
        self._sync_source(self.root, None, primary, fingerprints, not index or None in missing)
        for alias in sorted(aliases):
            self._sync_source(roots.get(alias), alias, index.get(alias,{}), fingerprints, alias in missing)

        self.inspection.sync(self, index)

    def intro(self, key):
        fields = self.entries[key][3]
        if fields.get('introEnd'):
            return [int(fields.get('introStart') or 0), int(fields['introEnd'])]
        return self.inspection.get(key).get('intro', [])

    def _sync_source(self, root, alias, paths, fingerprints, offline):
        # Logical directories are for the UI; only the real root can locate TV artwork.
        lookup = str(self.root) if not alias else str(self.root) + '\0' + alias
        src = identity(root) if root is not None else None
        now = {}
        for key,path in paths.items():
            relative = path.relative_to(root)
            if alias:
                relative = Path(alias) / relative
            now[key] = (relative.as_posix(), ':'.join(map(str,fingerprints.get(path,()))))
        added = {}
        try:
            with closing(self.connect()) as db, db:
                db.executescript("""
                CREATE TABLE IF NOT EXISTS files (source TEXT, id TEXT, path TEXT, signature TEXT,
                    active INTEGER, PRIMARY KEY(source,id));
                CREATE TABLE IF NOT EXISTS corrections (source TEXT, id TEXT, revision INTEGER, fields TEXT,
                    PRIMARY KEY(source,id));
                CREATE TABLE IF NOT EXISTS discovery (source TEXT, id TEXT, added INTEGER,
                    PRIMARY KEY(source,id));
                CREATE TABLE IF NOT EXISTS roots (root TEXT PRIMARY KEY, source TEXT);
                """)
                if offline:
                    stored = db.execute('SELECT source FROM roots WHERE root=?',(lookup,)).fetchone()
                    if stored and (alias or not os.getenv('NBX_SOURCE_ID')):
                        src = stored[0]
                old = {key:(path,sig) for key,path,sig in db.execute(
                    'SELECT id,path,signature FROM files WHERE source=? AND active=1',(src,))}
                if offline:
                    now = old
                elif old != now or not old:
                    db.execute('INSERT OR REPLACE INTO roots VALUES(?,?)',(lookup,src))
                    counts = Counter(sig for _,sig in old.values())
                    fresh = Counter(sig for _,sig in now.values())
                    gone = {old[k][1]:k for k in old.keys()-now.keys()}
                    db.execute('UPDATE files SET active=0 WHERE source=?',(src,))
                    for key in now.keys()-old.keys():
                        sig = now[key][1]
                        if sig and sig in gone and counts[sig] == fresh[sig] == 1:
                            db.execute('UPDATE OR IGNORE discovery SET id=? WHERE source=? AND id=?',
                                       (key,src,gone[sig]))
                            db.execute('UPDATE OR IGNORE corrections SET id=?, revision=revision+1 WHERE source=? AND id=?',
                                       (key,src,gone[sig]))
                    db.executemany('INSERT OR REPLACE INTO files VALUES(?,?,?,?,1)',
                                   ((src,k,p,s) for k,(p,s) in now.items()))
                # Backfill 1.5 catalogues once, using first observation, not filesystem mtime.
                added = dict(db.execute('SELECT id,added FROM discovery WHERE source=?', (src,)))
                if now.keys() - added.keys():
                    stamp = int(time.time())
                    db.executemany('INSERT INTO discovery VALUES(?,?,?)',
                                   ((src,k,stamp) for k in now.keys()-added.keys()))
                    added.update(dict.fromkeys(now.keys()-added.keys(), stamp))
                saved = {k:(rev,json.loads(raw)) for k,rev,raw in db.execute(
                    'SELECT id,revision,fields FROM corrections WHERE source=?',(src,)) if k in now}
        except (OSError,sqlite3.Error,ValueError):
            log.warning('Studio: local catalogue unavailable; using filenames only')
            saved = {}
            self.ready = False
        for k,(rel,signature) in now.items():
            if rel.startswith('/') or '..' in Path(rel).parts or len(Path(rel).parts)<2:
                continue
            if k in self.entries or (alias and Path(rel).parts[0] != alias):
                continue
            if offline:
                self.inactive.add(k)
                self.offline_signatures[k] = signature
            self.sources[k] = src
            if k in added:
                self.added[k] = added[k]
            rev,fields = saved.get(k,(0,{}))
            self.entries[k] = (Path(rel),infer(Path(rel)),rev,fields)
            if k in paths:
                self.paths[paths[k]] = k

    def meta(self,key):
        if key not in self.entries:
            return {}
        _,auto,revision,fields = self.entries[key]
        combined = {**auto,**fields}
        return {**auto, **{k:combined[k] for k in SHORT if combined.get(k)},'revision':revision,
                **({'added': self.added[key]} if key in self.added else {}),
                **{k: labels(fields[k]) for k in ('tags', 'collections') if fields.get(k)},
                'manual':bool(fields) and not fields.get('_auto'), 'automatic':bool(fields.get('_auto')),
                'complete':bool(combined.get('overview') and combined.get('genre')),
                'art':bool(fields.get('_art')),
                # A series edit can bump every revision while retaining existing covers.
                **({'art_id':fields['_art'][:16]} if fields.get('_art') else {})}

    def label(self,path):
        from .tv_osd import title
        if path not in self.paths:
            return title(path)
        m = self.meta(self.paths[path])
        return ' · '.join(v for v in [m['title'],m['episode'],m.get('subtitle')] if v)

    def detail(self,path):
        return self.entries[self.paths[path]][3] if path in self.paths else {}

    def summary(self, key):
        # Discovery is used for rules and single cards, not the bulk editor.
        item = self.meta(key)
        item.pop('added', None)
        return item

    def cached(self):
        groups = {}
        for key,(path,_,_,_) in self.entries.items():
            groups.setdefault(path.parts[0],[]).append(dict(id=key,title='/'.join(path.parts[1:]),
                                                         season=None,meta=self.summary(key)))
        return groups

    def cover(self,path):
        return self._cover(self.detail(path))

    def _cover(self, fields, field='_art'):
        h = fields.get(field)
        if not h or not re.fullmatch('[a-f0-9]{64}',h):
            return None
        p = self.images/(h+'.jpg')
        if not p.is_symlink() and p.is_file() and p.resolve()==p and p.stat().st_size<=65536:
            return p
        return None

    def _trim(self, limit):
        if not self.images.exists():
            return
        if self.images.resolve()!=self.images:
            raise OSError()
        size = 0
        for p in sorted(self.images.glob('*.jpg'),key=lambda f:f.lstat().st_mtime_ns,reverse=True):
            if not p.is_symlink() and re.fullmatch('[a-f0-9]{64}',p.stem) and p.is_file():
                size += p.stat().st_size
                if size>limit:
                    p.unlink()

    def _store(self, raw, size=(320,480)):
        from PIL import Image,ImageOps
        from io import BytesIO
        if not isinstance(raw,str) or len(raw)>88000:
            raise ValueError()
        data = base64.b64decode(raw,validate=True)
        try:
            decoded = Image.open(BytesIO(data),formats=('JPEG',))
        except Image.DecompressionBombError as exc:
            raise ValueError() from exc
        with decoded as image:
            if max(image.size)>1280 or image.width*image.height>1000000:
                raise ValueError()
            for quality in (78, 60, 42, 30):
                out = BytesIO()
                ImageOps.contain(image.convert('RGB'),size).save(out,'JPEG',quality=quality)
                if out.tell() <= 65536:
                    break
        data = out.getvalue()
        if len(data)>65536:
            raise ValueError()
        h = hashlib.sha256(data).hexdigest()
        if self.images.resolve()!=self.images:
            raise OSError()
        atomic(self.images/(h+'.jpg'),data)
        mib = os.getenv('NBX_CACHE_MB','64')
        self._trim(max(1,min(512,int(mib) if re.fullmatch('[0-9]{1,3}',mib) else 64))*1024**2)
        return h

    def _job(self, key):
        _, auto, revision, fields = self.entries[key]
        if revision or fields or auto['sample'] or key in self.inactive:
            return None
        return dict(id=key, source=self.sources[key], title=auto['title'],
                    year=auto['year'], episode=auto['episode'])

    def enrichment(self, body):
        # Private bus only: no paths, no media IO and no network calls here.
        if not self.ready:
            return 503, {}
        offset = body.get('offset')
        if set(body) == {'offset'} and type(offset) is int and 0 <= offset <= 30000:
            from itertools import islice
            jobs = [job for k in islice(self.entries, offset, offset + 128)
                    if (job := self._job(k)) is not None]
            return 200, {'jobs':jobs, 'next':offset + 128 if offset + 128 < len(self.entries) else None}
        job = body.get('job')
        if (set(body) != {'job','fields','image'} or not isinstance(job,dict)
                or type(job.get('id')) is not str):
            return 400, {}
        key = job['id']
        if key not in self.entries or self._job(key) != job:
            return 409, {}
        fields = body['fields']
        if (not valid(fields) or not fields.get('reference') or not fields.get('title')
                or fields.get('episode','') != job['episode']):
            return 400, {}
        return self.request(dict(op='save', id=key, revision=0, fields=fields,
                                 image=body['image']), automatic=True)

    def request(self, body, *, automatic=False):
        if body.get('op') in ('inspect','inspect_status','inspect_stop'):
            return self.inspection.request(body)
        if body.get('op') in ('filters', 'filter_save', 'filter_remove'):
            from .collections_ui import filters
            return filters(self, body)
        if body.get('op') == 'inspect_report':
            from .collections_ui import report
            return report(self, body)
        if body.get('op') == 'gaps':
            from .collections_ui import gaps
            return gaps(self, body)
        if body=={'op':'purge','confirm':True} and body['confirm'] is True:
            try:
                self._trim(0)
                return 200, {}
            except OSError:
                return 503, {}
        key = body.get('id'); op = body.get('op')
        if type(key) is not str or key not in self.entries:
            return 400, {}
        rel,auto,rev,fields = self.entries[key]
        if op == 'get' and (set(body) == {'op','id'} or
                            (set(body) == {'op','id','visuals'} and body['visuals'] is True)):
            artwork = {'technical': self.inspection.get(key)} if body.get('visuals') else {}
            for name, (field, _) in ARTWORK.items():
                if name != 'image' and not body.get('visuals'):
                    continue
                try:
                    image = self._cover(fields, field)
                    artwork[name] = base64.b64encode(image.read_bytes()).decode() if image else None
                except OSError:
                    artwork[name] = None
            return 200,dict(meta=self.meta(key), **artwork,
                            fields={k:v for k,v in {**auto,**fields}.items() if k in LIMITS})
        if (op!='save' or set(body)-{'op','id','revision','fields','scope'}-ARTWORK.keys()
                or not valid(body.get('fields'))):
            return 400, {}
        if not self.ready:
            return 503, {}
        if type(body.get('revision')) is not int or body['revision']!=rev:
            return 409, {}
        scope = body.get('scope','one')
        if scope not in ('one','series') or (scope=='series' and not auto['episode']):
            return 400, {}
        change = {k:v.strip() for k,v in body['fields'].items() if v.strip()}
        for name, (field, size) in ARTWORK.items():
            if name not in body:
                if field in fields:
                    change[field] = fields[field]
            elif body[name] is not None:
                try:
                    change[field] = self._store(body[name], size)
                except (ImportError, OSError, ValueError, SyntaxError, OverflowError):
                    return 400, {}
        if automatic:
            change['_auto'] = True
        updates = {key:change}
        if scope=='series':
            common = {k:v for k,v in change.items() if k in COMMON}
            if not common:
                return 400, {}
            for other,(file,info,_,prior) in self.entries.items():
                if (other!=key and self.sources[key]==self.sources[other] and info['episode'] and rel.parts[0]==file.parts[0]
                        and auto['title'].casefold()==info['title'].casefold()):
                    updates[other] = {**common,**prior}
        try:
            with closing(self.connect()) as db, db:
                db.executemany('INSERT OR REPLACE INTO corrections VALUES(?,?,?,?)',
                    ((self.sources[k],k,self.entries[k][2]+1,json.dumps(v)) for k,v in updates.items()))
        except (sqlite3.Error,OSError):
            return 503, {}
        self.revision += 1
        for k,v in updates.items():
            file,info,n,_ = self.entries[k]
            self.entries[k] = file,info,n+1,v
        return 200,{'changes':{k:self.meta(k) for k in updates}}