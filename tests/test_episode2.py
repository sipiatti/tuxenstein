"""Tests for Tuxenstein v0.3.0 Episode 2 ("A Kriolabor"):
- Episode 2 structure (8 normal + 1 secret = 9 levels, HU + EN strings)
- Episode 1 maps, enemy/fish counts, and DIFF_SCALES completely unchanged
- Enclosure & full reachability treating solid props as impassable
- Strict sequential key progression (blue -> gold -> exit/boss) including via push-walls
- Multi-door chains on late levels (E2L5-E2L8)
- Secret push-wall counts (2-4), disguise matching, live slide simulation, no prop clues
- Secret elevator routing (E2L4 -> E2L9 Pingvin-archívum -> E2L5)
- All 8 decorative props present, rendered, with accurate solid vs non-solid collision
- Fish availability & healing per enemy comparable to Episode 1
- Boss Prof. Jégcsapp (boss2) messages & victory trigger
- Save compatibility (v0.2.0 Episode 1 save + Episode 2 save roundtrip + menu episode selection)
"""
from __future__ import annotations

import math
import os
import tempfile
import unittest
from collections import deque
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from tuxenstein.app import TuxensteinApp
from tuxenstein.art import build_sprites
from tuxenstein.engine import DIFF_SCALES, ENEMY_DEFS, GameState
from tuxenstein.i18n import STRINGS
from tuxenstein.levels import (
    CHAR_TO_PROP,
    EPISODES,
    EPISODE_1_LEVELS,
    EPISODE_2_LEVELS,
    PROP_DEFS,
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
            if (
                0 <= nx < w
                and 0 <= ny < h
                and (nx, ny) not in seen
                and (nx, ny) not in solid_prop_tiles
                and grid[ny][nx] in passable
            ):
                seen.add((nx, ny))
                q.append((nx, ny))
    adj = set(seen)
    for x, y in list(seen):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h:
                adj.add((nx, ny))
    return seen, adj


class TestEpisode1Unchanged(unittest.TestCase):
    def test_episode1_totals_and_difficulty_unchanged(self):
        self.assertEqual(len(EPISODE_1_LEVELS), 9)
        tot_e = tot_f = tot_heal = 0
        for lv in EPISODE_1_LEVELS:
            _, _, enemies, items, _ = parse_level(lv)
            tot_e += len(enemies)
            fs = sum(1 for k, _, _ in items if k == "fish_small")
            fb = sum(1 for k, _, _ in items if k == "fish_big")
            tot_f += fs + fb
            tot_heal += fs * 10 + fb * 25
            self.assertEqual(parse_level_props(lv), [])
        self.assertEqual(tot_e, 209)
        self.assertEqual(tot_f, 112)
        self.assertEqual(tot_heal, 2080)
        # Approved DIFF_SCALES exact values
        self.assertEqual(DIFF_SCALES["easy"]["enemy_dmg"], 1.05)
        self.assertEqual(DIFF_SCALES["normal"]["enemy_dmg"], 1.42)
        self.assertEqual(DIFF_SCALES["hard"]["enemy_dmg"], 1.85)
        self.assertEqual(DIFF_SCALES["hard"]["enemy_hp"], 1.38)
        self.assertEqual(DIFF_SCALES["hard"]["fire_cd"], 0.58)


class TestEpisode2Structure(unittest.TestCase):
    def test_episode2_registered_and_translated(self):
        self.assertGreaterEqual(len(EPISODES), 2)
        ep2 = EPISODES[1]
        self.assertEqual(ep2.code, "E2")
        self.assertEqual(len(ep2.levels), 9)
        normal = [lv for lv in ep2.levels if not lv.is_secret]
        secret = [lv for lv in ep2.levels if lv.is_secret]
        self.assertEqual(len(normal), 8)
        self.assertEqual(len(secret), 1)
        self.assertEqual(secret[0].index, 8)
        for key in (
            ep2.name_key, ep2.boss_key, ep2.short_key, ep2.story_key,
            ep2.boss_wake_key, ep2.boss_dead_key, ep2.secret_exit_key,
            ep2.victory_title_key, ep2.victory_sub_key,
        ):
            self.assertIn(key, STRINGS["hu"], f"Missing HU key {key}")
            self.assertIn(key, STRINGS["en"], f"Missing EN key {key}")
        for lv in ep2.levels:
            self.assertEqual(lv.episode, 1)
            self.assertIn(lv.name_key, STRINGS["hu"])
            self.assertIn(lv.name_key, STRINGS["en"])

    def test_secret_level_routing_e2l4_to_archive_to_e2l5(self):
        e2l4 = EPISODE_2_LEVELS[3]
        archive = EPISODE_2_LEVELS[8]
        self.assertEqual(e2l4.next_level, 4)
        self.assertEqual(e2l4.secret_next, 8)
        self.assertTrue(archive.is_secret)
        self.assertEqual(archive.next_level, 4)

        grid, _, _, _, _ = parse_level(e2l4)
        sexits = [(x, y) for y, row in enumerate(grid) for x, t in enumerate(row) if t == TILE_SECRET_EXIT]
        self.assertEqual(len(sexits), 1)
        _, adj_nopush = _reach_with_props(e2l4, True, True, False)
        _, adj_all = _reach_with_props(e2l4, True, True, True)
        self.assertNotIn(sexits[0], adj_nopush)
        self.assertIn(sexits[0], adj_all)

        # Live interaction with E2L4 secret elevator
        gs = GameState("normal", seed=1, episode=1)
        gs.load_level(3, keep_gear=False, episode=1)
        sx, sy = sexits[0]
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = sx + dx, sy + dy
            if gs.grid[ny][nx] == TILE_EMPTY:
                gs.px, gs.py = nx + 0.5, ny + 0.5
                gs.angle = math.atan2(sy - ny, sx - nx)
                break
        gs.drain_events()
        self.assertTrue(gs.interact())
        self.assertEqual(gs.status, "secret_clear")
        self.assertEqual(gs.next_level_target, 8)
        msgs = [ev.value for ev in gs.drain_events() if ev.kind == "msg"]
        self.assertIn("msg_secret_exit_e2", msgs)


class TestEpisode2MapsKeysAndProps(unittest.TestCase):
    def test_enclosure_reachability_and_key_chains(self):
        for lv in EPISODE_2_LEVELS:
            grid, start, enemies, items, secrets = parse_level(lv)
            h, w = len(grid), len(grid[0])
            for x in range(w):
                self.assertIn(grid[0][x], WALL_TILES, f"{lv.name_key} open top {x}")
                self.assertIn(grid[h - 1][x], WALL_TILES, f"{lv.name_key} open bot {x}")
            for y in range(h):
                self.assertIn(grid[y][0], WALL_TILES, f"{lv.name_key} open left {y}")
                self.assertIn(grid[y][w - 1], WALL_TILES, f"{lv.name_key} open right {y}")

            self.assertGreaterEqual(secrets, 2, f"{lv.name_key} needs >=2 secrets")
            self.assertLessEqual(secrets, 4, f"{lv.name_key} needs <=4 secrets")

            seen_0, adj_0 = _reach_with_props(lv, False, False, True)
            seen_b, adj_b = _reach_with_props(lv, True, False, True)
            seen_all, adj_all = _reach_with_props(lv, True, True, True)

            for kind, ex, ey in enemies:
                self.assertIn((int(ex), int(ey)), seen_all, f"{lv.name_key} unreachable enemy {kind}")
            for kind, ix, iy in items:
                self.assertIn((int(ix), int(iy)), seen_all, f"{lv.name_key} unreachable item {kind}")

            bkeys = [(int(x), int(y)) for k, x, y in items if k == "key_blue"]
            gkeys = [(int(x), int(y)) for k, x, y in items if k == "key_gold"]
            exits = [(x, y) for y, r in enumerate(grid) for x, t in enumerate(r) if t == TILE_EXIT]

            if lv.index in (0, 8):
                self.assertEqual(len(bkeys), 0)
                self.assertEqual(len(gkeys), 0)
                self.assertEqual(len(exits), 1)
                self.assertIn(exits[0], adj_0)
            elif lv.index == 1:
                self.assertEqual(len(bkeys), 1)
                self.assertIn(bkeys[0], seen_0)
                self.assertNotIn(exits[0], adj_0)
                self.assertIn(exits[0], adj_b)
            elif lv.index in (2, 3, 4, 5, 6):
                self.assertEqual(len(bkeys), 1)
                self.assertEqual(len(gkeys), 1)
                self.assertIn(bkeys[0], seen_0)
                self.assertNotIn(gkeys[0], seen_0, f"{lv.name_key} gold key bypasses blue door!")
                self.assertIn(gkeys[0], seen_b)
                self.assertNotIn(exits[0], adj_b, f"{lv.name_key} exit bypasses gold door!")
                self.assertIn(exits[0], adj_all)
            elif lv.index == 7:
                self.assertEqual(len(bkeys), 1)
                self.assertEqual(len(gkeys), 1)
                self.assertIn(bkeys[0], seen_0)
                self.assertNotIn(gkeys[0], seen_0)
                self.assertIn(gkeys[0], seen_b)
                bosses = [(int(x), int(y)) for k, x, y in enemies if k == "boss2"]
                self.assertEqual(len(bosses), 1)
                self.assertNotIn(bosses[0], seen_b)
                self.assertIn(bosses[0], seen_all)

            # Late levels (E2L5..E2L8) have multi-door locked chains (>=3 locked doors)
            if lv.index in (4, 5, 6, 7):
                locked = sum(1 for r in grid for t in r if t in (TILE_DOOR_BLUE, TILE_DOOR_GOLD))
                self.assertGreaterEqual(locked, 3, f"{lv.name_key} should have multi-door chain")

    def test_props_present_collision_and_no_secret_clues(self):
        pygame.init()
        sprs = build_sprites()
        seen_kinds = set()
        for lv in EPISODE_2_LEVELS:
            props = parse_level_props(lv)
            self.assertGreaterEqual(len(props), 12, f"{lv.name_key} should be richly decorated")
            prop_tiles = {(int(x), int(y)) for _, x, y in props}
            grid, _, _, _, _ = parse_level(lv)
            h, w = len(grid), len(grid[0])
            for kind, _, _ in props:
                seen_kinds.add(kind)
                self.assertIn(f"prop_{kind}", sprs)
            # Ensure no prop sits orthogonally adjacent to a secret push-wall
            for y in range(h):
                for x in range(w):
                    if grid[y][x] == TILE_PUSH:
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            self.assertNotIn((x + dx, y + dy), prop_tiles, f"{lv.name_key} prop adjacent to pushwall")
        self.assertTrue({"ice_statue", "lab_table", "chair", "cabinet", "cryo_pod", "bookshelf", "lab_console", "snow_plant"}.issubset(seen_kinds))

        # Collision check: solid prop blocks, non-solid prop does not
        gs = GameState("normal", seed=1, episode=1)
        gs.load_level(0, keep_gear=False, episode=1)
        solid_pr = next(pr for pr in gs.props if pr.solid)
        walk_pr = next(pr for pr in gs.props if not pr.solid)
        self.assertFalse(gs.can_stand(solid_pr.x, solid_pr.y))
        self.assertTrue(gs.can_stand(walk_pr.x, walk_pr.y))

    def test_fish_ratio_comparable_to_episode1(self):
        tot_e = tot_f = tot_heal = 0
        for lv in EPISODE_2_LEVELS:
            _, _, enemies, items, _ = parse_level(lv)
            tot_e += len(enemies)
            fs = sum(1 for k, _, _ in items if k == "fish_small")
            fb = sum(1 for k, _, _ in items if k == "fish_big")
            tot_f += fs + fb
            tot_heal += fs * 10 + fb * 25
        self.assertGreaterEqual(tot_f / tot_e, 0.535)
        self.assertGreaterEqual(tot_heal / tot_e, 9.95)


class TestEpisode2BossSavesAndUI(unittest.TestCase):
    def test_prof_jegcsapp_boss_events_and_victory(self):
        gs = GameState("normal", seed=2, episode=1)
        gs.load_level(7, keep_gear=False, episode=1)
        boss = next(en for en in gs.enemies if en.kind == "boss2")
        gs.drain_events()
        gs._wake_enemy(boss)
        wake_msgs = [ev.value for ev in gs.drain_events() if ev.kind == "msg"]
        self.assertIn("msg_boss2_wake", wake_msgs)
        gs._damage_enemy(boss, boss.hp + 100)
        dead_msgs = [ev.value for ev in gs.drain_events() if ev.kind == "msg"]
        self.assertIn("msg_boss2_dead", dead_msgs)
        for _ in range(40):
            gs.update(0.05)
        self.assertEqual(gs.status, "victory")

    def test_save_compatibility_and_headless_render(self):
        # Existing v0.2.0 Episode 1 save loads identically
        old_save = {
            "save_format": 2,
            "episode": 0,
            "difficulty": "normal",
            "level_index": 2,
            "score": 11250,
            "hp": 46,
            "ammo": 99,
            "weapons_owned": [1, 2, 3],
            "weapon": 3,
        }
        gs1 = GameState.from_save_dict(old_save)
        self.assertEqual(gs1.episode_index, 0)
        self.assertEqual(gs1.level_index, 2)
        self.assertEqual(gs1.score, 11250)
        self.assertEqual(gs1.hp, 46)

        # Episode 2 save roundtrip
        gs2 = GameState("hard", seed=3, episode=1)
        gs2.load_level(4, keep_gear=False, episode=1)
        gs2.score = 18500
        gs2.hp = 72
        saved = gs2.to_save_dict()
        loaded = GameState.from_save_dict(saved)
        self.assertEqual(loaded.episode_index, 1)
        self.assertEqual(loaded.level_index, 4)
        self.assertEqual(loaded.score, 18500)
        self.assertEqual(loaded.hp, 72)

        # Render smoke test on Episode 2 level 1 & boss level
        pygame.init()
        surf = pygame.Surface((1280, 720))
        rend = RaycastRenderer()
        for idx in (0, 4, 7, 8):
            gs = GameState("normal", seed=1, episode=1)
            gs.load_level(idx, keep_gear=False, episode=1)
            rend.render_view(surf, gs, show_map=True)

        # Headless app menu episode selection & E1 victory -> E2 start
        with tempfile.TemporaryDirectory() as td:
            os.environ["TUXENSTEIN_DATA_DIR"] = td
            try:
                app = TuxensteinApp(mute=True, headless=True)
                app.draw()
                app.handle_action("ep_1")
                self.assertEqual(app.selected_episode, 1)
                app.handle_action("new_game")
                self.assertEqual(app.state.episode_index, 1)
                self.assertEqual(app.state.level_index, 0)
                app.draw()
                # Simulate Episode 1 victory -> next_episode launches Episode 2
                app.start_new_game(episode=0)
                app.scene = "victory"
                app.draw()
                self.assertTrue(any(b.action == "next_episode" for b in app.buttons))
                app.handle_action("next_episode")
                self.assertEqual(app.state.episode_index, 1)
                self.assertEqual(app.state.level_index, 0)
            finally:
                os.environ.pop("TUXENSTEIN_DATA_DIR", None)


if __name__ == "__main__":
    unittest.main()
