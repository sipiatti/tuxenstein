"""Headless pygame smoke test for TuxensteinApp scenes and rendering."""
from __future__ import annotations

import os
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from tuxenstein.app import TuxensteinApp


class TestAppHeadless(unittest.TestCase):
    def test_menu_play_pause_and_clear(self):
        with tempfile.TemporaryDirectory() as td:
            os.environ["TUXENSTEIN_DATA_DIR"] = td
            app = TuxensteinApp(headless=True)
            app.draw()
            self.assertEqual(app.scene, "menu")

            app.handle_action("new_game")
            self.assertEqual(app.scene, "playing")
            self.assertIsNotNone(app.state)

            for _ in range(10):
                app.update(1.0 / 60.0)
                app.draw()

            # Pause & resume
            app.scene = "paused"
            app.draw()
            app.handle_action("resume")
            self.assertEqual(app.scene, "playing")

            # Level clear & advance
            app.state.status = "level_clear"
            app.scene = "level_clear"
            app.draw()
            app.handle_action("next_level")
            self.assertEqual(app.state.level_index, 1)


if __name__ == "__main__":
    unittest.main()
