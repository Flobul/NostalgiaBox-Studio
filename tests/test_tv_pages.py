"""Remote, projections and offline render path for the optional GUIDE cycle."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from tests import test_television


@pytest.fixture
def box(monkeypatch):
    monkeypatch.setenv("NBX_UI_LOCALE", "fr")
    tv = test_television.TVTest()
    tv.setUp()
    tv.local.features = dict(art_guide=True, mosaic=True, teletext=True)
    try:
        yield tv
    finally:
        tv.doCleanups()


def keys(box, *actions):
    for key in actions:
        assert box.key(key)
    return box.tv.page


@pytest.mark.parametrize("enabled", [
    (), ("art_guide",), ("mosaic",), ("teletext",),
    ("art_guide", "mosaic"), ("art_guide", "teletext"), ("mosaic", "teletext"),
    ("art_guide", "mosaic", "teletext"),
])
def test_guide_cycle_and_hint_only_visit_enabled_views(box, enabled):
    from nostalgiabox.tv_i18n import tr

    box.local.features = dict.fromkeys(enabled, True)
    if not enabled:
        assert not box.key("GUIDE") and not box.screen()
        return
    for i, kind in enumerate(enabled):
        page = keys(box, "GUIDE")
        if not i:
            page = keys(box, "NAV_DOWN" if kind == "teletext" else "NAV_RIGHT")
        assert page.kind == kind and page.selected.number == 3
        if i + 1 < len(enabled):
            assert "GUIDE: " + tr(enabled[i + 1], "fr") in box.screen()
        else:
            assert "GUIDE:" not in box.screen()
    assert keys(box, "GUIDE") is None and not box.screen()
    box.app.select_channel_number.assert_not_called()


def test_guide_updates_next_hint_without_disabling_other_views(box):
    keys(box, "GUIDE")
    box.local.features["mosaic"] = False
    box.step(0)
    assert "GUIDE: Télétexte" in box.screen() and "Mosaïque" not in box.screen()
    keys(box, "GUIDE")
    box.local.features["art_guide"] = False
    box.step(0)
    assert box.tv.page.kind == "teletext"
    box.local.features["teletext"] = False
    box.step(0)
    assert box.tv.page is None and not box.screen()


@pytest.mark.parametrize("kind,option", [("art_guide", "guide_size"), ("mosaic", "mosaic_size")])
@pytest.mark.parametrize("count", [5, 6, 7, 8])
def test_four_card_navigation_tracks_incomplete_pages(box, kind, option, count):
    box.local.features = {kind: True, "episode_browser": True}
    box.local.pages = {option: 4}
    del box.lineup[count:]
    page = keys(box, "GUIDE")
    assert len(page.items) == 4 and page.columns == 2 and page.counter == "1 / 2"
    assert r"\pos(649,111)" in box.screen()
    assert keys(box, "NAV_RIGHT", "NAV_DOWN").cursor == 3
    page = keys(box, "NAV_DOWN")
    assert page.cursor == min(5, count - 1) and page.counter == "2 / 2"
    assert [active for _, _, active in page.page_marks()] == [False, True]
    assert keys(box, "NAV_UP").cursor == (2 if count == 5 else 3)
    for _ in range(count):
        page = keys(box, "NAV_RIGHT")
        assert page.selected.number == box.lineup[page.cursor].number
        assert page.items[0].number == box.lineup[page.cursor // 4 * 4].number
    assert keys(box, "BROWSE").capacity == 6
    assert keys(box, "BACK").selected == page.selected


def test_resizing_an_open_guide_keeps_selection_and_timeout(box):
    box.local.pages = {"mosaic_size": 4}
    page = keys(box, "GUIDE", "NAV_DOWN", "NAV_RIGHT")
    assert page.cursor == 4 and len(page.items) == 6
    box.step(59)
    box.local.pages["guide_size"] = 4
    box.step(0)
    assert box.tv.page.selected == page.selected and box.tv.page.counter == "2 / 2"
    assert box.tv.page.items[0] == page.selected
    box.step(1)
    assert box.tv.page is None and not box.screen()
    page = keys(box, "GUIDE", "NAV_DOWN", "NAV_DOWN")
    box.local.pages["mosaic_size"] = 6
    mosaic = keys(box, "GUIDE")
    assert mosaic.selected.number == page.selected.number and mosaic.counter == "1 / 2"
    assert mosaic.columns == 3 and len(mosaic.items) == 6


def test_guide_summary_switch_is_local_to_guide_and_updates_both_renderers(box):
    pytest.importorskip("PIL.Image")
    from nostalgiabox.tv_art import render_page

    box.local.pages = {}
    box.local.studio.media = SimpleNamespace(
        label=lambda p: p.stem, detail=lambda p: {"overview": "Résumé " + p.stem},
        cover=lambda p: None,
    )
    page = keys(box, "GUIDE", "NAV_RIGHT")
    assert page.selected.summary and page.selected.summary in box.screen()
    area = (65, 621, 1216, 650)
    before = render_page(page).crop(area).tobytes()
    box.local.pages["guide_summary"] = False
    box.step(0)
    assert box.tv.page.selected.summary == "" and page.selected.summary not in box.screen()
    assert render_page(box.tv.page).crop(area).tobytes() != before
    assert keys(box, "NAV_RIGHT").selected.summary == ""
    assert keys(box, "GUIDE").selected.summary
    assert keys(box, "GUIDE").selected.summary


def test_mosaic_program_labels_only_change_tiles_in_bitmap_and_ass(box):
    pytest.importorskip("PIL.Image")
    from nostalgiabox.tv_art import render_page

    box.local.pages = {"mosaic_size": 4}
    box.local.features = {"mosaic": True}
    box.ch.name = "Chaîne A"
    page = keys(box, "GUIDE")
    image = render_page(page)
    assert page.selected.name == "Chaîne A" and page.caption in box.screen()

    def primary():
        return next(line for line in box.screen().splitlines() if r"\pos(82,202)" in line)

    assert primary().endswith("}Chaîne A")
    box.local.pages["mosaic_labels"] = "program"
    box.step(0)
    updated = box.tv.page
    assert updated.selected == page.selected and updated.caption == page.caption
    assert updated.caption in box.screen()
    assert primary().endswith("}" + updated.selected.detail)
    after = render_page(updated)
    for i in range(len(page.items)):
        x, y, width = page.card(i)
        strip = (x, y + 182, x + width, y + 220)
        assert image.crop(strip).tobytes() != after.crop(strip).tobytes()
    footer = (64, 580, 1216, 720)
    assert image.crop(footer).tobytes() == after.crop(footer).tobytes()


def test_teletext_palette_refreshes_open_sheet_in_ass_and_bitmap(box):
    pytest.importorskip("PIL.Image")
    from nostalgiabox.tv_art import render_page

    box.local.features = {"teletext": True}
    box.local.pages = {}
    page = keys(box, "GUIDE", "NAV_RIGHT")
    assert page.sheet == 1
    initial = box.screen()
    classic = render_page(page)
    box.local.pages["teletext_palette"] = "amber"
    box.step(0)
    updated = box.tv.page
    assert updated.selected == page.selected and updated.sheet == page.sheet
    assert box.screen() != initial
    red, green, blue, _ = render_page(updated).getpixel((68, 38))
    assert red > green > blue
    assert (red, green, blue) != classic.getpixel((68, 38))[:3]
    assert f"&H{blue:02X}{green:02X}{red:02X}&" in box.screen()
    box.local.pages.clear()
    box.step(0)
    assert box.screen() == initial


def test_large_teletext_reflows_both_summaries_without_clipping(box, monkeypatch):
    draw = pytest.importorskip("PIL.ImageDraw").ImageDraw
    from nostalgiabox.tv_art import render_page

    box.local.features = {"teletext": True}
    box.local.pages = {}
    current, following = box.app._playing_path, box.ch.episodes[3]
    summaries = {current: "Départ " + "W" * 442 + " Arrivée", following: "Étape " * 70 + "Fin"}
    box.local.studio.media = SimpleNamespace(
        label=lambda p: p.stem, detail=lambda p: {"overview": summaries[p]},
    )
    standard = keys(box, "GUIDE")
    seen = []
    paint = draw.text

    def record(self, xy, text, *args, **kwargs):
        if 290 <= xy[1] < 596:
            seen.append((text, kwargs["font"].size))
        return paint(self, xy, text, *args, **kwargs)

    monkeypatch.setattr(draw, "text", record)
    render_page(standard)
    normal_size = seen[0][1]
    box.local.pages["teletext_large"] = True
    box.step(0)
    page = box.tv.page
    assert page.pages > standard.pages and page.selected == standard.selected
    text = {False: "", True: ""}
    for i, (later, lines) in enumerate(page.sheets):
        assert box.tv.page.sheet == i and box.tv.page.counter in box.screen()
        seen.clear()
        render_page(box.tv.page)
        assert [value for value, _ in seen] == list(lines)
        assert all(size > normal_size for _, size in seen)
        for line in lines:
            assert "}" + line + "\n" in box.screen()
            text[later] += line.replace(" ", "")
        keys(box, "NAV_RIGHT")
    assert box.tv.page.sheet == 0
    assert text[False] == summaries[current].replace(" ", "")
    assert text[True] == summaries[following].replace(" ", "")
    keys(box, "NAV_LEFT")
    box.local.pages["teletext_large"] = False
    box.step(0)
    assert box.tv.page.sheets == standard.sheets and box.tv.page.sheet < standard.pages


def test_stalled_bitmap_after_layout_change_falls_back_to_new_guide(box):
    pytest.importorskip("PIL.Image")
    overlay = box.image_mpv()
    box.local.pages = {}
    keys(box, "GUIDE")
    box.finish_render()
    with box.stalled_render() as clock:
        box.local.pages["guide_size"] = 4
        box.step(0)
        assert not box.screen()
        clock.return_value += 1.1
        box.step(1.1)
        assert r"\pos(649,111)" in box.screen()
        assert keys(box, "GUIDE") is None
    assert not box.screen()
    overlay.update.assert_called_once()
    overlay.remove.assert_called_once()


def test_mosaic_crosses_sparse_grid_and_preserves_browser_selection(box):
    box.local.features["episode_browser"] = True
    page = keys(box, "GUIDE", "GUIDE", "CHANNEL_DOWN")
    assert page.selected.number == 6 and "Télétexte" in box.screen()
    page = keys(box, "NAV_DOWN", "VOLUME_UP")
    assert page.selected.number == 15 and page.counter == "2 / 2"
    assert keys(box, "BROWSE").kind == "episode_browser"
    assert keys(box, "BACK").selected.number == 15
    assert box.tv.page.kind == "mosaic"
    assert keys(box, "NAV_LEFT", "ENTER") is None
    box.app.select_channel_number.assert_called_once_with(12)
    box.player.play.assert_not_called()


def test_mosaic_refreshes_local_cache_without_touching_media_or_resetting_timeout(box):
    image = pytest.importorskip("PIL.Image")
    overlay = box.image_mpv()
    box.local.features["mosaic"] = True
    poster = box.local.folder / "cover.png"
    image.new("RGB", (40, 40), "red").save(poster)
    box.local.studio.media = SimpleNamespace(
        label=lambda p: p.stem, detail=lambda p: {},
        cover=lambda p: poster if p == box.app._playing_path else None,
    )
    keys(box, "GUIDE")
    box.finish_render()
    # The media directory might be on an automounted share. Only read state cache.
    box.local.studio.root = Mock()
    keys(box, "GUIDE")
    box.finish_render()
    box.local.studio.root.resolve.assert_not_called()

    def pixel():
        return overlay.update.call_args.args[0].getpixel((180, 190))

    assert pixel() == (255, 0, 0, 255)
    image.new("RGB", (52, 52), "blue").save(poster)
    box.step(9)
    assert box.tv._menu.display._worker is None
    box.step(1)
    box.finish_render()
    assert pixel() == (0, 0, 255, 255)
    poster.unlink()
    poster.symlink_to(box.ch.episodes[0])
    box.step(10)
    box.finish_render()
    assert pixel() != (0, 0, 255, 255)
    box.step(40)
    assert box.tv.page is None
    overlay.remove.assert_called_once()
    box.player.play.assert_not_called()


def test_teletext_turns_summary_pages_without_losing_channel_or_replaying(box):
    now, later = box.app._playing_path, box.ch.episodes[3]
    titles = {now: "Les dunes", later: "Le phare"}
    summaries = {now: "Départ " + "vagues " * 80 + "Arrivée", later: "Retour au port"}
    box.local.studio.media = SimpleNamespace(
        label=lambda p: titles.get(p, p.stem),
        detail=lambda p: {"overview": summaries.get(p, "")}, cover=Mock(return_value=None),
    )
    keys(box, "GUIDE", "GUIDE")
    box.local.studio.media.cover.reset_mock()
    page = keys(box, "GUIDE")
    assert page.kind == "teletext" and page.selected.path == now
    assert all(t in box.screen() for t in ("P100", "Les dunes", "Le phare", "Départ", "1 / 3"))
    assert "Arrivée" not in box.screen()
    keys(box, "NAV_RIGHT")
    assert "Arrivée" in box.screen() and "2 / 3" in box.screen()
    box.step(10)
    assert "Arrivée" in box.screen()
    keys(box, "NAV_RIGHT")
    assert "Retour au port" in box.screen() and "3 / 3" in box.screen()
    keys(box, "NAV_RIGHT")
    assert "Départ" in box.screen()
    keys(box, "NAV_LEFT")
    assert "Retour au port" in box.screen()
    box.app._playing_path = later
    box.step(0)
    assert "1 / 2" in box.screen()
    assert keys(box, "NAV_UP").selected.number == 15
    assert "Pas de programme" in box.screen() and "P107" in box.screen()
    assert keys(box, "NAV_DOWN", "NAV_DOWN").selected.number == 3
    assert "P101" in box.screen()
    box.local.studio.media.cover.assert_not_called()
    assert keys(box, "ENTER") is None
    box.app.select_channel_number.assert_called_once_with(3)


def test_teletext_interlude_uses_reserved_episode(box):
    request = box.clips()
    box.local.features.update(art_guide=True, mosaic=True, teletext=True)
    assert box.tv.intercept(request)
    keys(box, "GUIDE", "GUIDE", "GUIDE")
    assert "Interlude" in box.screen() and "Série 1 ep05" in box.screen()
    assert "_breaks" not in box.screen() and "Série 1 ep04" not in box.screen()
    assert keys(box, "BACK") is None and box.tv.in_break


def test_real_shuffle_projection_matches_tuning_and_natural_end():
    from nostalgiabox.actions import Action
    from tests.test_television_app import TVLoopTest

    loop = TVLoopTest()
    loop.setUp()
    try:
        status, current = loop.local.request("features", {})
        assert status == 200
        status, current = loop.local.request("features", {
            "revision": current["revision"],
            "values": dict(current["values"], art_guide=True, mosaic=True, teletext=True),
            "pages": dict(current["pages"], guide_size=4, mosaic_labels="program"),
        })
        assert status == 200
        other = list(loop.app.lineup)[1]
        preview = loop.local.peek(other)
        loop.send(Action.GUIDE, Action.NAV_RIGHT)
        assert loop.tv.page.capacity == 4
        loop.send(Action.GUIDE)
        assert loop.tv.page.labels == "program"
        status, _ = loop.local.request("features", {
            "revision": current["revision"],
            "values": dict(current["values"], art_guide=False),
            "pages": dict(current["pages"], mosaic_size=4, teletext_large=True),
        })
        assert status == 200 and loop.tv.page.capacity == 4
        assert loop.local.request("tv", {"action": "guide"})[0] == 200
        assert loop.tv.page.large
        item = loop.tv.page.selected
        assert item.path == preview and item.following
        assert loop.local.peek(other) == preview
        loop.send(Action.ENTER)
        assert loop.player.current == preview
        loop.player.finish_current()
        loop.app.step()
        assert loop.local.studio.media.label(loop.player.current) == item.following
    finally:
        loop.doCleanups()


@pytest.mark.parametrize("locale,grid,heading", [
    ("fr", "Mosaïque", "TÉLÉTEXTE"), ("en", "Mosaic", "TELETEXT"),
    ("de", "Mosaik", "VIDEOTEXT"), ("es", "Mosaico", "TELETEXTO"),
    ("it", "Mosaico", "TELEVIDEO"), ("nl", "Mozaïek", "TELETEKST"),
    ("pt", "Mosaico", "TELETEXTO"),
])
def test_localized_controls_and_safe_teletext_bitmap(box, monkeypatch, locale, grid, heading):
    draw = pytest.importorskip("PIL.ImageDraw").ImageDraw
    from nostalgiabox.tv_art import render_page
    from nostalgiabox.tv_i18n import tr

    monkeypatch.setenv("NBX_UI_LOCALE", locale)
    box.local.features["episode_browser"] = True
    attack = "{\\pos(8,9)}\\N\n\x00\udcaa"
    box.ch.name = "NBX" + attack
    box.local.studio.media = SimpleNamespace(
        label=lambda p: p.stem + attack, detail=lambda p: {"overview": attack + p.stem},
        cover=lambda p: None,
    )
    painted = []
    paint = draw.text

    def record(self, xy, text, *args, **kwargs):
        painted.append(text)
        return paint(self, xy, text, *args, **kwargs)

    monkeypatch.setattr(draw, "text", record)
    for next_view in (grid, tr("teletext", locale)):
        page = keys(box, "GUIDE")
        hint = " ".join(page.keys.split())
        assert "GUIDE: " + next_view in hint and hint in box.screen()
        painted.clear()
        render_page(page)
        assert hint in painted
    assert grid in box.screen() and tr("teletext", locale) in box.screen()
    assert r"\pos(8,9)" not in box.screen()
    page = keys(box, "GUIDE")
    for key in ("now", "next", "watch", "browse", "pages", "text_keys", "back"):
        assert tr(key, locale) in box.screen()
    assert heading in box.screen() and str(box.root) not in box.screen()
    for unsafe in (r"\pos(8,9)", r"\N", "\x00", "\udcaa"):
        assert unsafe not in box.screen()
    painted.clear()
    first = render_page(page)
    assert " ".join(page.keys.split()) in painted
    assert all(any(tr(key, locale) in label for label in painted) for key in ("pages", "text_keys"))
    assert first.size == (1280, 720) and first.getpixel((0, 0)) == (0, 0, 0, 255)
    second = render_page(keys(box, "NAV_LEFT"))
    assert first.crop((66, 295, 1216, 590)).tobytes() != second.crop((66, 295, 1216, 590)).tobytes()


@pytest.mark.parametrize("pages,flag", [(1, "art_guide"), (2, "mosaic"), (3, "teletext")])
def test_hot_disable_invalidates_selection_and_browser_parent(box, pages, flag):
    box.local.features["episode_browser"] = True
    keys(box, *(["GUIDE"] * pages))
    box.local.features[flag] = False
    assert not box.key("ENTER") and not box.screen()
    box.app.select_channel_number.assert_not_called()
    box.local.features[flag] = True
    keys(box, *(["GUIDE"] * pages), "BROWSE")
    box.local.features[flag] = False
    assert keys(box, "BACK") is None and not box.screen()


def test_uncached_broadcast_preview_never_probes_or_anchors(box, monkeypatch):
    from nostalgiabox import channel
    from nostalgiabox.extensions import Extensions

    source = box.lineup[1]
    cfg = SimpleNamespace(number=3, name=source.name, path=source.config.path, order="in_order")
    other = channel.Channel(cfg, source.episodes, tune_in="broadcast")
    box.lineup[:] = [box.ch, other]
    box.local.peek = lambda ch: Extensions.peek(box.local, ch)
    monkeypatch.setattr(channel, "probe_duration", lambda p: pytest.fail("video probe"))
    page = keys(box, "GUIDE", "GUIDE", "NAV_RIGHT")
    assert page.selected.path == source.episodes[0]
    page = keys(box, "GUIDE")
    assert page.selected.path == source.episodes[0] and page.selected.following.endswith("ep02")
    assert other._broadcast is None and other.air_times is None


def test_mosaic_prefers_local_wide_art_and_rejects_symlink(box):
    from nostalgiabox.library import Library

    media = box.local.studio.media = Library(box.local.folder, box.root)
    media.images.mkdir(parents=True)
    wide = media.images / ("a" * 64 + ".jpg")
    poster = media.images / ("b" * 64 + ".jpg")
    wide.write_bytes(b"wide")
    poster.write_bytes(b"poster")
    media.detail = lambda p: {"_art": poster.stem, "_backdrop": wide.stem}
    assert keys(box, "GUIDE").selected.poster == poster
    assert keys(box, "GUIDE").selected.poster == wide
    wide.unlink()
    wide.symlink_to(poster)
    box.step(10)
    assert box.tv.page.selected.poster == poster


def test_mosaic_does_not_republish_static_ass_or_extend_idle_time(box):
    keys(box, "GUIDE", "GUIDE")
    box.player.set_overlay.reset_mock()
    box.step(10)
    box.player.set_overlay.assert_not_called()
    box.app._playing_path = box.ch.episodes[4]
    box.step(1)
    assert "Série 1 ep05" in box.screen()
    keys(box, "GUIDE")
    box.step(59)
    keys(box, "NAV_RIGHT")
    box.step(59)
    assert box.tv.page is not None
    box.step(1)
    assert not box.screen() and box.tv.page is None
