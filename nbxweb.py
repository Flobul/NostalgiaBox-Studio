"""NostalgiaBox LAN panel. Separate, unprivileged process; no shell or files API."""

import base64
import errno
import http.client
import platform
import shutil
from datetime import date
import hashlib
import hmac
import ipaddress
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import threading
import tempfile
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# The service starts with -I; only load companion modules from its installed directory.
if __name__ == '__main__':
    sys.path.append(str(Path(__file__).resolve().parent))
from nbx_metadata import Metadata, tmdb_language, TMDB_LANGUAGES
from nbx_network import Network


def support(os_id, major, arch, today):
    # Debian's published release calendar, not a guarantee about individual packages.
    # https://www.debian.org/releases/bookworm/
    if (os_id, major) != ('debian','12') or arch not in {
            'amd64','i386','arm64','armhf','ppc64el','armel','mips64el','mipsel','s390x'}:
        return 'unknown', None
    standard = date(2026, 7, 11)
    extended = arch in {'amd64','i386','arm64','armhf','ppc64el'}
    end = date(2028, 6, 30) if extended else standard
    days = (end - today).days
    status = ('ended' if days < 0 else 'soon' if days <= 90 else
              'lts' if today >= standard and extended else 'standard')
    return status, end.isoformat()


def system_info():
    try:
        data = platform.freedesktop_os_release()
    except (AttributeError, OSError):
        data = {}
    machine = platform.machine()
    arch = {'x86_64':'amd64','aarch64':'arm64'}.get(machine,machine)
    package = next((name for utility,name in [('apt-get','APT'),('dnf','DNF'),('zypper','Zypper'),
                  ('pacman','Pacman'),('apk','APK'),('yum','YUM'),('softwareupdate','macOS')]
                    if shutil.which(utility)), None)
    if package == 'APT' and Path('/var/lib/dpkg/arch').is_file():
        try:
            arch = Path('/var/lib/dpkg/arch').read_text().splitlines()[0][:24]
        except (OSError, IndexError, UnicodeError):
            pass
    version = data.get('VERSION_ID','')
    coverage, end = support(data.get('ID'),version,arch,date.today())
    return dict(name=data.get('PRETTY_NAME') or platform.system(),version=version,arch=arch,
                manager=package,support=coverage,end=end,checked=date.today().isoformat())


class _GitHubLimited(Exception):
    pass


def _public_json(host, path):
    # No redirection, proxy, SSH keys, cookies or HTTP authentication.
    conn = http.client.HTTPSConnection(host, timeout=3)
    try:
        conn.request('GET',path,headers={'User-Agent':'NostalgiaBox-Studio','Accept':'application/vnd.github+json'})
        res = conn.getresponse()
        if res.status == 404:
            return None
        if res.status in (403, 429):
            raise _GitHubLimited()
        if res.status != 200:
            raise ValueError()
        raw = res.read(2097153)
        if len(raw) > 2097152:
            raise ValueError()
        return json.loads(raw)
    finally:
        conn.close()


_release_slot = threading.BoundedSemaphore(2)


def _github_branch(value):
    return (isinstance(value, str) and 0 < len(value) <= 255 and '..' not in value
            and not re.search(r'[\x00-\x20\x7f~^:?*\[\\\ud800-\udfff]', value))


def releases(body):
    from urllib.parse import quote

    repo = body.get('repo')
    if set(body) - {'repo', 'branch'} or type(repo) is not str:
        return 400, {}
    if 'branch' in body and not _github_branch(body['branch']):
        return 400, {}
    repo = repo.strip().removeprefix('https://github.com/').removesuffix('/').removesuffix('.git')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.{1,2}$)[A-Za-z0-9_.-]{1,100}', repo):
        return 400, {}
    if not _release_slot.acquire(blocking=False):
        return 503, {}
    try:
        base = '/repos/' + repo
        # A separate, single-commit lookup keeps branch changes independent of
        # the overview and its HTTP timeout. Never fetch every branch head.
        if 'branch' in body:
            query = '/commits?sha=' + quote(body['branch'], safe='') + '&per_page=1'
            commits = _public_json('api.github.com', base + query)
            if not isinstance(commits, list) or not commits:
                return 200, {'state': 'unavailable'}
            stamp = commits[0]['commit']['committer']['date']
            return 200, {'state': 'ready', 'date': date.fromisoformat(stamp[:10]).isoformat()}

        rows = _public_json('api.github.com', base + '/branches?per_page=100')
        if rows is None:
            return 200, {'state': 'missing'}
        if not isinstance(rows, list):
            raise ValueError()
        branches = [row['name'] for row in rows[:100] if _github_branch(row.get('name'))]
        data = _public_json('api.github.com', base + '/releases?per_page=20')
        if data is None:
            return 200, {'state': 'missing'}
        if not isinstance(data,list):
            raise ValueError()
        items = [dict(tag=str(row['tag_name'])[:128],date=str(row.get('published_at') or '')[:10],
                      pre=bool(row.get('prerelease')),notes=str(row.get('body') or '')[:3000])
                 for row in data[:20] if not row.get('draft')]
        return 200, {'state':'ready','items':items,'branches':branches}
    except _GitHubLimited:
        return 200, {'state': 'limited'}
    except (http.client.HTTPException, OSError, ValueError, TypeError, RecursionError, KeyError, AttributeError):
        return 200, {'state':'unavailable'}
    finally:
        _release_slot.release()


_tmdb_lock = threading.Lock()


def _tmdb_read(root):
    if not root:
        return None
    try:
        path = Path(root) / 'tmdb'
        if path.is_symlink():
            return None
        with path.open('r', encoding='ascii') as stream:
            value = stream.read(1026).strip()
        if re.fullmatch(r'[A-Za-z0-9._-]{20,1024}', value):
            return value
    except (OSError, ValueError):
        pass
    return None


def _tmdb_token():
    return _tmdb_read(os.getenv('CREDENTIALS_DIRECTORY')) or _tmdb_read(os.getenv('STATE_DIRECTORY'))


def _tmdb_status():
    managed = bool(_tmdb_read(os.getenv('CREDENTIALS_DIRECTORY')))
    return dict(lookup=managed or bool(_tmdb_read(os.getenv('STATE_DIRECTORY'))), tmdb_managed=managed)


def configure_tmdb(body):
    # Authenticated Studio administrators only. Never return the value or send it to the player.
    clear = body.get('op') == 'clear' and body.get('confirm') is True and set(body) == {'op', 'confirm'}
    value = body.get('key')
    if not clear and not (body.get('op') == 'save' and set(body) == {'op', 'key'}
                          and isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9._-]{20,1024}', value)):
        return 400, {}
    with _tmdb_lock:
        if _tmdb_read(os.getenv('CREDENTIALS_DIRECTORY')):
            return 409, {}
        root = os.getenv('STATE_DIRECTORY', '')
        if not os.path.isabs(root) or ':' in root:
            return 503, {}
        directory = Path(root)
        st = directory.stat()
        if directory.is_symlink() or st.st_uid != os.geteuid() or st.st_mode & 0o077:
            return 503, {}
        path = directory / 'tmdb'
        if clear:
            path.unlink(missing_ok=True)
        else:
            with tempfile.NamedTemporaryFile(dir=directory, delete=False) as f:
                temp = Path(f.name)
                try:
                    f.write(value.encode('ascii'))
                    f.flush()
                    os.fsync(f.fileno())
                    os.replace(temp, path)
                finally:
                    temp.unlink(missing_ok=True)
        return 200, _tmdb_status()


def _tmdb_api(path):
    conn = http.client.HTTPSConnection('api.themoviedb.org',timeout=3)
    try:
        token = _tmdb_token()
        if not token:
            raise ValueError()
        headers = {}
        if re.fullmatch(r'[0-9a-fA-F]{32}', token):
            path += ('&' if '?' in path else '?') + 'api_key=' + token
        else:
            headers['Authorization'] = 'Bearer ' + token
        conn.request('GET', '/3/' + path, headers=headers)
        response = conn.getresponse()
        if response.status!=200:
            raise ValueError()
        return json.loads(response.read(1048576))
    finally:
        conn.close()


def _poster(path):
    if not path or not re.fullmatch(r'/[A-Za-z0-9_-]{1,160}\.jpg',path):
        return None
    conn = http.client.HTTPSConnection('image.tmdb.org',timeout=2)
    try:
        conn.request('GET','/t/p/w185'+path)
        response = conn.getresponse()
        data = response.read(65537)
        if response.status==200 and len(data)<=65536 and data.startswith(b'\xff\xd8'):
            return base64.b64encode(data).decode()
    except (OSError,http.client.HTTPException):
        pass
    finally:
        conn.close()
    return None


def auto_resolver(public=None):
    from functools import lru_cache
    import unicodedata
    from nbx_metadata import safe_title

    def normalize(s):
        return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalnum())

    @lru_cache(maxsize=64)
    def search(kind,title,year,period,language):
        code, result = lookup(dict(op='search',kind=kind,title=title,year=year),automatic=True,language=language)
        if code != 200:
            raise OSError()
        return result

    @lru_cache(maxsize=4)
    def series(path,period):
        return _tmdb_api(path)

    @lru_cache(maxsize=8)
    def artwork(path,period):
        return _poster(path)

    def resolve(title,year,episode):
        if not safe_title(title) or not normalize(title):
            return 400, {}
        if _tmdb_token():
            kind = 'tv' if episode else 'movie'
            period = int(time.monotonic()//3600)
            try:
                language = tmdb_language()
                rows = search(kind,title,year,period,language)
                matches = [r for r in rows['results'] if normalize(r['title']) == normalize(title)
                           and (not year or r['date'][:4]==year)]
                if len(matches)>1 or rows.get('more'):
                    return 409, {}
                if len(matches)==1:
                    item = dict(op='details',kind=kind,id=matches[0]['id'],episode=episode)
                    code, card = lookup(item,automatic=True,language=language,
                        main_api=(lambda p:series(p,period)) if episode else None,
                        poster=lambda p:artwork(p,period))
                    if code==200:
                        fields = card['fields']
                        if (normalize(fields['title'])!=normalize(title) or
                                (year and fields.get('year')!=year)):
                            return 409, {}
                        return code, card
            except OSError:
                pass
        if public is None:
            from nbx_public import resolve as provider
        else:
            provider = public
        return provider(title,year,episode)
    return resolve


def lookup(body, *, automatic=False, main_api=None, poster=None, language=None):
    from urllib.parse import urlencode
    tag = TMDB_LANGUAGES[language or tmdb_language()]
    kind = body.get('kind')
    if kind not in ('movie','tv'):
        return 400, {}
    if body.get('op')=='search':
        query = body.get('title'); year = body.get('year','')
        if (set(body)-{'op','title','year','kind'} or type(query) is not str or not query.strip()
                or len(query)>160 or not query.isprintable() or re.search(r'[/\\:@]|\.\.|\.[A-Za-z0-9]{2,5}$',query)
                or type(year) is not str or not re.fullmatch(r'(?:[12][0-9]{3})?',year)):
            return 400, {}
        args = dict(query=query.strip(),language=tag,include_adult='false')
        if year:
            args['primary_release_year' if kind=='movie' else 'first_air_date_year'] = year
        path = 'search/'+kind+'?'+urlencode(args)
    elif body.get('op')=='details':
        kid = body.get('id'); ep = body.get('episode','')
        if (set(body)-{'op','id','episode','kind'} or type(kid) is not int or not 0<kid<2**31
                or type(ep) is not str or (ep and (kind!='tv' or not re.fullmatch(r'S[0-9]{1,3}E[0-9]{1,4}',ep)))):
            return 400, {}
        path = f'{kind}/{kid}?language={tag}&append_to_response=credits,'+('content_ratings' if kind=='tv' else 'release_dates')
    else:
        return 400, {}
    if not _tmdb_token() or not _release_slot.acquire(blocking=False):
        return 503, {}
    try:
        main = (main_api or _tmdb_api)(path)
        def title(row):return row.get('title') or row.get('name') or ''
        def date_of(row):return row.get('release_date') or row.get('first_air_date') or row.get('air_date') or ''
        if body['op']=='search':
            rows = main['results'] if automatic else main['results'][:8]
            results = [dict(id=r['id'],title=title(r)[:160],date=date_of(r)[:10])
                       for r in rows if not r.get('adult') and type(r.get('id')) is int]
            if automatic:
                return 200, dict(results=results, more=main.get('total_pages',1)>1)
            return 200, dict(results=results)
        if main.get('adult'):
            return 400, {}
        show = main
        if ep:
            s,n=map(int,ep[1:].split('E'))
            show = _tmdb_api(f'tv/{kid}/season/{s}/episode/{n}?language={tag}&append_to_response=credits')
        actors = show.get('credits',{}).get('cast') or main.get('credits',{}).get('cast',[])
        cert = ''
        for country in (main.get('content_ratings') or main.get('release_dates') or {}).get('results',[]):
            if country.get('iso_3166_1')=='FR':
                cert = country.get('rating') or next((x['certification'] for x in country.get('release_dates',[])
                                                     if x.get('certification')),'')
        fields = dict(title=title(main)[:160],original=(main.get('original_title') or main.get('original_name') or '')[:160],
                      episode=ep,subtitle=title(show)[:160] if ep else '',date=date_of(show)[:10],year=date_of(main)[:4],
                      minutes=str(show.get('runtime') or ''), genre=', '.join(g['name'] for g in main.get('genres',[]))[:128],
                      overview=' '.join((show.get('overview') or main.get('overview') or '').split())[:2500],
                      cast=', '.join(r['name'] for r in actors[:8])[:400],certificate=('FR · '+cert)[:64] if cert else '',
                      rating=f"TMDB · {show['vote_average']:.1f}/10" if show.get('vote_count') else '',
                      reference=f'TMDB {kind} {kid}')
        return 200, dict(fields={k:v for k,v in fields.items() if v},image=(poster or _poster)(main.get('poster_path')))
    except (ValueError,TypeError,KeyError,AttributeError,OSError,http.client.HTTPException,RecursionError):
        return 502, {}
    finally:
        _release_slot.release()


def _apt_snapshot(apt_pkg):
    """Only in the isolated helper: use APT's local policy, never refresh its lists."""
    apt_pkg.init()
    for key in ("pkgcache", "srcpkgcache"):
        apt_pkg.config.set("Dir::Cache::" + key, "")  # Build in memory, even if writable.
    cache = apt_pkg.Cache(None)
    indexes = [f for f in cache.file_list if f.index_type == "Debian Package Index"]
    mtimes = []
    for index in indexes:
        try:
            mtimes.append(int(os.stat(index.filename).st_mtime))
        except OSError:
            pass
    policy = apt_pkg.Policy(cache)
    policy.read_pinfile(apt_pkg.config.find_file("Dir::Etc::preferences"))
    policy.read_pindir(apt_pkg.config.find_dir("Dir::Etc::preferencesparts"))

    def versions(name, pkg):
        installed = pkg.current_ver if pkg is not None else None
        candidate = policy.get_candidate_ver(pkg) if indexes and pkg is not None else None
        return dict(name=name, installed=installed.ver_str if installed else None,
                    candidate=candidate.ver_str if candidate else None)

    packages = []
    for name in ("mpv", "ffmpeg"):
        try:
            pkg = cache[name]
        except KeyError:
            pkg = None
        packages.append(versions(name, pkg))
    updates = []
    count = 0
    if indexes:
        installed = (p for p in cache.packages if p.current_ver is not None)
        for pkg in sorted(installed, key=lambda p: p.get_fullname(True)):
            row = versions(pkg.get_fullname(True), pkg)
            if row["candidate"] and apt_pkg.version_compare(row["candidate"], row["installed"]) > 0:
                count += 1
                if len(updates) < 100:
                    updates.append(row)
    return dict(state="ready" if indexes else "no_index", index_mtime=max(mtimes, default=None),
                packages=packages, count=count if indexes else None, updates=updates,
                truncated=count > len(updates))


_APT_TIMEOUT = 5
_APT_LIMIT = 65536


def _read_apt_local():
    """One bounded, unprivileged probe. No client data, credentials or user paths."""
    unavailable = {"state": "unavailable"}
    if sys.platform != "linux" or os.geteuid() == 0:
        return unavailable
    try:
        with subprocess.Popen(
            ["/usr/bin/python3", "-I", "-B", str(Path(__file__).resolve()), "--apt-local"],
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, cwd="/",
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        ) as child:
            # Bound the read itself, not just wait() or the decoded JSON.
            watchdog = threading.Timer(_APT_TIMEOUT, child.kill)
            try:
                watchdog.start()
                raw = child.stdout.read(_APT_LIMIT + 1)
                if len(raw) > _APT_LIMIT or child.wait() != 0:
                    return unavailable
            finally:
                watchdog.cancel()
                if child.poll() is None:
                    child.kill()
        report = json.loads(raw)
        if isinstance(report, dict) and report.get("state") in ("ready", "no_index"):
            return report
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        pass
    return unavailable


class _AptCache:
    """One background read per web process. The HTTP threads never wait for APT."""

    def __init__(self):
        self.lock = threading.Lock()
        self.expires = 0
        self.value = None

    def get(self):
        with self.lock:
            if self.expires is not None and time.monotonic() >= self.expires:
                self.expires = None  # In flight, including concurrent status requests.
                self.value = {"state": "loading"}
                try:
                    threading.Thread(target=self._refresh, daemon=True).start()
                except RuntimeError:
                    self.value = {"state": "unavailable"}
                    self.expires = time.monotonic() + 60
            return self.value

    def _refresh(self):
        report = _read_apt_local()
        with self.lock:
            self.value = report
            self.expires = time.monotonic() + (60 if report["state"] == "unavailable" else 300)


_apt_cache = _AptCache()


def strict_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def reject_number(_):
    raise ValueError("not finite")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 8
    primary_listener = False
    next_refresh = 0

    def service_actions(self):
        if self.primary_listener and time.monotonic() >= self.next_refresh:
            self.next_refresh = time.monotonic() + 3
            self.network.refresh()

    def server_close(self):
        if self.primary_listener:
            self.network.close()
        super().server_close()

    def add_listener(self, address):
        extra = listen((address, self.server_port), retries=0)
        try:
            # Share the primary's access policy, credentials, worker limit and jobs.
            for name in ('public_cert', 'networks', 'capacity', 'policy', 'tls', 'page',
                         'admin', 'automation', 'rpc', 'metadata', 'network', 'snapshots', 'health'):
                setattr(extra, name, getattr(self, name))
            extra.host = '%s:%d' % extra.server_address
            threading.Thread(target=extra.serve_forever, args=(.1,), daemon=True).start()
        except BaseException:
            extra.server_close()
            raise

        def stop():
            extra.shutdown()
            extra.server_close()

        return stop

    def verify_request(self, request, address):
        peer = ipaddress.ip_address(address[0])
        return any(peer in net for net in self.networks)

    def process_request(self, request, address):
        if not self.capacity.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.capacity.release()
            raise

    def process_request_thread(self, request, address):
        try:
            request.settimeout(4)
            with self.tls.wrap_socket(request, server_side=True) as secure:
                self.finish_request(secure, address)
        except (OSError, ValueError):
            pass
        finally:
            request.close()
            self.capacity.release()


class Handler(BaseHTTPRequestHandler):
    server_version = "Telecommande"
    sys_version = ""

    def log_message(self, *args):
        pass  # Never log headers, bodies or query strings.

    def send_error(self, code, message=None, explain=None):
        self.reply(code)

    def reply(self, code, data=None, html=False, *, cookie=None):
        self.close_connection = True
        result = data if html else json.dumps(data or {}).encode()
        self.send_response(code)
        self.send_header(
            "Content-Type",
            ("text/html" if html else "application/json") + "; charset=utf-8",
        )
        self.send_header("Content-Length", str(len(result)))
        self.send_header("Cache-Control", "no-store")
        if cookie is not None:
            token, age = cookie
            self.send_header("Set-Cookie", f"__Host-nbx={token}; Max-Age={age}; Path=/; "
                             "HttpOnly; Secure; SameSite=Strict")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", self.server.policy)
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(result)

    def browser(self):
        # Reject ambiguous cookies. A browser credential is never a bearer key.
        values = [part.strip().partition("=")[2]
                  for header in self.headers.get_all("Cookie", []) for part in header.split(";")
                  if part.strip().partition("=")[0] == "__Host-nbx"]
        if len(values) != 1 or not re.fullmatch(r"[A-Za-z0-9_-]{43}", values[0]):
            return 401, {}
        try:
            status, account = self.server.rpc("authenticate", {"token": values[0]})
            if status == 401:
                return 401, {}
            if (status == 200 and isinstance(account, dict) and account.get("role") in ("remote", "admin")
                    and re.fullmatch("[a-f0-9]{32}", account.get("id", ""))):
                return 200, account
        except (ValueError, RecursionError, OSError, TypeError):
            pass
        return 503, {}

    def associate(self, data):
        if set(data) != {"name", "code"}:
            return self.reply(400)
        try:
            status, grant = self.server.rpc("pair", dict(data, ip=self.client_address[0]))
            if status != 200:
                return self.reply(status if status in (400, 401, 409, 429) else 503)
            if (not re.fullmatch(r"[A-Za-z0-9_-]{43}", grant["token"])
                    or not re.fullmatch(r"[a-f0-9]{32}", grant["id"])
                    or type(grant["max_age"]) is not int or grant["max_age"] <= 0):
                return self.reply(503)
        except (KeyError, TypeError, ValueError, RecursionError, OSError):
            return self.reply(503)
        # Only the public session handle is visible to JavaScript.
        return self.reply(200, {"id": grant["id"]}, cookie=(grant["token"], grant["max_age"]))

    def do_GET(self):
        server = self.server
        if (
            "Transfer-Encoding" in self.headers
            or len(self.headers.get_all("Content-Length", [])) > 1
        ):
            return self.reply(400)
        # Closing TLS with an unread POST body can reset the connection before
        # the caller receives a denial. Bound the read, parse only after auth.
        if self.command == "POST":
            size = self.headers.get("Content-Length", "")
            if not re.fullmatch("[1-9][0-9]{0,8}", size):
                return self.reply(400)
            limit = 131072 if self.path in ("/api/station", "/api/update", "/api/ir") else 8192
            if self.path == "/api/media":
                limit = 288 * 1024  # Three base64 JPEGs plus metadata
            if self.path == "/api/portable":
                limit = 4 * 1024 * 1024  # includes the JSON envelope and encoded logos
            if int(size) > limit:
                return self.reply(413)
            raw = self.rfile.read(int(size))
            if len(raw) != int(size):
                return self.reply(400)
        if self.headers.get_all("Host") != [server.host]:
            return self.reply(403)
        if "Origin" in self.headers and self.headers.get_all("Origin") != [
            "https://" + server.host
        ]:
            return self.reply(403)
        if self.command == "GET" and self.path == "/":
            return self.reply(200, server.page, True)
        route = {
            ("GET", "/api/session"): "session",
            ("POST", "/api/pair"): "pair",
            ("POST", "/api/display-code"): "display-code",
            ("GET", "/api/sessions"): "sessions",
            ("POST", "/api/revoke"): "revoke",
            ("POST", "/api/logout"): "logout",
            ("GET", "/api/state"): "state",
            ("GET", "/api/information"): "information",
            ("GET", "/api/network"): "network",
            ("POST", "/api/network"): "network",
            ("GET", "/api/jeedom-kit"): "jeedom-kit",
            ("GET", "/api/studio"): "studio",
            ("POST", "/api/station"): "station",
            ("POST", "/api/tv"): "tv",
            ("POST", "/api/ir"): "ir",
            ("POST", "/api/media"): "media",
            ("POST", "/api/tmdb"): "tmdb",
            ("POST", "/api/lookup"): "lookup",
            ("POST", "/api/metadata"): "metadata",
            ("POST", "/api/releases"): "releases",
            ("POST", "/api/features"): "features",
            ("POST", "/api/capture"): "capture",
            ("POST", "/api/mix"): "mix",
            ("POST", "/api/maintenance"): "maintenance",
            ("POST", "/api/episode"): "episode",
            ("POST", "/api/update"): "update",
            ("POST", "/api/restore"): "restore",
            ("POST", "/api/snapshots"): "snapshots",
            ("POST", "/api/explore"): "explore",
            ("POST", "/api/portable"): "portable",
            ("POST", "/api/rescan"): "rescan",
            ("POST", "/api/command"): "command",
            ("POST", "/api/settings"): "settings",
        }.get((self.command, self.path))
        if not route:
            return self.reply(404)
        headers = self.headers.get_all("Authorization", [])
        marker = self.headers.get_all("X-NBX-Studio", [])
        account = None
        if route in ("pair", "display-code", "session"):
            if headers or marker != [route] or (route != "session" and "Origin" not in self.headers):
                return self.reply(403)
            if route == "session":
                status, account = self.browser()
                if status == 503:
                    return self.reply(503)
                return self.reply(200, {"id": account["id"]} if account else {})
        elif headers:
            # Never elevate an explicit (even invalid) key via ambient cookies.
            if len(headers) != 1 or not headers[0].isascii():
                return self.reply(401)
            admin = hmac.compare_digest(server.admin, headers[0])
            automation = hmac.compare_digest(server.automation, headers[0])
            if not (admin or automation):
                return self.reply(401)
            if route == "logout" or (not admin and route not in ("state", "command")):
                return self.reply(403)
        else:
            if self.command == "POST" and "Origin" not in self.headers and "Cookie" in self.headers:
                return self.reply(403)
            status, account = self.browser()
            if status != 200:
                return self.reply(status)
            # A stale tab must not silently switch to a newly paired account.
            if marker != [account["id"]]:
                return self.reply(401)
            admin = account["role"] == "admin"
            if not admin and route not in ("state", "command", "logout"):
                return self.reply(403)
        data = {}
        if self.command == "POST":
            if self.headers.get_content_type() != "application/json":
                return self.reply(415)
            try:
                data = json.loads(
                    raw.decode("utf-8"),
                    object_pairs_hook=strict_object,
                    parse_constant=reject_number,
                )
                if not isinstance(data, dict):
                    return self.reply(400)
            except (ValueError, RecursionError):
                return self.reply(400)
        if route == "pair":
            return self.associate(data)
        if route == "logout":
            if data:
                return self.reply(400)
            route, data = "revoke", {"id": account["id"]}
        try:
            if route == 'display-code':
                if set(data) != {'role'} or data['role'] not in ('remote', 'admin'):
                    return self.reply(400)
                status, _ = server.rpc(route, dict(data, ip=self.client_address[0]))
                # Never relay any prompt content or a grant from this endpoint.
                return self.reply(status if status in (200, 409, 429) else 503, {})
            if route == 'network':
                return self.reply(*server.network.request(
                    server.server_address[0], data if self.command == 'POST' else None))
            if route == 'jeedom-kit':
                return self.reply(200, {'zip': jeedom_kit(server.public_cert)})
            if route == 'tmdb':
                return self.reply(*configure_tmdb(data))
            if route == 'snapshots':
                return self.reply(*server.snapshots.request(data))
            if route == 'metadata':
                return self.reply(*server.metadata.request(data))
            if route == 'lookup':
                return self.reply(*lookup(data))
            if route == 'releases':
                return self.reply(*releases(data))
            code, body = server.rpc(route, data)
            if route == 'studio' and code == 200 and isinstance(body, dict):
                body = dict(body, **_tmdb_status())
            if route == 'information' and code == 200 and isinstance(body, dict):
                stats = body.get('system') or {}
                body = dict(body, system={**stats, **system_info()}, health=server.health.sample(stats))
        except (ValueError, RecursionError, OSError):
            return self.reply(503)
        if route == "revoke" and code == 200 and account and account["id"] == data.get("id"):
            return self.reply(200, cookie=("", 0))
        if (route == "maintenance" and data == {"action": "status"}
                and code == 200 and isinstance(body, dict)):
            body = dict(body, apt_local=_apt_cache.get())
        # Select the landing page without probing a forbidden API. Authorization stays above.
        if route == "state" and code == 200 and isinstance(body, dict):
            body = dict(body, studio_access=admin)
        self.reply(code, body)

    do_POST = do_GET


def bridge(route, obj):
    msg = (
        json.dumps([route, obj], ensure_ascii=False, separators=(",", ":")).encode()
        + b"\n"
    )
    if len(msg) > {"portable": 4 * 1024 * 1024 + 32, "media": 288 * 1024 + 32}.get(route, 131104):
        return 413, {}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(3)
        if route=="maintenance":
            try:
                s.connect(os.environ.get("NBX_MAINT_SOCKET","/run/nbx-maint/control.sock"))
            except OSError:
                return 503,{"error":"Maintenance indisponible. Activez le service nbx-maint sur la machine."}
        else:
            s.connect(os.environ.get("NBX_SOCKET","/run/nbx-control/remote.sock"))
        s.sendall(msg)
        with s.makefile("rb") as f:
            return json.loads(f.readline(4194305))


def listen(address, retries=600):
    """Allow late DHCP without broadening the bind address or restarting the service."""
    while True:
        try:
            return Server(address, Handler)
        except OSError as exc:
            if exc.errno != errno.EADDRNOTAVAIL or retries <= 0:
                raise
            if retries == 600:
                print('Waiting for the configured network address', file=sys.stderr, flush=True)
            retries -= 1
            time.sleep(1)


def public_certificate(cert):
    # A PEM file can contain a chain or even a private key. Export only the leaf.
    raw = Path(cert).read_bytes()
    match = re.search(rb'-----BEGIN CERTIFICATE-----\s+([A-Za-z0-9+/=\r\n]+)-----END CERTIFICATE-----', raw)
    if not match:
        return None
    der = base64.b64decode(b''.join(match[1].split()), validate=True)
    return ssl.DER_cert_to_PEM_cert(der).encode('ascii')


def jeedom_kit(public_cert):
    import io
    import zipfile
    if not public_cert:
        raise ValueError('missing public certificate')
    client = Path(__file__).resolve().parent / 'integrations/jeedom/NostalgiaBox.php'
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w') as archive:
        archive.writestr('NostalgiaBox.php', client.read_bytes())
        archive.writestr('NostalgiaBox.crt', public_cert)
    return base64.b64encode(data.getvalue()).decode('ascii')


def create(address, cert, key, admin, automation, page, rpc, networks):
    if (
        not all(re.fullmatch(r"[A-Za-z0-9_-]{40,96}", x) for x in (admin, automation))
        or admin == automation
    ):
        raise ValueError("invalid credentials")
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.minimum_version = ssl.TLSVersion.TLSv1_2
    tls.load_cert_chain(cert, key)
    hashes = script_hashes(page)
    leaf = public_certificate(cert)
    if address[0] == 'auto':
        if not 1 <= address[1] <= 65535:
            raise ValueError('invalid automatic port')
        # Unbound coordinator: only the per-address servers accept connections.
        server = Server(address, Handler, bind_and_activate=False)
        server.server_port = address[1]
    else:
        server = listen(address)
    server.public_cert = leaf
    server.networks = [ipaddress.ip_network(n) for n in networks]
    server.capacity = threading.BoundedSemaphore(10)
    server.host = "%s:%d" % server.server_address
    server.policy = (
        "default-src 'none'; script-src "
        + hashes
        + "; connect-src 'self'; style-src 'unsafe-inline'; "
        "img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    )
    server.tls = tls
    server.page = page
    server.admin = "Bearer " + admin
    server.automation = "Bearer " + automation
    from nbx_snapshots import Snapshots
    from nbx_health import Health
    server.health = Health()
    server.snapshots = Snapshots(os.environ.get('STATE_DIRECTORY'), rpc)
    server.rpc = rpc
    server.metadata = Metadata(rpc,auto_resolver())
    server.network = Network(server, cert, server.add_listener)
    server.primary_listener = True
    return server


def script_hashes(page):
    scripts = re.findall(rb"<script(?:\s[^>]*)?>(.*?)</script>", page, re.S | re.I)
    if not scripts:
        raise ValueError("missing panel")
    hashes = " ".join(
        "'sha256-"
        + base64.b64encode(hashlib.sha256(js.replace(b"\r\n", b"\n")).digest()).decode()
        + "'"
        for js in scripts
    )
    return hashes


def panel():
    """One static, self-contained document. Only packaged, local files are included."""
    root=Path(__file__).with_name('web')
    page=(root/'template.html').read_text(encoding='utf-8')
    for tag,asset in (('STYLE','studio.css'),('ADMIN','admin.js'),('NETTOOLS','nettools.js'),('MAINTENANCE','maintenance.js'),
                      ('LOCALE','locale.js'),('NAVIGATION','navigation.js'),('CONTROLS','controls.js'),('SAMPLES','tv-samples.js'),('STATION','station.js')):
        marker='__NBX_'+tag+'__'
        if page.count(marker)!=1:
            raise ValueError('incomplete panel')
        page=page.replace(marker,(root/asset).read_text(encoding='utf-8'))
    catalogs = {'fr': {}}
    reference_keys = {}
    for language in ('en', 'de', 'es', 'it', 'nl', 'pt'):
        translations = {}
        for part in ('studio', 'maintenance'):
            name = f'{part}.{language}.json'
            messages = json.loads((root / name).read_text(encoding='utf-8'))
            if messages.keys() != reference_keys.setdefault(part, messages.keys()):
                raise ValueError(f'incomplete translations: {name}')
            for source, target in messages.items():
                if not isinstance(target, str) or not target.strip():
                    raise ValueError(f'empty translation: {source}')
                if sorted(re.findall(r'{\w+}',source)) != sorted(re.findall(r'{\w+}',target)):
                    raise ValueError(f'translation parameters: {source}')
                if source in translations and target != translations[source]:
                    raise ValueError(f'conflicting translation: {source}')
            translations.update(messages)
        catalogs[language] = translations
    if page.count('__NBX_MESSAGES__') != 1:
        raise ValueError('incomplete translations')
    catalog = json.dumps(catalogs, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    page = page.replace('__NBX_MESSAGES__', catalog.replace('<', r'\u003c'))
    if '[truncated]' in page:
        raise ValueError('truncated panel')
    return page.replace("__NBX_HASHES__",script_hashes(page.encode("utf-8"))).encode("utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["--apt-local"]:
        if sys.platform != "linux" or os.geteuid() == 0:
            sys.exit(1)
        import apt_pkg  # Optional system package python3-apt, never loaded by the web worker.

        print(json.dumps(_apt_snapshot(apt_pkg)))
        sys.exit(0)

    conf = Path(os.environ["CREDENTIALS_DIRECTORY"])
    server = create(
        (os.environ["NBX_BIND"], int(os.environ.get("NBX_PORT",8443))),
        conf / "cert",
        conf / "key",
        (conf / "admin").read_text().strip(),
        (conf / "automation").read_text().strip(),
        panel(),
        bridge,
        os.environ["NBX_ALLOW"].split(","),
    )
    threading.Thread(target=server.snapshots.run, daemon=True).start()
    threading.Thread(target=server.metadata.run, daemon=True).start()
    try:
        if server.network.automatic:
            while True:
                server.network.refresh()
                time.sleep(3)
        else:
            server.serve_forever()
    finally:
        server.snapshots.stop.set()
        server.metadata.stop()
        server.server_close()