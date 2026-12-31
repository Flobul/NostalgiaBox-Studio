"""OSD faces. Only rasterized examples and public labels cross the Studio bus."""
from __future__ import annotations

import base64
import io
from pathlib import Path

from .tv_i18n import tr


ASSETS = Path(__file__).resolve().parent / "assets" / "fonts"
DEJAVU = Path("/usr/share/fonts/truetype/dejavu")
# Bundled and system masks live in tv-samples.js, not in every Studio response.
STANDARD = ("VT323", "DejaVu Sans", "DejaVu Sans Mono", "DejaVu Serif")
RETRO = (
    "Press Start 2P", "Silkscreen", "Rubik Mono One", "Monoton", "Pacifico", "Bungee Shade",
    "Jersey 10", "Tiny5", "Share Tech Mono", "Audiowide", "Faster One",
    "Lobster", "Modak", "Bungee Inline", "Bungee Outline",
)


def sample_mask(path, *, standard=False, stroke=0):
    """Draw a transparent mask for displayDemo, keeping wide banners off the digits."""
    from PIL import Image, ImageDraw, ImageFont

    alpha = Image.new("L", (1280, 720))
    draw = ImageDraw.Draw(alpha)
    for text, x, y, height, anchor in (("CH 05", 1063, 43, 88, "rt"),
                                       ("Horizons", 1063, 147, 40, "rt"),
                                       # Spare space beside the digits holds the other two volume labels.
                                       (tr("volume", "fr"), 271, 567, 48, "lt"),
                                       (tr("volume", "de"), 12, 343, 48, "lt"),
                                       (tr("volume", "es"), 802, 343, 48, "lt"),
                                       ("05", 640, 343, 60, "mt")):
        face = ImageFont.truetype(str(path), height)
        # ASS expresses size as line height, not pixels per em.
        if not standard:
            size = round(height * height / max(1, sum(face.getmetrics())))
            face = face.font_variant(size=max(1, min(size, 2 * height)))
        draw.text((x, y), text, font=face, anchor=anchor, fill=255, stroke_width=stroke)
    mask = Image.new("L", alpha.size, 255)
    mask.putalpha(alpha)
    return mask


# Keys are real family names, never file names or arbitrary ASS overrides.
OPTIONAL = {
    "Arcade Normal": "Arcade · Yuji Adachi (Normal)",
    "Arcade Rounded": "Arcade · Yuji Adachi (Rounded)",
    "Arcade Interlaced": "Arcade · Yuji Adachi (Interlaced)",
    "Arcade Classic": "Arcade Classic · Glitch",
    "ArcadeClassic": "Arcade Classic · Pizzadude",
    "VCR OSD Mono": "VCR OSD Mono",
    "Bayshore": "Bayshore",
    "lazer84": "Lazer 84",
    "Lazer 84": "Lazer 84",
    "TeleVision": "TeleVision",
    "Cooper Black": "Cooper Black",
    "Alba": "Alba",
    "Vonique 64": "Vonique 64 · Bold",
    "Vonique64": "Vonique 64",
    "Boogie Nights Shadow": "Boogie Nights Shadow",
    "Boogie Nights ShadowNF": "Boogie Nights Shadow",
    "Prisma": "Prisma",
}


def local_faces(folder):
    """Private installation only. Names from the network never become paths."""
    if folder.is_symlink() or not folder.is_dir():
        return {}
    from PIL import ImageFont

    result = {}
    for path in sorted(folder.glob("*")):
        if path.suffix.lower() not in (".ttf", ".otf") or path.is_symlink():
            continue
        try:
            if not path.is_file() or path.stat().st_size > 4 * 1024 * 1024:
                continue
            family, style = ImageFont.truetype(str(path), 32).getname()
            if family in OPTIONAL and style not in ("Italic", "Bold Italic"):
                if family not in result or style == "Regular":
                    result[family] = path
        except (OSError, ValueError):
            continue
    return result


def face_path(name, system_dir):
    stem = name.replace(" ", "")
    if name in RETRO or name == "VT323":
        return ASSETS / (stem + "-Regular.ttf")
    return system_dir / (stem + "-Bold.ttf")


def catalog(files):
    from PIL import ImageFont

    names = {}
    for name in STANDARD + RETRO:
        path = face_path(name, DEJAVU)
        try:
            if path.is_file() and ImageFont.truetype(str(path), 32).getname()[0] == name:
                names[name] = name
        except (OSError, ValueError):
            continue
    samples = {}
    for name in OPTIONAL:
        if name in files:
            try:
                buffer = io.BytesIO()
                sample_mask(files[name]).save(buffer, "PNG")
                png = base64.b64encode(buffer.getvalue()).decode("ascii")
                samples[name] = "data:image/png;base64," + png
                names[name] = OPTIONAL[name]
            except (OSError, ValueError):
                continue
    return names, samples
