"""Optional Pillow renderer. No player, network, window or writable cache required."""

from __future__ import annotations

import os
import stat
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .tv_i18n import tr
from .tv_osd import HEIGHT, WIDTH, Item, Page, clean, draw_teletext

_INK = "#0C1628"
_CARD = "#1B304B"
_PAPER = "#FFF9E8"
_MINT = "#70F2C2"
_GOLD = "#FFDA76"
_DIM = "#B8CEE4"
_PALETTES = (
    ("#284B70", "#376A8A", "#67DCD1"),
    ("#5B3057", "#834865", "#FF9774"),
    ("#19505B", "#287178", "#A4DF89"),
    ("#403D75", "#63599E", "#FFA0AE"),
    ("#6A3940", "#985745", "#FFBD68"),
    ("#1D4568", "#2B6187", "#8BAFFF"),
)
_PIXEL_FONT = Path(__file__).parent / "assets" / "fonts" / "VT323-Regular.ttf"
_FILTER = getattr(Image, "Resampling", Image)


@lru_cache(maxsize=32)
def _font(size, pixel=False):
    if not pixel or not _PIXEL_FONT.is_file():
        for face in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                     "/System/Library/Fonts/Supplemental/Arial Bold.ttf"):
            if Path(face).is_file():
                return ImageFont.truetype(face, size)
    return ImageFont.truetype(str(_PIXEL_FONT), size if pixel else round(size * 1.24))


def _label(draw, x, y, text, size, color, width, pixel=False):
    font = _font(size, pixel)
    text = clean(text)
    if font.getlength(text) > width:
        lo, hi = 0, len(text)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if font.getlength(text[:mid] + "…") <= width:
                lo = mid
            else:
                hi = mid
        text = text[:lo] + "…"
    draw.text((x, y), text, font=font, anchor="lm", fill=color)


@lru_cache(maxsize=18)
def _decode(path, identity, size):
    # Cache only the small crop, keyed by file identity, not decoded originals.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or _identity(st) != identity:
            return None
        try:
            with Image.open(stream, formats=("JPEG", "PNG")) as image:
                if image.width * image.height > 8_388_608 or max(image.size) > 8192:
                    return None
                image.draft("RGB", size)
                crop = ImageOps.fit(image, size, method=_FILTER.LANCZOS)
                return crop.convert("RGBA")
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            return None


def _identity(st):
    return st.st_dev, st.st_ino, st.st_mtime_ns, st.st_size


def _picture(item, root, size):
    if item.poster is not None:
        try:
            st = item.poster.lstat()
            if stat.S_ISREG(st.st_mode) and 0 < st.st_size <= 65536:
                poster = _decode(item.poster, _identity(st), size)
                if poster is not None:
                    return poster
        except OSError:
            pass
    if root is None:
        return None
    # Mixed stations may point into another series. Walk up from the preview,
    # then try the channel folder. Never read a tile above the library root.
    for folder in (item.path.parent if item.path else None, item.folder):
        if folder is None:
            continue
        try:
            folder = folder.resolve()
        except (RuntimeError, OSError):
            continue
        while folder != root and folder.is_relative_to(root):
            for name in ("tile.jpg", "tile.png"):
                path = folder / name
                try:
                    st = path.lstat()
                    if stat.S_ISREG(st.st_mode) and 0 < st.st_size <= 8 * 1024**2:
                        picture = _decode(path, _identity(st), size)
                        if picture is not None:
                            return picture
                except OSError:
                    continue
            folder = folder.parent
    return None


@lru_cache(maxsize=18)
def _dial(number, size):
    # A test-pattern dial gives every station an identity even without artwork.
    base, stripe, accent = _PALETTES[(number - 1) % len(_PALETTES)]
    tile = Image.new("RGBA", size, base)
    d = ImageDraw.Draw(tile)
    cx = size[0] // 2
    for x in range(-144, size[0], 32):
        d.line((x, 144, x + 120, 0), stripe, 9)
    for left, right in ((4, cx - 78), (cx + 78, size[0] - 4)):
        for y in range(52, 94, 10):
            d.line((left, y, right, y), accent, 4)
    d.ellipse((cx - 76, -4, cx + 76, 148), _INK, accent, 5)
    d.ellipse((cx - 66, 6, cx + 66, 138), outline=stripe, width=2)
    d.text((cx, 67), f"{number:02d}", font=_font(105 if number < 100 else 77, True),
           anchor="mm", fill=_PAPER)
    return tile


def _live(draw, x, y, locale):
    draw.rounded_rectangle((x, y, x + 124, y + 32), 7, _MINT)
    draw.ellipse((x + 10, y + 11, x + 20, y + 21), _INK)
    _label(draw, x + 28, y + 15, tr("on_air", locale), 16, _INK, 94)


@lru_cache(maxsize=2)
def _mask(size):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), 9, 255)
    return mask


def _card(image, draw, item: Item, bounds, focus, root, locale):
    x, y, width = bounds
    size = (width - 10, 144)
    draw.rounded_rectangle((x, y, x + width - 1, y + 225), 13, _GOLD if focus else _CARD)
    picture = _picture(item, root, size)
    tile = picture if picture is not None else _dial(item.number, size)
    if picture is not None:
        # A transparent PNG is a logo, not a cut-out into the playing video.
        tile = Image.alpha_composite(Image.new("RGBA", size, _INK), picture)
    image.paste(tile, (x + 5, y + 5), _mask(size))
    if picture is not None:
        draw.rounded_rectangle((x + 15, y + 14, x + 88, y + 53), 7, _INK)
        _label(draw, x + 26, y + 31, f"{item.number:02d}", 38, _PAPER, 58, True)
    if item.live:
        _live(draw, x + width - 141, y + 15, locale)
    if item.progress is not None:
        draw.rectangle((x + 12, y + 141, x + width - 13, y + 147), "#314862")
        if item.progress:
            end = x + 11 + (width - 24) * item.progress // 100
            draw.rectangle((x + 12, y + 141, end, y + 147), _MINT)
    _label(draw, x + 16, y + 174, item.name, 28, _INK if focus else _PAPER, width - 32)
    _label(draw, x + 16, y + 206, item.detail, 22, "#373323" if focus else _DIM, width - 32)


def _monitor(image, draw, item, bounds, focus, page):
    x, y, width = bounds
    edge = _MINT if focus else "#36577B"
    draw.rectangle((x, y, x + width - 1, y + 225), _INK, edge, 5 if focus else 2)
    # Only the Studio image cache, never a probe of a channel folder or video.
    size = (width - 12, 176)
    tile = _picture(item, None, size)
    if tile is None:
        tile = _dial(item.number, (size[0], 144))
    image.alpha_composite(tile, (x + 6, y + 6 + (size[1] - tile.height) // 2))
    draw.rectangle((x + 6, y + 6, x + 84, y + 47), edge)
    _label(draw, x + 19, y + 25, f"{item.number:02d}", 40, _INK if focus else _PAPER, 60, True)
    if item.live:
        _live(draw, x + width - 141, y + 15, page.locale)
    draw.rectangle((x + 6, y + 182, x + width - 7, y + 219), edge if focus else _CARD)
    _label(draw, x + 16, y + 200, page.card_labels(item)[0], 24, _INK if focus else _PAPER, width - 32)


def _row(draw, item: Item, i, focus, episodes, locale):
    top = 125 + i * 81
    center = top + 35
    fg, sub = (_INK, "#373323") if focus else (_PAPER, _DIM)
    draw.rounded_rectangle((64, top, 1216, top + 71), 12, _GOLD if focus else _CARD)
    _label(draw, 88, center - 2, f"{item.number:02d}", 42, fg if focus else _MINT, 110, True)
    end = 1054 if item.live else 1192
    detail_x = 880 if episodes else 538
    width = (detail_x - 22 if item.detail else end) - 171
    _label(draw, 171, center, item.name, 28, fg, width)
    if item.detail:
        _label(draw, detail_x, center, item.detail, 23 if episodes else 26, sub, end - detail_x)
    if item.live:
        _live(draw, 1072, center - 16, locale)


def _teletext(draw, page):
    def rgb(bgr):
        return tuple(reversed(bytes.fromhex(bgr)))

    def box(x, y, w, h, color):
        draw.rectangle((x, y, x + w - 1, y + h - 1), rgb(color))

    def text(x, y, size, value, limit, color):
        # VT323 fits the same character cells as the ASS monospace fallback.
        height = round(size * 1.35)
        width = min(WIDTH - 64 - x, round(size * .61 * limit))
        _label(draw, x, y + size // 2, value, height, rgb(color), width, True)

    draw_teletext(page, box, text)


def render_page(page: Page, root: Path | None = None):
    """Return the same 1280×720 RGBA frame used by mpv, also usable on a Mac."""
    try:
        root = root.resolve() if root and page.kind == "art_guide" else None
    except (RuntimeError, OSError):
        root = None
    image = Image.new("RGBA", (WIDTH, HEIGHT), _INK)
    d = ImageDraw.Draw(image)
    if page.sheets:
        _teletext(d, page)
        return image
    for y in range(0, HEIGHT, 5):
        d.line((0, y, WIDTH, y), "#101D32")
    for i, color in enumerate((_GOLD, _MINT, "#80AEFF", "#FF8080")):
        d.rounded_rectangle((65 + i * 14, 46, 75 + i * 14, 86), 3, color)
    _label(d, 137, 64, page.heading, 44, _PAPER, 690)
    _label(d, 864, 63, "NOSTALGIABOX", 36, _MINT, 190, True)
    d.rounded_rectangle((1061, 44, 1216, 88), 9, _CARD)
    counter = page.counter
    size = 34
    while size > 16 and _font(size, True).getlength(counter) > 136:
        size -= 2
    d.text((1138, 64), counter, font=_font(size, True), anchor="mm", fill=_PAPER)
    for x, width, active in page.page_marks():
        d.rounded_rectangle((x, 63, x + width - 1, 70), 4, _MINT if active else "#314862")
    for i, item in enumerate(page.items):
        if page.kind == "mosaic":
            _monitor(image, d, item, page.card(i), item is page.selected, page)
        elif page.kind == "art_guide":
            _card(image, d, item, page.card(i), item is page.selected, root, page.locale)
        else:
            _row(d, item, i, item is page.selected, page.kind == "episode_browser", page.locale)
    if not page.items:
        _label(d, 410, 348, tr("no_episodes", page.locale), 43, _PAPER, 600)
    selected = page.selected
    if page.kind in ("art_guide", "mosaic") and selected:
        _label(d, 65, 605, page.caption, 24, _GOLD, 1050 if selected.progress is not None else 1146)
        if selected.progress is not None:
            _label(d, 1130, 605, f"{selected.progress}%", 24, _MINT, 86)
        if selected.summary:
            _label(d, 65, 636, selected.summary, 20, _PAPER, 1146)
        if selected.following:
            _label(d, 65, 664, page.up_next, 20, _MINT, 1146)
        _label(d, 65, 696, page.keys, 19, _DIM, 855)
        hint = tr("arrows", page.locale)
        _label(d, 998, 696, hint, 19, _DIM, 218)
        return image
    d.line((64, 627, 1216, 627), "#314862", 2)
    if selected and (selected.summary or selected.following):
        if selected.summary:
            _label(d, 65, 645, selected.summary, 19, _PAPER, 1146)
        if selected.following:
            _label(d, 65, 671, page.up_next, 19, _MINT, 1146)
        _label(d, 65, 699, page.keys, 17, _DIM, 1146)
        return image
    _label(d, 65, 662, page.keys, 23, _PAPER, 855)
    hint = tr("pages", page.locale)
    _label(d, 930, 662, hint, 20, _MINT, 286)
    return image


def fit_display(image, size):
    """Bitmap overlays take physical OSD pixels (not the ASS canvas size)."""
    w, h = size
    scale = min(w / WIDTH, h / HEIGHT)
    size = (round(WIDTH * scale), round(HEIGHT * scale))
    if min(size) <= 0 or size[0] * size[1] > 3840 * 2160:
        raise ValueError("Unsupported OSD resolution")
    if size != image.size:
        image = image.resize(size, _FILTER.BILINEAR)
    return image, ((w - size[0]) // 2, (h - size[1]) // 2)
