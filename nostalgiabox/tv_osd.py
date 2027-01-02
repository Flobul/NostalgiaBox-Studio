"""Local TV overlays. The player owns ASS slots 1–4; we only clear our own."""

from __future__ import annotations

import logging
import textwrap
from dataclasses import dataclass
from pathlib import Path
from threading import Thread
from time import monotonic

from .tv_i18n import tr, tv_locale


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
        return tr("no_program")
    return clean(path.stem.replace("_", " ")) or tr("untitled")


def _box(x, y, w, h, color):
    return (rf"{{\an7\pos({x},{y})\bord0\shad0\1c&H{color}&\p1}}"
            rf"m 0 0 l {w} 0 {w} {h} 0 {h}{{\p0}}")


def _text(x, y, size, value, limit, color="F1F6FF", *, font="DejaVu Sans Mono"):
    value = clean(value).translate(str.maketrans({"{": "(", "}": ")", "\\": "/"}))
    if len(value) > limit:
        value = value[:limit - 1] + "…"
    return (rf"{{\an7\pos({x},{y})\q2\fn{font}\b1\fs{size}"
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
    progress: int | None = None


@dataclass(frozen=True)
class Page:
    kind: str
    heading: str
    items: tuple[Item, ...]
    cursor: int
    total: int
    browse: bool = False
    english: bool = False
    locale: str | None = None
    guide_to: str | None = None
    sheets: tuple[tuple[bool, tuple[str, ...]], ...] = ()
    sheet: int = 0
    capacity: int = PAGE_SIZE
    labels: str = "channel"
    palette: str = "classic"
    large: bool = False

    def __post_init__(self):
        # Keep the original seventh positional argument and english= keyword.
        lang = tv_locale(self.locale) if self.locale is not None else ("en" if self.english else "fr")
        object.__setattr__(self, "locale", lang)
        object.__setattr__(self, "english", lang == "en")

    @property
    def focus(self):
        # A stale bitmap can hide new controls or a layout change even at the
        # same cursor. Routine progress updates do not need a fallback timer.
        summary = self.kind == "art_guide" and bool(self.selected and self.selected.summary)
        return (self.kind, self.cursor, self.sheet, self.capacity, self.labels,
                self.palette, self.large, self.guide_to, self.browse, summary)

    def _columns_at(self, index):
        start = index - index % self.capacity
        return 2 if min(self.capacity, self.total - start) <= 4 else 3

    @property
    def columns(self):
        return self._columns_at(self.cursor)

    def adjacent_row(self, delta):
        # The last page can be narrower. Find a cell in the target row
        # before projecting the current column onto it.
        col = self.cursor % self.columns
        start = self.cursor - col
        if delta > 0:
            target = start + self.columns
            if target >= self.total:
                target = 0
        else:
            target = (start - 1) % self.total
        width = self._columns_at(target)
        row = target - target % width
        return min(row + min(col, width - 1), self.total - 1)

    @property
    def selected(self) -> Item | None:
        index = 0 if self.sheets else self.cursor % self.capacity
        return self.items[index] if self.items else None

    @property
    def pages(self):
        if self.sheets:
            return len(self.sheets)
        return max(1, (self.total + self.capacity - 1) // self.capacity)

    @property
    def counter(self):
        if self.sheets:
            return f"{self.sheet + 1} / {self.pages}"
        return f"{self.cursor // self.capacity + 1} / {self.pages}"

    def card(self, i):
        row, col = divmod(i, self.columns)
        pitch = 1170 // self.columns
        return 64 + col * pitch, 111 + row * 242, pitch - 18

    def card_labels(self, item):
        if self.kind == "mosaic" and self.labels == "program":
            return item.detail, item.name
        return item.name, item.detail

    def page_marks(self):
        # A sliding thumb instead of hundreds of tiny marks on large lineups.
        if self.kind not in ("art_guide", "mosaic") or self.pages == 1:
            return
        current = self.cursor // self.capacity
        if self.pages > 16:
            yield 480, 320, False
            yield 480 + round(300 * current / (self.pages - 1)), 20, True
        else:
            for i in range(self.pages):
                yield 480 + i * 320 // self.pages, 320 // self.pages - 6, i == current

    @property
    def caption(self):
        item = self.selected
        return f"{item.number:02d} · {item.name} — {item.detail}"

    @property
    def up_next(self):
        return tr("up_next", self.locale) + " · " + self.selected.following

    @property
    def keys(self):
        hint = tr("play" if self.kind == "episode_browser" else "watch", self.locale)
        if self.guide_to:
            hint += "   •   GUIDE: " + tr(self.guide_to, self.locale)
        if self.browse:
            hint += "   •   " + tr("browse", self.locale)
        return hint + "   •   " + tr("back", self.locale)


def _text_grid(large):
    # Characters per line, lines per sheet, font size and line spacing.
    return (44, 5, 40, 57) if large else (56, 7, 31, 41)


def text_sheets(item, following_summary, locale, large=False):
    # Split after sanitizing so ASS and bitmap agree even on long words.
    width, rows, _, _ = _text_grid(large)
    sheets = []
    for later, title, summary in ((False, item.detail, item.summary),
                                  (True, item.following, following_summary)):
        if later and not title:
            continue
        lines = textwrap.wrap(clean(title), width) if len(title) > 44 else []
        lines += textwrap.wrap(clean(summary or "") or tr("no_summary", locale), width)
        for start in range(0, len(lines), rows):
            sheets.append((later, tuple(lines[start:start + rows])))
    return tuple(sheets)


def draw_teletext(page, box, text):
    """One fixed character grid for both renderers. Colours are ASS BGR."""
    black = "000000"
    if page.palette == "amber":
        header, inactive, stripe = "002D57", "06203A", "1966DD"
        body, accent, info, help_color = "CEF0FF", "00BFFF", "64D8FF", "38A6FF"
    else:
        header, inactive, stripe = "B00000", "703000", "3030FF"
        body, accent, info, help_color = "FFFFFF", "00FFFF", "FFFF00", "00FF70"
    item = page.selected
    later, lines = page.sheets[page.sheet]
    box(0, 0, WIDTH, HEIGHT, black)
    box(64, 36, 1152, 64, header)
    box(64, 36, 172, 64, accent)
    text(80, 46, 42, f"P{100 + page.cursor}", 5, black)
    text(260, 46, 42, page.heading.upper(), 26, body)
    text(1012, 50, 34, page.counter, 9, info)
    text(76, 115, 36, f"{item.number:02d}  {item.name}", 50, info)
    for y, key, title, active in ((171, "now", item.detail, not later),
                                  (226, "next", item.following, later)):
        box(66, y, 218, 48, accent if active else inactive)
        text(80, y + 7, 29, tr(key, page.locale), 10, black if active else body)
        text(306, y + 5, 32, title or "—", 44, accent if active else body)
    width, _, size, pitch = _text_grid(page.large)
    for i, line in enumerate(lines):
        text(76, 300 + pitch * i, size, line, width, body)
    for i, color in enumerate((stripe, help_color, accent, info)):
        box(64 + i * 288, 596, 281, 8, color)
    text(76, 618, 26, tr("text_keys", page.locale) + "   •   " + tr("pages", page.locale), 68, help_color)
    text(76, 661, 24, page.keys, 76, info)


def ass_page(page: Page) -> str:
    """Text-only variant with the same geometry and remote semantics."""
    if page.sheets:
        parts = []
        # A missing named face can fall back to proportional glyphs and clip
        # whole words. Request the platform's fixed-pitch family for the grid.
        draw_teletext(page, lambda *args: parts.append(_box(*args)),
                      lambda *args: parts.append(_text(*args, font="monospace")))
        return "\n".join(parts)
    parts = [_box(0, 0, WIDTH, HEIGHT, "28170B"),
             _text(70, 42, 48, page.heading, 32, "B8F957"),
             _text(1040, 53, 32, page.counter, 10)]
    selected = page.selected
    if page.kind in ("art_guide", "mosaic") and selected:
        parts.append(_text(64, 588, 28, page.caption, 61, "76DAFF"))
        if selected.progress is not None:
            parts.append(_text(1130, 588, 28, f"{selected.progress}%", 4, "B8F957"))
        if selected.summary:
            parts.append(_text(64, 620, 23, selected.summary, 82))
        if selected.following:
            parts.append(_text(64, 649, 23, page.up_next, 82, "B8F957"))
        parts.append(_text(64, 683, 22, page.keys, 80, "E4CEB8"))
    else:
        parts.append(_text(74, 636, 30, page.keys, 66, "B8F957"))
    for x, width, active in page.page_marks():
        parts.append(_box(x, 63, width, 8, "B8F957" if active else "624831"))
    if not page.items:
        parts.append(_text(420, 325, 46, tr("no_episodes", page.locale), 20))
    for i, item in enumerate(page.items):
        focus = item is page.selected
        bg, fg = ("B8F957", "28170B") if focus else ("492E1A", "F1F6FF")
        number = f"{item.number:02d}" + (" •" if item.live else "")
        if page.kind in ("art_guide", "mosaic"):
            x, y, width = page.card(i)
            primary, secondary = page.card_labels(item)
            parts.extend((_box(x, y, width, 226, bg), _text(x+18, y+14, 58, number, 8, fg),
                          _text(x+18, y+91, 33, primary, (width-36)//20, fg),
                          _text(x+18, y+149, 27, secondary, (width-36)//17, fg)))
            if item.progress is not None:
                parts.append(_box(x + 18, y + 203, width - 36, 7, "624831"))
                if item.progress:
                    parts.append(_box(x + 18, y + 203, (width - 36) * item.progress // 100, 7, "C2F270"))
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
        self._focus = None
        self._fallback_at = None

    def refresh_mosaic(self, page):
        # An image may change in place. Don't invalidate a pending render,
        # or re-emit the same ASS if bitmap output is unavailable.
        if self._image is not None and self._wanted is None:
            self.show(page, None)

    def show(self, page, root):
        # A progress/metadata refresh can keep the current bitmap indefinitely.
        # Bound the wait for a new selection, even under continuous navigation.
        if self._focus == page.focus:
            self._fallback_at = None
        elif self._fallback_at is None:
            self._fallback_at = monotonic() + (0.35 if self._image is None else 1.0)
        self._wanted = (page, root)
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
            if self._text or mpv is None:
                self._show_text(page)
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
                    self._focus = page.focus
                    self._fallback_at = None
                    self._wanted = None
                    return
                next_job = _Render(self._wanted, _display_size(mpv))
                next_job.start()
                self._worker = next_job
            if self._fallback_at is not None and monotonic() >= self._fallback_at:
                self._show_text(page)
        except Exception:
            log.debug("Bitmap menu unavailable, using ASS", exc_info=True)
            self._show_text(page)

    def _show_text(self, page):
        # Commit to ASS until close: never swap back when a late job finishes.
        self._wanted = None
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
        self._focus = self._fallback_at = None
        self._wanted = None
        self._remove_image()
        self._clear_text()
