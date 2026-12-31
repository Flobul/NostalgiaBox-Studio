"""Two-phase updates. Only server-side plans, never request fields, reach apply."""
import hashlib
from pathlib import Path
import re
import stat

from .commands import APT, GIT, run
from .policy import require, trusted_dir, valid_branch

_GIT = [GIT, '--no-pager', '-c', 'core.hooksPath=/dev/null', '-c', 'core.fsmonitor=false',
        '-c', 'credential.helper=', '-c', 'http.followRedirects=false', '-c', 'http.sslVerify=true',
        '-c', 'gc.auto=0', '-c', 'submodule.recurse=false']
# A dedicated clone, not a developer checkout: no includes, filters, aliases,
# proxy/URL rewrites, per-URL TLS exceptions, remote helpers or branch merge options.
_CONFIG_KEY = re.compile(r'core\.(?:repositoryformatversion|filemode|bare|logallrefupdates|ignorecase|'
                         r'precomposeunicode|symlinks|autocrlf)|remote\.[\w.-]+\.(?:url|fetch)|'
                         r'branch\.[\w./-]+\.(?:remote|merge)|user\.(?:name|email)')
_OID = re.compile('[0-9a-f]{40}(?:[0-9a-f]{24})?')
_DRIFT = 'L’aperçu a changé. Vérifiez à nouveau avant de confirmer.'


def _clone(profile, player):
    path = Path(profile['path'])
    trusted_dir(path.parent)
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == player[0] and not info.st_mode & 0o022,
            'Le clone doit appartenir au lecteur, sans lien ni écriture de groupe.')
    # The privileged process never enters or opens files inside the player tree.
    config = run(_GIT + ['config', '--file', str(path / '.git/config'), '--no-includes',
                         '--name-only', '--null', '--list'], 'Configuration Git inaccessible', player=player)
    keys = config.rstrip('\0').split('\0')
    require(all(_CONFIG_KEY.fullmatch(key) for key in keys),
            'Configuration Git locale non autorisée. Utilisez un clone dédié.')

    def git(*args, label='Échec Git'):
        return run(_GIT + ['-C', str(path), *args], label, player=player, timeout=180).rstrip('\n')

    require(git('rev-parse', '--show-toplevel') == str(path)
            and git('rev-parse', '--absolute-git-dir') == str(path / '.git'),
            'Clone Git autonome requis à cet emplacement.')
    return git


def _current(git):
    name = git('symbolic-ref', '--quiet', '--short', 'HEAD', label='Branche locale requise')
    oid = git('rev-parse', '--verify', 'HEAD^{commit}')
    require(valid_branch(name) and _OID.fullmatch(oid), 'Révision locale invalide.')
    require(not git('status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignore-submodules=none'),
            'Le clone contient des changements locaux. Aucun écrasement automatique.')
    return name, oid


def git_preview(profile, player):
    git = _clone(profile, player)
    branch, current = _current(git)
    ref = 'refs/heads/' + profile['branch']
    # Resolve independently outside the player checkout, without its .git/config.
    remote = run(_GIT + ['ls-remote', '--exit-code', '--refs', profile['repo'], ref],
                 'Dépôt HTTPS ou branche inaccessible', player=player).strip().split('\t')
    require(len(remote) == 2 and remote[1] == ref and _OID.fullmatch(remote[0]), 'Révision distante invalide.')
    target = remote[0]
    count = 0
    if target != current:
        git('fetch', '--no-tags', '--no-recurse-submodules', '--no-auto-gc', profile['repo'], ref,
            label='Récupération Git impossible')
        require(git('rev-parse', '--verify', 'FETCH_HEAD^{commit}') == target, _DRIFT)
        git('merge-base', '--is-ancestor', current, target, label='Avance rapide impossible : historique divergent')
        count = int(git('rev-list', '--count', current + '..' + target))
    return dict(local_branch=branch, current=current, target=target, count=count)


def git_apply(profile, player, plan):
    require(plan['count'] and git_preview(profile, player) == plan, _DRIFT)
    git = _clone(profile, player)
    require(_current(git) == (plan['local_branch'], plan['current']), _DRIFT)
    git('merge', '--ff-only', '--no-edit', '--no-overwrite-ignore', plan['target'],
        label='Avance rapide refusée')
    require(_current(git) == (plan['local_branch'], plan['target']), 'État final Git à vérifier localement.')
    return {'current': plan['target'], 'message': 'Clone mis à jour. Redémarrez le lecteur pour l’activer.'}


_UPGRADE = ['--no-remove', '-o', 'APT::Get::Upgrade-Allow-New=false', 'upgrade']
_INSTALL = re.compile(r'Inst ([a-z0-9.+:-]+) \[([a-zA-Z0-9.+:~-]+)\] \(([a-zA-Z0-9.+:~-]+)(?: |\))')


def _simulate():
    output = run([APT, '--simulate', *_UPGRADE], 'Simulation APT impossible', timeout=180)
    packages = []
    installing, configuring = set(), set()
    for line in output.splitlines():
        require(not line.startswith(('Remv ', 'Purg ')), 'Suppression APT refusée.')
        if line.startswith('Inst '):
            match = _INSTALL.match(line)
            require(match, 'Ajout de paquet ou simulation APT non reconnue.')
            name, old, new = match.groups()
            installing.add(name)
            packages.append(f'{name} : {old} → {new}')
        elif line.startswith('Conf '):
            configuring.add(line.split(' ', 2)[1])
    require(configuring <= installing, 'Des paquets sont en attente de configuration. Vérifiez dpkg localement.')
    require(len(packages) <= 512 and sum(map(len, packages)) <= 98304,
            'Trop de paquets pour un aperçu complet. Utilisez la console locale.')
    return dict(count=len(packages), packages=packages,
                digest=hashlib.sha256(output.encode()).hexdigest())


def apt_preview():
    run([APT, '-o', 'APT::Update::Error-Mode=any', 'update'], 'Index APT non actualisé',
        timeout=600, capture=False)
    return _simulate()


def apt_apply(plan):
    require(plan['count'] and _simulate() == plan, _DRIFT)
    run([APT, '--assume-yes', *_UPGRADE], 'Échec APT : vérifier les journaux APT/dpkg',
        timeout=3600, capture=False)
    return {'message': 'Mise à jour APT terminée. Vérifiez si un redémarrage est nécessaire.'}
