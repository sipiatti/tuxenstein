"""Unit tests for Tuxenstein game engine, levels, doors, push-walls, combat, and saves."""
from __future__ import annotations

import math
import tempfile
import unittest
from collections import deque
from pathlib import Path

from tuxenstein.engine import GameState
from tuxenstein.levels import (
    DOOR_TILES,
    LEVELS,
    TILE_DOOR,
    TILE_DOOR_BLUE,
    TILE_EMPTY,
    TILE_EXIT,
    TILE_PUSH,
    TILE_SECRET_EXIT,
    parse_level,
)
from tuxenstein.storage import Store


class TestLevels(unittest.TestCase):
    def test_all_levels_enclosed_and_reachable(self):
        for ld in LEVELS:
            grid, start, enemies, items, secrets = parse_level(ld)
            h, w = len(grid), len(grid[0])
            for x in range(w):
                self.assertNotEqual(grid[0][x], TILE_EMPTY)
                self.assertNotEqual(grid[h - 1][x], TILE_EMPTY)
            for y in range(h):
                self.assertNotEqual(grid[y][0], TILE_EMPTY)
                self.assertNotEqual(grid[y][w - 1], TILE_EMPTY)
            sx, sy = int(start[0]), int(start[1])
            seen = {(sx, sy)}
            q = deque([(sx, sy)])
            passable = {TILE_EMPTY, TILE_PUSH, *DOOR_TILES}
            while q:
                x, y = q.popleft()
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and grid[ny][nx] in passable:
                        seen.add((nx, ny))
                        q.append((nx, ny))
            for _, ex, ey in enemies:
                self.assertIn((int(ex), int(ey)), seen, f"Unreachable enemy in {ld.name_key}")
            for _, ix, iy in items:
                self.assertIn((int(ix), int(iy)), seen, f"Unreachable item in {ld.name_key}")
            self.assertGreaterEqual(secrets, 2)


class TestEngine(unittest.TestCase):
    def test_wall_collision_blocks_player(self):
        gs = GameState("normal", seed=1)
        start_x, start_y = gs.px, gs.py
        # Face north into top outer wall (y=0)
        gs.angle = -math.pi / 2
        for _ in range(30):
            gs.move_player(1.0, 0.0, 0.0, 0.05)
        self.assertGreater(gs.py, 1.0)
        self.assertAlmostEqual(gs.px, start_x, places=2)

    def test_door_open_and_walk_through(self):
        gs = GameState("normal", seed=1)
        # Level 1 door at (4, 2)
        self.assertIn((4, 2), gs.doors)
        self.assertTrue(gs.is_blocking(4, 2))
        gs.px, gs.py, gs.angle = 3.3, 2.5, 0.0
        self.assertTrue(gs.interact())
        for _ in range(30):
            gs.update(0.05)
        self.assertFalse(gs.is_blocking(4, 2))

    def test_locked_blue_door_requires_key(self):
        gs = GameState("normal", seed=1)
        gs.load_level(1, keep_gear=False)
        # Find blue door
        bpos = next(pos for pos, d in gs.doors.items() if d.tile == TILE_DOOR_BLUE)
        gs.px, gs.py, gs.angle = bpos[0] - 0.7, bpos[1] + 0.5, 0.0
        self.assertFalse(gs.interact())
        gs.keys_owned.add("blue")
        self.assertTrue(gs.interact())

    def test_secret_pushwall_opens_and_scores(self):
        gs = GameState("normal", seed=1)
        # Level 1 push-wall at (10, 3)
        self.assertEqual(gs.grid[3][10], TILE_PUSH)
        gs.px, gs.py, gs.angle = 9.3, 3.5, 0.0
        old_score = gs.score
        self.assertTrue(gs.interact())
        self.assertEqual(gs.secrets_found, 1)
        self.assertEqual(gs.score, old_score + 500)
        for _ in range(50):
            gs.update(0.05)
        self.assertEqual(gs.grid[3][10], TILE_EMPTY)

    def test_pushwall_does_not_trap_player_at_destination(self):
        gs = GameState("normal", seed=1)
        self.assertEqual(gs.grid[3][10], TILE_PUSH)
        gs.px, gs.py, gs.angle = 9.3, 3.5, 0.0
        self.assertTrue(gs.interact())
        pw = gs.pushwalls[0]
        dest = (pw.x + pw.dx * pw.steps_left, pw.y + pw.dy * pw.steps_left)
        # Player runs into the destination cell of the sliding wall
        gs.px, gs.py = dest[0] + 0.5, dest[1] + 0.5
        for _ in range(80):
            gs.update(0.05)
        self.assertEqual(gs.grid[dest[1]][dest[0]], TILE_EMPTY)
        self.assertEqual((pw.x, pw.y, pw.steps_left), (dest[0], dest[1], 0))
        self.assertIn(pw, gs.pushwalls)
        self.assertTrue(gs.can_stand(gs.px, gs.py))
        # Player can walk back out the way they came
        start = gs.px
        for _ in range(40):
            gs.move_player(0.0, 0.0, 0.0, 0.0)
            gs.px -= 0.05
            self.assertTrue(gs.can_stand(gs.px, gs.py))
        self.assertLess(gs.px, start - 1.5)
        for _ in range(5):
            gs.update(0.05)
        self.assertNotIn(pw, gs.pushwalls)
        self.assertEqual((pw.x, pw.y), dest)
        self.assertNotEqual(gs.grid[dest[1]][dest[0]], TILE_EMPTY)

    def test_pushwall_player_can_move_away_via_move_player(self):
        gs = GameState("normal", seed=1)
        gs.px, gs.py, gs.angle = 9.3, 3.5, 0.0
        self.assertTrue(gs.interact())
        pw = gs.pushwalls[0]
        dest = (pw.x + pw.dx * pw.steps_left, pw.y + pw.dy * pw.steps_left)
        gs.px, gs.py = dest[0] + 0.5, dest[1] + 0.5
        for _ in range(80):
            gs.update(0.05)
        gs.angle = math.pi  # face back west
        x0 = gs.px
        for _ in range(30):
            gs.move_player(1.0, 0.0, 0.0, 0.05)
        self.assertLess(gs.px, x0 - 0.5)

    def test_weapons_ammo_and_damage(self):
        gs = GameState("normal", seed=42)
        # Place player facing first enemy directly
        en = gs.enemies[0]
        gs.px, gs.py, gs.angle = en.x - 1.0, en.y, 0.0
        if not gs.has_line_of_sight(gs.px, gs.py, en.x, en.y):
            gs.px = en.x - 0.6
        hp0 = en.hp
        ammo0 = gs.ammo
        self.assertTrue(gs.fire_weapon())  # snowball
        self.assertEqual(gs.ammo, ammo0 - 1)
        self.assertLess(en.hp, hp0)

        # Deplete ammo -> auto-switches to ice spike (weapon 1)
        gs.ammo = 1
        gs.weapon_cd = 0.0
        gs.fire_weapon()
        self.assertEqual(gs.ammo, 0)
        self.assertEqual(gs.weapon, 1)

    def test_pickups_fish_and_snow(self):
        gs = GameState("normal", seed=1)
        gs.hp = 60
        gs.ammo = 10
        # Move onto small snow pile at (3.5, 2.5)
        gs.px, gs.py = 3.4, 2.5
        gs.move_player(0.1, 0.0, 0.0, 0.05)
        self.assertGreater(gs.ammo, 10)

    def test_boss_defeat_triggers_victory(self):
        gs = GameState("normal", seed=1)
        gs.load_level(7, keep_gear=False)
        boss = next(e for e in gs.enemies if e.kind == "boss")
        gs._damage_enemy(boss, 9999)
        self.assertEqual(boss.state, "dead")
        for _ in range(40):
            gs.update(0.05)
        self.assertEqual(gs.status, "victory")

    def test_save_and_continue_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            st = Store(Path(td) / "save.json")
            gs = GameState("hard", seed=1)
            gs.score = 1234
            gs.weapons_owned.add(3)
            gs.weapon = 3
            st.data["current"] = gs.to_save_dict()
            st.save()

            st2 = Store(Path(td) / "save.json")
            gs2 = GameState.from_save_dict(st2.data["current"])
            self.assertEqual(gs2.score, 1234)
            self.assertEqual(gs2.difficulty, "hard")
            self.assertIn(3, gs2.weapons_owned)


if __name__ == "__main__":
    unittest.main()
