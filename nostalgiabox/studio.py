"""Validated Web overlay for the local player. Never edits the YAML or media."""

from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import re
import time
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

from . import planning, smart_rules, source_access, tv_fonts
from .channel import PlayRequest, build_lineup, detect_season
from .config import DEFAULT_VIDEO_EXTENSIONS, ChannelConfig
from .local_tv import atomic, read_json

log = logging.getLogger(__name__)


class Catalogue(dict):
    """Store each episode once; directory subtrees are projections, not copies."""
    def __init__(self):
        super().__init__()
        self.directories=[]
        self.clips=[]
        self.sounds=[]
        self.signature={}
        self.identities={}
        self.roots = {}
        self.offline = set()

    def retain_offline(self, previous):
        for name, files in previous.items():
            root = getattr(previous, 'roots', {}).get(name)
            if (name if root else None) not in self.offline or name in self:
                continue
            if root:
                self.roots[name] = root
            self[name] = files
            self.directories.extend(s for s in previous.directories if s.split('/')[0] == name)
            self.signature.update((p, previous.signature[p]) for p in files.values())
            self.identities.update((p, previous.identities[p]) for p in files.values() if p in previous.identities)
        if None in self.offline:
            self.clips = getattr(previous, 'clips', [])
            self.sounds = getattr(previous, 'sounds', [])


def media_path(index, root, name):
    top, *rest = name.split('/')
    return getattr(index, 'roots', {}).get(top, root / top).joinpath(*rest)


def valid_source(name):
    return (type(name) is str and 0<len(name)<=1024 and name.isprintable()
            and "\\" not in name and name.split('/')[0] != '_breaks'
            and all(part and not part.startswith('.') for part in name.split('/')))


def sources(row):
    return [row['folder'], *row.get('additional',[])]


def collect(index,root,names):
    group={}
    for name in names:
        top=name.split('/')[0]
        if name==top:
            group.update(index.get(name,{}))
        else:
            sub=media_path(index, root, name)
            group.update((i,p) for i,p in index.get(top,{}).items() if p.is_relative_to(sub))
    return group


def catalogue(root):
    root = Path(root)
    if not source_access.enabled():
        return _scan(root)
    try:
        if not source_access.primary_ready(root):
            raise OSError('Offline')
        index = _scan(root)
    except OSError:
        index = Catalogue()
        index.offline.add(None)
    for name, path in source_access.roots():
        if name in index:
            raise ValueError('Duplicate media source')
        try:
            if path is None:
                raise OSError('Offline')
            extra = _scan(path, name)
        except OSError:
            index.offline.add(name)
            continue
        index.update(extra)
        index.roots[name] = path
        index.signature.update(extra.signature)
        index.identities.update(extra.identities)
        index.directories.extend(extra.directories)
        if len(index.signature) > 30000:
            raise ValueError('Catalogue trop grand')
    return index


def _scan(root, alias=None):
    if not root.is_absolute() or root.is_symlink() or root == Path("/"):
        raise ValueError("Racine invalide")
    if not source_access.enabled() and os.environ.get("NBX_REQUIRE_MOUNT")=="1" and not root.is_mount():
        raise OSError("Partage non monté")
    folders=Catalogue()
    count = 0

    def relative(path):
        rel = path.relative_to(root)
        return Path(alias) / rel if alias else rel

    def visit(path, depth):
        nonlocal count
        rel = relative(path)
        if depth > 16:
            raise ValueError("Trop de sous-dossiers")
        try:
            with os.scandir(path) as listing:
                entries = sorted(listing, key=lambda e: e.name.casefold())
        except PermissionError:
            if alias and depth == 0:
                raise
            # A private folder on a NAS or lost+found on an ext4 disk does
            # not make the entire library unusable. Root errors still propagate.
            return
        if rel.parts[0]!="_breaks":
            folders.directories.append(rel.as_posix())
        for entry in entries:
            count += 1
            if count > 30000:
                raise ValueError("Catalogue trop grand")
            if (
                entry.name.startswith(".")
                or not entry.name.isprintable()
                or entry.is_symlink()
                or "\\" in entry.name
            ):
                continue
            child = Path(entry.path)
            if entry.is_dir(follow_symlinks=False):
                yield from visit(child, depth + 1)
            elif entry.is_file(follow_symlinks=False):
                ext = child.suffix.lower()
                sound = not alias and rel.parts[0] == '_breaks' and ext in {'.wav', '.mp3', '.flac', '.m4a', '.ogg'}
                if not sound and ext not in DEFAULT_VIDEO_EXTENSIONS:
                    continue
                info=entry.stat(follow_symlinks=False)
                folders.signature[child]=(info.st_size,info.st_mtime_ns,info.st_ino)
                if sound:
                    # Keep audio out of the rotation and automatic video breaks.
                    folders.sounds.append(child)
                    continue
                folders.identities[child]=(info.st_ino,info.st_size,info.st_mtime_ns)
                yield child

    for folder in ([root] if alias else sorted(root.iterdir(), key=lambda p: p.name.casefold())):
        if (
            folder.name.startswith(".")
            or folder.is_symlink()
            or not folder.is_dir()
            or "\\" in folder.name
            or not folder.name.isprintable()
        ):
            continue
        if folder.name=="_breaks":
            folders.clips=list(visit(folder,0))
            continue
        before = len(folders.directories)
        files = {}
        from .channel import natural_sort_key
        for path in sorted(visit(folder, 0),key=lambda p:natural_sort_key(relative(p).as_posix())):
            key = hashlib.sha256(
                relative(path).as_posix().encode()
            ).hexdigest()[:20]
            files[key] = path
        if len(folders.directories) != before:
            folders[alias or folder.name] = files
    return folders


def defaults(cfg):
    result = {
        k: getattr(cfg, k)
        for k in (
            "tune_in",
            "start_channel",
            "force_4_3",
            "start_offset_min",
            "start_offset_max",
            "transition_duration",
            "bridge_seconds",
            "channel_bug_seconds",
            "osd_duration",
            "initial_volume",
            "volume_step",
            "power_off_on_min_volume",
            "scan_recursive",
            "shuffle_seed",
        )
    }
    result.update(
        transition=cfg.transition_effect,
        audio_device=cfg.audio_device or "auto",
        video_extensions=list(cfg.video_extensions),
        language="fr",
        subtitles="no",
        cache_secs=60,
        cache_mib=128,
        watchdog=45,
        preload=True,
        remember_last=True,
        save_interval=15,
        brightness=0,
        contrast=0,
        saturation=0,
        gamma=0,
        hue=0,
        crt_phosphor_mask=False,
        crt_phosphor_intensity=0.15,
        crt_blur=0,
        crt_noise=0,
        crt_glow=0,
        crt_chromatic_aberration=0,
    )
    for key in ("crt", "ui"):
        result.update({key + "_" + k: v for k, v in vars(getattr(cfg, key)).items()})
    return result


def program(ch):
    return {
        "number": ch.number,
        "name": ch.name,
        "folder": ch.path.name,
        "shuffle": ch.order == "shuffle",
        "exclude": list(ch.exclude),
        "exclude_seasons": sorted(ch.exclude_seasons),
        "selection": [],
    }


def require(ok, message="Réglage invalide."):
    if not ok:
        raise ValueError(message)


def number(v, lo, hi, whole=False):
    return (
        type(v) is int or (not whole and type(v) is float and math.isfinite(v))
    ) and lo <= v <= hi


def valid_text(v):
    return (
        type(v) is str
        and 0 < len(v) <= 36
        and v.strip()
        and v.isprintable()
        and not any(c in v for c in "{}\\")
    )


LIMITS = {
    "start_offset_min": (0, 3600),
    "start_offset_max": (0, 3600),
    "transition_duration": (0, 10),
    "bridge_seconds": (0, 10),
    "channel_bug_seconds": (0, 60),
    "osd_duration": (0, 60),
    "crt_curvature": (0, 0.5),
    "crt_corner_radius": (0, 0.3),
    "crt_vignette": (0, 1),
    "crt_scanline_intensity": (0, 1),
    "crt_phosphor_intensity": (0, 1),
    "crt_glow": (0, 0.6),
    "crt_blur": (0, 1),
    "crt_noise": (0, 0.12),
    "crt_chromatic_aberration": (0, 0.01),
    "initial_volume": (0, 100, True),
    "volume_step": (1, 100, True),
    "cache_secs": (1, 180, True),
    "cache_mib": (16, 256, True),
    "watchdog": (15, 180, True),
    "save_interval": (5, 120, True),
    **{
        k: (-100, 100, True)
        for k in ("brightness", "contrast", "gamma", "hue", "saturation")
    },
}


def check_options(base, o, devices, fonts):
    template = defaults(base)
    require(
        isinstance(o, dict) and set(o) == set(template),
        "Options incomplètes ou inconnues.",
    )
    for key, v in template.items():
        if type(v) is bool:
            require(type(o[key]) is bool)
    for key, bounds in LIMITS.items():
        require(number(o[key], *bounds), "Valeur hors limites : " + key)
    for key, choices in {
        "tune_in": ("resume", "random", "broadcast"),
        "transition": ("static", "glitch", "none"),
        "ui_font": fonts,
        "language": ("fr", "en", "de", "it", "es", "ja", "auto"),
        "subtitles": ("no", "auto", "fr", "en", "de", "it", "es"),
        "audio_device": devices,
    }.items():
        require(type(o[key]) is str and o[key] in choices, "Choix inconnu : " + key)
    for k in ["ui_color", "ui_dim_color"]:
        require(isinstance(o[k], str) and re.fullmatch("#[0-9a-fA-F]{6}", o[k]))
    require(
        o["start_offset_min"] <= o["start_offset_max"],
        "Le décalage minimum dépasse le maximum.",
    )
    require(o["shuffle_seed"] is None or number(o["shuffle_seed"], 0, 2147483647, True))
    extensions = o["video_extensions"]
    require(
        type(extensions) is list
        and 0 < len(extensions) <= len(DEFAULT_VIDEO_EXTENSIONS)
        and all(v in DEFAULT_VIDEO_EXTENSIONS for v in extensions)
        and len(extensions) == len(set(extensions)),
        "Sélectionnez des formats pris en charge.",
    )
    return replace(
        base,
        **{
            k: o[k]
            for k in (
                "tune_in",
                "start_channel",
                "force_4_3",
                "start_offset_min",
                "start_offset_max",
                "transition_duration",
                "bridge_seconds",
                "channel_bug_seconds",
                "osd_duration",
                "initial_volume",
                "volume_step",
                "power_off_on_min_volume",
                "scan_recursive",
                "shuffle_seed",
            )
        },
        transition_effect=o["transition"],
        audio_device=None if o["audio_device"] == "auto" else o["audio_device"],
        video_extensions=tuple(extensions),
        crt=replace(base.crt, **{k: o["crt_" + k] for k in vars(base.crt)}),
        ui=replace(base.ui, **{k: o["ui_" + k] for k in vars(base.ui)}),
    )


def valid_schedule(rows, available, loading=False, *, previous=()):
    require(type(rows) is list and len(rows) <= 96, "96 horaires au maximum.")
    result = []
    for item in rows:
        require(
            isinstance(item, dict)
            and (set(item) == {"time", "channel"} or
                 set(item) - planning.EXTRA == {"time", "channel", "days", "episode"})
        )
        n = item["channel"]
        hour = item["time"]
        days = item.get("days", [1, 2, 3, 4, 5, 6, 7])
        ep = item.get("episode")
        # A missing file must not trap a saved slot in its locked state.
        # Only the exact original row may retain a stale reference on unlock.
        keep_ids = loading or (item.get('locked') is not True and
                               dict(item, locked=True) in previous)
        require(
            type(n) is int and n in available, "Un horaire utilise une chaîne absente."
        )
        require(
            isinstance(hour, str)
            and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", hour),
            "Heure incorrecte.",
        )
        require(
            ep is None
            or (
                type(ep) is str
                and re.fullmatch("[a-f0-9]{20}", ep)
                and (keep_ids or ep in available[n])
            ),
            "Épisode programmé absent de la chaîne.",
        )
        require(
            type(days) is list
            and 0 < len(days) <= 7
            and all(number(v, 1, 7, True) for v in days),
            "Sélectionnez au moins un jour.",
        )
        require(len(days) == len(set(days)))
        row = dict(item, days=sorted(days), episode=ep)
        planning.options(row, available[n], keep_ids)
        result.append(row)
    planning.validate(result)
    return sorted(result, key=lambda r: (r["time"], r["days"][0]))


class Studio:
    def __init__(self, local):
        self.local = local
        self.app = local.app
        self.root = Path(os.environ["NBX_MEDIA_ROOT"])
        self.base = self.app.config
        self.index = self.app.media_index
        from .library import Library
        self.media = Library(local.folder, self.root)
        self.media.sync(self.index)
        self.options = defaults(self.base)
        private = getattr(self.app.player, "local_fonts", None)
        if private is None:  # mock player / offline Studio
            private = tv_fonts.local_faces(local.folder / "fonts")
        self.fonts, self.font_samples = tv_fonts.catalog(private)
        self.programs = [dict(program(ch),folder=ch.path.relative_to(self.root).as_posix()) for ch in self.base.channels]
        self.devices = ["auto"]
        try:
            for item in self.app.player._mpv.audio_device_list or ():
                device=item.get("name")
                if isinstance(device,str) and device.isprintable() and len(device)<=200 and device not in self.devices:
                    self.devices.append(device)
        except (RuntimeError, ValueError, TypeError, AttributeError, OSError):
            pass
        if self.options["audio_device"] not in self.devices:
            self.devices.append(self.options["audio_device"])
        self.air_times = {}
        self.future = None
        self.probe = None
        self.demand = 0
        self.refresh_sources = False
        self.scanning = False
        self.scan_error = not self.index or bool(getattr(self.index, "offline", None))
        self.generation = 0
        self._rule_keys = set()
        self._rule_stamp = self._rule_hold = None
        self._next_rules = 0
        self.next_scan = 0
        self.next_auto=self.app._clock()+60
        self.pending_signature=None
        # Manual refresh changes the editor's index before the lineup is saved.
        self.applied_signature=(getattr(self.index,'signature',None), self.directories, frozenset(getattr(self.index,'offline',())))
        self.automatic=False

    def rescan(self,automatic=False, *, maintenance=False):
        from concurrent.futures import Future
        from threading import Thread

        now = self.app._clock()
        if self.scanning or (self.probe and not self.probe.done()) or (not maintenance and now < self.next_scan) or source_access.locked():
            return 409, {
                "error": "Attendez quelques secondes avant de relancer la recherche."
            }
        if not automatic and not maintenance and source_access.enabled() and self.app.standby:
            self.demand += 1
        self.next_scan = now + 15
        self.next_auto = now + 60
        self.automatic = automatic
        self.scanning = True
        self.scan_error = False
        self.future = Future()

        def scan():
            try:
                self.future.set_result(catalogue(self.root))
            except (OSError, ValueError, RuntimeError):
                self.future.set_result(None)

        Thread(target=scan, daemon=True).start()
        return 200, {"scanning": True}

    def poll(self):
        now=self.app._clock()
        if not self.scanning and self.refresh_sources:
            if self.rescan(maintenance=True)[0] == 200:
                self.refresh_sources = False
        elif not self.scanning and self.local.features['auto_scan'] and now>=self.next_auto:
            self.rescan(automatic=True)
        if self.app._switch_deadline is not None or self.local.tv.in_break:
            return
        if not self.scanning:
            if self._rule_keys:
                released = self._rule_hold and self._rule_hold != self._playing()
                if released or now >= self._next_rules:
                    self._next_rules = now + 1
                    stamp = self._rule_version()
                    if released or stamp != self._rule_stamp:
                        self._refresh_channels({}, stamp)
            return
        if not self.future.done():
            return
        new=self.future.result()
        self.scanning=False
        if getattr(new, 'offline', None):
            new.retain_offline(self.index)
        self.scan_error=not new or bool(getattr(new, 'offline', None))
        if not new or (self.automatic and not self.local.features['auto_scan']):
            self.pending_signature=None
            return
        if self.automatic:
            sig=(new.signature,new.directories,frozenset(getattr(new,"offline",())))
            if sig==self.applied_signature and self.index.signature==new.signature and self.directories==new.directories:
                self.pending_signature=None
                return
            if sig!=self.pending_signature:
                self.pending_signature=sig
                return
        self.pending_signature=None
        previous, self.index = self.index, new
        chosen = {}
        if self.automatic:
            # Check ordinary channels before accepting the index into the local library.
            app = self.app
            rows = {r['number']: r for r in self.programs}
            try:
                for old in app.lineup:
                    row = rows[old.number]
                    if 'rule' in row:
                        continue
                    paths, _ = self._paths(app.config, old.config, row, time.time())
                    if old.episodes and not paths:
                        raise ValueError('media temporarily offline')
                    if (old is app.lineup.current and not app.standby and app._playing_path
                            and app._playing_path not in paths):
                        raise ValueError('playing file unavailable')
                    chosen[old.number] = paths
            except (TypeError, KeyError, ValueError):
                self.index = previous
                self.scan_error = True
                return
            self.applied_signature = sig
        # Rules need the new metadata, including migrated corrections and discovery dates.
        self.media.sync(self.index)
        self._refresh_channels(chosen, self._rule_version(), scanned=True)
        self.generation += 1

    def _playing(self):
        if not self.app.standby and self.app._playing_path:
            return self.app.lineup.current.number, self.app._playing_path
        return None

    def _rule_version(self):
        station = self.local.station
        seen = None
        if 'unseen' in self._rule_keys and station.v['history']:
            seen = frozenset(k for k, item in station.items.items() if item.get('seen'))
        inspection = getattr(self.media, 'inspection', None)
        technical = self._rule_keys.intersection({'language', 'minutes_min', 'minutes_max'})
        return (getattr(self.media, 'revision', 0),
                getattr(inspection, 'revision', 0) if technical else 0, seen,
                time.time() // 60 if 'days' in self._rule_keys else None)

    def release_finished(self):
        """Drop an excluded item before consuming the next (possibly preloaded) one."""
        if not self._rule_keys:
            return False
        current = self.app.lineup.current
        stamp = self._rule_version()
        if self._rule_hold or stamp != self._rule_stamp:
            self._refresh_channels({}, stamp, finished=True)
        return current is not self.app.lineup.current and self.app._playing_path not in self.app.lineup.current.episodes

    def _refresh_channels(self, chosen, stamp, *, scanned=False, finished=False):
        # Never write an editor revision. Defer a disappearing on-air item until a handoff.
        app = self.app
        self._rule_hold = None
        rows = {r['number']: r for r in self.programs if 'rule' in r}
        now = time.time()
        for old in app.lineup:
            n = old.number
            if n in rows:
                row = rows[n]
                paths, _ = self._paths(app.config, old.config, row, now)
                if not paths and (not self.media.ready or any(not self._available(s) for s in sources(row))):
                    # No matches from an unavailable source is not proof the queue is empty.
                    paths = old.episodes
                if (not finished and old is app.lineup.current and not app.standby and app._playing_path
                        and app._playing_path not in paths):
                    self._rule_hold = self._playing()
                    paths = old.episodes
                chosen[n] = paths
            else:
                chosen.setdefault(n, old.episodes)
        self._rule_stamp = stamp
        changed = any(chosen[ch.number] != ch.episodes for ch in app.lineup)
        if changed:
            candidate = build_lineup(app.config, indexed=chosen)
            candidate.select_number(app.lineup.current.number)
            if not app.standby and not finished:
                app._remember_position()
            for idx, (old, ch) in enumerate(zip(app.lineup, candidate)):
                if old.episodes == ch.episodes:
                    candidate._channels[idx] = old
                    candidate._by_number[ch.number] = old
                else:
                    self.local.upcoming.pop(ch.number, None)
                    if old._resume_path in ch.episodes:
                        ch.remember(old._resume_path, old._resume_position)
            app.lineup = candidate
            if not app.standby and app._playing_path in candidate.current.episodes:
                candidate.current.mark_playing(app._playing_path)
        if changed or scanned:
            self.local.station.configure()
        if changed and not app.standby and not app._playing_path and not app.lineup.current.is_empty:
            app.tune_current(show_static=False)

    @property
    def directories(self):
        return getattr(self.index,'directories',list(self.index))

    def group(self,row):
        return collect(self.index,self.root,sources(row))

    def rule_seen(self, key, *, history=None):
        station = self.local.station
        if history is None:
            history = station and station.v['history']
        return bool(history and station.items.get(key, {}).get('seen'))

    def _rule_group(self, group, rule, now, history=None):
        inspection = getattr(self.media, 'inspection', None)
        technical = inspection and ('language' in rule or 'minutes_min' in rule or 'minutes_max' in rule)
        return {key: path for key, path in group.items()
                if smart_rules.matches(rule, self.media.meta(key), inspection.get(key) if technical else {},
                                       self.rule_seen(key, history=history) if 'unseen' in rule else False, now)}

    def preview_rule(self, body):
        if (type(body) is not dict or set(body) != {'op', 'folders', 'rule'}
                or body['op'] != 'preview_rule' or not smart_rules.validate(body['rule'])):
            return 400, {}
        names = body['folders']
        if not (type(names) is list and 1 <= len(names) <= 16
                and all(valid_source(name) and name in self.directories for name in names)
                and len(set(names)) == len(names)):
            return 400, {}
        group = collect(self.index, self.root, names)
        ids = list(self._rule_group(group, body['rule'], time.time()))
        return 200, {'ids': ids, 'count': len(ids)}

    def mix(self,body):
        if set(body)!={'folders','count','prefix'}:
            return 400,{}
        names,count,prefix=body['folders'],body['count'],body['prefix']
        if not (type(names) is list and 1<=len(names)<=16
                and all(valid_source(v) and v in self.directories for v in names)
                and len(set(names))==len(names) and number(count,1,min(16,32-len(self.programs)),True)
                and valid_text(prefix) and len(prefix)<=32):
            return 400,{'error':'Choisissez 1 à 16 dossiers, un nom et un nombre de chaînes valide.'}
        eligible=list(collect(self.index,self.root,names))
        if not count<=len(eligible)<=min(count*1000,4000):
            return 400,{'error':'Il faut au moins un épisode par chaîne et au plus 1 000 par chaîne (4 000 au total).'}
        taken={c['number'] for c in self.programs}
        free=(i for i in range(1,1000) if i not in taken)
        return 200,{'channels':[dict(number=next(free),name=f'{prefix.strip()} {j+1:02}',folder=names[0],
                        additional=names[1:],shuffle=True,exclude=[],exclude_seasons=[],selection=eligible[j::count])
                        for j in range(count)]}

    def observe(self, channel, path):
        if path in self.air_times:
            return
        try:
            value = self.app.player._mpv.duration
            if value and math.isfinite(value) and value > 0:
                self.air_times[path] = value
                station = getattr(getattr(self,'local',None),'station',None)
                if station:
                    station.measure(path,value)
                if channel._broadcast:
                    schedule = channel._broadcast
                    i = schedule._episodes.index(path)
                    schedule._durations[i] = max(1.0, value)
                    schedule._cycle = sum(schedule._durations)
        except (ValueError, TypeError, AttributeError, OSError):
            pass

    def _available(self, name):
        # Retained catalogue rows are not proof that the mount is online.
        top = name.split('/')[0]
        key = top if top in self.index.roots or top.startswith('@') else None
        return key not in self.index.offline

    def _paths(self, cfg, ch, row, now, loading=True, history=None):
        selection = row['selection']
        names=sources(row)
        require(all(valid_source(nm) and (loading or nm in self.directories) for nm in names)
                and len(names)==len(set(names)),"Dossier inconnu, non autorisé ou en double.")
        group=self.group(row)
        if 'fallback' in row:
            reserve = row['fallback']
            require(valid_source(reserve) and reserve not in names and not selection
                    and (loading or reserve in self.directories))
            online = [name for name in names if self._available(name)]
            if not online and self._available(reserve):
                online = [reserve]
            names = online
            group = collect(self.index, self.root, names)
        require(
            type(selection) is list
            and len(selection) <= 1000
            and all(
                type(i) is str
                and re.fullmatch("[a-f0-9]{20}", i)
                and (loading or i in group)
                for i in selection
            )
            and len(selection) == len(set(selection)),
            "Sélection inconnue ou en double.",
        )
        if 'rule' in row:
            require(not selection and smart_rules.validate(row['rule']))
            group = self._rule_group(group, row['rule'], now, history)
        subset = (
            {i: group[i] for i in selection if i in group} if selection else group
        )
        return filter_paths(cfg, ch, self.root, names, subset.values(), self.index), subset

    def _plan(self, body, loading=False, *, history=None):
        require(set(body) == {"revision", "channels", "schedule", "options"})
        opts = body["options"]
        if loading and isinstance(opts,dict) and isinstance(opts.get('audio_device'),str) and opts['audio_device'] not in self.devices:
            # HDMI hotplug or migration: never lose the entire lineup for a missing sink.
            log.warning('Saved audio output unavailable; using automatic selection')
            opts['audio_device']='auto'
        # A local license/file may have been removed since the last save. Keep the lineup.
        if loading and isinstance(opts, dict) and isinstance(opts.get("ui_font"), str):
            font = opts["ui_font"]
            if font not in self.fonts and (font in tv_fonts.OPTIONAL or font in tv_fonts.STANDARD + tv_fonts.RETRO):
                opts["ui_font"] = "VT323"
        cfg = check_options(self.base, opts, self.devices, self.fonts)
        rows = body["channels"]
        require(
            type(rows) is list and 1 <= len(rows) <= 32,
            "Il faut entre 1 et 32 chaînes.",
        )
        channels = []
        chosen = {}
        ids = {}
        now = time.time()
        for row in rows:
            require(
                isinstance(row, dict)
                and set(row)-{"additional", "fallback", "rule"}
                == {
                    "number",
                    "name",
                    "folder",
                    "shuffle",
                    "exclude",
                    "exclude_seasons",
                    "selection",
                }
            )
            n = row["number"]
            name = row["name"]
            folder = row["folder"]
            selection = row["selection"]
            require(
                number(n, 0, 999, True) and n not in chosen,
                "Numéro de chaîne invalide ou en double.",
            )
            require(valid_text(name), "Nom de chaîne invalide.")
            require(valid_source(folder), "Dossier inconnu, non autorisé ou en double.")
            require(type(row.get('additional',[])) is list and len(row.get('additional',[]))<16)
            require(type(row["shuffle"]) is bool)
            exclude = row["exclude"]
            seasons = row["exclude_seasons"]
            require(
                type(exclude) is list
                and len(exclude) <= 32
                and all(
                    type(x) is str and x.isprintable() and 0 < len(x) <= 100
                    for x in exclude
                ),
                "Exclusions incorrectes.",
            )
            require(
                type(seasons) is list
                and len(seasons) <= 128
                and all(number(v, 0, 999, True) for v in seasons),
                "Saisons incorrectes.",
            )
            row["name"] = name.strip()
            ch = ChannelConfig(
                n,
                row["name"],
                media_path(self.index, self.root, folder),
                "shuffle" if row["shuffle"] else "in_order",
                tuple(exclude),
                frozenset(seasons),
            )
            chosen[n], subset = self._paths(cfg, ch, row, now, loading, history)
            # A rolling window or unseen queue may legitimately be empty.
            require(loading or 'rule' in row or chosen[n], f"Chaîne {n} : aucune vidéo après filtrage.")
            present = set(chosen[n])
            ids[n] = {i for i, p in subset.items() if p in present}
            if selection and not loading:
                require(
                    len(present) == len(selection),
                    f"Chaîne {n} : des épisodes choisis sont exclus par les filtres.",
                )
            channels.append(ch)
        require(
            cfg.start_channel is None
            or type(cfg.start_channel) is int
            and cfg.start_channel in chosen,
            "Choisissez une chaîne de démarrage valide.",
        )
        body["schedule"] = valid_schedule(body["schedule"], ids, loading, previous=self.local.schedule)
        if not loading:
            planning.protect(self.local.schedule, body["schedule"])
        body["channels"] = sorted(rows, key=lambda x: x["number"])
        cfg = cfg.with_channels(sorted(channels, key=lambda ch: ch.number))
        lineup = build_lineup(cfg, indexed=chosen)
        for channel in lineup:
            channel.air_times = self.air_times
        return cfg, lineup

    def _upgrade(self, body):
        if set(body) == {"revision", "channels", "schedule"}:
            names = {e["number"]: e["name"] for e in body["channels"]}
            body["options"] = defaults(self.base)
            body["channels"] = [
                dict(program(ch), name=names[ch.number]) for ch in self.base.channels
            ]
        return body

    def load(self):
        for p in (self.local.settings, self.local.folder / "settings.previous.json"):
            data = read_json(p)
            if not data:
                continue
            try:
                if self.apply(self._upgrade(data), loading=True)[0] == 200:
                    return
            except (TypeError, KeyError, ValueError):
                pass
            log.warning("Invalid programme; trying backup")

    def apply(self, data, loading=False):
        app = self.app
        local = self.local
        if not number(data.get("revision"), 0, 2**53 - 2, True):
            return 400, {}
        if not loading and (
            local.revision != data["revision"] or app._switch_deadline is not None
        ):
            return 409, {}
        body = deepcopy(data)
        try:
            cfg, lineup = self._plan(body, loading)
        except (ValueError, TypeError, KeyError, RecursionError) as err:
            return 400, {
                "error": str(err)
                if type(err) is ValueError
                else "Configuration invalide."
            }
        preserved = set()
        if loading:
            lineup.select_number(cfg.start_channel)
        else:
            body["revision"] += 1
            if not app.standby:
                app._remember_position()
            current = app.lineup.current.number
            if not lineup.select_number(current):
                lineup.select_number(cfg.start_channel)
            for ch in lineup:
                old = next((v for v in app.lineup if v.number == ch.number), None)
                if (
                    old
                    and old.episodes == ch.episodes
                    and old.config.order == ch.config.order
                    and all(
                        getattr(cfg, k) == getattr(app.config, k)
                        for k in (
                            "tune_in",
                            "shuffle_seed",
                            "start_offset_min",
                            "start_offset_max",
                        )
                    )
                ):
                    preserved.add(ch.number)
                before = next(
                    (v for v in self.programs if v["number"] == ch.number), None
                )
                after = next(v for v in body["channels"] if v["number"] == ch.number)
                if (
                    old
                    and before
                    and before["selection"] == after["selection"]
                    and old._resume_path in ch.episodes
                ):
                    ch.remember(old._resume_path, old._resume_position)
            if (
                not app.standby
                and app._playing_path in lineup.current.episodes
                and lineup.current.number == current
            ):
                lineup.current.mark_playing(app._playing_path)
        old_opts = self.options
        try:
            self.player_options(old_opts, body["options"], cfg)
            if not loading:
                self._commit(body)
        except Exception:
            log.warning("Cannot apply media settings", exc_info=True)
            try:
                self.player_options(body["options"], old_opts, app.config)
            except Exception:
                log.exception("Player settings rollback failed")
            return 503, {
                "error": "Réglages refusés par le lecteur ou stockage indisponible."
            }
        if not loading:
            if local.tv.in_break:
                local.tv.finish_break()
            local.tv.cancel()
        for ch in lineup:
            if ch.number in preserved:
                prior = next(v for v in app.lineup if v.number == ch.number)
                prior.config = ch.config
                prior.air_times = self.air_times
                lineup._channels[lineup.index_of(ch.number)] = prior
                lineup._by_number[ch.number] = prior
        self.install_plan(body, cfg, lineup, preserved)
        if loading:
            app.volume = cfg.initial_volume
            app.player.set_volume(app.volume)
        elif app.standby:
            app.overlay.show_standby()
        elif (
            app._playing_path not in lineup.current.episodes
            or lineup.current.number != current
        ):
            app.tune_current(show_static=False)
        else:
            app._show_info()
        if not loading:
            local.save()
        return 200, self.view()

    def install_plan(self, body, cfg, lineup, preserved=()):
        app, local = self.app, self.local
        self.programs = body["channels"]
        self._rule_keys = {k for row in self.programs for k in row.get('rule', {})}
        # A worker may have finished between planning and installation. Reconcile
        # once from a stamp sampled before evaluating the rules, never after.
        self._rule_stamp = None
        self._rule_hold = None
        self._next_rules = 0
        self.options = body["options"]
        local.schedule = body["schedule"]
        local.revision = body["revision"]
        local.positions = {}
        # A preview already consumed an item from the queue. Do not lose that item when disabling future reads.
        local.upcoming = {n: r for n, r in local.upcoming.items() if n in preserved}
        if lineup.current.number not in preserved:
            local.watching = None
        local.next_save = app._clock() + self.options["save_interval"]
        app.lineup = lineup
        local.station.configure()
        self.applied_signature=(getattr(self.index,"signature",None),self.directories,frozenset(getattr(self.index,"offline",())))
        app.config = cfg
        app.overlay._config = cfg
        app.overlay._ui = cfg.ui
        app._transition_path = app._resolve_transition_asset()

    def _commit(self, body):
        # An atomic rename cannot by itself preserve both the current and undo
        # documents if the second write fails. Link the old undo slot first.
        from tempfile import TemporaryDirectory

        prev = self.local.folder / "settings.previous.json"
        self.local.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with TemporaryDirectory(dir=self.local.folder) as temp:
            saved = Path(temp) / "previous"
            if prev.is_file():
                os.link(prev, saved)
            atomic(prev, json.dumps(self.settings()).encode())
            try:
                atomic(self.local.settings, json.dumps(body).encode())
            except Exception:
                if saved.is_file():
                    os.replace(saved, prev)
                else:
                    prev.unlink(missing_ok=True)
                raise

    def player_options(self, old, new, cfg):
        if hasattr(self.app.player, "configure_tv"):
            self.app.player.configure_tv(old, new, cfg, self.local.folder)

    def restore(self, body):
        if set(body) != {"revision"} or type(body["revision"]) is not int:
            return 400, {}
        if body["revision"] != self.local.revision:
            return 409, {}
        data = read_json(self.local.folder / "settings.previous.json")
        if not data:
            return 404, {}
        data["revision"] = body["revision"]
        return self.apply(self._upgrade(data))

    def play(self, n, episode, start=0.0):
        a = self.app
        if a.standby or a._switch_deadline is not None:
            return 409
        if type(n) is not int or not isinstance(episode, str):
            return 400
        ch = next((v for v in a.lineup if v.number == n), None)
        if not ch:
            return 400
        row=next(row for row in self.programs if row["number"]==n)
        path=self.group(row).get(episode)
        if path not in ch.episodes:
            return 400
        a._remember_position()
        self.local.tv.cancel()
        if a.lineup.current.number != n:
            a._last_channel_number = a.lineup.current.number
            a.lineup.select_number(n)
        self.local.upcoming.pop(n, None)
        ch.remember(path, start)
        if ch.tune_in_mode == "broadcast":
            import time

            ch._ensure_broadcast(epoch=time.time()).anchor(path, time.time()-start)
        a._play_request(PlayRequest(path=path, start=start))
        a._show_info()
        return 200

    def settings(self):
        return {
            "channels": self.programs,
            "options": self.options,
            "schedule": self.local.schedule,
            "revision": self.local.revision,
        }

    def view(self):
        library = {}
        for name, group in self.index.items():
            base = media_path(self.index, self.root, name)
            library[name] = [
                {
                    "id": i,
                    "meta": self.media.summary(i),
                    "title": p.relative_to(base).as_posix(),
                    "season": detect_season(
                        p.relative_to(base).as_posix().lower()
                    ),
                }
                for i, p in group.items()
            ]
        missing = [
            row["number"]
            for row in self.programs
            if any(name not in self.directories for name in sources(row))
            or not set(row["selection"]).issubset(self.group(row))
        ]
        return {
            **deepcopy(self.settings()),
            "defaults": defaults(self.base),
            "missing": missing,
            "library": library,
            "cached_library": self.media.cached() if self.media.offline else {},
            "media_ready": self.media.ready,
            "directories": self.directories,
            "audio_devices": self.devices,
            "fonts": dict(self.fonts),
            "font_samples": dict(self.font_samples),
            "extensions": list(DEFAULT_VIDEO_EXTENSIONS),
            "scanning": self.scanning,
            "scan_error": self.scan_error,
            "generation": self.generation,
            "previous": (self.local.folder / "settings.previous.json").is_file(),
            "portable_previous": (self.local.folder / "portable.previous.json").is_file(),
        }


def filter_paths(config,channel,root,names,files,index=None):
    from .channel import _is_excluded
    result=[]
    folders=[media_path(index, root, name) for name in names]
    for path in files:
        if path.suffix.lower() not in config.video_extensions:
            continue
        base=next((folder for folder in folders if path.parent==folder or
                   (config.scan_recursive and path.is_relative_to(folder))),None)
        if base is not None and not _is_excluded(path,base,[e.lower() for e in channel.exclude],channel.exclude_seasons):
            result.append(path)
    return result


def initial_index(config,index,root):
    result={}
    for c in config.channels:
        name=c.path.relative_to(root).as_posix()
        require(valid_source(name),"Source hors catalogue")
        result[c.number]=filter_paths(config,c,root,[name],collect(index,root,[name]).values())
    return result
