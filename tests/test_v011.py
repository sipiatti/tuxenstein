"""Regression tests for Tuxenstein v0.1.1: doors, sensitivity, audio mix, enemy pace."""
from __future__ import annotations

import json
import math
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from tuxenstein.art import JAMB_TEX
from tuxenstein.engine import DIFF_SCALES, ENEMY_DEFS, GameState
from tuxenstein.levels import DOOR_TILES
from tuxenstein.renderer import RaycastRenderer
from tuxenstein.storage import Store


def door_columns(renderer):
    return [i for i, t in enumerate(renderer.col_tile) if int(t) in DOOR_TILES]


class TestDoorRendering(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.Surface((1280, 720))
        cls.r = RaycastRenderer()

    def _render(self, px, py, angle):
        st = GameState("normal", seed=1)
        st.px, st.py, st.angle = px, py, angle
        self.r.render_view(self.screen, st)
        return st

    def test_side_view_does_not_repeat_door_texture(self):
        # Door (4, 2) has walls north and south. Stand close and look along it.
        self._render(3.1, 2.15, 0.35)
        cols = door_columns(self.r)
        self.assertGreater(len(cols), 20)
        tex = [float(self.r.col_tex[i]) for i in cols]
        drops = sum(1 for a, b in zip(tex, tex[1:]) if b + 0.04 < a)
        self.assertEqual(drops, 0, "door texture repeated beside the door")
        self.assertTrue(any(int(t) == JAMB_TEX for t in self.r.col_tile), "door jamb missing")

    def test_close_front_shows_jambs_beside_door(self):
        self._render(3.55, 2.5, 0.0)
        tiles = [int(t) for t in self.r.col_tile]
        self.assertIn(8, tiles)
        self.assertGreaterEqual(tiles.count(JAMB_TEX), 8)

    def test_north_south_door_close(self):
        # Door (3, 4) passage runs north-south.
        self._render(3.5, 3.45, math.pi / 2)
        cols = door_columns(self.r)
        self.assertGreater(len(cols), 20)
        tex = [float(self.r.col_tex[i]) for i in cols]
        drops = sum(1 for a, b in zip(tex, tex[1:]) if b + 0.04 < a)
        self.assertEqual(drops, 0)

    def test_open_door_reveals_room_beyond(self):
        st = GameState("normal", seed=1)
        st.px, st.py, st.angle = 3.4, 2.5, 0.0
        d = st.doors[(4, 2)]
        d.open_amount = 1.0
        d.state = "open"
        self.r.render_view(self.screen, st)
        self.assertEqual(len(door_columns(self.r)), 0)


class TestSettingsAndBalance(unittest.TestCase):
    def test_old_audio_defaults_migrate(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "save.json"
            p.write_text(json.dumps({"settings": {"music_volume": 0.45, "sfx_volume": 0.8, "music_muted": True}}))
            st = Store(p)
            self.assertAlmostEqual(st.settings["music_volume"], 0.22)
            self.assertAlmostEqual(st.settings["sfx_volume"], 1.0)
            self.assertTrue(st.settings["music_muted"])

    def test_custom_audio_kept(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "save.json"
            p.write_text(json.dumps({"settings": {"music_volume": 0.7, "sfx_volume": 0.5}}))
            st = Store(p)
            self.assertAlmostEqual(st.settings["music_volume"], 0.7)
            self.assertAlmostEqual(st.settings["sfx_volume"], 0.5)

    def test_enemies_faster_and_shoot_sooner(self):
        self.assertGreater(ENEMY_DEFS["guard"]["speed"], 1.75)
        self.assertLess(ENEMY_DEFS["guard"]["fire_cd"], 1.15)
        self.assertLess(DIFF_SCALES["hard"]["fire_cd"], DIFF_SCALES["easy"]["fire_cd"])
        self.assertLess(DIFF_SCALES["easy"]["speed"], DIFF_SCALES["hard"]["speed"])

    def test_sensitivity_setting_roundtrip(self):
        os.environ["TUXENSTEIN_DATA_DIR"] = tempfile.mkdtemp()
        from tuxenstein.app import TuxensteinApp
        app = TuxensteinApp(headless=True)
        self.assertEqual(app.sensitivity_percent(), 100)
        app.adjust_sensitivity(20)
        self.assertEqual(app.sensitivity_percent(), 120)
        app.adjust_sensitivity(-200)
        self.assertEqual(app.sensitivity_percent(), 30)
        app.adjust_sensitivity(500)
        self.assertEqual(app.sensitivity_percent(), 300)
        app.scene = "settings"
        app.draw()
        saved = json.loads(Path(app.store.path).read_text())
        self.assertAlmostEqual(saved["settings"]["mouse_sensitivity"], 0.0028 * 3, places=5)


if __name__ == "__main__":
    unittest.main()
