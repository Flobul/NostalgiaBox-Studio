"""Remote navigation. A page is a snapshot, never a second playback queue."""

from __future__ import annotations

import math
import time
from dataclasses import replace

from . import tv_osd as osd
from .actions import Action
from .channel import Channel
from .rotation import slots
from .tv_i18n import tr, tv_locale

_OPEN = {Action.LIVE_GUIDE: "live_guide", Action.BROWSE: "episode_browser"}
_GUIDE = ("art_guide", "mosaic", "teletext")
_NAV = {Action.NAV_UP, Action.NAV_DOWN, Action.NAV_LEFT, Action.NAV_RIGHT}
# Stock evdev and CEC backends share channel/volume actions with the D-pad.
# In a menu, Left should never turn the volume down (or power off at zero).
_DPAD = {
    Action.CHANNEL_UP: Action.NAV_UP, Action.CHANNEL_DOWN: Action.NAV_DOWN,
    Action.VOLUME_DOWN: Action.NAV_LEFT, Action.VOLUME_UP: Action.NAV_RIGHT,
    Action.LAST_CHANNEL: Action.BACK,
}


class Menu:
    def __init__(self, tv):
        self.tv = tv
        self.local = tv.local
        self.app = tv.app
        self.display = osd.MenuOverlay(self.app.player)
        self.page = None
        self._parent = None
        self._lineup = None
        self._channels = ()
        self._channel = None

    def close(self):
        if self.page is not None:
            self.display.clear()
            self.page = self._parent = self._lineup = self._channel = None
            self._channels = ()

    def _next_guide(self, kind):
        start = _GUIDE.index(kind) + 1 if kind in _GUIDE else 0
        return next((view for view in _GUIDE[start:] if self.tv._enabled(view)), None)

    def _active(self):
        if self.page and (not self.tv._enabled(self.page.kind) or self.app.lineup is not self._lineup):
            self.close()
        return self.page is not None

    def handle(self, action):
        active = self._active()
        if action == Action.GUIDE:
            current = self.page.kind if active else None
            kind = self._next_guide(current)
            if kind:
                self._open(kind)
            elif current in _GUIDE:
                self.close()
            else:
                return False
            return True
        kind = _OPEN.get(action)
        if kind:
            if not self.tv._enabled(kind):
                return False
            if active and kind == self.page.kind:
                self._back()
            else:
                self._open(kind)
            return True
        if not active:
            return False
        action = _DPAD.get(action, action)
        if action in _NAV:
            self._move(action)
        elif action == Action.ENTER:
            self._choose()
        elif action == Action.BACK:
            self._back()
        else:
            if action in {Action.DIGIT, Action.INFO, Action.POWER, Action.QUIT}:
                self.close()
            return False
        return True

    def _back(self):
        if self._parent and self.tv._enabled(self._parent):
            self._open(self._parent)
        else:
            self.close()

    def _open(self, kind):
        # TV locale is independent of the audio track and browser preferences.
        self.locale = tv_locale()
        self.tv._hide()
        self._lineup = self.app.lineup
        self._channels = tuple(self._lineup)
        if not self._channels:
            self.close()
            return
        if not self.page:
            self._channel = self._lineup.current
        elif self.page.kind != "episode_browser":
            self._channel = self._channels[self.page.cursor]
        ch = self._channel
        self._parent = None
        if kind == "episode_browser":
            if self.page:
                self._parent = self.page.kind
            if ch is self._lineup.current and self.tv.in_break:
                preview = self.tv.pending_path
            elif self.page and self.page.selected:
                preview = self.page.selected.path
            else:
                preview = self.app._playing_path if ch is self._lineup.current else self.local.peek(ch)
            cursor = ch.episodes.index(preview) if preview in ch.episodes else 0
        else:
            cursor = self._channels.index(ch)
        self._draw(kind, cursor, self.app._clock())

    def _move(self, action):
        page = self.page
        if not page.total:
            return
        delta = -1 if action in (Action.NAV_UP, Action.NAV_LEFT) else 1
        vertical = action in (Action.NAV_UP, Action.NAV_DOWN)
        grid = page.kind in ("art_guide", "mosaic")
        if page.kind == "teletext":
            now = self.app._clock()
            if vertical:
                self._draw(page.kind, (page.cursor + delta) % page.total, now)
            else:
                self._until = now + 60
                self._present(replace(page, sheet=(page.sheet + delta) % page.pages))
            return
        if grid and vertical:
            cursor = page.adjacent_row(delta)
        elif not grid and not vertical:
            # Preserve the row on a list page turn.
            width = page.capacity
            row, col = divmod(page.cursor, width)
            rows = (page.total + width - 1) // width
            cursor = min(((row + delta) % rows) * width + col, page.total - 1)
        else:
            cursor = (page.cursor + delta) % page.total
        now = self.app._clock()
        if (cursor // page.capacity == page.cursor // page.capacity
                and now < self._refresh and self._last == self._state()):
            # A highlight move shouldn't copy several whole shuffle bags.
            self._until = now + 60
            self._present(replace(page, cursor=cursor))
        else:
            self._draw(page.kind, cursor, now)

    def _choose(self):
        item = self.page.selected
        if item is None:
            return
        if self.page.kind != "episode_browser":
            self.close()
            self.app.select_channel_number(item.number)
            return
        # Only pass a displayed, still-listed Path. Never turn OSD text into a
        # path or a Studio ID, and never tune the channel before choosing it.
        ch = self._channel
        self.close()
        if item.path not in ch.episodes or not self.local.play_path(ch.number, item.path):
            error = (tr("playback", self.locale), tr("episode_missing", self.locale))
            self.tv._show("episode_browser", error)

    def _state(self):
        return (self.app._playing_path, self.tv.in_break, self._lineup.current.number,
                self.tv._enabled("episode_browser"), tuple(map(self.tv._enabled, _GUIDE)),
                getattr(self.local, "pages", {}).copy())

    def tick(self, now):
        if not self._active():
            self.display.tick()  # Collect any late result without showing it.
            return
        if now >= self._until:
            self.close()
        elif now >= self._refresh or self._state() != self._last:
            self._draw(self.page.kind, self.page.cursor, now, interactive=False)
        self.display.tick()

    def _draw(self, kind, cursor, now, interactive=True):
        if interactive:
            self._until = now + 60
        self._refresh = now + 10
        self._last = self._state()
        episodes = kind == "episode_browser"
        source = self._channel.episodes if episodes else self._channels
        cursor = min(cursor, max(0, len(source) - 1))
        options = getattr(self.local, "pages", {})
        heading = tr(kind, self.locale)
        if kind == "teletext":
            item, following_summary = self._teletext(source[cursor])
            large = options.get("teletext_large", False)
            sheets = osd.text_sheets(item, following_summary, self.locale, large=large)
            old = self.page
            sheet = old.sheet if (not interactive and old.selected == item and old.sheets == sheets) else 0
            self._present(osd.Page(kind, heading, (item,), cursor, len(source),
                                   self.tv._enabled("episode_browser"), locale=self.locale,
                                   sheets=sheets, sheet=sheet, large=large,
                                   palette=options.get("teletext_palette", "classic")))
            return
        capacity = osd.PAGE_SIZE
        if kind in ("art_guide", "mosaic"):
            key = "guide_size" if kind == "art_guide" else "mosaic_size"
            if options.get(key) == 4:
                capacity = 4
        start = cursor - cursor % capacity
        visible = source[start:start + capacity]
        if episodes:
            heading += f" · {self._channel.name}"
            items = tuple(self._episode(i, path) for i, path in enumerate(visible, start + 1))
        else:
            summaries = kind != "art_guide" or options.get("guide_summary", True)
            items = tuple(self._station(ch, kind, summaries) for ch in visible)
        browse = not episodes and self.tv._enabled("episode_browser")
        guide_to = self._next_guide(kind) if kind in _GUIDE else None
        labels = options.get("mosaic_labels", "channel") if kind == "mosaic" else "channel"
        self._present(osd.Page(kind, heading, items, cursor, len(source), browse,
                               locale=self.locale, guide_to=guide_to, capacity=capacity, labels=labels))

    def _present(self, page):
        if page != self.page:
            self.display.show(page, getattr(self.local.studio, "root", None))
            self.page = page
        elif page.kind == "mosaic":
            self.display.refresh_mosaic(page)

    def label(self, path):
        if path is None:
            return osd.title(None)
        media = getattr(self.local.studio, 'media', None)
        return media.label(path) if media else osd.title(path)

    def _progress(self, ch, path):
        # Only read the active player's position when the duration is known.
        # No file probing, per-key polling or player calls on the render thread.
        duration = (getattr(ch, "air_times", None) or {}).get(path)
        if not isinstance(duration, (float, int)) or not math.isfinite(duration) or duration <= 0:
            return None
        try:
            position = self.app.player.get_time_pos()
            if position is not None and math.isfinite(position) and position >= 0:
                return int(100 * min(1.0, position / duration))
        except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
            pass
        return None

    def _preview(self, ch, kind):
        # Project off-air channels without advancing a shuffle bag or probing
        # media. Even the initial guide can encounter an uncached broadcast.
        if isinstance(ch, Channel) and (kind in ("mosaic", "teletext") or
                                        (ch.tune_in_mode == "broadcast" and ch.air_times is None)):
            now = time.time()
            rows = slots(ch, now, float("inf"), now, None, 0, limit=2 if kind == "teletext" else 1)
            return (rows[0][0] if rows else None, rows[1][0] if len(rows) > 1 else None)
        return self.local.peek(ch), None

    def _teletext(self, ch):
        live = ch is self._lineup.current
        interlude = live and self.tv.in_break
        if interlude:
            path, following = None, self.tv.pending_path
        elif live:
            path, following = self.app._playing_path, self.local.peek(ch)
        else:
            path, following = self._preview(ch, "teletext")
        media = getattr(self.local.studio, "media", None)

        def summary(program):
            return media.detail(program).get("overview", "") if media and program else ""

        detail = tr("interlude", self.locale) if interlude else self.label(path)
        item = osd.Item(ch.number, ch.name, detail, path, live, summary=summary(path),
                        following=self.label(following) if following else "")
        return item, summary(following)

    def _station(self, ch, kind, summaries):
        grid = kind in ("art_guide", "mosaic")
        live = ch is self._lineup.current
        path = self.app._playing_path if live else self._preview(ch, kind)[0]
        interlude = live and self.tv.in_break
        media = getattr(self.local.studio, 'media', None)
        poster = None
        summary = following = ''
        if media and path and not interlude:
            fields = media.detail(path)
            if summaries:
                summary = fields.get("overview", "")
            try:
                if kind == "mosaic" and hasattr(media, "_cover"):
                    poster = media._cover(fields, "_backdrop") or media._cover(fields, "_banner")
                poster = poster or media.cover(path)
            except (OSError, RuntimeError):
                pass
            if live:
                next_path = self.local.peek(ch)
                if next_path:
                    following = ' · '.join(filter(None,(media.label(next_path),media.detail(next_path).get('overview'))))
        progress = self._progress(ch, path) if grid and live and path and not interlude else None
        detail = tr("interlude", self.locale) if interlude else self.label(path)
        return osd.Item(ch.number, ch.name, detail, None if interlude else path, live,
                        ch.config.path, poster, summary, following, progress)

    def _episode(self, index, path):
        ch = self._channel
        live = ch is self._lineup.current and not self.tv.in_break and path == self.app._playing_path
        section = path.parent.name if path.parent != ch.config.path else ""
        return osd.Item(index, self.label(path), section, path, live)
