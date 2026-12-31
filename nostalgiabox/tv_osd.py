"""Local TV overlays. The player owns ASS slots 1–4; we only clear our own."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path


log = logging.getLogger(__name__)
WIDTH, HEIGHT = 1280, 720
NOTICE = 21
MENU = 22
PAGE_SIZE = 6


def clean(text: str) -> str:
    # Strip control characters, including unpaired filesystem surrogates. Never
    # let a filename insert a new ASS event, an override or even a hard break.
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())


def title(path: Path | None) -> str:
    if path is None:
        return "Pas de programme"
    return clean(path.stem.replace("_", " ")) or "Sans titre"


def _box(x, y, w, h, color):
    return (rf"{{\an7\pos({x},{y})\bord0\shad0\1c&H{color}&\p1}}"
            rf"m 0 0 l {w} 0 {w} {h} 0 {h}{{\p0}}")


def _text(x, y, size, value, limit, color="F1F6FF"):
    value = clean(value).translate(str.maketrans({"{": "(", "}": ")", "\\": "/"}))
    if len(value) > limit:
        value = value[:limit - 1] + "…"
    return (rf"{{\an7\pos({x},{y})\q2\fnDejaVu Sans Mono\b1\fs{size}"
            rf"\1c&H{color}&\bord0\shad0}}" + value)


def banner(first: tuple[str, str], second: tuple[str, str] | None = None) -> str:
    rows = (first, second) if second else (first,)
    h = len(rows) * 47 + 22
    y = 665 - h
    parts = [_box(204, y, 872, h, "311B10"), _box(204, y, 8, h, "B8F957")]
    for i, (label, text) in enumerate(rows):
        top = y + 13 + 47 * i
        parts.extend((_text(232, top + 3, 26, label, 11, "B8F957"),
                      _text(420, top, 32, text, 33)))
    return "\n".join(parts)


@dataclass(frozen=True)
class Item:
    number: int
    name: str
    detail: str
    path: Path | None
    live: bool
    folder: Path | None = None
    poster: Path | None = None
    summary: str = ""
    following: str = ""


@dataclass(frozen=True)
class Page:
    kind: str
    heading: str
    items: tuple[Item, ...]
    cursor: int
    total: int
    browse: bool = False

    @property
    def selected(self) -> Item | None:
        return self.items[self.cursor % PAGE_SIZE] if self.items else None

    @property
    def counter(self):
        pages = max(1, (self.total + PAGE_SIZE - 1) // PAGE_SIZE)
        return f"{self.cursor // PAGE_SIZE + 1} / {pages}"

    @property
    def keys(self):
        hint = "OK : Lire" if self.kind == "episode_browser" else "OK : Regarder"
        if self.browse:
            hint += "   •   Parcourir : Épisodes"
        return hint + "   •   Retour"


def ass_page(page: Page) -> str:
    """Text-only variant with the same geometry and remote semantics."""
    parts = [_box(0, 0, WIDTH, HEIGHT, "28170B"),
             _text(70, 42, 48, page.heading, 32, "B8F957"),
             _text(1040, 53, 32, page.counter, 10),
             _text(74, 636, 30, page.keys, 66, "B8F957")]
    if not page.items:
        parts.append(_text(420, 325, 46, "Aucun épisode", 20))
    for i, item in enumerate(page.items):
        focus = item is page.selected
        bg, fg = ("B8F957", "28170B") if focus else ("492E1A", "F1F6FF")
        number = f"{item.number:02d}" + (" •" if item.live else "")
        if page.kind == "art_guide":
            x, y = 70 + 386 * (i % 3), 127 + 242 * (i // 3)
            parts.extend((_box(x, y, 366, 222, bg), _text(x+18, y+14, 58, number, 8, fg),
                          _text(x+18, y+91, 33, item.name, 17, fg),
                          _text(x+18, y+149, 27, item.detail, 20, fg)))
        else:
            y = 127 + 81 * i
            parts.extend((_box(70, y, 1138, 71, bg), _text(88, y+17, 32, number, 6, fg)))
            if page.kind == "episode_browser":
                parts.extend((_text(213, y+17, 32, item.name, 38, fg),
                              _text(942, y+21, 25, item.detail, 16, fg)))
            else:
                parts.extend((_text(213, y+17, 32, item.name, 17, fg),
                              _text(551, y+19, 30, item.detail, 37, fg)))
    return "\n".join(parts)


class MenuOverlay:
    def __init__(self, player):
        self.player = player
        self._image = None
        self._text = False

    def show(self, page, root):
        mpv = getattr(self.player, "_mpv", None)
        if mpv is not None and not self._text:
            try:
                # Lazy import: no Pillow cost for headless or disabled setups.
                from .tv_art import fit_display, render_page

                frame, pos = fit_display(render_page(page, root), mpv)
                if self._image is None:
                    self._image = mpv.create_image_overlay()
                self._image.update(frame, pos=pos)
                return
            except Exception:
                log.debug("Bitmap menu unavailable, using ASS", exc_info=True)
                self.clear()
        self._text = True
        self.player.set_overlay(MENU, ass_page(page), WIDTH, HEIGHT)

    def clear(self):
        if self._image is not None:
            try:
                self._image.remove()
            except Exception:
                log.debug("Could not remove bitmap overlay", exc_info=True)
            self._image = None
        if self._text:
            self.player.clear_overlay(MENU)
            self._text = False
