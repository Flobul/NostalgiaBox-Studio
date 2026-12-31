"""Local TV overlays. The player owns ASS slots 1–4; we only clear our own."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from threading import Thread
from time import monotonic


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


def _display_size(mpv):
    # Only the player thread may read mpv properties or change overlays.
    try:
        dims = mpv.osd_dimensions
        return int(dims["w"]), int(dims["h"])
    except (AttributeError, KeyError, TypeError, ValueError):
        return (int(getattr(mpv, "osd_width", None) or WIDTH),
                int(getattr(mpv, "osd_height", None) or HEIGHT))


class _Render(Thread):
    """One immutable menu snapshot. A stalled share must not hold up shutdown."""

    def __init__(self, request, size):
        super().__init__(name="guide-art", daemon=True)
        self.request = request
        self.size = size
        self.result = None

    def run(self):
        try:
            from .tv_art import fit_display, render_page

            self.result = fit_display(render_page(*self.request), self.size)
        except Exception:
            log.debug("Bitmap menu unavailable, using ASS", exc_info=True)


class MenuOverlay:
    def __init__(self, player):
        self.player = player
        self._image = None
        self._text = False
        self._worker = None
        self._wanted = None
        self._disabled = False

    def show(self, page, root):
        # Coalesce navigation: at most one running job and one desired page.
        # Give the first mosaic a chance to appear without flashing the text menu.
        # Repeated key presses must not postpone the fallback on a slow share.
        if self._wanted is None:
            self._fallback_at = monotonic() + (0.35 if self._image is None and page.kind == "art_guide" else 0.12)
        self._wanted = (page, root)
        if self._text or (self._image is None and page.kind != "art_guide"):
            self._show_text(page)
        self.tick()

    def tick(self):
        job = self._worker
        if job is not None and not job.is_alive():
            self._worker = None
        if self._wanted is None:
            return
        page, _ = self._wanted
        try:
            mpv = getattr(self.player, "_mpv", None)
            if self._disabled or mpv is None:
                if not self._text:
                    self._show_text(page)
                self._wanted = None
                return
            if self._worker is None:
                # Identity, not equality: a closed and reopened page may look identical.
                if job is not None and job.request is self._wanted:
                    if job.result is None:
                        raise RuntimeError("No bitmap")
                    frame, pos = job.result
                    if self._image is None:
                        self._image = mpv.create_image_overlay()
                    self._image.update(frame, pos=pos)
                    self._wanted = None
                    self._clear_text()
                    return
                next_job = _Render(self._wanted, _display_size(mpv))
                next_job.start()
                self._worker = next_job
            if not self._text and monotonic() >= self._fallback_at:
                self._show_text(page)
        except Exception:
            log.debug("Bitmap menu unavailable, using ASS", exc_info=True)
            self._wanted = None
            self._disabled = True
            self._show_text(page)

    def _show_text(self, page):
        self._remove_image()
        self._text = True
        self.player.set_overlay(MENU, ass_page(page), WIDTH, HEIGHT)

    def _remove_image(self):
        if self._image is not None:
            try:
                self._image.remove()
            except Exception:
                log.debug("Could not remove bitmap overlay", exc_info=True)
            self._image = None

    def _clear_text(self):
        if self._text:
            self.player.clear_overlay(MENU)
            self._text = False

    def clear(self):
        self._wanted = None
        self._disabled = False
        self._remove_image()
        self._clear_text()
