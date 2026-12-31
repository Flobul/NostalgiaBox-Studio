"""Remote navigation. A page is a snapshot, never a second playback queue."""

from __future__ import annotations

from dataclasses import replace

from . import tv_osd as osd
from .actions import Action

_OPEN = {Action.GUIDE: "art_guide", Action.LIVE_GUIDE: "live_guide", Action.BROWSE: "episode_browser"}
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

    def _active(self):
        if self.page and (not self.tv._enabled(self.page.kind) or self.app.lineup is not self._lineup):
            self.close()
        return self.page is not None

    def handle(self, action):
        active = self._active()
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
        grid = page.kind == "art_guide"
        if vertical == grid:
            # Preserve the column in the grid, or the row on a page turn.
            width = 3 if grid else osd.PAGE_SIZE
            row, col = divmod(page.cursor, width)
            rows = (page.total + width - 1) // width
            cursor = min(((row + delta) % rows) * width + col, page.total - 1)
        else:
            cursor = (page.cursor + delta) % page.total
        now = self.app._clock()
        if (cursor // osd.PAGE_SIZE == page.cursor // osd.PAGE_SIZE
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
            self.tv._show("episode_browser", ("LECTURE", "Épisode indisponible"))

    def _state(self):
        return (self.app._playing_path, self.tv.in_break, self._lineup.current.number,
                self.tv._enabled("episode_browser"))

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
        start = cursor - cursor % osd.PAGE_SIZE
        visible = source[start:start + osd.PAGE_SIZE]
        if episodes:
            heading = f"Épisodes · {self._channel.name}"
            items = tuple(self._episode(i, path) for i, path in enumerate(visible, start + 1))
        else:
            heading = "Guide TV" if kind == "art_guide" else "À l’antenne"
            items = tuple(self._station(ch) for ch in visible)
        browse = not episodes and self.tv._enabled("episode_browser")
        self._present(osd.Page(kind, heading, items, cursor, len(source), browse))

    def _present(self, page):
        if page != self.page:
            self.display.show(page, getattr(self.local.studio, "root", None))
            self.page = page

    def label(self, path):
        media = getattr(self.local.studio, 'media', None)
        return media.label(path) if media else osd.title(path)

    def _station(self, ch):
        live = ch is self._lineup.current
        path = self.app._playing_path if live else self.local.peek(ch)
        interlude = live and self.tv.in_break
        media = getattr(self.local.studio, 'media', None)
        poster = None
        summary = following = ''
        if media and not interlude:
            summary = media.detail(path).get('overview','')
            try:
                poster = media.cover(path)
            except (OSError, RuntimeError):
                pass
            if live:
                next_path = self.local.peek(ch)
                if next_path:
                    following = ' · '.join(filter(None,(media.label(next_path),media.detail(next_path).get('overview'))))
        return osd.Item(ch.number, ch.name, "Interlude" if interlude else self.label(path),
                        None if interlude else path, live, ch.config.path, poster, summary, following)

    def _episode(self, index, path):
        ch = self._channel
        live = ch is self._lineup.current and not self.tv.in_break and path == self.app._playing_path
        section = path.parent.name if path.parent != ch.config.path else ""
        return osd.Item(index, self.label(path), section, path, live)
