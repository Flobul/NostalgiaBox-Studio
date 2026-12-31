"""Validate the entire local allowlist before accepting a single request."""
import json
from pathlib import Path
import re
import stat

CONFIG = Path('/etc/nbx-maint/policy.json')
MEDIA_ROOT = '/srv/nostalgiabox/media'
SOURCE_ROOT = Path('/srv/nostalgiabox/sources')
ID = r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}'
HOST = r'[a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?'
PART = r'[a-zA-Z0-9_][a-zA-Z0-9_.-]*'
PATH = rf'(?:/{PART})+'
UUID = r'(?:[\da-fA-F]{4}-[\da-fA-F]{4}|[\da-fA-F]{16}|[\da-fA-F]{8}(?:-[\da-fA-F]{4}){3}-[\da-fA-F]{12})'


class Error(Exception):
    """Only messages intended for the administrator, never subprocess output."""


def require(ok, message='Politique de maintenance invalide.'):
    if not ok:
        raise Error(message)


def decode(text):
    def unique(pairs):
        data = dict(pairs)
        require(len(data) == len(pairs), 'Clé JSON dupliquée.')
        return data

    try:
        return json.loads(text, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise Error('JSON invalide.') from None


def trusted_dir(path):
    """Walk top down: a checked parent cannot be swapped by an untrusted UID."""
    require(path.is_absolute() and '..' not in path.parts)
    for component in (*reversed(path.parents), path):
        info = component.lstat()
        require(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022,
                'Dossier non protégé : vérifier propriétaire, droits et liens.')


def trusted_file(path):
    trusted_dir(path.parent)
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o077,
            'Fichier local non protégé : root, mode 0600 requis.')


def load(path=CONFIG):
    trusted_file(path)
    require(path.stat().st_size <= 65536)
    return validate(decode(path.read_bytes()))


def match(pattern, value):
    return (isinstance(value, str) and len(value) <= 240 and '..' not in value
            and re.fullmatch(pattern, value, re.ASCII) is not None)


def valid_branch(name):
    return (match(r'[A-Za-z0-9_][A-Za-z0-9_.-]*(?:/' + PART + ')*', name)
            and name != 'HEAD' and not name.endswith('.')
            and not any(p.endswith('.lock') for p in name.split('/')))


def validate(data):
    require(type(data) is dict and data.keys() <= {'media_root', 'git', 'apt', 'mounts', 'sources'})
    cfg = {'media_root': MEDIA_ROOT, 'apt': False, 'git': [], 'mounts': [], **data}
    require(type(cfg['apt']) is bool)
    root = cfg['media_root']
    require(match(r'/(?:srv|mnt|media)' + PATH, root))
    for key in ('git', 'mounts', 'sources'):
        items = cfg.get(key, [])
        require(type(items) is list and len(items) <= 16)
        require(all(type(p) is dict and match(ID, p.get('id')) for p in items))
        require(len({p['id'] for p in items}) == len(items))
    for p in cfg['git']:
        require(p.keys() == {'id', 'path', 'repo', 'branch'})
        require(match(PATH, p['path']) and match(r'https://' + HOST + PATH, p['repo']))
        require(valid_branch(p['branch']))
        git, media = Path(p['path']), Path(root)
        require(git != media and git not in media.parents and media not in git.parents)
        if 'sources' in cfg:
            require(git != SOURCE_ROOT and git not in SOURCE_ROOT.parents and SOURCE_ROOT not in git.parents)
    sources = cfg.get('sources', [])
    if sources:
        require(not cfg['mounts'] and Path(root) != SOURCE_ROOT and Path(root) not in SOURCE_ROOT.parents
                and SOURCE_ROOT not in Path(root).parents)
        require(sum('fstab' in p for p in sources) <= 1 and all('reconnect' not in p for p in sources))
    profiles = cfg['mounts'] + sources
    for p in profiles:
        kind = p.get('type')
        if 'fstab' in p:
            require(sources and p.keys() == {'id', 'type', 'source', 'fstab'} and p['fstab'] is True)
            require((kind == 'smb' and match(r'//' + HOST + '/' + PART, p['source'])) or
                    (kind == 'nfs' and match(HOST + ':' + PATH, p['source'])))
        elif kind == 'usb':
            require({'id', 'type', 'uuid', 'fs'} <= p.keys() <= {'id', 'type', 'uuid', 'fs', 'reconnect'})
            require(match(UUID, p['uuid']) and p['fs'] in ('ext4', 'exfat', 'vfat', 'ntfs3'))
            require(type(p.get('reconnect', False)) is bool)
        elif kind == 'smb':
            require(p.keys() == {'id', 'type', 'source', 'credentials'})
            require(match(r'//' + HOST + '/' + PART, p['source']) and match(ID, p['credentials']))
        else:
            require(kind == 'nfs' and p.keys() == {'id', 'type', 'source'})
            require(match(HOST + ':' + PATH, p['source']))
    shares = [p['source'] for p in sources if 'source' in p]
    require(len(shares) == len(set(shares)))
    uuids = [p['uuid'].lower() for p in profiles if p['type'] == 'usb']
    require(len(uuids) == len(set(uuids)))
    return cfg