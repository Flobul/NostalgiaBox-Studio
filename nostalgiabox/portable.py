"""Versioned preferences, never a dump of player state or the host filesystem."""
import base64
from copy import deepcopy
import io
import json
import logging
import os
from pathlib import Path
import re
import secrets
from tempfile import TemporaryDirectory

from . import extensions, station
from . import source_access
from .input.bindings import valid_replacement
from .local_tv import atomic
from .studio import require, sources

log = logging.getLogger(__name__)
FORMAT = 'nbx-studio-1'
MAX_FILE = 3584 * 1024  # up to 32 compact PNG logos plus the Studio settings
INVALID = 'Sauvegarde Studio invalide ou incompatible.'
TOO_LARGE = 'La sauvegarde dépasse 3,5 Mio.'
MISSING = 'Jingle introuvable. Vérifiez le dossier _breaks et relancez l’analyse.'


def _encode(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()


def _clips(local, values, *, exporting):
    # Branding tokens depend on the absolute root. Only resolve against indexed
    # clips; never join, stat or open any path supplied by the file.
    for key in ('folder', 'intro', 'outro', 'startup'):
        index = {'folder': local.station.folders, 'startup': local.station.openings}.get(key, local.station.clips)
        names = {i: p.relative_to(local.studio.root).as_posix() for i, p in index.items()}
        lookup = names if exporting else {name: i for i, name in names.items()}
        for rule in values['channels'].values():
            value = rule[key]
            if value != '':
                require(type(value) is str and value in lookup, MISSING)
                rule[key] = lookup[value]


def _valid_ir(ir):
    return (type(ir) is dict and set(ir) == {'keys', 'pairing_hold'}
            and valid_replacement(ir['keys'], ir['pairing_hold']))


def _program(local, data, *, exporting, history=None):
    # The editor validates all leaves, including selections and schedule IDs.
    # Do not export arbitrary machine paths embedded in local YAML exclusions.
    for row in data['channels']:
        for name in [*sources(row), *([row['fallback']] if 'fallback' in row else []), *row['exclude']]:
            require(type(name) is str and not re.search(r'(^/|^~|:|\\|(?:^|/)\.\.(?:/|$))', name))
    return local.studio._plan(data, loading=exporting, history=history)


def _logo_path(folder, number):
    path = folder / 'logos' / f'{number}.png'
    if path.parent.is_symlink() or path.is_symlink():
        raise OSError('Invalid logo path')
    return path


def _logos(local, numbers):
    logos = {}
    for n in sorted(numbers):
        path = _logo_path(local.folder, n)
        if path.exists():
            require(path.is_file() and path.stat().st_size <= 80000)
            logos[n] = base64.b64encode(path.read_bytes()).decode('ascii')
    return logos


def _decode_logo(value):
    # Accept only compact PNGs. Re-encode without metadata or trailing bytes.
    from PIL import Image
    require(type(value) is str and len(value) <= 106668)
    payload = base64.b64decode(value, validate=True)
    require(len(payload) <= 80000)
    try:
        with Image.open(io.BytesIO(payload), formats=['PNG']) as im:
            require(im.width <= 180 and im.height <= 100 and not im.is_animated)
            image = im.convert('RGBA')
            image.info.clear()
            out = io.BytesIO()
            image.save(out, 'PNG')
            return out.getvalue()
    except (OSError, SyntaxError, Image.DecompressionBombError) as err:
        raise ValueError(INVALID) from err


def _export(local):
    data = deepcopy(local.studio.settings())
    _program(local, data, exporting=True)
    del data['revision'], data['options']['audio_device']
    values = deepcopy(local.station.v)
    numbers = {str(row['number']) for row in data['channels']}
    values['channels'] = {k:v for k,v in values['channels'].items() if k in numbers}
    ir = dict(keys=local.remote.mapping, pairing_hold=local.remote.pairing_hold)
    require(station.valid(values) and extensions.valid(local.features) and _valid_ir(ir))
    require(extensions.valid_pages(local.pages))
    _clips(local, values, exporting=True)
    return _encode(dict(data, format=FORMAT, station=values, features=local.features, ir=ir,
                        pages=local.pages, logos=_logos(local, numbers)))


PREVIOUS = 'portable.previous.json'
JOURNAL = '.portable-pending'
FILES = (PREVIOUS, 'station.json', 'features.json', 'remote.json', 'settings.json')
BUSY = 'Mettez le lecteur en veille et attendez la fin des opérations avant de confirmer.'
STALE = 'Aperçu expiré ou configuration modifiée. Recommencez l’aperçu.'
RECEIVER = 'Configurez le nom ou le chemin du récepteur dédié.'
POWER = 'Cette touche est réservée à la veille.'
MEDIA = 'Vérifiez les dossiers, les épisodes et les horaires sur ce lecteur avant l’import.'


def _unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def _plan(local, raw, undo):
    doc = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique)
    require(type(doc) is dict and doc.pop('format') == FORMAT)
    flags, values, ir = doc.pop('features'), doc.pop('station'), doc.pop('ir')
    legacy = extensions.upgrade(flags)
    pages = extensions.PAGE_DEFAULTS.copy() if legacy else doc.pop('pages')
    require(extensions.valid_pages(pages))
    station.upgrade(values)
    logos = doc.pop('logos')
    require(set(doc) == {'channels', 'schedule', 'options'} and extensions.valid(flags) and _valid_ir(ir))
    require(type(values) is dict and type(values['channels']) is dict and len(values['channels']) <= 32)
    _clips(local, values, exporting=False)
    require(station.valid(values))
    remote = local.remote
    if ir['keys'] != remote.mapping or ir['pairing_hold'] != remote.pairing_hold:
        require(bool(remote.devices), RECEIVER)
        require(remote.protects_power(ir['keys']), POWER)
    options = doc['options']
    require(type(options) is dict and 'audio_device' not in options)
    options['audio_device'] = local.studio.options['audio_device']
    # A preference for standby must not inadvertently enable local shutdown.
    require(type(options['power_off_on_min_volume']) is bool)
    if local.app.config.power_off_command:
        options['power_off_on_min_volume'] = local.studio.options['power_off_on_min_volume']
    doc['revision'] = local.revision + 1
    try:
        # A local undo may legitimately restore an empty factory channel.
        # Resolve dynamic channels with the incoming opt-in, never import viewing records.
        cfg, lineup = _program(local, doc, exporting=undo, history=values['history'])
        if undo:
            from .planning import protect
            protect(local.schedule, doc['schedule'])
    except ValueError as err:
        raise ValueError(MEDIA) from err
    numbers = {str(c.number) for c in lineup}
    require(values['channels'].keys() <= numbers)
    require(type(logos) is dict and logos.keys() <= numbers)
    images = {n: _decode_logo(v) for n, v in logos.items()}
    lineup.select_number(cfg.start_channel)
    return doc, cfg, lineup, values, flags, ir, images, pages


def _version(local):
    return (local.revision, local.station.rev, local.feature_rev, local.remote.revision,
            local.studio.generation, getattr(local.station, 'logo_revision', 0))


def _preview(local, raw, undo):
    if len(raw) > MAX_FILE:
        return 413, {'error': TOO_LARGE}
    doc, _, _, values, flags, ir, images, _ = _plan(local, raw, undo)
    token = secrets.token_urlsafe(24)
    local.portable_preview = (token, local.app._clock() + 120, _version(local), raw, undo)
    return 200, dict(token=token, channels=[dict(number=c['number'], name=c['name']) for c in doc['channels']],
                     schedule=len(doc['schedule']), rules=len(values['channels']), keys=len(ir['keys']), logos=len(images),
                     history=values['history'], budget=values['budget'], pairing_hold=ir['pairing_hold'],
                     features=[k for k, v in flags.items() if v],
                     options=[k for k, v in doc['options'].items() if v != local.studio.options[k]])


def recover(folder):
    # Hard links preserve the exact pre-import files even when storage is full.
    # The journal appears atomically before any replacement and stays replayable
    # until all restores finish (including across a killed player process).
    journal = folder / JOURNAL
    if journal.is_symlink():
        raise OSError('Invalid recovery directory')
    if not journal.exists():
        return
    with TemporaryDirectory(dir=folder) as temp:
        targets = {name: folder / name for name in FILES}
        for item in journal.iterdir():
            match = re.fullmatch(r'logo-([0-9]{1,3})[.]png(?:[.]absent)?', item.name)
            if match:
                targets[item.name.removesuffix('.absent')] = _logo_path(folder, match[1])
        for name, target in targets.items():
            saved = journal / name
            if saved.is_symlink():
                raise OSError('Invalid rollback file')
            if saved.is_file():
                copy = Path(temp) / name
                os.link(saved, copy)
                os.replace(copy, target)
            elif (journal / (name + '.absent')).is_file():
                target.unlink(missing_ok=True)
            else:
                raise OSError('Incomplete rollback')
        os.replace(journal, Path(temp) / 'done')


def _commit(local, plan, previous):
    doc, cfg, lineup, values, flags, ir, images, pages = plan
    app, studio, st, remote = local.app, local.studio, local.station, local.remote
    files = {PREVIOUS: previous, 'settings.json': _encode(doc),
             'station.json': _encode(dict(revision=st.rev+1, values=values)),
             'features.json': _encode(dict(revision=local.feature_rev+1, values=flags, pages=pages)),
             'remote.json': _encode(dict(revision=remote.revision+1, **ir))}
    folder = local.folder
    journal = folder / JOURNAL
    if journal.is_symlink() or journal.exists():
        raise OSError('Recovery pending')
    old_options, old_cfg, old_flags, old_values = studio.options, app.config, local.features, st.v
    old_pages = local.pages
    old_doc, old_lineup = studio.settings(), app.lineup
    old_runtime = local.positions, local.upcoming, local.watching, local.next_save, studio.applied_signature
    with TemporaryDirectory(dir=folder) as temp:
        saved = Path(temp) / 'saved'
        saved.mkdir(mode=0o700)
        targets = {name: folder / name for name in FILES}
        numbers = {str(c['number']) for c in doc['channels'] + old_doc['channels']}
        for n in numbers:
            path = _logo_path(folder, n)
            if n in images or path.exists():
                name = f'logo-{n}.png'
                targets[name] = path
                files[name] = images.get(n)
        for name, path in targets.items():
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise OSError('Invalid state path')
            if path.exists():
                os.link(path, saved / name)
            else:
                (saved / (name + '.absent')).touch()
        os.replace(saved, journal)
        try:
            for name, path in targets.items():
                if files[name] is None:
                    path.unlink(missing_ok=True)
                else:
                    atomic(path, files[name])
            studio.player_options(old_options, doc['options'], cfg)
            st.v, local.features, local.pages = values, flags, pages
            studio.install_plan(doc, cfg, lineup)
            os.replace(journal, saved)
        except Exception:
            st.v, local.features, local.pages = old_values, old_flags, old_pages
            try:
                recover(folder)
            finally:
                try:
                    studio.install_plan(old_doc, old_cfg, old_lineup)
                    studio.player_options(doc['options'], old_options, old_cfg)
                finally:
                    (local.positions, local.upcoming, local.watching, local.next_save,
                     studio.applied_signature) = old_runtime
            raise
    st.clear_badge()
    st.rev += 1
    local.feature_rev += 1
    with remote.lock:
        remote.install(dict(revision=remote.revision+1, **ir))
    st.counts, st.last_clip, st.previous = {}, {}, {}
    st.exempt = 0
    st.grace = st.last = st.warned = None
    local.pending_episode = None
    local.ir_power.cancel()
    st.sync_audio(old_values['controls'])
    if old_flags['google_home'] != flags['google_home']:
        local.voice.sync()
    app.overlay.show_standby()


def _apply(local, token):
    pending = local.portable_preview
    if not pending or pending[0] != token:
        return 409, {'error': STALE}
    _, expires, version, raw, undo = pending
    if expires <= local.app._clock() or version != _version(local):
        local.portable_preview = None
        return 409, {'error': STALE}
    if (not local.app.standby or local.app._switch_deadline is not None or local.tv.in_break
            or local.pairing.active or local.studio.scanning or local.studio.refresh_sources
            or local.remote.deadline > local.app._clock() or source_access.locked()):
        return 409, {'error': BUSY}
    local.portable_preview = None
    plan = _plan(local, raw, undo)
    previous = _export(local)
    if len(previous) > MAX_FILE:
        return 413, {'error': TOO_LARGE}
    try:
        _commit(local, plan, previous)
    except Exception:
        log.exception('Portable import failed')
        return 503, {'error': 'Import non confirmé. Vérifiez le lecteur avant de recommencer.'}
    return 200, {'revision': local.revision}


def request(local, body):
    try:
        if body == {'op': 'export'}:
            raw = _export(local)
            if len(raw) > MAX_FILE:
                return 413, {'error': TOO_LARGE}
            return 200, {'file': raw.decode()}
        op = body.get('op')
        if op in ('preview', 'undo') and type(body.get('revision')) is int:
            local.portable_preview = None
            if body['revision'] != local.revision:
                return 409, {'error': STALE}
            if op == 'preview' and set(body) == {'op', 'revision', 'file'} and type(body['file']) is str:
                return _preview(local, body['file'].encode(), False)
            if op == 'undo' and set(body) == {'op', 'revision'}:
                path = local.folder / PREVIOUS
                require(not path.is_symlink() and path.is_file())
                with path.open('rb') as f:
                    return _preview(local, f.read(MAX_FILE+1), True)
        if (op == 'apply' and set(body) == {'op', 'token', 'confirm'}
                and type(body['token']) is str and body['confirm'] is True):
            return _apply(local, body['token'])
    except (TypeError, KeyError, ValueError, RecursionError, OverflowError) as err:
        return 400, {'error': str(err) if str(err) in (MISSING, POWER, RECEIVER, MEDIA) else INVALID}
    except OSError:
        return 503, {}
    return 400, {'error': INVALID}
