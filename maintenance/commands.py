"""Constrained Linux subprocess boundary. No inherited environment or shell."""
import os
import selectors
import signal
import subprocess
import time

from .policy import Error, require

GIT = '/usr/bin/git'
APT = '/usr/bin/apt-get'
MOUNT = '/usr/bin/mount'
UMOUNT = '/usr/bin/umount'
SYSTEMCTL = '/usr/bin/systemctl'


def run(argv, label, *, player=None, timeout=60, capture=True):
    env = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C', 'HOME': '/nonexistent'}
    identity = {}
    if argv[0] == GIT:
        require(player and all(type(n) is int and n > 0 for n in player), 'Compte lecteur invalide.')
        identity = dict(user=player[0], group=player[1], extra_groups=[])
        env.update(GIT_ALLOW_PROTOCOL='https', GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1',
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_NO_REPLACE_OBJECTS='1', GIT_ATTR_NOSYSTEM='1')
    elif argv[0] == SYSTEMCTL:
        import re
        require(player is None and argv[1:3] == ['--no-pager', '--no-ask-password'] and
                ((len(argv) == 7 and argv[3:5] == ['show', '--all'] and argv[5].startswith('--property=')) or
                 (len(argv) in (6, 7) and argv[3] == '--job-mode=fail' and argv[4] in ('start', 'stop')))
                and all(re.fullmatch(r'(?:media|mnt|srv)-[a-zA-Z0-9._\\-]+\.(?:auto)?mount', name)
                        for name in argv[6 if argv[3] == 'show' else 5:]), 'Programme interdit.')
    else:
        require(argv[0] in (APT, MOUNT, UMOUNT) and player is None, 'Programme interdit.')
        if argv[0] == APT:
            env.update(DEBIAN_FRONTEND='noninteractive', HOME='/root')
    try:
        with subprocess.Popen(argv, cwd='/', env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, start_new_session=True, umask=0o022,
                              **identity) as proc:
            try:
                output = _collect(proc, timeout)
            except BaseException:
                # Include helpers (e.g. HTTPS transport), not just the first process.
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                raise
            require(proc.returncode == 0, f'{label} (code {proc.returncode}).')
            return output
    except (TimeoutError, subprocess.TimeoutExpired):
        raise Error(f'{label} : délai dépassé, vérifier l’état local.') from None
    except OSError:
        raise Error(f'{label} : programme absent ou impossible à lancer.') from None


def _collect(proc, timeout):
    deadline = time.monotonic() + timeout
    data = bytearray()
    if proc.stdout is not None:
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout, selectors.EVENT_READ)
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not selector.select(remaining):
                    raise TimeoutError
                chunk = os.read(proc.stdout.fileno(), 65536)
                if not chunk:
                    break
                data.extend(chunk)
                require(len(data) <= 1024 * 1024, 'Sortie trop volumineuse.')
    proc.wait(timeout=max(0, deadline - time.monotonic()))
    return data.decode('utf-8', 'replace')