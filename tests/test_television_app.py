"""Local integration: real loop, lineup, feature dispatch and Studio; no devices."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nostalgiabox.actions import Action, InputEvent
from nostalgiabox.app import TVApp
from nostalgiabox.config import config_from_dict
from nostalgiabox.input.manager import InputManager
from nostalgiabox.player import END_ERROR, MockPlayer
from tests.helpers import FakeClock, make_show


class TVLoopTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        root = folder / "media"
        env = patch.dict(os.environ, {
            "NBX_MEDIA_ROOT": str(root), "NBX_STATE": str(folder / "state"),
            "HOME": tmp.name, "TMPDIR": tmp.name,
        }, clear=True)
        env.start()
        self.addCleanup(env.stop)
        channels = [dict(number=n, name=f"Canal {n}", path=str(make_show(root, f"Canal {n}", 8)))
                    for n in (1, 3)]
        self.clips = make_show(root, "_breaks", 2)
        cfg = config_from_dict(dict(channels=channels, power_off_command=[], bridge_seconds=0,
                                    start_offset=0, tune_in="resume", shuffle_seed=8))
        self.player = MockPlayer()
        self.app = TVApp(cfg, self.player, InputManager([]), clock=FakeClock())
        self.addCleanup(self.app.shutdown)
        self.app.start()
        self.local = self.app.local
        self.tv = self.local.tv

    def features(self, **flags):
        code, current = self.local.request("features", {})
        self.assertEqual(code, 200)
        code, _ = self.local.request("features", {
            "values": dict(current["values"], **flags), "revision": current["revision"],
        })
        self.assertEqual(code, 200)

    def send(self, *actions):
        for action in actions:
            self.app.handle_event(InputEvent(action))

    def test_hot_guides_preserve_shuffle_and_bedtime_only_enters_standby(self):
        self.assertEqual(self.local.request("tv", {"action": "guide"})[0], 409)
        self.features(art_guide=True, live_guide=True, now_next=True, bedtime=True)
        self.assertEqual(self.local.request("tv", {"action": "guide"})[0], 200)
        self.send(Action.NAV_RIGHT)
        expected = self.tv.page.selected.path
        self.send(Action.LIVE_GUIDE, Action.ENTER)
        self.assertEqual(self.app.lineup.current.number, 3)
        self.assertEqual(self.player.current, expected)
        following = self.local.peek(self.app.lineup.current)
        self.send(Action.INFO, Action.BEDTIME)
        self.player.finish_current()
        self.app.step()
        self.assertTrue(self.app.standby)
        self.assertFalse(self.app.powered_off)
        self.assertEqual(len(self.player.played), 2)
        self.send(Action.POWER)
        self.assertEqual(self.player.current, following)
        self.send(Action.GUIDE)
        self.features(art_guide=False)
        self.assertIsNone(self.tv.page)

    def test_active_menu_dpad_can_never_trigger_volume_poweroff(self):
        self.features(episode_browser=True)
        self.app.volume = 0
        self.send(Action.BROWSE, Action.VOLUME_DOWN, Action.CHANNEL_UP, Action.LAST_CHANNEL)
        self.assertFalse(self.app.powered_off)
        self.assertEqual(self.app.volume, 0)
        self.assertEqual(self.app.lineup.current.number, 1)
        self.assertIsNone(self.tv.page)

    def test_episode_choice_preserves_previous_position_and_order(self):
        self.features(live_guide=True, episode_browser=True)
        old = self.player.current
        self.player.time_pos = 42.5
        self.send(Action.LIVE_GUIDE, Action.NAV_DOWN, Action.BROWSE, Action.NAV_DOWN)
        selected = self.tv.page.selected.path
        self.send(Action.ENTER)
        self.assertEqual(self.player.played[-1], (selected, 0))
        self.assertEqual(self.app.lineup.current.number, 3)
        self.send(Action.LAST_CHANNEL)
        self.assertEqual(self.player.played[-1], (old, 42.5))

    def test_clip_error_and_cancel_cannot_advance_twice(self):
        self.features(intermissions=True)
        following = self.local.peek(self.app.lineup.current)
        self.player.finish_current()
        self.app.step()
        self.assertTrue(self.tv.in_break)
        self.assertEqual(self.player.current.parent, self.clips)
        self.player.finish_current(END_ERROR)
        self.app.step()
        self.assertEqual(self.player.current, following)
        self.assertEqual(len(self.player.played), 3)
        self.player.finish_current()
        self.app.step()
        self.assertTrue(self.tv.in_break)
        self.send(Action.CHANNEL_UP)
        self.assertFalse(self.tv.in_break)
        self.tv.finish_break()
        self.assertEqual(len(self.player.played), 5)
        self.assertIn(self.player.current, self.app.lineup.current.episodes)
