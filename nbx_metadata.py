"""One opt-in enrichment worker in the unprivileged gateway, never in the player."""
import os
from pathlib import Path
import re
import tempfile
import threading
import time


def _flag():
    root = os.getenv('STATE_DIRECTORY', '')
    if not os.path.isabs(root) or ':' in root:
        raise OSError()
    directory = Path(root)
    st = directory.stat()
    if directory.is_symlink() or st.st_uid != os.geteuid() or st.st_mode & 0o077:
        raise OSError()
    return directory / 'metadata.enabled'


TMDB_LANGUAGES = dict(fr='fr-FR',en='en-US',de='de-DE',es='es-ES',it='it-IT',nl='nl-NL',pt='pt-PT')


def tmdb_language():
    try:
        path = _flag().with_name('tmdb.language')
        if not path.is_symlink() and path.is_file() and path.stat().st_size == 3:
            value = path.read_text(encoding='ascii').strip()
            if value in TMDB_LANGUAGES:
                return value
    except (OSError,ValueError):
        pass
    return 'fr'


def _enabled():
    try:
        path = _flag()
        return (not path.is_symlink() and path.is_file() and path.stat().st_size == 3
                and path.read_bytes() == b'on\n')
    except OSError:
        return False


def safe_title(title):
    return (isinstance(title, str) and 1 < len(title.strip()) <= 160 and title.isprintable()
            and not re.search(r'[/\\:@]|\.\.|\.[A-Za-z0-9]{2,5}$',title)
            and not re.fullmatch(r'(?i)(?:track|episode|part|video|disc|cd|film|saison)?[ ._-]*\d{1,3}',title))


class Metadata:
    def __init__(self, rpc, resolve, delay=3.2):
        self.rpc, self.resolve, self.delay = rpc, resolve, delay
        self.lock = threading.Lock()
        self.wake = threading.Event()
        self.enabled = _enabled()
        self.generation = 0
        self.stopped = False
        self.report = dict(running=False, saved=0, unmatched=0, errors=0, pending=0)
        self.retry_after = {}
        self.transient = {}

    def request(self, body):
        with self.lock:
            if set(body) == {'enabled'} and type(body['enabled']) is bool:
                enabled = body['enabled']
                try:
                    path = _flag()
                    if enabled:
                        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
                            temp = Path(f.name)
                            try:
                                f.write(b'on\n')
                                f.flush()
                                os.fsync(f.fileno())
                                os.replace(temp,path)
                            finally:
                                temp.unlink(missing_ok=True)
                    else:
                        path.unlink(missing_ok=True)
                except OSError:
                    return 503, {}
                if enabled != self.enabled:
                    self.generation += 1
                    self.enabled = enabled
                    self.report.update(running=False,pending=0)
                    self.wake.set()
            elif set(body) == {'tmdb_language'}:
                value = body['tmdb_language']
                if not isinstance(value,str) or value not in TMDB_LANGUAGES:
                    return 400, {}
                if value != tmdb_language():
                    try:
                        path = _flag().with_name('tmdb.language')
                        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
                            temp = Path(f.name)
                            try:
                                f.write((value+'\n').encode('ascii'))
                                f.flush()
                                os.fsync(f.fileno())
                                os.replace(temp,path)
                            finally:
                                temp.unlink(missing_ok=True)
                    except OSError:
                        return 503, {}
                    self.generation += 1
                    self.report.update(running=False,pending=0)
                    if self.enabled:
                        self.wake.set()
            elif body != {'op':'status'}:
                return 400, {}
            return 200, dict(self.report,enabled=self.enabled,tmdb_language=tmdb_language())

    def stop(self):
        with self.lock:
            self.stopped = True
            self.generation += 1
            self.wake.set()

    def run(self):
        while not self.stopped:
            try:
                self.cycle()
            except Exception:
                # Never log queries, credentials or provider error bodies.
                with self.lock:
                    self.report.update(running=False,errors=self.report['errors']+1)
            self.wake.wait(90 if self.enabled else None)

    def cycle(self):
        with self.lock:
            if self.stopped:
                return
            self.wake.clear()
            if not self.enabled:
                return
            generation = self.generation
        offset, jobs = 0, []
        while offset is not None:
            if generation != self.generation:
                return
            status,page = self.rpc('enrichment',{'offset':offset})
            if status != 200:
                raise OSError()
            jobs.extend(page['jobs'])
            offset = page['next']
        now = time.monotonic()
        self.retry_after = {k:v for k,v in self.retry_after.items() if v>now}
        self.transient = {k:v for k,v in self.transient.items() if v>now}
        with self.lock:
            if generation != self.generation:
                return
            self.report.update(running=bool(jobs),pending=len(jobs),unmatched=0,errors=0)
        failures = 0
        for job in jobs:
            if generation != self.generation:
                return
            query = job['title'],job['year'],job['episode']
            retry_key = query + (tmdb_language(),)
            skipped = (not safe_title(query[0]) or retry_key in self.retry_after)
            if retry_key in self.transient:
                with self.lock:
                    if generation != self.generation:
                        return
                    self.report['errors'] += 1
                    self.report['pending'] -= 1
                continue
            if skipped:
                status = 409
            else:
                try:
                    status, card = self.resolve(*query)
                except Exception:
                    status = 502
            with self.lock:
                if generation != self.generation:
                    return
                if status == 200:
                    payload = dict(job=job,fields=card['fields'],image=card.get('image'))
                    status,_ = self.rpc('enrichment',payload)
                    if status == 400 and payload['image']:
                        status,_ = self.rpc('enrichment',dict(payload,image=None))
                elif status in (404,409) and not skipped and len(self.retry_after)<30000:
                    self.retry_after[retry_key] = time.monotonic()+86400
                category = 'saved' if status==200 else 'unmatched' if status in (400,404,409) else 'errors'
                if category=='errors' and len(self.transient)<30000:
                    self.transient[retry_key] = time.monotonic()+600
                self.report[category] += 1
                self.report['pending'] -= 1
                failures = failures+1 if category=='errors' else 0
            if failures>=3 or (not skipped and self.wake.wait(self.delay)):
                break
        with self.lock:
            if generation==self.generation:
                self.report['running'] = False
