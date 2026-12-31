"""Exercise the local TV hooks without touching real media, mpv or the system."""

from __future__ import annotations

import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

try:
    from PIL import Image
except ImportError:
    Image = None

from nostalgiabox.actions import Action, InputEvent
from nostalgiabox.config import Config
from tests.helpers import FakeClock, make_show


class TVTest(unittest.TestCase):
    def setUp(self):
        from nostalgiabox.television import Television

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "Médias"
        self.channels = []
        for n in (1, 3, 5, 6, 8, 10, 12, 15):
            folder = make_show(self.root, f"Série {n}", 9 if n != 15 else 0)
            self.channels.append(SimpleNamespace(
                number=n, name=folder.name, config=SimpleNamespace(path=folder),
                episodes=sorted(folder.iterdir()),
            ))
        self.ch = self.channels[0]
        self.lineup = type("Lineup", (list,), {})(self.channels)
        self.lineup.current = self.ch
        self.clock = FakeClock()
        self.osd = {}
        self.player = SimpleNamespace(
            play=Mock(), get_time_pos=Mock(return_value=10.0),
            set_overlay=Mock(side_effect=lambda i, ass, w, h: self.osd.update({i: ass})),
            clear_overlay=Mock(side_effect=lambda i: self.osd.pop(i, None)),
        )
        self.app = SimpleNamespace(
            player=self.player, config=Config([]), _clock=self.clock, standby=False,
            _playing_path=self.ch.episodes[2], lineup=self.lineup,
            select_channel_number=Mock(return_value=True), _play_request=Mock(),
            _toggle_standby=Mock(side_effect=self.standby),
        )
        self.local = SimpleNamespace(
            app=self.app, folder=Path(tmp.name), features={}, break_clips=[],
            studio=SimpleNamespace(root=self.root, options={}),
            peek=Mock(side_effect=lambda ch: ch.episodes[3] if ch.episodes else None),
            play_path=Mock(return_value=True),
        )
        self.tv = Television(self.local)
        self.addCleanup(self.tv.close)

    def standby(self):
        self.app.standby = not self.app.standby
        self.tv.cancel()

    def key(self, name):
        return self.tv.handle(InputEvent(Action[name]))

    def step(self, seconds):
        self.clock.advance(seconds)
        self.tv.tick(self.clock())

    def screen(self):
        return "\n".join(self.osd.values())

    def test_now_next_is_opt_in_expires_and_escapes_ass(self):
        self.osd[1] = "CH 01"
        self.tv.zap()
        self.local.peek.assert_not_called()
        self.assertEqual(self.screen(), "CH 01")
        self.app._playing_path = self.root / "Été_{\\pos(8,9)}\\N\n01.mkv"
        self.local.features = {"now_next": True}
        self.tv.zap()
        self.local.peek.assert_called_once_with(self.ch)
        self.assertIn("Été", self.screen())
        self.assertIn("Série 1 ep04", self.screen())
        self.assertNotIn("\\pos(8,9)", self.screen())
        self.assertNotIn("\\N", self.screen())
        self.assertNotIn(".mkv", self.screen())
        self.assertNotIn(str(self.root), self.screen())
        self.step(1)
        self.player.set_overlay.assert_called_once()
        self.step(7)
        self.assertEqual(self.osd, {1: "CH 01"})
        self.tv.zap()
        self.local.features["now_next"] = False
        self.step(0)
        self.assertEqual(self.osd, {1: "CH 01"})

    def clips(self):
        self.local.features = {"intermissions": True, "now_next": True}
        folder = make_show(self.root, "_breaks", 2)
        self.local.break_clips = sorted(folder.glob("*.mp4"))
        return SimpleNamespace(path=self.ch.episodes[4], start=17.25)

    def test_intermission_resumes_exact_request_once_and_rotates(self):
        request = self.clips()
        original = self.app._playing_path
        self.assertFalse(self.tv.intercept(None))
        self.assertTrue(self.tv.intercept(request))
        self.assertTrue(self.tv.in_break)
        self.player.play.assert_called_once_with(self.local.break_clips[0])
        self.assertEqual(self.app._playing_path, original)
        self.tv.zap()
        self.assertIn("Interlude", self.screen())
        self.assertIn("Série 1 ep05", self.screen())
        self.local.peek.assert_not_called()
        self.tv.finish_break()
        self.tv.finish_break()
        self.assertFalse(self.tv.in_break)
        self.app._play_request.assert_called_once_with(request)
        self.assertTrue(self.tv.intercept(request))
        self.player.play.assert_called_with(self.local.break_clips[1])
        self.tv.cancel()
        self.tv.finish_break()
        self.app._play_request.assert_called_once()

    def test_intermission_timeout_and_switching_off_never_strand_viewer(self):
        request = self.clips()
        self.assertTrue(self.tv.intercept(request))
        self.step(301)
        self.app._play_request.assert_called_once_with(request)
        self.assertFalse(self.tv.in_break)
        self.assertTrue(self.tv.intercept(request))
        self.local.features.clear()
        self.step(0)
        self.assertEqual(self.app._play_request.call_count, 2)
        self.assertFalse(self.tv.intercept(request))
        self.local.features["intermissions"] = True
        self.assertTrue(self.tv.intercept(request))
        self.app.standby = True
        self.tv.finish_break()
        self.assertFalse(self.tv.in_break)
        self.assertEqual(self.app._play_request.call_count, 2)

    def test_no_intermission_for_empty_list_or_play_failure(self):
        request = self.clips()
        self.player.play.side_effect = OSError("USB absent")
        with self.assertLogs("nostalgiabox.television", level="WARNING"):
            self.assertFalse(self.tv.intercept(request))
        self.assertFalse(self.tv.in_break)
        self.local.break_clips.clear()
        self.assertFalse(self.tv.intercept(request))
        self.app._play_request.assert_not_called()

    def test_bedtime_has_priority_over_clips_even_without_next_request(self):
        request = self.clips()
        self.assertFalse(self.key("BEDTIME"))
        self.local.features["bedtime"] = True
        self.assertTrue(self.key("BEDTIME"))
        self.assertTrue(self.tv.intercept(request))
        self.assertTrue(self.app.standby)
        self.assertFalse(self.tv.in_break)
        self.player.play.assert_not_called()
        self.app._play_request.assert_not_called()
        self.assertFalse(self.key("BEDTIME"))
        self.step(3600)
        self.app._toggle_standby.assert_called_once()
        self.app.standby = False
        self.assertFalse(self.tv.intercept(None))
        self.key("BEDTIME")
        self.assertTrue(self.tv.intercept(None))
        self.assertTrue(self.app.standby)

    def test_bedtime_second_press_and_live_disable_cancel_timer(self):
        self.local.features["bedtime"] = True
        self.key("BEDTIME")
        self.key("BEDTIME")
        self.assertIn("annul", self.screen())
        self.step(1800)
        self.key("BEDTIME")
        self.local.features["bedtime"] = False
        self.step(1800)
        self.assertEqual(self.osd, {})
        self.local.features["bedtime"] = True
        self.step(60)
        self.app._toggle_standby.assert_not_called()
        self.key("BEDTIME")
        self.app.standby = True
        self.step(1)
        self.app.standby = False
        self.step(1800)
        self.app._toggle_standby.assert_not_called()

    def test_bedtime_short_remaining_time_has_eof_grace_then_sleeps_once(self):
        self.local.features["bedtime"] = True
        self.player._mpv = SimpleNamespace(duration=5010)
        self.player.get_time_pos.return_value = 3810
        self.assertTrue(self.key("BEDTIME"))
        self.step(910)
        self.assertFalse(self.app.standby)
        self.assertIn("5 min", self.screen())
        self.step(1)
        self.assertEqual(self.player.set_overlay.call_count, 2)
        self.step(289)
        self.assertFalse(self.app.standby)
        self.step(5)
        self.assertTrue(self.app.standby)
        self.step(1)
        self.app._toggle_standby.assert_called_once()

    def test_bedtime_unknown_or_long_caps_at_fifteen_minutes_even_after_zap(self):
        self.local.features["bedtime"] = True
        for duration in (None, float("nan"), 7200):
            with self.subTest(duration=duration):
                self.app.standby = False
                self.player._mpv = SimpleNamespace(duration=duration)
                self.key("BEDTIME")
                self.tv.cancel()
                self.step(899)
                self.assertFalse(self.app.standby)
                self.step(1)
                self.assertTrue(self.app.standby)

    def test_bedtime_during_interlude_does_not_start_episode(self):
        self.assertTrue(self.tv.intercept(self.clips()))
        self.local.features["bedtime"] = True
        self.key("BEDTIME")
        self.tv.finish_break()
        self.assertTrue(self.app.standby)
        self.app._play_request.assert_not_called()

    def setup_crt(self):
        options = {"crt_" + k: v for k, v in vars(self.app.config.crt).items()}
        options.update(crt_blur=0, crt_glow=0, crt_phosphor_mask=False,
                       crt_phosphor_intensity=0.15, crt_chromatic_aberration=0,
                       crt_noise=0, brightness=13, language="fr")
        self.local.studio.options = options.copy()
        self.player.configure_tv = Mock()
        self.local.features = {"crt_remote": True}
        return options

    def test_crt_cycle_leaves_saved_settings_untouched(self):
        original = self.setup_crt()
        old = original
        for label in ("Tube doux", "VHS", "Sans filtre", "Studio"):
            self.assertTrue(self.key("CRT"))
            previous, new, cfg, folder = self.player.configure_tv.call_args.args
            self.assertEqual(previous, old)
            self.assertNotEqual(previous, new)
            self.assertEqual(new["brightness"], 13)
            self.assertEqual(new["language"], "fr")
            self.assertEqual(folder, self.local.folder)
            self.assertEqual(new["crt_enabled"], label != "Sans filtre")
            for k, v in vars(cfg.crt).items():
                self.assertEqual(v, new["crt_" + k])
            self.assertEqual(self.local.studio.options, original)
            self.assertEqual(self.app.config, Config([]))
            self.assertIn(label, self.screen())
            old = new
        self.assertEqual(old, original)

    def test_crt_disable_and_studio_replacement_return_to_saved_picture_once(self):
        original = self.setup_crt()
        self.key("CRT")
        self.local.features.clear()
        self.step(0)
        self.assertEqual(self.player.configure_tv.call_args.args[1], original)
        self.step(2)
        self.assertEqual(self.player.configure_tv.call_count, 2)
        self.assertFalse(self.key("CRT"))
        self.local.features["crt_remote"] = True
        self.key("CRT")
        self.local.studio.options = dict(original, language="de")
        self.step(0)
        old, new, *_ = self.player.configure_tv.call_args.args
        self.assertEqual(new, self.local.studio.options)
        self.assertEqual(old["language"], "de")
        self.assertNotEqual(old["crt_curvature"], new["crt_curvature"])

    def test_crt_absent_or_failing_player_does_not_claim_success(self):
        self.local.features["crt_remote"] = True
        self.assertTrue(self.key("CRT"))
        self.assertIn("indisponible", self.screen())
        original = self.setup_crt()
        self.player.configure_tv.side_effect = OSError("read-only")
        with self.assertLogs(level="WARNING"):
            self.key("CRT")
        self.assertIn("indisponible", self.screen())
        self.player.configure_tv.side_effect = None
        self.key("CRT")
        self.assertEqual(self.player.configure_tv.call_args.args[0], original)
        self.assertIn("Tube doux", self.screen())

    def test_existing_player_builds_shader_and_removes_it_in_flat_profile(self):
        from nostalgiabox.player import MpvPlayer
        from nostalgiabox.studio import defaults

        self.local.features["crt_remote"] = True
        self.local.studio.options = defaults(self.app.config)
        player = MpvPlayer.__new__(MpvPlayer)
        player._mpv = SimpleNamespace(command=Mock())
        self.app.player = player
        self.key("CRT")
        shader = self.local.folder / "picture-1.glsl"
        self.assertIn("#define CURVATURE 0.08000", shader.read_text())
        player._mpv.command.assert_any_call("set", "glsl-shaders", str(shader))
        self.key("CRT")
        self.key("CRT")
        player._mpv.command.assert_any_call("change-list", "glsl-shaders", "clr", "")
        self.tv.close()
        self.assertIn("#define CURVATURE 0.12000", shader.read_text())

    def test_art_grid_navigates_non_contiguous_channels_and_does_not_draw_per_tick(self):
        for action in ("GUIDE", "LIVE_GUIDE", "BROWSE", "ENTER", "BACK", "NAV_DOWN"):
            self.assertFalse(self.key(action))
        self.local.features = {"art_guide": True}
        self.assertTrue(self.key("GUIDE"))
        self.assertEqual(self.tv.page.selected.number, 1)
        self.assertIn("Série 1 ep03", self.screen())
        self.assertIn("Série 3 ep04", self.screen())
        self.assertNotIn("Série 12", self.screen())
        self.assertEqual(self.local.peek.call_count, 5)
        for _ in range(50):
            self.step(0.1)
        self.player.set_overlay.assert_called_once()
        self.assertEqual(self.local.peek.call_count, 5)
        self.step(10)
        self.player.set_overlay.assert_called_once()
        self.assertTrue(self.key("NAV_DOWN"))
        self.assertEqual(self.tv.page.selected.number, 6)
        self.key("NAV_DOWN")
        self.assertEqual(self.tv.page.selected.number, 12)
        self.assertIn("Pas de programme", self.screen())
        self.key("NAV_RIGHT")
        self.assertEqual(self.tv.page.selected.number, 15)
        self.key("NAV_LEFT")
        self.assertTrue(self.key("ENTER"))
        self.app.select_channel_number.assert_called_once_with(12)
        self.assertEqual(self.osd, {})
        self.assertIsNone(self.tv.page)
        self.assertFalse(self.key("ENTER"))

    def test_live_guide_follows_playback_and_refreshes_only_if_changed(self):
        self.local.features = {"live_guide": True}
        self.assertTrue(self.key("LIVE_GUIDE"))
        self.assertIn("Série 1 ep03", self.screen())
        self.assertNotIn("Série 1 ep04", self.screen())
        self.app._playing_path = self.ch.episodes[1]
        self.step(0.25)
        self.assertIn("Série 1 ep02", self.screen())
        self.key("NAV_RIGHT")
        self.assertEqual(self.tv.page.selected.number, 12)
        self.key("NAV_LEFT")
        self.key("NAV_UP")
        self.assertEqual(self.tv.page.selected.number, 15)
        self.key("NAV_DOWN")
        self.assertEqual(self.tv.page.selected.number, 1)
        self.local.features = {"episode_browser": True}
        self.step(0)
        self.assertIsNone(self.tv.page)
        self.assertEqual(self.osd, {})
        self.key("BROWSE")
        self.step(61)
        self.assertIsNone(self.tv.page)
        self.assertEqual(self.osd, {})

    def test_browser_from_guide_returns_to_highlight_and_plays_exact_path(self):
        self.local.features = {"live_guide": True, "episode_browser": True}
        self.key("LIVE_GUIDE")
        self.key("NAV_DOWN")
        self.assertTrue(self.key("BROWSE"))
        self.assertEqual(self.tv.page.selected.path, self.channels[1].episodes[3])
        self.assertTrue(self.key("BACK"))
        self.assertEqual(self.tv.page.selected.number, 3)
        self.key("BROWSE")
        self.key("NAV_DOWN")
        self.assertTrue(self.key("ENTER"))
        self.local.play_path.assert_called_once_with(3, self.channels[1].episodes[4])
        self.app.select_channel_number.assert_not_called()
        self.assertEqual(self.osd, {})

    def test_browser_solo_respects_channel_order_and_rejects_stale_items(self):
        self.local.features = {"episode_browser": True}
        self.ch.episodes.reverse()
        self.key("BROWSE")
        self.assertEqual(self.tv.page.selected.path, self.app._playing_path)
        self.key("NAV_DOWN")
        selected = self.tv.page.selected.path
        self.assertEqual(selected, self.ch.episodes[7])
        self.ch.episodes.remove(selected)
        self.key("ENTER")
        self.local.play_path.assert_not_called()
        self.assertIn("indisponible", self.screen())
        self.key("BROWSE")
        self.key("BACK")
        self.assertEqual(self.osd, {})
        self.assertFalse(self.key("BACK"))
        self.lineup.current = self.channels[-1]
        self.app._playing_path = None
        self.key("BROWSE")
        self.assertIn("Aucun épisode", self.screen())
        self.key("NAV_UP")
        self.key("ENTER")
        self.local.play_path.assert_not_called()

    def test_guide_disabled_between_presses_never_hijacks_keys_or_plays(self):
        self.local.features["art_guide"] = True
        self.key("GUIDE")
        self.local.features.clear()
        self.assertFalse(self.key("ENTER"))
        self.app.select_channel_number.assert_not_called()
        self.assertEqual(self.osd, {})
        self.local.features["live_guide"] = True
        self.key("LIVE_GUIDE")
        self.assertFalse(self.key("DIGIT"))
        self.assertEqual(self.osd, {})
        self.key("LIVE_GUIDE")
        self.key("LIVE_GUIDE")
        self.assertEqual(self.osd, {})
        self.key("LIVE_GUIDE")
        self.tv.cancel()
        self.assertEqual(self.osd, {})
        self.tv.close()
        self.assertFalse(self.key("LIVE_GUIDE"))

    def image_mpv(self, width=1280, height=720):
        overlay = SimpleNamespace(update=Mock(), remove=Mock())
        self.player._mpv = SimpleNamespace(
            osd_width=width, osd_height=height, create_image_overlay=Mock(return_value=overlay),
        )
        self.local.features = {"art_guide": True, "live_guide": True, "episode_browser": True}
        return overlay

    def finish_render(self):
        # Only the test waits. Run the player's normal tick to publish the result.
        worker = self.tv._menu.display._worker
        self.assertIsNotNone(worker)
        worker.join(timeout=3)
        self.assertFalse(worker.is_alive())
        self.step(0)

    @unittest.skipIf(Image is None, "Optional Pillow not installed")
    def test_slow_tile_does_not_block_guide_or_resurrect_closed_menu(self):
        import threading
        from nostalgiabox import tv_art

        overlay = self.image_mpv()
        started, release, finished = (threading.Event() for _ in range(3))
        callers = []
        def stalled(page, root):
            callers.append(threading.current_thread())
            started.set()
            release.wait(2)
            finished.set()
            return Image.new("RGBA", (1280, 720))

        with patch.object(tv_art, "render_page", stalled), \
                patch("nostalgiabox.tv_osd.monotonic", return_value=10.0) as clock:
            try:
                self.assertTrue(self.key("GUIDE"))
                self.assertTrue(started.wait(1))
                self.assertFalse(finished.is_set(), "Guide waited for the artwork")
                self.assertFalse(self.osd)
                clock.return_value = 10.2
                self.key("NAV_RIGHT")
                self.assertFalse(self.osd)
                clock.return_value = 10.4
                self.step(0)
                self.assertIn("Guide TV", self.screen())
                for _ in range(8):
                    self.key("NAV_RIGHT")
                    self.step(0)
                self.assertEqual(self.tv.page.selected.number, 3)
                self.assertTrue(self.key("BACK"))
                self.assertIsNone(self.tv.page)
                self.assertFalse(self.osd)
            finally:
                release.set()
            self.assertTrue(finished.wait(1))
            self.assertEqual(len(callers), 1)
            callers[0].join(1)
            self.step(0)
            overlay.update.assert_not_called()
            self.assertFalse(self.osd)

    @contextmanager
    def stalled_render(self):
        import threading
        from nostalgiabox import tv_art

        release = threading.Event()
        render = tv_art.render_page

        def delayed(*args):
            release.wait(3)
            return render(*args)

        with patch.object(tv_art, "render_page", delayed), \
                patch("nostalgiabox.tv_osd.monotonic", return_value=10.0) as clock:
            try:
                yield clock
            finally:
                release.set()
            self.finish_render()

    @unittest.skipIf(Image is None, "Optional Pillow not installed")
    def test_bitmap_survives_slow_progress_refresh_then_navigation(self):
        overlay = self.image_mpv()
        self.ch.air_times = {self.app._playing_path: 100}
        self.key("GUIDE")
        self.finish_render()
        with self.stalled_render() as clock:
            self.player.get_time_pos.return_value = 25.0
            self.step(10)  # Actual automatic guide refresh, not a second key.
            self.assertEqual(self.tv.page.selected.progress, 25)
            clock.return_value += 2
            self.step(2)
            self.key("NAV_RIGHT")
            clock.return_value += .4
            self.step(.4)
            self.player.set_overlay.assert_not_called()
            overlay.remove.assert_not_called()
        self.finish_render()  # most recent selection, not the stale refresh
        self.assertEqual(overlay.update.call_count, 2)
        self.player._mpv.create_image_overlay.assert_called_once()
        self.key("BACK")
        overlay.remove.assert_called_once()

    @unittest.skipIf(Image is None, "Optional Pillow not installed")
    def test_blocked_navigation_falls_back_once_and_discards_late_frame(self):
        overlay = self.image_mpv()
        self.key("GUIDE")
        self.finish_render()
        with self.stalled_render() as clock:
            self.key("NAV_RIGHT")
            clock.return_value += .6
            self.key("NAV_RIGHT")
            clock.return_value += .5
            self.step(1.1)
            self.assertIn("05 · Série 5", self.screen())
        self.assertIn("05 · Série 5", self.screen())
        self.assertIsNone(self.tv._menu.display._worker)  # no retry behind ASS
        overlay.update.assert_called_once()
        overlay.remove.assert_called_once()

    @unittest.skipIf(Image is None, "Optional Pillow not installed")
    def test_slow_first_bitmap_keeps_text_until_close_then_retries(self):
        overlay = self.image_mpv()
        with self.stalled_render() as clock:
            self.key("GUIDE")
            clock.return_value += .4
            self.step(.4)
            self.assertIn("Guide TV", self.screen())
        self.assertIn("Guide TV", self.screen())
        self.key("NAV_RIGHT")
        self.assertIn("03 · Série 3", self.screen())
        overlay.update.assert_not_called()
        self.key("BACK")
        self.key("GUIDE")
        self.finish_render()
        overlay.update.assert_called_once()
        self.assertFalse(self.osd)

    @unittest.skipIf(Image is None, "Optional Pillow not installed")
    def test_fast_lists_do_not_flash_ass_on_open(self):
        overlay = self.image_mpv()
        for action in ("LIVE_GUIDE", "BROWSE"):
            self.key(action)
            self.finish_render()
            self.key("BACK")
        self.assertEqual(overlay.update.call_count, 2)
        self.assertEqual(self.player.set_overlay.call_count, 0)

    @unittest.skipIf(Image is None, "Optional Pillow not installed")
    def test_bitmap_single_overlay_real_pixels_scaled_and_removed(self):
        overlay = self.image_mpv(960, 720)
        folder = self.ch.config.path
        Image.new("RGB", (640, 480), "#66affe").save(folder / "tile.png")
        self.key("GUIDE")
        self.finish_render()
        self.player.set_overlay.assert_not_called()  # No flash of the text-only guide.
        overlay.update.assert_called_once()
        (frame,), kwargs = overlay.update.call_args
        self.assertEqual(frame.mode, "RGBA")
        self.assertEqual(frame.size, (960, 540))
        self.assertEqual(kwargs["pos"], (0, 90))
        self.assertEqual(frame.getpixel((190, 166)), (102, 175, 254, 255))
        self.assertFalse(self.osd)
        self.step(16)
        overlay.update.assert_called_once()
        self.key("NAV_RIGHT")
        self.finish_render()
        self.assertNotEqual(frame.tobytes(), overlay.update.call_args.args[0].tobytes())
        self.key("LIVE_GUIDE")
        self.finish_render()
        self.key("BROWSE")
        self.finish_render()
        self.assertEqual(overlay.update.call_count, 4)
        self.player._mpv.create_image_overlay.assert_called_once()
        self.local.features.clear()
        self.step(0)
        self.tv.close()
        overlay.remove.assert_called_once()
        self.assertFalse(self.osd)

    @unittest.skipIf(Image is None, "Optional Pillow not installed")
    def test_artwork_local_ancestors_invalid_fallback_cache_and_symlinks(self):
        from nostalgiabox.tv_art import render_page

        self.local.features["art_guide"] = True
        show = self.root / "Mix" / "Magazines"
        season = show / "Saison 2"
        season.mkdir(parents=True)
        self.app._playing_path = season / "La mer.mp4"
        self.key("GUIDE")
        page = self.tv.page
        sample = (245, 220)
        plain = render_page(page, self.root)
        self.assertEqual(plain.size, (1280, 720))
        external = self.root.parent / "outside.png"
        Image.new("RGB", (400, 400), "#00ff00").save(external)
        (show / "tile.jpg").write_bytes(b"not a jpg")
        link = show / "tile.png"
        link.symlink_to(external)
        self.assertEqual(plain.tobytes(), render_page(page, self.root).tobytes())
        link.unlink()
        external.replace(link)
        self.assertEqual(render_page(page, self.root).getpixel(sample), (0, 255, 0, 255))
        Image.new("RGB", (500, 300), "#773399").save(link)
        self.assertEqual(render_page(page, self.root).getpixel(sample), (119, 51, 153, 255))
        Image.new("RGB", (500, 300), "#aa5511").save(season / "tile.jpg")
        r, g, b, alpha = render_page(page, self.root).getpixel(sample)
        self.assertAlmostEqual(r, 170, delta=3)
        self.assertAlmostEqual(g, 85, delta=3)
        self.assertAlmostEqual(b, 17, delta=3)
        self.assertEqual(alpha, 255)
        self.assertEqual(plain.tobytes(), render_page(page, self.root / "Other").tobytes())

    @unittest.skipIf(Image is None, "Optional Pillow not installed")
    def test_failed_mpv_image_drops_handle_and_falls_back_to_ass(self):
        overlay = self.image_mpv()
        overlay.update.side_effect = RuntimeError("bitmap unavailable")
        self.key("GUIDE")
        self.finish_render()
        overlay.remove.assert_called_once()
        self.assertIn("Guide TV", self.screen())
        self.key("NAV_RIGHT")
        self.assertEqual(self.tv.page.selected.number, 3)
        self.key("BACK")
        self.assertEqual(self.osd, {})
        overlay.remove.assert_called_once()

    def test_no_pillow_uses_escaped_ass_without_new_instructions(self):
        import sys

        overlay = self.image_mpv()
        self.ch.name = "Zèbre{\\fs999}\n{\\pos(8,9)}"
        with patch.dict(sys.modules, {"nostalgiabox.tv_art": None, "PIL": None}):
            self.key("GUIDE")
            self.finish_render()
        self.assertIn("Zèbre", self.screen())
        self.assertNotIn("\\fs999", self.screen())
        self.assertNotIn("\\pos(8,9)", self.screen())
        overlay.update.assert_not_called()

    def test_existing_dpad_bindings_navigate_only_while_open(self):
        from nostalgiabox.input.keymap import evdev_key_to_event

        self.local.features["art_guide"] = True
        self.assertFalse(self.tv.handle(evdev_key_to_event("KEY_LEFT")))
        self.assertTrue(self.tv.handle(evdev_key_to_event("KEY_HOME")))
        self.assertTrue(self.tv.handle(evdev_key_to_event("KEY_RIGHT")))
        self.assertTrue(self.tv.handle(evdev_key_to_event("KEY_DOWN")))
        self.assertEqual(self.tv.page.selected.number, 8)
        self.assertTrue(self.tv.handle(evdev_key_to_event("KEY_BACK")))
        self.assertIsNone(self.tv.page)
        self.assertFalse(self.tv.handle(evdev_key_to_event("KEY_DOWN")))

    @unittest.skipIf(Image is None, "Optional Pillow not installed")
    def test_bitmap_uses_mpv_osd_dimensions_and_fits_opaque_png(self):
        overlay = self.image_mpv()
        self.player._mpv.osd_dimensions = {"w": 1920, "h": 1080}
        Image.new("RGBA", (32, 32), "#FFBF00A0").save(self.ch.config.path / "tile.png")
        self.key("GUIDE")
        self.finish_render()
        frame = overlay.update.call_args.args[0]
        self.assertEqual(frame.size, (1920, 1080))
        self.assertEqual(frame.getchannel("A").getextrema(), (255, 255))

    def test_channel_previews_not_copied_on_every_highlight(self):
        self.local.features["art_guide"] = True
        self.key("GUIDE")
        self.key("NAV_RIGHT")
        self.key("NAV_DOWN")
        self.key("NAV_LEFT")
        self.assertEqual(self.local.peek.call_count, 5)

    def test_bedtime_on_natural_end_bookmarks_following_episode_not_credits(self):
        self.local.features["bedtime"] = True
        self.ch.tune_in_mode = "resume"
        self.ch.remember = Mock()
        self.key("BEDTIME")
        request = SimpleNamespace(path=self.ch.episodes[3], start=3.5)
        self.tv.intercept(request)
        self.assertTrue(self.app.standby)
        self.ch.remember.assert_called_once_with(request.path, request.start)
        self.player.play.assert_not_called()

    def test_browser_opens_highlighted_preview_without_another_shuffle_peek(self):
        self.local.features = {"live_guide": True, "episode_browser": True}
        self.key("LIVE_GUIDE")
        self.key("NAV_DOWN")
        chosen = self.tv.page.selected.path
        self.local.peek.reset_mock()
        self.key("BROWSE")
        self.assertEqual(self.tv.page.selected.path, chosen)
        self.local.peek.assert_not_called()

    def test_browse_during_break_focuses_pending_request_not_finished_episode(self):
        request = self.clips()
        self.tv.intercept(request)
        self.local.features["episode_browser"] = True
        self.key("BROWSE")
        self.assertEqual(self.tv.page.selected.path, request.path)
        self.assertFalse(any(row.live for row in self.tv.page.items))

    def test_volume_osd_not_hidden_by_notice(self):
        self.local.features["now_next"] = True
        self.tv.zap()
        self.assertFalse(self.key("VOLUME_UP"))
        self.assertFalse(self.osd)

    @unittest.skipIf(Image is None, "Optional Pillow not installed")
    def test_package_missing_pixel_font_keeps_bitmap_if_system_font_available(self):
        import nostalgiabox.tv_art as art

        overlay = self.image_mpv()
        self.addCleanup(art._font.cache_clear)
        self.addCleanup(art._dial.cache_clear)
        with patch.object(art, "_PIXEL_FONT", self.root / "nonexistent.ttf"):
            art._font.cache_clear()
            art._dial.cache_clear()
            self.key("GUIDE")
            self.finish_render()
            overlay.update.assert_called_once()
