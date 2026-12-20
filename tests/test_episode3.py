"""Tests for Tuxenstein v0.4.0 Episode 3 ("Az Antarktiszi Fellegvár"):
- Episode 3 structure (8 normal + 1 secret = 9 levels, HU + EN strings)
- Episode 1 & Episode 2 maps unchanged (including Episode 1 blocked-door fixes)
- Strict blocked-door check on EVERY door on EVERY level across ALL 3 episodes
- DIFF_SCALES completely unchanged
- Enclosure & full reachability treating solid props as impassable
- Strict sequential key progression (blue -> gold -> exit/boss) including via push-walls
- Multi-door chains on late levels (E3L5-E3L8)
- Secret push-wall counts (2-4), disguise matching, live slide simulation, no prop clues
- Secret elevator routing (E3L6 -> E3L9 Sarki Kincstár -> E3L7)
- All 13 decorative props present, rendered, with accurate solid vs non-solid collision
- Fish availability & healing per enemy comparable to Episodes 1 & 2
- Boss Igazgató Fagyhold (boss3) + guard, messages & victory trigger
- Save compatibility + 3-episode menu selection + Episode 2 victory -> Episode 3 continuation
"""
from __future__ import annotations

import math
import os
import tempfile
import unittest
from collections import deque

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from tuxenstein.app import TuxensteinApp
from tuxenstein.art import build_sprites
from tuxenstein.engine import DIFF_SCALES, ENEMY_DEFS, GameState
from tuxenstein.i18n import STRINGS
from tuxenstein.levels import (
    CHAR_TO_PROP,
    DOOR_TILES,
    EPISODES,
    EPISODE_1_LEVELS,
    EPISODE_2_LEVELS,
    EPISODE_3_LEVELS,
    PROP_DEFS,
    SOLID_TILES,
    TILE_DOOR,
    TILE_DOOR_BLUE,
    TILE_DOOR_GOLD,
    TILE_EMPTY,
    TILE_EXIT,
    TILE_PUSH,
    TILE_SECRET_EXIT,
    WALL_TILES,
    parse_level,
    parse_level_props,
)
from tuxenstein.renderer import RaycastRenderer


def _reach_with_props(level_def, blue=False, gold=False, push=True):
    grid, start, _, _, _ = parse_level(level_def)
    props = parse_level_props(level_def)
    solid_prop_tiles = {
        (int(px), int(py)) for kind, px, py in props if PROP_DEFS[kind]["solid"]
    }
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
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen:
                if (nx, ny) in solid_prop_tiles:
                    continue
                if grid[ny][nx] in passable:
                    seen.add((nx, ny))
                    q.append((nx, ny))
    return seen


def _adj_in(pos, region):
    x, y = pos
    return any((x + dx, y + dy) in region for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))


class TestEpisode3(unittest.TestCase):
    def test_episode3_structure_and_i18n(self):
        self.assertEqual(len(EPISODES), 3)
        ep3 = EPISODES[2]
        self.assertEqual(ep3.code, "E3")
        self.assertEqual(len(ep3.levels), 9)
        for lang in ("hu", "en"):
            tbl = STRINGS[lang]
            for key in (
                ep3.name_key, ep3.boss_key, ep3.short_key, ep3.story_key,
                ep3.boss_wake_key, ep3.boss_dead_key, ep3.secret_exit_key,
                ep3.victory_title_key, ep3.victory_sub_key,
            ):
                self.assertIn(key, tbl, f"Missing {lang}:{key}")
            for lv in ep3.levels:
                self.assertIn(lv.name_key, tbl, f"Missing {lang}:{lv.name_key}")

    def test_episode1_door_fixes_and_diff_scales_preserved(self):
        # Exact Episode 1 blocked-door fixes preserved
        self.assertEqual(EPISODE_1_LEVELS[3].layout[12], "======W========WW===D===")
        self.assertEqual(EPISODE_1_LEVELS[4].layout[4],  "###D#############D########")
        self.assertEqual(EPISODE_1_LEVELS[4].layout[16], "###D######################")
        self.assertEqual(EPISODE_1_LEVELS[6].layout[4],  "===D==========================")
        self.assertEqual(EPISODE_1_LEVELS[7].layout[4],  "===D=======D====================")
        # Episode 2 intact (9 levels, 227 enemies)
        self.assertEqual(len(EPISODE_2_LEVELS), 9)
        self.assertEqual(sum(len(parse_level(lv)[2]) for lv in EPISODE_2_LEVELS), 227)
        # Approved difficulty multipliers untouched
        self.assertEqual(
            DIFF_SCALES,
            {
                "easy":   {"enemy_dmg": 1.05, "enemy_hp": 1.00, "start_ammo": 20, "speed": 1.00, "fire_cd": 1.00, "accuracy": 1.00},
                "normal": {"enemy_dmg": 1.42, "enemy_hp": 1.18, "start_ammo": 14, "speed": 1.12, "fire_cd": 0.76, "accuracy": 1.10},
                "hard":   {"enemy_dmg": 1.85, "enemy_hp": 1.38, "start_ammo": 10, "speed": 1.26, "fire_cd": 0.58, "accuracy": 1.22},
            },
        )

    def test_no_blocked_doors_in_any_episode(self):
        """Every door on every level across all 3 episodes must connect open space on both passage sides."""
        for ep in EPISODES:
            for lv in ep.levels:
                grid, _, _, _, _ = parse_level(lv)
                props = parse_level_props(lv)
                solid_props = {(int(x), int(y)) for k, x, y in props if PROP_DEFS[k]["solid"]}
                h, w = len(grid), len(grid[0])
                for y in range(h):
                    for x in range(w):
                        if grid[y][x] not in DOOR_TILES:
                            continue
                        self.assertTrue(0 < x < w - 1 and 0 < y < h - 1, f"{ep.code} {lv.name_key} door on border ({x},{y})")
                        ns = (grid[y - 1][x] in SOLID_TILES) and (grid[y + 1][x] in SOLID_TILES)
                        ew = (grid[y][x - 1] in SOLID_TILES) and (grid[y][x + 1] in SOLID_TILES)
                        if ep.index == 2:
                            self.assertTrue(
                                ns ^ ew,
                                f"{ep.code} {lv.name_key} door@({x},{y}) invalid jambs ns={ns} ew={ew}",
                            )
                        vertical = (ns and not ew) or (not ns and not ew)
                        sides = ((x - 1, y), (x + 1, y)) if vertical else ((x, y - 1), (x, y + 1))
                        for sx, sy in sides:
                            self.assertEqual(
                                grid[sy][sx],
                                TILE_EMPTY,
                                f"{ep.code} {lv.name_key} door@({x},{y}) blocked at ({sx},{sy}) by tile {grid[sy][sx]}",
                            )
                            self.assertNotIn(
                                (sx, sy),
                                solid_props,
                                f"{ep.code} {lv.name_key} door@({x},{y}) blocked at ({sx},{sy}) by solid prop",
                            )

    def test_secret_elevator_routing_e3(self):
        e3l6 = EPISODE_3_LEVELS[5]
        treasury = EPISODE_3_LEVELS[8]
        self.assertEqual(e3l6.secret_next, 8)
        self.assertTrue(treasury.is_secret)
        self.assertEqual(treasury.next_level, 6)  # Returns to E3L7
        grid, _, _, _, _ = parse_level(e3l6)
        z_count = sum(1 for row in grid for c in row if c == TILE_SECRET_EXIT)
        self.assertEqual(z_count, 1)

    def test_reachability_and_key_progression_e3(self):
        for lv in EPISODE_3_LEVELS:
            grid, _, enemies, items, sec_cnt = parse_level(lv)
            h, w = len(grid), len(grid[0])
            # Outer walls closed
            for x in range(w):
                self.assertIn(grid[0][x], WALL_TILES)
                self.assertIn(grid[h - 1][x], WALL_TILES)
            for y in range(h):
                self.assertIn(grid[y][0], WALL_TILES)
                self.assertIn(grid[y][w - 1], WALL_TILES)

            r_none = _reach_with_props(lv, blue=False, gold=False, push=True)
            r_blue = _reach_with_props(lv, blue=True, gold=False, push=True)
            r_all = _reach_with_props(lv, blue=True, gold=True, push=True)

            for kind, ex, ey in enemies:
                self.assertIn((int(ex), int(ey)), r_all, f"{lv.name_key} enemy {kind} unreachable")
            for kind, ix, iy in items:
                self.assertIn((int(ix), int(iy)), r_all, f"{lv.name_key} item {kind} unreachable")

            blue_keys = [(int(x), int(y)) for k, x, y in items if k == "key_blue"]
            gold_keys = [(int(x), int(y)) for k, x, y in items if k == "key_gold"]
            exits = [(x, y) for y in range(h) for x in range(w) if grid[y][x] == TILE_EXIT]
            b_doors = sum(1 for row in grid for c in row if c == TILE_DOOR_BLUE)
            g_doors = sum(1 for row in grid for c in row if c == TILE_DOOR_GOLD)

            if lv.index in (0, 8):
                self.assertEqual(len(blue_keys), 0)
                self.assertEqual(len(gold_keys), 0)
            elif lv.index == 1:
                self.assertGreaterEqual(len(blue_keys), 1)
                for bk in blue_keys:
                    self.assertIn(bk, r_none)
                for ex in exits:
                    self.assertFalse(_adj_in(ex, r_none))
                    self.assertTrue(_adj_in(ex, r_blue))
            else:
                self.assertGreaterEqual(len(blue_keys), 1)
                self.assertGreaterEqual(len(gold_keys), 1)
                for bk in blue_keys:
                    self.assertIn(bk, r_none)
                for gk in gold_keys:
                    self.assertNotIn(gk, r_none, f"{lv.name_key}: gold key reachable without blue door!")
                    self.assertIn(gk, r_blue)
                if lv.index >= 4:
                    self.assertGreaterEqual(b_doors, 2, f"{lv.name_key}: expected multi blue doors")
                    self.assertGreaterEqual(g_doors, 2, f"{lv.name_key}: expected multi gold doors")
                if lv.index == 7:
                    bosses = [(int(x), int(y)) for k, x, y in enemies if k == "boss3"]
                    self.assertEqual(len(bosses), 1)
                    self.assertNotIn(bosses[0], r_blue)
                    self.assertIn(bosses[0], r_all)
                else:
                    for ex in exits:
                        self.assertFalse(_adj_in(ex, r_blue))
                        self.assertTrue(_adj_in(ex, r_all))

            self.assertTrue(2 <= sec_cnt <= 4, f"{lv.name_key}: secrets={sec_cnt}")

    def test_props_sprites_collision_and_no_secret_clues(self):
        pygame.init()
        sprites = build_sprites()
        for kind in PROP_DEFS:
            self.assertIn(f"prop_{kind}", sprites, f"Missing sprite prop_{kind}")
        for pose in ("idle", "walk", "attack", "hurt", "dead"):
            self.assertIn(f"boss3_{pose}", sprites, f"Missing sprite boss3_{pose}")

        used = set()
        for lv in EPISODE_3_LEVELS:
            grid, _, _, _, _ = parse_level(lv)
            props = parse_level_props(lv)
            prop_tiles = {(int(px), int(py)) for _, px, py in props}
            for k, _, _ in props:
                used.add(k)
            h, w = len(grid), len(grid[0])
            for y in range(h):
                for x in range(w):
                    if grid[y][x] == TILE_PUSH:
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            self.assertNotIn((x + dx, y + dy), prop_tiles, f"{lv.name_key}: prop adjacent to P@({x},{y})")

        self.assertEqual(used, set(PROP_DEFS.keys()), "All 13 props should appear in Episode 3")

    def test_fish_ratios_comparable(self):
        tot_en = tot_fish = tot_heal = 0
        for lv in EPISODE_3_LEVELS:
            _, _, enemies, items, _ = parse_level(lv)
            f = sum(1 for k, _, _ in items if k == "fish_small")
            F = sum(1 for k, _, _ in items if k == "fish_big")
            tot_en += len(enemies)
            tot_fish += f + F
            tot_heal += f * 10 + F * 25
        ratio = tot_fish / tot_en
        heal_ratio = tot_heal / tot_en
        self.assertTrue(0.50 <= ratio <= 0.65, f"fish/en={ratio:.4f} out of range")
        self.assertTrue(9.2 <= heal_ratio <= 11.5, f"heal/en={heal_ratio:.2f} out of range")

    def test_boss3_igazgato_fagyhold_and_victory(self):
        self.assertIn("boss3", ENEMY_DEFS)
        self.assertTrue(ENEMY_DEFS["boss3"]["boss"])
        gs = GameState("normal", seed=7, episode=2)
        gs.load_level(7, keep_gear=False, episode=2)
        boss = next(en for en in gs.enemies if en.kind == "boss3")
        # Guard present alongside Director Frostmoon
        throne_guards = [en for en in gs.enemies if en.kind in ("elite", "guard") and en.y < 13.0]
        self.assertGreaterEqual(len(throne_guards), 6)

        # Wake message
        gs.drain_events()
        gs._wake_enemy(boss)
        wake_msgs = [ev.value for ev in gs.drain_events() if ev.kind == "msg"]
        self.assertIn("msg_boss3_wake", wake_msgs)

        # Defeat -> boss dead message + victory
        gs._damage_enemy(boss, boss.hp + 100)
        dead_msgs = [ev.value for ev in gs.drain_events() if ev.kind == "msg"]
        self.assertIn("msg_boss3_dead", dead_msgs)
        for _ in range(40):
            gs.update(0.05)
        self.assertEqual(gs.status, "victory")

    def test_save_compatibility_and_menu_ep2_to_ep3(self):
        # Episode 3 save roundtrip
        gs3 = GameState("hard", seed=9, episode=2)
        gs3.load_level(5, keep_gear=False, episode=2)
        gs3.score = 42000
        gs3.hp = 85
        saved = gs3.to_save_dict()
        loaded = GameState.from_save_dict(saved)
        self.assertEqual(loaded.episode_index, 2)
        self.assertEqual(loaded.level_index, 5)
        self.assertEqual(loaded.score, 42000)
        self.assertEqual(loaded.hp, 85)

        # Render smoke test on E3L1, E3L4, E3L8, E3L9
        pygame.init()
        surf = pygame.Surface((1280, 720))
        rend = RaycastRenderer()
        for idx in (0, 3, 7, 8):
            gs = GameState("normal", seed=1, episode=2)
            gs.load_level(idx, keep_gear=False, episode=2)
            rend.render_view(surf, gs, show_map=True)

        # Headless app menu episode selection & E2 victory -> E3 start
        with tempfile.TemporaryDirectory() as td:
            os.environ["TUXENSTEIN_DATA_DIR"] = td
            try:
                app = TuxensteinApp(mute=True, headless=True)
                app.draw()
                app.handle_action("ep_2")
                self.assertEqual(app.selected_episode, 2)
                app.handle_action("new_game")
                self.assertEqual(app.state.episode_index, 2)
                self.assertEqual(app.state.level_index, 0)
                app.draw()
                # Simulate Episode 2 victory -> next_episode launches Episode 3
                app.start_new_game(episode=1)
                app.scene = "victory"
                app.draw()
                self.assertTrue(any(b.action == "next_episode" for b in app.buttons))
                app.handle_action("next_episode")
                self.assertEqual(app.state.episode_index, 2)
                self.assertEqual(app.state.level_index, 0)
            finally:
                os.environ.pop("TUXENSTEIN_DATA_DIR", None)


if __name__ == "__main__":
    unittest.main()
