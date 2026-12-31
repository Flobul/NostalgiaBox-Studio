"""Illustrated guide: real menu snapshots, simulated remote and player."""

from types import SimpleNamespace

import pytest

from tests import test_television


@pytest.fixture
def box(monkeypatch):
    monkeypatch.delenv("NBX_UI_LOCALE", raising=False)
    tv = test_television.TVTest()
    tv.setUp()
    tv.local.features = {"art_guide": True, "episode_browser": True}
    try:
        yield tv
    finally:
        tv.doCleanups()


def test_four_channels_move_two_at_a_time_and_return_from_browser(box):
    del box.lineup[4:]
    box.key("GUIDE")
    box.key("NAV_DOWN")
    assert box.tv.page.selected.number == 5
    box.key("NAV_RIGHT")
    assert box.tv.page.selected.number == 6
    assert box.local.peek.call_count == 3
    box.key("BROWSE")
    box.key("BACK")
    assert box.tv.page.selected.number == 6
    box.key("NAV_UP")
    box.key("ENTER")
    box.app.select_channel_number.assert_called_once_with(3)


def test_last_four_channels_form_their_own_grid(box):
    for number in (19, 23):
        box.lineup.append(SimpleNamespace(**{**vars(box.ch), "number": number}))
    box.key("GUIDE")
    for expected in (3, 5):
        box.key("NAV_RIGHT")
        assert box.tv.page.selected.number == expected
    # Third column clamps to the second of the remaining two columns.
    box.key("NAV_DOWN")
    assert box.tv.page.selected.number == 10
    box.key("NAV_DOWN")
    assert box.tv.page.selected.number == 15
    assert box.tv.page.counter == "2 / 2"
    box.key("NAV_DOWN")
    assert box.tv.page.selected.number == 23
    box.key("NAV_UP")
    assert box.tv.page.selected.number == 15


@pytest.mark.parametrize("count", range(1, 9))
def test_navigation_never_highlights_a_gap(box, count):
    del box.lineup[count:]
    box.key("GUIDE")
    for channel in box.lineup:
        assert box.tv.page.selected.number == channel.number
        for key in ("NAV_UP", "NAV_DOWN", "NAV_LEFT", "NAV_RIGHT"):
            index = box.tv.page.cursor
            box.key(key)
            page = box.tv.page
            assert 0 <= page.cursor < count
            assert page.selected.number == box.lineup[page.cursor].number
            for _ in range((index - page.cursor) % count):
                box.key("NAV_RIGHT")
        box.key("NAV_RIGHT")
    assert box.tv.page.cursor == 0


@pytest.mark.parametrize("count, columns", [(4, 2), (6, 3)])
def test_art_and_text_share_rows_and_image_priority(box, count, columns):
    Image = pytest.importorskip("PIL.Image")
    from nostalgiabox.tv_art import render_page

    del box.lineup[count:]
    poster = box.root / "cover.png"
    Image.new("RGB", (50, 50), "#cc5522").save(poster)
    Image.new("RGB", (50, 50), "#223344").save(box.ch.config.path / "tile.png")
    box.local.studio.media = SimpleNamespace(
        label=lambda p: p.stem, detail=lambda p: {},
        cover=lambda p: poster if p == box.app._playing_path else None,
    )
    box.key("GUIDE")
    frame = render_page(box.tv.page, box.root)
    pitch = 1170 // columns
    assert frame.getpixel((64 + pitch - 35, 215)) == (204, 85, 34, 255)
    assert frame.getpixel((64 + pitch - 9, 215)) != (204, 85, 34, 255)
    assert rf"\pos({64 + pitch},111)" in box.screen()
    assert r"\pos(64,353)" in box.screen()
    poster.unlink()
    assert render_page(box.tv.page, box.root).getpixel((245, 220)) == (34, 51, 68, 255)


def test_visual_page_indicator_tracks_wrap_in_both_renderers(box):
    pytest.importorskip("PIL.Image")
    from nostalgiabox.tv_art import render_page

    box.key("GUIDE")
    first = render_page(box.tv.page)
    assert "1 / 2" in box.screen()
    assert r"\pos(480,63)" in box.screen()
    box.key("NAV_LEFT")
    second = render_page(box.tv.page)
    assert "2 / 2" in box.screen()
    assert r"\pos(640,63)" in box.screen()
    assert first.getpixel((515, 66)) != first.getpixel((675, 66))
    assert first.getpixel((515, 66)) == second.getpixel((675, 66))
    assert first.getpixel((675, 66)) == second.getpixel((515, 66))


@pytest.mark.parametrize("locale, heading, next_up, watch", [
    ("fr", "Guide TV", "À suivre", "Regarder"),
    ("en", "TV Guide", "Up next", "Watch"),
])
def test_details_follow_focus_in_both_languages(box, monkeypatch, locale, heading, next_up, watch):
    monkeypatch.setenv("NBX_UI_LOCALE", locale)
    box.local.studio.options["language"] = "fr" if locale == "en" else "en"
    box.local.studio.media = SimpleNamespace(
        label=lambda p: p.stem,
        detail=lambda p: {"overview": p.parent.name + r" synopsis {\fs999}"},
        cover=lambda p: None,
    )
    box.key("GUIDE")
    assert heading in box.screen() and watch in box.screen()
    assert "01 · Série 1" in box.screen() and "Série 1 synopsis" in box.screen()
    assert next_up + " · Série 1_ep04" in box.screen()
    assert r"\fs999" not in box.screen()
    box.key("NAV_RIGHT")
    assert "03 · Série 3" in box.screen() and "Série 3 synopsis" in box.screen()
    assert "Série 1 synopsis" not in box.screen() and next_up not in box.screen()


def test_only_live_progress_uses_cached_time_on_snapshot_refresh(box):
    box.ch.air_times = {box.app._playing_path: 40}
    box.lineup[1].air_times = {box.lineup[1].episodes[3]: 40}
    box.key("GUIDE")
    assert "25%" in box.screen()
    box.key("NAV_RIGHT")
    assert "%" not in box.screen()
    box.key("NAV_LEFT")
    box.step(9)
    box.player.get_time_pos.assert_called_once()
    box.player.get_time_pos.return_value = 55
    box.step(1)
    assert "100%" in box.screen()
    box.player.get_time_pos.side_effect = RuntimeError("playback stopped")
    box.step(10)
    assert "%" not in box.screen()
    box.player.get_time_pos.reset_mock()
    box.ch.air_times[box.app._playing_path] = float("nan")
    box.step(10)
    box.player.get_time_pos.assert_not_called()


def test_bitmap_progress_bar_and_selected_caption(box):
    pytest.importorskip("PIL.Image")
    from nostalgiabox.tv_art import render_page

    box.ch.air_times = {box.app._playing_path: 20}
    box.key("GUIDE")
    first = render_page(box.tv.page)
    assert first.getpixel((135, 255)) != first.getpixel((355, 255))
    box.key("NAV_RIGHT")
    second = render_page(box.tv.page)
    assert first.crop((64, 583, 900, 625)).tobytes() != second.crop((64, 583, 900, 625)).tobytes()


def test_large_lineup_retains_full_counter_and_bounded_page_marks(box, monkeypatch):
    ImageDraw = pytest.importorskip("PIL.ImageDraw")
    from nostalgiabox.tv_art import render_page

    box.lineup.extend(SimpleNamespace(**{**vars(box.ch), "number": n}) for n in range(16, 1000))
    box.key("GUIDE")
    box.key("NAV_LEFT")
    page = box.tv.page
    assert page.selected.number == 999
    assert list(page.page_marks()) == [(480, 320, False), (780, 20, True)]
    labels = []
    paint = ImageDraw.ImageDraw.text

    def record(draw, xy, text, *args, **kwargs):
        labels.append(text)
        return paint(draw, xy, text, *args, **kwargs)

    monkeypatch.setattr(ImageDraw.ImageDraw, "text", record)
    render_page(page)
    assert page.counter in labels
