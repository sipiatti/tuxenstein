#!/usr/bin/env python3
"""Headless balance simulation for Tuxenstein.

A simple bot walks each floor toward the exit, opens doors, picks fights with
visible enemies, and records damage taken, deaths and clears.
Not a perfect player: it does not strafe-dodge and does not hunt secret rooms.
"""
from __future__ import annotations

import math
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tuxenstein.engine import GameState
from tuxenstein.levels import DOOR_TILES, LEVELS, TILE_EMPTY, TILE_EXIT, TILE_PUSH, TILE_SECRET_EXIT


def passable(gs: GameState, x: int, y: int) -> bool:
    if x < 0 or y < 0 or x >= gs.w or y >= gs.h:
        return False
    t = gs.grid[y][x]
    return t == TILE_EMPTY or t in DOOR_TILES or t == TILE_PUSH


def bfs_next(gs: GameState, goal_tiles: set[tuple[int, int]]):
    start = (int(gs.px), int(gs.py))
    q = deque([start])
    prev = {start: None}
    found = None
    while q:
        cur = q.popleft()
        if cur in goal_tiles and cur != start:
            found = cur
            break
        x, y = cur
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if (nx, ny) not in prev and passable(gs, nx, ny):
                prev[(nx, ny)] = cur
                q.append((nx, ny))
    if found is None:
        return None
    cur = found
    while prev[cur] is not None and prev[cur] != start:
        cur = prev[cur]
    return cur


def exit_tiles(gs: GameState) -> set[tuple[int, int]]:
    goals = set()
    for y in range(gs.h):
        for x in range(gs.w):
            if gs.grid[y][x] in (TILE_EXIT, TILE_SECRET_EXIT):
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if passable(gs, x + dx, y + dy):
                        goals.add((x + dx, y + dy))
    return goals


def angle_diff(a, b):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return d


def play_level(gs: GameState, max_time=180.0):
    dt = 1.0 / 30.0
    t = 0.0
    hp0 = gs.hp
    deaths = 0
    stuck = 0.0
    last = (gs.px, gs.py)
    while t < max_time and gs.status == "playing":
        # nearest visible live enemy
        target = None
        best = 1e9
        for en in gs.enemies:
            if en.state == "dead":
                continue
            d = math.hypot(en.x - gs.px, en.y - gs.py)
            if d < best and gs.has_line_of_sight(gs.px, gs.py, en.x, en.y):
                best = d
                target = en
        turn = 0.0
        fwd = 0.0
        if target is not None and best < 10.0:
            want = math.atan2(target.y - gs.py, target.x - gs.px)
            diff = angle_diff(gs.angle, want)
            turn = max(-3.2, min(3.2, diff * 6.0))
            if abs(diff) < 0.12:
                # choose best owned weapon
                if 4 in gs.weapons_owned and gs.ammo >= 2:
                    gs.select_weapon(4)
                elif 3 in gs.weapons_owned and gs.ammo >= 1:
                    gs.select_weapon(3)
                elif gs.ammo >= 1:
                    gs.select_weapon(2)
                else:
                    gs.select_weapon(1)
                gs.fire_weapon()
            if best > 3.2:
                fwd = 0.7
            elif best < 1.6:
                fwd = -0.4
        else:
            goals = exit_tiles(gs)
            nxt = bfs_next(gs, goals)
            if nxt is None:
                # try to use whatever is ahead
                gs.interact()
                fwd = 0.3
            else:
                tx, ty = nxt[0] + 0.5, nxt[1] + 0.5
                want = math.atan2(ty - gs.py, tx - gs.px)
                diff = angle_diff(gs.angle, want)
                turn = max(-3.2, min(3.2, diff * 6.0))
                if abs(diff) < 0.35:
                    fwd = 1.0
                # open door / use exit if facing it
                gs.interact()
        gs.move_player(fwd, 0.0, turn, dt)
        gs.update(dt)
        t += dt
        if math.hypot(gs.px - last[0], gs.py - last[1]) < 0.002:
            stuck += dt
            if stuck > 0.6:
                gs.interact()
                gs.angle += 0.7
                stuck = 0.0
        else:
            stuck = 0.0
        last = (gs.px, gs.py)
        if gs.status == "gameover":
            deaths = 1
            break
    return {
        "status": gs.status,
        "time": t,
        "hp": gs.hp,
        "damage": max(0, hp0 - gs.hp) if gs.status != "gameover" else hp0,
        "died": gs.status == "gameover",
        "kills": gs.kills,
    }


def run(difficulty: str, seeds=12):
    results = []
    for seed in range(seeds):
        gs = GameState(difficulty, seed=seed)
        level_rows = []
        # play main floors in order; if dead, retry same floor once then count death
        order = [0, 1, 2, 3]
        for idx in order:
            if gs.level_index != idx:
                gs.load_level(idx, keep_gear=True)
            tries = 0
            while True:
                row = play_level(gs)
                row["level"] = idx
                level_rows.append(row)
                if row["died"]:
                    tries += 1
                    if tries >= 3:
                        break
                    gs.load_level(idx, keep_gear=True)
                    gs.hp = 100
                    continue
                break
            if row["died"]:
                break
            if gs.status in ("level_clear", "secret_clear"):
                nxt = gs.next_level_target
                if nxt is None:
                    break
                gs.load_level(nxt, keep_gear=True)
            elif gs.status == "victory":
                break
        results.append(level_rows)
    return results


def summarize(difficulty: str, results):
    runs = len(results)
    cleared = 0
    deaths = 0
    dmg = []
    for rows in results:
        deaths += sum(1 for r in rows if r["died"])
        if rows and rows[-1]["status"] == "victory":
            cleared += 1
        for r in rows:
            if not r["died"]:
                dmg.append(r["damage"])
    avg_dmg = sum(dmg) / len(dmg) if dmg else 0
    print(f"{difficulty:7} runs={runs} episode_cleared={cleared}/{runs} deaths={deaths} avg_damage_per_cleared_floor={avg_dmg:.1f}")
    # per level
    by = {}
    for rows in results:
        for r in rows:
            by.setdefault(r["level"], []).append(r)
    for lv in sorted(by):
        rows = by[lv]
        d = sum(1 for r in rows if r["died"])
        ok = [r for r in rows if not r["died"]]
        avg = sum(r["damage"] for r in ok) / len(ok) if ok else 0
        avg_hp = sum(r["hp"] for r in ok) / len(ok) if ok else 0
        timeout = sum(1 for r in rows if r["status"] == "playing")
        print(f"  floor {lv}: attempts={len(rows)} deaths={d} timeouts={timeout} avg_damage={avg:.1f} avg_hp_left={avg_hp:.1f}")


if __name__ == "__main__":
    for diff in ("easy", "normal", "hard"):
        summarize(diff, run(diff, seeds=8))
