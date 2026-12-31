"""Read-only snapshot. No shell, media rescan, SMART, logs or credentials."""

import math
import os
import platform
import re
import shutil
import stat
import sys
import time
from pathlib import Path

from . import __version__


def _text(path):
    try:
        return Path(path).read_text(errors="replace").strip()
    except OSError:
        return ""


def _safe_float(n):
    return (
        round(n, 2) if type(n) in (float, int) and math.isfinite(n) and n >= 0 else None
    )


def _flirc():
    try:
        events = {
            "/dev/input/" + p.name
            for p in Path("/sys/class/input").glob("event*")
            if "flirc" in _text(p / "device/name").lower()
        }
        if not events:
            return "absent"
        for p in Path("/proc/self/fd").iterdir():
            try:
                if os.readlink(p) in events:
                    return "open"
            except OSError:
                pass
        return "detected"
    except OSError:
        return None


def _media_mounts(root):
    if not root:
        return []
    # Use the player's own namespace. Never stat media or wake an automount.
    raw = _text('/proc/self/mountinfo')
    if not raw:
        return None
    mounts = {}
    for line in raw.splitlines():
        left, _, right = line.partition(' - ')
        parts, details = left.split(), right.split()
        if len(parts) < 6 or len(details) < 3 or details[0] == 'autofs':
            continue
        target = Path(re.sub(r'\\([0-7]{3})', lambda m: chr(int(m[1], 8)), parts[4]))
        if not target.is_relative_to(root) or '..' in target.parts:
            continue
        # Never pass the source (NAS, device), credentials or option strings to HTTP.
        mounts[target] = {
            'target': str(target),
            'fs': details[0],
            'read_only': 'ro' in parts[5].split(','),
        }
    return [mounts[path] for path in sorted(mounts)]


def _installation():
    # Inspect only the running source tree, independent of cwd and policy profiles.
    try:
        mode = (Path(__file__).parent.parent / '.git').lstat().st_mode
    except FileNotFoundError:
        return 'copy'
    except OSError:
        return 'unknown'
    return 'git' if stat.S_ISDIR(mode) or stat.S_ISREG(mode) else 'unknown'


def _system():
    stats = {}
    try:
        stats["board"] = (_text("/sys/class/dmi/id/board_name") or
                          _text("/proc/device-tree/model").rstrip("\x00") or None)
        stats["debian"] = _text("/etc/debian_version") or None
        stats["kernel"] = platform.release() if platform.system() == 'Linux' else None
        stats["uptime"] = int(float(_text("/proc/uptime").split()[0]))
        stats["load"] = round(os.getloadavg()[0], 2)
        stats["cores"] = os.cpu_count()
        mem = {
            s.split(":")[0]: int(s.split()[1]) // 1024
            for s in _text("/proc/meminfo").splitlines()
            if s.startswith(("MemTotal:", "MemAvailable:"))
        }
        stats.update(ram=mem.get("MemTotal"), available=mem.get("MemAvailable"))
        space = shutil.disk_usage("/")
        stats.update(
            total=round(space.total / 2**30, 1), free=round(space.free / 2**30, 1)
        )
        for z in Path("/sys/class/thermal").glob("thermal_zone*"):
            if _text(z / "type") in ("x86_pkg_temp", "cpu-thermal", "cpu_thermal"):
                stats["temperature"] = round(int(_text(z / "temp")) / 1000, 1)
        for line in _text("/proc/net/wireless").splitlines()[2:]:
            if ":" in line:
                stats["signal"] = int(float(line.split()[3]))
                break
    except (ValueError, IndexError, OSError):
        pass
    return stats


def snapshot(local):
    app = local.app
    mpv = getattr(app.player, "_mpv", None)

    def prop(name):
        try:
            v = getattr(mpv, name, None)
            if isinstance(v, str):
                return v[:96]
            return _safe_float(v)
        except (AttributeError, OSError, TypeError, RuntimeError, ValueError):
            return None

    live = not app.standby and app._playing_path and app._switch_deadline is None
    rows = [
        {"number": c.number, "name": c.name, "count": len(c.episodes)}
        for c in app.lineup
    ]
    path = app._playing_path if live else None
    nxt = local.upcoming.get(app.lineup.current.number)
    mounts = _media_mounts(local.studio.root if local.studio else
                           app.config.active_media_root or app.config.media_root)
    from . import source_access
    if source_access.enabled() and mounts is not None:
        mounts.extend(_media_mounts(source_access.BASE) or [])
    return {
        **local.state(),
        "version": __version__,
        "installation": _installation(),
        "python": sys.version.split()[0],
        "mpv": prop("mpv_version"),
        "ffmpeg": prop("ffmpeg_version"),
        "system": _system(),
        "flirc": _flirc(),
        "clock": time.strftime("%H:%M:%S"),
        "elapsed": max(0, int(app._clock() - local.started)),
        "mounted": bool(mounts),
        "media_mounts": mounts,
        "current": path.stem[:180] if path else None,
        "next": nxt.path.stem[:180] if nxt and live else None,
        "position": _safe_float(app.player.get_time_pos()) if live else None,
        "duration": prop("duration") if live else None,
        "decoder": prop("hwdec_current") if live else None,
        "codec": prop("video_format") if live else None,
        "width": prop("width") if live else None,
        "height": prop("height") if live else None,
        "dropped": prop("frame_drop_count") if live else None,
        "buffer": prop("demuxer_cache_duration") if live else None,
        "channels": rows,
        "episodes": sum(c["count"] for c in rows),
        "inputs": {
            k: bool(app.config.input_options.get(k))
            for k in ("keyboard", "cec", "stdin")
        },
    }