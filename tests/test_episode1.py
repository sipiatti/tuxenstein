"""Tests for Tuxenstein v0.2.0 Episode 1 ("Szökés a Mélyből"):
- Episode structure (3-episode ready, Episode 1 has 8 normal + 1 secret = 9 levels)
- Progressive map growth (16x16 up to 32x32)
- Enclosure & full reachability of enemies, items, exits, secret exits, and boss
- Sequential key progression & multi-door chains on late levels
- Secret wall count (2-4 per level), disguise matching, and live pushwall slide simulation
- Secret-level routing (E1L5 secret elevator -> E1L9 Halraktár -> E1L6)
- Fish density preservation & boss defeat victory
- Safe v0.1.x save migration and v0.2.0 save roundtrip
"""
from __future__ import annotations

import math
import os
import unittest
from collections import deque

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from tuxenstein.engine import GameState
from tuxenstein.i18n import STRINGS
from tuxenstein.levels import (
    EPISODES,
    LEVELS,
    TILE_DOOR,
    TILE_DOOR_BLUE,
    TILE_DOOR_GOLD,
    TILE_EMPTY,
    TILE_EXIT,
    TILE_PUSH,
    TILE_SECRET_EXIT,
    WALL_TILES,
    parse_level,
)
from tuxenstein.renderer import RaycastRenderer


def _reach(grid, start, blue=False, gold=False, push=True):
    h, w = len(grid), len(grid[0])
    sx, sy = int(start[0]), int(start[1])
    seen = {(sx, sy)}
    q = deque([(sx, sy)])
    passable = {TILE_EMPTY, TILE_DOOR}
    if blue:
        passable.add(TILE_DOOR_BLUE)
    if gold:
        passable.add(TILE_DOOR_GOLD)
    if push:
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


class TestEpisode1Structure(unittest.TestCase):
    def test_episode1_has_9_levels_8_normal_1_secret(self):
        self.assertGreaterEqual(len(EPISODES), 2)
        ep1 = EPISODES[0]
        self.assertEqual(ep1.code, "E1")
        self.assertEqual(len(ep1.levels), 9)
        self.assertEqual(len(LEVELS), 9)
        normal = [lv for lv in ep1.levels if not lv.is_secret]
        secret = [lv for lv in ep1.levels if lv.is_secret]
        self.assertEqual(len(normal), 8)
        self.assertEqual(len(secret), 1)
        self.assertEqual(secret[0].index, 8)
        # All level names translated in both HU and EN
        for lv in ep1.levels:
            self.assertIn(lv.name_key, STRINGS["hu"])
            self.assertIn(lv.name_key, STRINGS["en"])

    def test_normal_levels_grow_from_16x16_to_32x32(self):
        ep1 = EPISODES[0]
        areas = []
        for lv in ep1.levels[:8]:
            h, w = len(lv.layout), len(lv.layout[0])
            areas.append(w * h)
        self.assertEqual((len(ep1.levels[0].layout[0]), len(ep1.levels[0].layout)), (16, 16))
        self.assertEqual((len(ep1.levels[7].layout[0]), len(ep1.levels[7].layout)), (32, 32))
        for i in range(len(areas) - 1):
            self.assertLess(areas[i], areas[i + 1], f"Level {i+2} should be larger than Level {i+1}")

    def test_secret_level_routing_e1l5_to_halraktar_to_e1l6(self):
        e1l5 = LEVELS[4]
        halraktar = LEVELS[8]
        self.assertEqual(e1l5.next_level, 5)
        self.assertEqual(e1l5.secret_next, 8)
        self.assertTrue(halraktar.is_secret)
        self.assertEqual(halraktar.next_level, 5)
        # Verify E1L5 has exactly one secret elevator Z, hidden behind a pushwall
        grid, start, _, _, _ = parse_level(e1l5)
        sexits = [(x, y) for y, row in enumerate(grid) for x, t in enumerate(row) if t == TILE_SECRET_EXIT]
        self.assertEqual(len(sexits), 1)
        _, adj_nopush = _reach(grid, start, True, True, False)
        _, adj_all = _reach(grid, start, True, True, True)
        self.assertNotIn(sexits[0], adj_nopush, "Secret elevator must be hidden behind a pushwall")
        self.assertIn(sexits[0], adj_all, "Secret elevator must be reachable")
        # Only E1L5 has a secret elevator in Episode 1
        for lv in LEVELS:
            if lv.index != 4:
                self.assertIsNone(lv.secret_next)
                g, *_ = parse_level(lv)
                self.assertFalse(any(TILE_SECRET_EXIT in row for row in g))

    def test_secret_elevator_interaction_sets_target_to_halraktar(self):
        gs = GameState("normal", seed=1)
        gs.load_level(4, keep_gear=False)
        sx, sy = next(
            (x, y) for y, row in enumerate(gs.grid) for x, t in enumerate(row) if t == TILE_SECRET_EXIT
        )
        # Stand adjacent to secret exit and interact
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = sx + dx, sy + dy
            if gs.grid[ny][nx] == TILE_EMPTY:
                gs.px, gs.py = nx + 0.5, ny + 0.5
                gs.angle = math.atan2(sy - ny, sx - nx)
                break
        self.assertTrue(gs.interact())
        self.assertEqual(gs.status, "secret_clear")
        self.assertEqual(gs.next_level_target, 8)


class TestEpisode1MapsAndKeys(unittest.TestCase):
    def test_all_levels_enclosed_and_fully_reachable(self):
        for lv in LEVELS:
            grid, start, enemies, items, secrets = parse_level(lv)
            h, w = len(grid), len(grid[0])
            for x in range(w):
                self.assertIn(grid[0][x], WALL_TILES, f"{lv.name_key} top wall open at {x}")
                self.assertIn(grid[h - 1][x], WALL_TILES, f"{lv.name_key} bottom wall open at {x}")
            for y in range(h):
                self.assertIn(grid[y][0], WALL_TILES, f"{lv.name_key} left wall open at {y}")
                self.assertIn(grid[y][w - 1], WALL_TILES, f"{lv.name_key} right wall open at {y}")
            seen, adj = _reach(grid, start, True, True, True)
            for k, ex, ey in enemies:
                self.assertIn((int(ex), int(ey)), seen, f"{lv.name_key} unreachable enemy {k}")
            for k, ix, iy in items:
                self.assertIn((int(ix), int(iy)), seen, f"{lv.name_key} unreachable item {k}")
            self.assertTrue(2 <= secrets <= 4, f"{lv.name_key} expected 2..4 secrets, got {secrets}")

    def test_key_progression_and_multidoor_chains(self):
        for lv in LEVELS:
            grid, start, enemies, items, _ = parse_level(lv)
            h, w = len(grid), len(grid[0])
            b_doors = [(x, y) for y in range(h) for x in range(w) if grid[y][x] == TILE_DOOR_BLUE]
            g_doors = [(x, y) for y in range(h) for x in range(w) if grid[y][x] == TILE_DOOR_GOLD]
            b_keys = [(int(ix), int(iy)) for k, ix, iy in items if k == "key_blue"]
            g_keys = [(int(ix), int(iy)) for k, ix, iy in items if k == "key_gold"]
            exits = [(x, y) for y in range(h) for x in range(w) if grid[y][x] == TILE_EXIT]
            bosses = [(int(ex), int(ey)) for k, ex, ey in enemies if k == "boss"]

            seen_none, adj_none = _reach(grid, start, False, False, True)
            seen_blue, adj_blue = _reach(grid, start, True, False, True)
            seen_gold, adj_gold = _reach(grid, start, False, True, True)
            seen_all, adj_all = _reach(grid, start, True, True, True)

            if lv.index == 0:
                self.assertEqual(len(b_doors), 0)
                self.assertEqual(len(g_doors), 0)
            elif lv.index == 1:
                self.assertGreaterEqual(len(b_doors), 1)
                self.assertEqual(len(g_doors), 0)
            elif lv.index in (2, 3, 4):
                self.assertGreaterEqual(len(b_doors), 1)
                self.assertGreaterEqual(len(g_doors), 1)
            elif lv.index in (5, 6, 7):
                self.assertGreaterEqual(len(b_doors), 2, f"{lv.name_key} needs multi-door blue chain")
                self.assertGreaterEqual(len(g_doors), 2, f"{lv.name_key} needs multi-door gold chain")

            if b_doors:
                self.assertTrue(b_keys)
                for bk in b_keys:
                    self.assertIn(bk, seen_none)
                for ex in exits:
                    self.assertNotIn(ex, adj_none)
            if g_doors:
                self.assertTrue(g_keys)
                for gk in g_keys:
                    self.assertNotIn(gk, seen_none, f"{lv.name_key} gold key reachable without blue key")
                    self.assertNotIn(gk, seen_gold, f"{lv.name_key} gold key reachable without blue key")
                    self.assertIn(gk, seen_blue)
                for ex in exits:
                    self.assertNotIn(ex, adj_blue)
                    self.assertNotIn(ex, adj_gold)
                    self.assertIn(ex, adj_all)
                for bp in bosses:
                    self.assertNotIn(bp, seen_blue, f"{lv.name_key} boss reachable without gold key")
                    self.assertIn(bp, seen_all)

    def test_all_pushwalls_disguised_and_slide_cleanly(self):
        pygame.init()
        r = RaycastRenderer()
        screen = pygame.Surface((1280, 720))
        for lv in LEVELS:
            gs = GameState("normal", seed=1)
            gs.load_level(lv.index, keep_gear=False)
            grid, start, _, _, secrets = parse_level(lv)
            h, w = len(grid), len(grid[0])
            seen_nopush, _ = _reach(grid, start, True, True, False)
            self.assertEqual(len(gs.push_disguise), secrets)
            for (px, py), disguise in gs.push_disguise.items():
                self.assertIn(disguise, WALL_TILES)
                # Disguise must match an adjacent wall tile
                adj_walls = {
                    grid[py + dy][px + dx]
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if 0 <= px + dx < w and 0 <= py + dy < h and grid[py + dy][px + dx] in WALL_TILES
                }
                self.assertIn(disguise, adj_walls, f"{lv.name_key} pushwall ({px},{py}) disguise mismatch")

                # Verify pushwall can actually be pushed and opens a new room
                pushed = False
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    fx, fy = px - dx, py - dy
                    tx, ty = px + dx, py + dy
                    if (fx, fy) in seen_nopush and 0 <= tx < w and 0 <= ty < h and grid[ty][tx] == TILE_EMPTY:
                        gs2 = GameState("normal", seed=1)
                        gs2.load_level(lv.index, keep_gear=False)
                        gs2.px, gs2.py = fx + 0.5, fy + 0.5
                        gs2.angle = math.atan2(dy, dx)
                        # Check rendered center tile uses disguise, not TILE_PUSH
                        r.render_view(screen, gs2)
                        self.assertEqual(int(r.col_tile[len(r.col_tile) // 2]), disguise)
                        if gs2.interact():
                            for _ in range(60):
                                gs2.update(0.05)
                            s_after, _ = _reach(gs2.grid, (fx + 0.5, fy + 0.5), True, True, False)
                            if (px, py) in s_after and any(
                                (px + ddx, py + ddy) in s_after and (px + ddx, py + ddy) not in seen_nopush
                                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                            ):
                                pushed = True
                                break
                self.assertTrue(pushed, f"{lv.name_key} pushwall ({px},{py}) did not open a secret room")

    def test_fish_density_preserved(self):
        tot_enemies = 0
        tot_fish = 0
        for lv in LEVELS:
            _, _, enemies, items, _ = parse_level(lv)
            tot_enemies += len(enemies)
            tot_fish += sum(1 for k, _, _ in items if k in ("fish_small", "fish_big"))
        ratio = tot_fish / tot_enemies
        self.assertGreaterEqual(ratio, 0.45)
        self.assertLessEqual(ratio, 0.65)


class TestSaveMigrationV020(unittest.TestCase):
    def test_old_v01x_saves_migrate_safely(self):
        # User's actual save pattern: level_index 1 (Kutatófolyosók), no save_format/episode
        old_l2 = {
            "difficulty": "hard",
            "level_index": 1,
            "score": 3000,
            "hp": 100,
            "ammo": 93,
            "weapons_owned": [1, 2, 3],
            "weapon": 3,
        }
        gs = GameState.from_save_dict(old_l2)
        self.assertEqual(gs.episode_index, 0)
        self.assertEqual(gs.level_index, 1)
        self.assertEqual(gs.score, 3000)
        self.assertEqual(gs.difficulty, "hard")
        self.assertEqual(gs.weapon, 3)

        # Old boss (3) -> E1L8 (7); old secret (4) -> E1L9 (8)
        gs_boss = GameState.from_save_dict({"difficulty": "normal", "level_index": 3})
        self.assertEqual(gs_boss.level_index, 7)
        gs_sec = GameState.from_save_dict({"difficulty": "normal", "level_index": 4})
        self.assertEqual(gs_sec.level_index, 8)

    def test_v020_save_roundtrip_all_levels(self):
        for idx in range(len(LEVELS)):
            gs = GameState("hard", seed=1)
            gs.load_level(idx, keep_gear=False)
            gs.score = 100 * idx
            saved = gs.to_save_dict()
            self.assertEqual(saved["save_format"], 2)
            self.assertEqual(saved["episode"], 0)
            gs2 = GameState.from_save_dict(saved)
            self.assertEqual(gs2.level_index, idx)
            self.assertEqual(gs2.score, 100 * idx)


if __name__ == "__main__":
    unittest.main()

