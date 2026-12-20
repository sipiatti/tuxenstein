"""Regression tests for Tuxenstein v0.1.2:
- door trapping fix & door closing sound
- secret push-wall disguise (no distinguishing mark)
- remapped difficulty scale & save migration
- sequential key progression & enemy counts
- version metadata consistency
"""
from __future__ import annotations

import json
import math
import os
import tempfile
import unittest
from collections import deque
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame

import tuxenstein
from tuxenstein.art import build_wall_textures
from tuxenstein.audio import SOUND_NAMES
from tuxenstein.engine import DIFF_SCALES, GameState
from tuxenstein.levels import (
    LEVELS,
    TILE_CRYO,
    TILE_DOOR,
    TILE_DOOR_BLUE,
    TILE_DOOR_GOLD,
    TILE_EMPTY,
    TILE_EXIT,
    TILE_ICE,
    TILE_LAB,
    TILE_PUSH,
    TILE_STEEL,
    parse_level,
)
from tuxenstein.renderer import RaycastRenderer
from tuxenstein.resources import ASSETS
from tuxenstein.storage import Store


def _reachable(grid, start, allow_blue=False, allow_gold=False, allow_push=True):
    h, w = len(grid), len(grid[0])
    sx, sy = int(start[0]), int(start[1])
    seen = {(sx, sy)}
    q = deque([(sx, sy)])
    passable = {TILE_EMPTY, TILE_DOOR}
    if allow_blue:
        passable.add(TILE_DOOR_BLUE)
    if allow_gold:
        passable.add(TILE_DOOR_GOLD)
    if allow_push:
        passable.add(TILE_PUSH)
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and grid[ny][nx] in passable:
                seen.add((nx, ny))
                q.append((nx, ny))
    adj = set(seen)
    for x, y in list(seen):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h:
                adj.add((nx, ny))
    return seen, adj


class TestDoorSafetyAndSound(unittest.TestCase):
    def test_door_waits_when_player_stands_at_doorway_edge(self):
        gs = GameState("normal", seed=1)
        # Level 1 door at (4, 2). Open it fully.
        d = gs.doors[(4, 2)]
        d.state = "open"
        d.open_amount = 1.0
        d.timer = 0.05
        # Stand at edge: center is in tile 3 (3.86), hitbox (radius 0.24) overlaps tile 4 (4.10).
        gs.px, gs.py, gs.angle = 3.86, 2.5, math.pi
        for _ in range(120):
            gs.update(0.05)
        self.assertEqual(d.state, "open", "Door must not close while player hitbox overlaps doorway")
        self.assertFalse(gs.is_blocking(4, 2))
        # Player can move freely away
        old_x = gs.px
        gs.move_player(1.0, 0.0, 0.0, 0.08)
        self.assertLess(gs.px, old_x - 0.1)

    def test_door_waits_when_enemy_occupies_doorway(self):
        gs = GameState("normal", seed=1)
        d = gs.doors[(4, 2)]
        d.state = "open"
        d.open_amount = 1.0
        d.timer = 0.05
        gs.px, gs.py = 1.5, 13.5  # out of LOS so enemy stays in doorway
        en = gs.enemies[0]
        en.x, en.y = 4.15, 2.5
        en.alerted = False
        for _ in range(40):
            gs.update(0.05)
        self.assertEqual(d.state, "open")

    def test_closing_door_reopens_on_player_entry_and_emits_close_sound_when_clear(self):
        gs = GameState("normal", seed=1)
        d = gs.doors[(4, 2)]
        d.state = "open"
        d.open_amount = 1.0
        d.timer = 0.05
        gs.px, gs.py = 1.5, 1.5
        gs.drain_events()
        # Update until door starts closing -> must emit door_close sfx
        gs.update(0.06)
        self.assertEqual(d.state, "closing")
        sfx = [ev.value for ev in gs.drain_events() if ev.kind == "sfx"]
        self.assertIn("door_close", sfx)

        # Now step into doorway edge while closing -> must re-open
        gs.px, gs.py = 3.85, 2.5
        gs.update(0.05)
        self.assertEqual(d.state, "opening")
        sfx2 = [ev.value for ev in gs.drain_events() if ev.kind == "sfx"]
        self.assertIn("door", sfx2)

    def test_manual_close_blocked_while_in_doorway_and_emits_sound_when_clear(self):
        gs = GameState("normal", seed=1)
        d = gs.doors[(4, 2)]
        d.state = "open"
        d.open_amount = 1.0
        gs.px, gs.py, gs.angle = 3.85, 2.5, 0.0
        self.assertFalse(gs.interact(), "Must not manually close door on self")
        self.assertEqual(d.state, "open")

        gs.px, gs.py, gs.angle = 3.3, 2.5, 0.0
        gs.drain_events()
        self.assertTrue(gs.interact())
        self.assertEqual(d.state, "closing")
        sfx = [ev.value for ev in gs.drain_events() if ev.kind == "sfx"]
        self.assertIn("door_close", sfx)

    def test_forced_overlap_with_closed_door_does_not_trap_player(self):
        gs = GameState("normal", seed=1)
        d = gs.doors[(4, 2)]
        d.state = "closed"
        d.open_amount = 0.0
        # Artificially place player overlapping closed door
        gs.px, gs.py, gs.angle = 3.86, 2.5, math.pi
        for _ in range(10):
            gs.move_player(1.0, 0.0, 0.0, 0.05)
        self.assertLess(gs.px, 3.5, "Player must be able to walk out of an overlapping closed door")

    def test_door_close_audio_asset_registered(self):
        self.assertIn("door_close", SOUND_NAMES)
        wav = ASSETS / "sounds" / "door_close.wav"
        self.assertTrue(wav.exists())
        self.assertGreater(wav.stat().st_size, 1000)


class TestSecretWallAppearance(unittest.TestCase):
    def test_push_texture_has_no_mark(self):
        pygame.init()
        tex = build_wall_textures()
        self.assertTrue(np.array_equal(tex[TILE_PUSH], tex[TILE_ICE]))

    def test_push_walls_match_surrounding_wall_theme_and_render_identically(self):
        pygame.init()
        r = RaycastRenderer()
        screen = pygame.Surface((1280, 720))
        for ld in LEVELS:
            gs = GameState("normal", seed=1)
            gs.load_level(ld.index, keep_gear=False)
            self.assertGreaterEqual(len(gs.push_disguise), 2)
            for (px, py), disguise in gs.push_disguise.items():
                self.assertIn(disguise, (TILE_ICE, TILE_STEEL, TILE_LAB, TILE_CRYO), f"Level {ld.index} pushwall {(px, py)} bad disguise")

        # Level 1: render looking straight at pushwall (10, 3) -> center column must use TILE_ICE, not TILE_PUSH
        gs = GameState("normal", seed=1)
        gs.px, gs.py, gs.angle = 8.5, 3.5, 0.0
        r.render_view(screen, gs)
        center_tile = int(r.col_tile[len(r.col_tile) // 2])
        self.assertEqual(center_tile, TILE_ICE)


class TestDifficultyAndMigration(unittest.TestCase):
    def test_difficulty_remapping(self):
        # New Easy == old Normal
        self.assertEqual(DIFF_SCALES["easy"], {"enemy_dmg": 1.05, "enemy_hp": 1.00, "start_ammo": 20, "speed": 1.00, "fire_cd": 1.00, "accuracy": 1.00})
        # New Normal == old Hard
        self.assertEqual(DIFF_SCALES["normal"], {"enemy_dmg": 1.42, "enemy_hp": 1.18, "start_ammo": 14, "speed": 1.12, "fire_cd": 0.76, "accuracy": 1.10})
        # New Hard strictly harder than new Normal
        h, n = DIFF_SCALES["hard"], DIFF_SCALES["normal"]
        self.assertGreater(h["enemy_dmg"], n["enemy_dmg"])
        self.assertGreater(h["enemy_hp"], n["enemy_hp"])
        self.assertLess(h["start_ammo"], n["start_ammo"])
        self.assertGreater(h["speed"], n["speed"])
        self.assertLess(h["fire_cd"], n["fire_cd"])
        self.assertGreater(h["accuracy"], n["accuracy"])

    def test_old_difficulty_scale_migration(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "save.json"
            p.write_text(json.dumps({
                "settings": {"difficulty": "hard", "music_muted": True, "audio_mix": 2}
            }))
            st = Store(p)
            self.assertEqual(st.settings["difficulty"], "normal")
            self.assertEqual(st.settings["difficulty_scale"], 2)
            self.assertTrue(st.settings["music_muted"])
            # Saving and reloading must NOT migrate again
            st.settings["difficulty"] = "hard"
            st.save()
            st2 = Store(p)
            self.assertEqual(st2.settings["difficulty"], "hard")

            p2 = Path(td) / "save2.json"
            p2.write_text(json.dumps({"settings": {"difficulty": "normal", "audio_mix": 2}}))
            st3 = Store(p2)
            self.assertEqual(st3.settings["difficulty"], "easy")


class TestKeyProgressionAndLevels(unittest.TestCase):
    def test_key_progression_sequential_all_levels(self):
        for ld in LEVELS:
            grid, start, enemies, items, _ = parse_level(ld)
            has_blue = any(TILE_DOOR_BLUE in row for row in grid)
            has_gold = any(TILE_DOOR_GOLD in row for row in grid)
            blue_keys = [(int(ix), int(iy)) for k, ix, iy in items if k == "key_blue"]
            gold_keys = [(int(ix), int(iy)) for k, ix, iy in items if k == "key_gold"]
            exits = [(x, y) for y, row in enumerate(grid) for x, t in enumerate(row) if t == TILE_EXIT]

            seen_none, adj_none = _reachable(grid, start, False, False, True)
            seen_blue, adj_blue = _reachable(grid, start, True, False, True)
            seen_gold_only, adj_gold_only = _reachable(grid, start, False, True, True)
            seen_all, adj_all = _reachable(grid, start, True, True, True)

            if has_blue:
                self.assertTrue(blue_keys, f"{ld.name_key} has blue door but no blue key")
                self.assertTrue(any(pos in seen_none for pos in blue_keys), f"{ld.name_key} blue key unreachable")
                for ex in exits:
                    self.assertNotIn(ex, adj_none, f"{ld.name_key} exit reachable without blue key")

            if has_blue and has_gold:
                self.assertTrue(gold_keys, f"{ld.name_key} has gold door but no gold key")
                # Gold key MUST NOT be reachable without blue key (even via secret walls!)
                for gk in gold_keys:
                    self.assertNotIn(gk, seen_none, f"{ld.name_key} gold key reachable without blue key!")
                    self.assertNotIn(gk, seen_gold_only, f"{ld.name_key} gold key reachable without blue key!")
                    self.assertIn(gk, seen_blue, f"{ld.name_key} gold key unreachable even with blue key!")
                for ex in exits:
                    self.assertNotIn(ex, adj_blue, f"{ld.name_key} exit reachable without gold key!")
                    self.assertNotIn(ex, adj_gold_only, f"{ld.name_key} exit reachable without blue key!")
                    self.assertIn(ex, adj_all, f"{ld.name_key} exit unreachable with all keys!")

    def test_enemy_counts_increased(self):
        min_counts = {0: 6, 1: 9, 2: 9, 3: 12, 4: 15, 5: 18, 6: 20, 7: 20, 8: 10}
        for ld in LEVELS:
            _, _, enemies, _, _ = parse_level(ld)
            self.assertGreater(len(enemies), min_counts[ld.index], f"{ld.name_key} enemy count too low")

    def test_version_metadata_consistent(self):
        self.assertEqual(tuxenstein.__version__, "0.4.2")
        pyp = (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('version = "0.4.2"', pyp)


if __name__ == "__main__":
    unittest.main()
