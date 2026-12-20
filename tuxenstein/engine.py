"""Pure game logic for Tuxenstein: player, weapons, doors, push-walls, AI, pickups."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .levels import (
    DOOR_TILES,
    EPISODES,
    LEVELS,
    get_episode,
    SOLID_TILES,
    TILE_DOOR,
    TILE_DOOR_BLUE,
    TILE_DOOR_GOLD,
    TILE_EMPTY,
    TILE_EXIT,
    TILE_ICE,
    TILE_PUSH,
    TILE_SECRET_EXIT,
    PROP_DEFS,
    parse_level,
    parse_level_props,
    pushwall_disguise_tile,
)

# Weapons: 1=icicle, 2=snowball, 3=rifle, 4=spreader
WEAPON_DEFS = {
    1: {"id": 1, "name_key": "w_icicle", "ammo_cost": 0, "cooldown": 0.34, "damage": 28, "range": 1.55, "pellets": 1, "spread": 0.0, "auto": False, "silent": True, "sfx": "icicle"},
    2: {"id": 2, "name_key": "w_snowball", "ammo_cost": 1, "cooldown": 0.36, "damage": 24, "range": 16.0, "pellets": 1, "spread": 0.02, "auto": False, "silent": False, "sfx": "snowball"},
    3: {"id": 3, "name_key": "w_rifle", "ammo_cost": 1, "cooldown": 0.14, "damage": 19, "range": 18.0, "pellets": 1, "spread": 0.035, "auto": True, "silent": False, "sfx": "rifle"},
    4: {"id": 4, "name_key": "w_spreader", "ammo_cost": 2, "cooldown": 0.24, "damage": 16, "range": 14.0, "pellets": 3, "spread": 0.11, "auto": True, "silent": False, "sfx": "spreader"},
}

ENEMY_DEFS = {
    "researcher": {"hp": 45, "speed": 2.35, "fire_cd": 0.95, "damage": 8, "accuracy": 0.52, "score": 150, "drop": "snow_small", "boss": False},
    "guard":      {"hp": 75, "speed": 2.80, "fire_cd": 0.72, "damage": 11, "accuracy": 0.62, "score": 300, "drop": "snow_small", "boss": False},
    "elite":      {"hp": 120, "speed": 3.20, "fire_cd": 0.54, "damage": 14, "accuracy": 0.72, "score": 500, "drop": "snow_big", "boss": False},
    "boss":       {"hp": 450, "speed": 2.45, "fire_cd": 0.48, "damage": 16, "accuracy": 0.78, "score": 5000, "drop": None, "boss": True},
    "boss2":      {"hp": 520, "speed": 2.55, "fire_cd": 0.46, "damage": 16, "accuracy": 0.80, "score": 6000, "drop": None, "boss": True},
    "boss3":      {"hp": 600, "speed": 2.65, "fire_cd": 0.44, "damage": 17, "accuracy": 0.82, "score": 7500, "drop": None, "boss": True},
}

DIFF_SCALES = {
    "easy":   {"enemy_dmg": 1.05, "enemy_hp": 1.00, "start_ammo": 20, "speed": 1.00, "fire_cd": 1.00, "accuracy": 1.00},
    "normal": {"enemy_dmg": 1.42, "enemy_hp": 1.18, "start_ammo": 14, "speed": 1.12, "fire_cd": 0.76, "accuracy": 1.10},
    "hard":   {"enemy_dmg": 1.85, "enemy_hp": 1.38, "start_ammo": 10, "speed": 1.26, "fire_cd": 0.58, "accuracy": 1.22},
}


@dataclass
class DoorState:
    x: int
    y: int
    tile: int
    open_amount: float = 0.0   # 0.0 = closed, 1.0 = open
    state: str = "closed"      # closed | opening | open | closing
    timer: float = 0.0


@dataclass
class PushWallState:
    x: int
    y: int
    dx: int
    dy: int
    steps_left: int
    progress: float = 0.0      # 0..1 within current step
    texture: int = TILE_ICE


@dataclass
class Enemy:
    kind: str
    x: float
    y: float
    hp: int
    max_hp: int
    state: str = "idle"        # idle | chase | attack | hurt | dead
    timer: float = 0.0
    attack_cd: float = 0.8
    anim_t: float = 0.0
    alerted: bool = False


@dataclass
class Item:
    kind: str
    x: float
    y: float
    collected: bool = False


@dataclass
class Prop:
    kind: str
    x: float
    y: float
    solid: bool = True
    radius: float = 0.30


@dataclass
class GameEvent:
    kind: str          # "sfx" | "msg" | "flash" | "level_clear" | "secret_clear" | "victory" | "gameover"
    value: str = ""
    extra: dict = field(default_factory=dict)


class GameState:
    def __init__(self, difficulty: str = "normal", seed: int | None = None, episode: int = 0):
        self.difficulty = difficulty if difficulty in DIFF_SCALES else "normal"
        self.rng = random.Random(seed)
        self.episode_index = episode if 0 <= episode < len(EPISODES) else 0
        self.level_index = 0
        self.score = 0
        self.hp = 100
        self.max_hp = 100
        self.god_mode = False
        self.ammo = DIFF_SCALES[self.difficulty]["start_ammo"]
        self.max_ammo = 99
        self.weapons_owned: set[int] = {1, 2}
        self.weapon: int = 2
        self.weapon_cd: float = 0.0
        self.weapon_anim: float = 0.0
        self.muzzle_flash: float = 0.0

        self.px = 1.5
        self.py = 1.5
        self.angle = 0.0
        self.bob_phase = 0.0

        self.keys_owned: set[str] = set()   # "blue", "gold"
        self.grid: list[list[int]] = []
        self.w = 0
        self.h = 0
        self.doors: dict[tuple[int, int], DoorState] = {}
        self.pushwalls: list[PushWallState] = []
        self.enemies: list[Enemy] = []
        self.items: list[Item] = []
        self.props: list[Prop] = []
        self.explored: set[tuple[int, int]] = set()

        # Level stats
        self.kills = 0
        self.kills_total = 0
        self.secrets_found = 0
        self.secrets_total = 0
        self.treasures_found = 0
        self.treasures_total = 0

        self.status = "playing"   # playing | level_clear | secret_clear | victory | gameover
        self.next_level_target: int | None = None
        self.events: list[GameEvent] = []
        self.boss_dead_timer: float = 0.0

        self.load_level(0, keep_gear=False)

    # ------------------------------------------------------------ level setup
    def load_level(self, index: int, keep_gear: bool = True, episode: int | None = None) -> None:
        if episode is not None:
            self.episode_index = episode if 0 <= episode < len(EPISODES) else 0
        ep = get_episode(self.episode_index)
        self.level_index = index if 0 <= index < len(ep.levels) else 0
        ldef = ep.levels[self.level_index]
        grid, start, raw_enemies, raw_items, secrets_total = parse_level(ldef)
        self.grid = grid
        self.h = len(grid)
        self.w = len(grid[0])
        self.px, self.py = start
        self.angle = ldef.start_angle
        self.keys_owned = set()
        self.doors = {}
        self.pushwalls = []
        self.push_disguise: dict[tuple[int, int], int] = {}
        self.explored = set()
        self.status = "playing"
        self.next_level_target = ldef.next_level
        self.boss_dead_timer = 0.0

        for y in range(self.h):
            for x in range(self.w):
                t = self.grid[y][x]
                if t in DOOR_TILES:
                    self.doors[(x, y)] = DoorState(x=x, y=y, tile=t)
                elif t == TILE_PUSH:
                    self.push_disguise[(x, y)] = pushwall_disguise_tile(self.grid, x, y)

        diff = DIFF_SCALES[self.difficulty]
        hp_scale = diff["enemy_hp"]
        cd_scale = diff["fire_cd"]
        self.enemies = []
        for kind, ex, ey in raw_enemies:
            ed = ENEMY_DEFS[kind]
            ehp = max(15, int(round(ed["hp"] * hp_scale)))
            self.enemies.append(Enemy(kind=kind, x=ex, y=ey, hp=ehp, max_hp=ehp, attack_cd=ed["fire_cd"] * cd_scale * 0.55))

        self.items = [Item(kind=k, x=ix, y=iy) for k, ix, iy in raw_items]
        raw_props = parse_level_props(ldef)
        self.props = [
            Prop(kind=k, x=px, y=py, solid=PROP_DEFS[k]["solid"], radius=PROP_DEFS[k]["radius"])
            for k, px, py in raw_props
        ]
        self.kills = 0
        self.kills_total = len(self.enemies)
        self.secrets_found = 0
        self.secrets_total = secrets_total
        self.treasures_found = 0
        self.treasures_total = sum(1 for it in self.items if it.kind.startswith("treasure_"))

        if not keep_gear:
            self.score = 0
            self.hp = self.max_hp
            self.ammo = DIFF_SCALES[self.difficulty]["start_ammo"]
            self.weapons_owned = {1, 2}
            self.weapon = 2
        else:
            # Ensure player starts a new floor with at least 40 HP and 8 ammo if very low
            self.hp = max(self.hp, 40)
            self.ammo = max(self.ammo, 8)

        self._mark_explored()

    @property
    def episode_def(self):
        return get_episode(self.episode_index)

    @property
    def level_def(self):
        return self.episode_def.levels[self.level_index]

    def drain_events(self) -> list[GameEvent]:
        out = self.events
        self.events = []
        return out

    def _emit(self, kind: str, value: str = "", **extra) -> None:
        self.events.append(GameEvent(kind=kind, value=value, extra=extra))

    # ------------------------------------------------------------ collision & LOS
    def is_blocking(self, tx: int, ty: int) -> bool:
        if tx < 0 or ty < 0 or tx >= self.w or ty >= self.h:
            return True
        t = self.grid[ty][tx]
        if t in SOLID_TILES:
            return True
        if t in DOOR_TILES:
            d = self.doors.get((tx, ty))
            return d is None or d.open_amount < 0.72
        return False

    def _door_occupied(self, dx: int, dy: int, margin: float = 0.28) -> bool:
        """True if player or any live enemy overlaps or hugs door tile (dx, dy)."""
        if (dx - margin) < self.px < (dx + 1.0 + margin) and (dy - margin) < self.py < (dy + 1.0 + margin):
            return True
        for en in self.enemies:
            if en.state != "dead":
                if (dx - margin) < en.x < (dx + 1.0 + margin) and (dy - margin) < en.y < (dy + 1.0 + margin):
                    return True
        return False

    def _blocking_doors_at(self, x: float, y: float, radius: float = 0.24) -> set[tuple[int, int]]:
        hits: set[tuple[int, int]] = set()
        for ox in (-radius, radius):
            for oy in (-radius, radius):
                tx, ty = int(x + ox), int(y + oy)
                if 0 <= tx < self.w and 0 <= ty < self.h and self.grid[ty][tx] in DOOR_TILES:
                    if self.is_blocking(tx, ty):
                        hits.add((tx, ty))
        return hits

    def _can_stand_allowing(self, x: float, y: float, radius: float = 0.24, allow_doors: set[tuple[int, int]] | None = None) -> bool:
        for ox in (-radius, radius):
            for oy in (-radius, radius):
                tx, ty = int(x + ox), int(y + oy)
                if allow_doors and (tx, ty) in allow_doors:
                    continue
                if self.is_blocking(tx, ty):
                    return False
        for pr in self.props:
            if pr.solid:
                min_d = radius + pr.radius
                dx = x - pr.x
                dy = y - pr.y
                if dx * dx + dy * dy < min_d * min_d:
                    return False
        return True

    def can_stand(self, x: float, y: float, radius: float = 0.24) -> bool:
        return self._can_stand_allowing(x, y, radius=radius)

    def has_line_of_sight(self, x0: float, y0: float, x1: float, y1: float) -> bool:
        dx = x1 - x0
        dy = y1 - y0
        dist = math.hypot(dx, dy)
        if dist < 1e-4:
            return True
        steps = max(1, int(dist * 10))
        sx = dx / steps
        sy = dy / steps
        cx, cy = x0, y0
        for _ in range(steps - 1):
            cx += sx
            cy += sy
            if self.is_blocking(int(cx), int(cy)):
                return False
        return True

    def _mark_explored(self) -> None:
        px, py = int(self.px), int(self.py)
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                nx, ny = px + dx, py + dy
                if 0 <= nx < self.w and 0 <= ny < self.h:
                    self.explored.add((nx, ny))

    # ------------------------------------------------------------ player controls
    def move_player(self, forward: float, strafe: float, turn: float, dt: float, sprint: bool = False) -> None:
        if self.status != "playing":
            return
        self.angle = (self.angle + turn * dt) % (2.0 * math.pi)
        speed = (4.6 if sprint else 3.2) * dt
        cos_a = math.cos(self.angle)
        sin_a = math.sin(self.angle)
        mx = (cos_a * forward - sin_a * strafe) * speed
        my = (sin_a * forward + cos_a * strafe) * speed
        # Normalize diagonal speed
        mag = math.hypot(mx, my)
        if mag > speed and mag > 1e-6:
            mx = mx / mag * speed
            my = my / mag * speed

        # If player somehow already overlaps a closed door tile, allow stepping out
        # without entering any solid wall or new closed door so they can never be trapped.
        allow_doors = self._blocking_doors_at(self.px, self.py) if not self.can_stand(self.px, self.py) else None
        moved = False
        if self._can_stand_allowing(self.px + mx, self.py, allow_doors=allow_doors):
            self.px += mx
            moved = moved or abs(mx) > 1e-5
        if self._can_stand_allowing(self.px, self.py + my, allow_doors=allow_doors):
            self.py += my
            moved = moved or abs(my) > 1e-5
        if moved:
            self.bob_phase += dt * (11.0 if sprint else 8.0)
            self._mark_explored()
            self._collect_pickups()

    def select_weapon(self, w_id: int) -> bool:
        if w_id in self.weapons_owned:
            if w_id != 1 and self.ammo <= 0:
                return False
            self.weapon = w_id
            return True
        return False

    def cycle_weapon(self, delta: int) -> None:
        avail = sorted(w for w in self.weapons_owned if w == 1 or self.ammo > 0)
        if not avail:
            return
        idx = avail.index(self.weapon) if self.weapon in avail else 0
        self.weapon = avail[(idx + delta) % len(avail)]

    def interact(self) -> bool:
        """Open door, push secret wall, or activate elevator switch in front of player."""
        if self.status != "playing":
            return False
        cos_a = math.cos(self.angle)
        sin_a = math.sin(self.angle)
        # Check 0.7 to 1.25 tiles ahead
        checked = set()
        for dist in (0.65, 0.95, 1.25):
            tx = int(self.px + cos_a * dist)
            ty = int(self.py + sin_a * dist)
            if (tx, ty) in checked or tx < 0 or ty < 0 or tx >= self.w or ty >= self.h:
                continue
            checked.add((tx, ty))
            tile = self.grid[ty][tx]

            if tile in DOOR_TILES:
                if tile == TILE_DOOR_BLUE and "blue" not in self.keys_owned:
                    self._emit("sfx", "locked")
                    self._emit("msg", "msg_need_blue")
                    return False
                if tile == TILE_DOOR_GOLD and "gold" not in self.keys_owned:
                    self._emit("sfx", "locked")
                    self._emit("msg", "msg_need_gold")
                    return False
                d = self.doors[(tx, ty)]
                if d.state in ("closed", "closing"):
                    d.state = "opening"
                    self._emit("sfx", "door")
                    return True
                elif d.state == "open":
                    if self._door_occupied(tx, ty):
                        return False
                    d.state = "closing"
                    self._emit("sfx", "door_close")
                    return True

            if tile == TILE_PUSH:
                # Determine cardinal push direction from player to wall
                ddx = (tx + 0.5) - self.px
                ddy = (ty + 0.5) - self.py
                if abs(ddx) >= abs(ddy):
                    pdir = (1 if ddx > 0 else -1, 0)
                else:
                    pdir = (0, 1 if ddy > 0 else -1)
                nx1, ny1 = tx + pdir[0], ty + pdir[1]
                if 0 <= nx1 < self.w and 0 <= ny1 < self.h and self.grid[ny1][nx1] == TILE_EMPTY:
                    nx2, ny2 = tx + 2 * pdir[0], ty + 2 * pdir[1]
                    steps = 2 if (0 <= nx2 < self.w and 0 <= ny2 < self.h and self.grid[ny2][nx2] == TILE_EMPTY) else 1
                    self.grid[ty][tx] = TILE_EMPTY
                    tex = self.push_disguise.pop((tx, ty), TILE_ICE)
                    self.pushwalls.append(PushWallState(x=tx, y=ty, dx=pdir[0], dy=pdir[1], steps_left=steps, texture=tex))
                    self.secrets_found += 1
                    self.score += 500
                    self._emit("sfx", "secret")
                    self._emit("msg", "msg_secret")
                    return True

            if tile == TILE_EXIT:
                self._emit("sfx", "elevator")
                self.status = "level_clear"
                self.next_level_target = self.level_def.next_level
                self._emit("level_clear")
                return True

            if tile == TILE_SECRET_EXIT:
                self._emit("sfx", "elevator")
                self._emit("msg", self.episode_def.secret_exit_key)
                self.status = "secret_clear"
                self.next_level_target = self.level_def.secret_next
                self._emit("secret_clear")
                return True

        return False

    def fire_weapon(self) -> bool:
        if self.status != "playing" or self.weapon_cd > 0.0:
            return False
        wdef = WEAPON_DEFS[self.weapon]
        cost = wdef["ammo_cost"]
        if cost > 0 and self.ammo < cost:
            # Auto-fallback to snowball or icicle
            if self.ammo >= 1 and 2 in self.weapons_owned:
                self.weapon = 2
                wdef = WEAPON_DEFS[2]
                cost = wdef["ammo_cost"]
            else:
                self.weapon = 1
                wdef = WEAPON_DEFS[1]
                cost = 0

        self.ammo = max(0, self.ammo - cost)
        self.weapon_cd = wdef["cooldown"]
        self.weapon_anim = 1.0
        if not wdef["silent"]:
            self.muzzle_flash = 0.08
            self._alert_nearby_enemies(9.5)
        self._emit("sfx", wdef["sfx"])

        # Resolve hitscan pellets
        for _ in range(wdef["pellets"]):
            ang = self.angle + self.rng.uniform(-wdef["spread"], wdef["spread"])
            self._cast_player_shot(ang, wdef["range"], wdef["damage"])

        if self.ammo == 0 and self.weapon != 1:
            self.weapon = 1
        return True

    def _cast_player_shot(self, angle: float, max_range: float, damage: int) -> None:
        # Find closest alive enemy aligned with shot angle and unobstructed
        best_enemy: Enemy | None = None
        best_dist = max_range
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)

        for en in self.enemies:
            if en.state == "dead":
                continue
            dx = en.x - self.px
            dy = en.y - self.py
            dist = math.hypot(dx, dy)
            if dist > best_dist or dist < 0.05:
                continue
            # Perpendicular distance to ray
            proj = dx * cos_a + dy * sin_a
            if proj <= 0.0:
                continue
            perp = abs(-dx * sin_a + dy * cos_a)
            hit_radius = 0.44 if ENEMY_DEFS[en.kind]["boss"] else 0.34
            if perp <= hit_radius and self.has_line_of_sight(self.px, self.py, en.x, en.y):
                best_dist = dist
                best_enemy = en

        if best_enemy is not None:
            self._damage_enemy(best_enemy, damage)

    def _damage_enemy(self, en: Enemy, damage: int) -> None:
        if en.state == "dead":
            return
        en.hp -= damage
        en.alerted = True
        if en.hp <= 0:
            en.hp = 0
            en.state = "dead"
            en.timer = 0.0
            self.kills += 1
            ed = ENEMY_DEFS[en.kind]
            self.score += ed["score"]
            drop = ed["drop"]
            if drop:
                self.items.append(Item(kind=drop, x=en.x, y=en.y))
            if ed["boss"]:
                self._emit("sfx", "boss_die")
                self._emit("msg", self.episode_def.boss_dead_key)
                self.boss_dead_timer = 1.6
            else:
                self._emit("sfx", "enemy_die")
        else:
            en.state = "hurt"
            en.timer = 0.18

    def _alert_nearby_enemies(self, radius: float) -> None:
        for en in self.enemies:
            if en.state == "dead" or en.alerted:
                continue
            if math.hypot(en.x - self.px, en.y - self.py) <= radius:
                if self.has_line_of_sight(self.px, self.py, en.x, en.y):
                    self._wake_enemy(en)

    def _wake_enemy(self, en: Enemy) -> None:
        if en.alerted:
            return
        en.alerted = True
        en.state = "chase"
        if ENEMY_DEFS[en.kind]["boss"]:
            self._emit("sfx", "boss_alert")
            self._emit("msg", self.episode_def.boss_wake_key)
        else:
            self._emit("sfx", "enemy_alert")

    # ------------------------------------------------------------ pickups
    def _collect_pickups(self) -> None:
        for it in self.items:
            if it.collected:
                continue
            if math.hypot(it.x - self.px, it.y - self.py) > 0.58:
                continue

            if it.kind == "fish_small":
                if self.hp >= self.max_hp:
                    continue
                gain = min(10, self.max_hp - self.hp)
                self.hp += gain
                it.collected = True
                self._emit("sfx", "pickup_fish")
                self._emit("flash", "good")
                self._emit("msg", "msg_got_fish", n=gain)
            elif it.kind == "fish_big":
                if self.hp >= self.max_hp:
                    continue
                gain = min(25, self.max_hp - self.hp)
                self.hp += gain
                it.collected = True
                self._emit("sfx", "pickup_fish")
                self._emit("flash", "good")
                self._emit("msg", "msg_got_fish", n=gain)
            elif it.kind == "snow_small":
                if self.ammo >= self.max_ammo:
                    continue
                gain = min(8, self.max_ammo - self.ammo)
                self.ammo += gain
                it.collected = True
                self._emit("sfx", "pickup_snow")
                self._emit("flash", "pickup")
                self._emit("msg", "msg_got_snow", n=gain)
            elif it.kind == "snow_big":
                if self.ammo >= self.max_ammo:
                    continue
                gain = min(20, self.max_ammo - self.ammo)
                self.ammo += gain
                it.collected = True
                self._emit("sfx", "pickup_snow")
                self._emit("flash", "pickup")
                self._emit("msg", "msg_got_snow", n=gain)
            elif it.kind == "weapon_rifle":
                self.weapons_owned.add(3)
                self.weapon = 3
                self.ammo = min(self.max_ammo, self.ammo + 10)
                it.collected = True
                self._emit("sfx", "pickup_weapon")
                self._emit("flash", "pickup")
                self._emit("msg", "msg_got_rifle")
            elif it.kind == "weapon_spreader":
                self.weapons_owned.add(4)
                self.weapon = 4
                self.ammo = min(self.max_ammo, self.ammo + 16)
                it.collected = True
                self._emit("sfx", "pickup_weapon")
                self._emit("flash", "pickup")
                self._emit("msg", "msg_got_spreader")
            elif it.kind == "key_blue":
                self.keys_owned.add("blue")
                it.collected = True
                self._emit("sfx", "pickup_key")
                self._emit("flash", "pickup")
                self._emit("msg", "msg_got_blue")
            elif it.kind == "key_gold":
                self.keys_owned.add("gold")
                it.collected = True
                self._emit("sfx", "pickup_key")
                self._emit("flash", "pickup")
                self._emit("msg", "msg_got_gold")
            elif it.kind == "treasure_crystal":
                self.score += 250
                self.treasures_found += 1
                it.collected = True
                self._emit("sfx", "pickup_treasure")
                self._emit("flash", "gold")
                self._emit("msg", "msg_got_treasure", n=250)
            elif it.kind == "treasure_trophy":
                self.score += 1000
                self.treasures_found += 1
                it.collected = True
                self._emit("sfx", "pickup_treasure")
                self._emit("flash", "gold")
                self._emit("msg", "msg_got_treasure", n=1000)

    # ------------------------------------------------------------ per-frame update
    def update(self, dt: float) -> None:
        if self.status != "playing":
            return
        dt = min(dt, 0.08)
        self.weapon_cd = max(0.0, self.weapon_cd - dt)
        self.weapon_anim = max(0.0, self.weapon_anim - dt * 3.8)
        self.muzzle_flash = max(0.0, self.muzzle_flash - dt)

        # Boss victory delay
        if self.boss_dead_timer > 0.0:
            self.boss_dead_timer -= dt
            if self.boss_dead_timer <= 0.0:
                self.status = "victory"
                self._emit("sfx", "victory")
                self._emit("victory")
                return

        self._update_doors(dt)
        self._update_pushwalls(dt)
        self._update_enemies(dt)

    def _update_doors(self, dt: float) -> None:
        for (dx, dy), d in self.doors.items():
            if d.state == "opening":
                d.open_amount = min(1.0, d.open_amount + dt * 1.8)
                if d.open_amount >= 1.0:
                    d.state = "open"
                    d.timer = 4.2
            elif d.state == "open":
                d.timer -= dt
                if d.timer <= 0.0:
                    # Wait to close while player or any live enemy occupies or hugs the doorway
                    if self._door_occupied(dx, dy):
                        d.timer = 0.25
                    else:
                        d.state = "closing"
                        self._emit("sfx", "door_close")
            elif d.state == "closing":
                # Re-open immediately if player or an enemy enters the doorway
                if self._door_occupied(dx, dy):
                    d.state = "opening"
                    self._emit("sfx", "door")
                    continue
                d.open_amount = max(0.0, d.open_amount - dt * 1.6)
                if d.open_amount <= 0.0:
                    d.state = "closed"

    def _pushwall_player_overlaps(self, pw, margin: float = 0.28) -> bool:
        """True if the player's body (radius 0.24, plus slack) overlaps push-wall tile."""
        return (pw.x - margin) < self.px < (pw.x + 1.0 + margin) and (pw.y - margin) < self.py < (pw.y + 1.0 + margin)

    def _update_pushwalls(self, dt: float) -> None:
        still_moving = []
        for pw in self.pushwalls:
            if pw.steps_left > 0:
                pw.progress += dt * 1.35
                if pw.progress >= 1.0:
                    pw.x += pw.dx
                    pw.y += pw.dy
                    pw.steps_left -= 1
                    pw.progress = 0.0
            if pw.steps_left <= 0:
                # Arrived: stay put (never advance further) while the player overlaps the tile,
                # so the wall never turns solid on top of the player.
                pw.progress = 0.0
                if self._pushwall_player_overlaps(pw):
                    still_moving.append(pw)
                    continue
                # Settle as solid wall only if no item/enemy occupies that tile
                occupied = any(
                    (not it.collected and int(it.x) == pw.x and int(it.y) == pw.y)
                    for it in self.items
                ) or any(
                    (en.state != "dead" and int(en.x) == pw.x and int(en.y) == pw.y)
                    for en in self.enemies
                )
                if not occupied and 0 <= pw.x < self.w and 0 <= pw.y < self.h:
                    self.grid[pw.y][pw.x] = pw.texture
                continue
            still_moving.append(pw)
        self.pushwalls = still_moving

    def _update_enemies(self, dt: float) -> None:
        dmg_scale = DIFF_SCALES[self.difficulty]["enemy_dmg"]
        for en in self.enemies:
            if en.state == "dead":
                continue
            en.anim_t += dt
            dx = self.px - en.x
            dy = self.py - en.y
            dist = math.hypot(dx, dy)
            can_see = dist < 11.5 and self.has_line_of_sight(en.x, en.y, self.px, self.py)

            if not en.alerted:
                if can_see and dist < 8.5:
                    self._wake_enemy(en)
                continue

            if en.state == "hurt":
                en.timer -= dt
                if en.timer <= 0.0:
                    en.state = "chase"
                continue

            ed = ENEMY_DEFS[en.kind]
            diff = DIFF_SCALES[self.difficulty]
            en.attack_cd -= dt

            if can_see and dist < 9.0 and en.attack_cd <= 0.0:
                # Shoot at player!
                en.state = "attack"
                en.timer = 0.28
                en.attack_cd = ed["fire_cd"] * diff["fire_cd"] * self.rng.uniform(0.85, 1.25)
                self._emit("sfx", "enemy_shot")
                # Distance-scaled hit chance
                hit_prob = min(0.95, max(0.16, ed["accuracy"] * diff["accuracy"] - dist * 0.035))
                if self.rng.random() < hit_prob:
                    dmg = max(2, int(round(ed["damage"] * dmg_scale * self.rng.uniform(0.8, 1.2))))
                    self._damage_player(dmg)
                continue

            if en.state == "attack":
                en.timer -= dt
                if en.timer <= 0.0:
                    en.state = "chase"
                continue

            # Chase player if not too close
            if dist > 1.35:
                step = ed["speed"] * diff["speed"] * dt
                vx = (dx / max(dist, 1e-4)) * step
                vy = (dy / max(dist, 1e-4)) * step
                # Open unlocked doors if bumping into them
                nx_tile = int(en.x + vx * 3.0)
                ny_tile = int(en.y + vy * 3.0)
                if (nx_tile, ny_tile) in self.doors:
                    d = self.doors[(nx_tile, ny_tile)]
                    if d.tile == TILE_DOOR and d.state == "closed":
                        d.state = "opening"
                        self._emit("sfx", "door")
                if self.can_stand(en.x + vx, en.y, radius=0.22):
                    en.x += vx
                if self.can_stand(en.x, en.y + vy, radius=0.22):
                    en.y += vy

    def _damage_player(self, dmg: int) -> None:
        if self.status != "playing":
            return
        if getattr(self, "god_mode", False):
            return
        self.hp = max(0, self.hp - dmg)
        self._emit("sfx", "player_hurt")
        self._emit("flash", "hurt")
        if self.hp <= 0:
            self.status = "gameover"
            self._emit("sfx", "defeat")
            self._emit("gameover")

    # ------------------------------------------------------------ serialization
    def to_save_dict(self) -> dict:
        return {
            "save_format": 2,
            "episode": self.episode_index,
            "difficulty": self.difficulty,
            "level_index": self.level_index,
            "score": self.score,
            "hp": self.hp,
            "ammo": self.ammo,
            "weapons_owned": sorted(self.weapons_owned),
            "weapon": self.weapon,
        }

    @classmethod
    def from_save_dict(cls, data: dict) -> "GameState":
        gs = cls(difficulty=data.get("difficulty", "normal"))
        gs.score = int(data.get("score", 0))
        gs.hp = max(40, min(100, int(data.get("hp", 100))))
        gs.ammo = max(8, min(99, int(data.get("ammo", 20))))
        owned = set(int(w) for w in data.get("weapons_owned", [1, 2]) if int(w) in WEAPON_DEFS)
        owned.update({1, 2})
        gs.weapons_owned = owned
        w = int(data.get("weapon", 2))
        gs.weapon = w if w in owned else 2
        ep_idx = int(data.get("episode", 0))
        if not (0 <= ep_idx < len(EPISODES)):
            ep_idx = 0
        idx = int(data.get("level_index", 0))
        # Migrate v0.1.x saves (5 levels: 0..2 main, 3 boss, 4 secret) to Episode 1 (9 levels)
        if int(data.get("save_format", 1)) < 2 and ep_idx == 0:
            idx = {0: 0, 1: 1, 2: 2, 3: 7, 4: 8}.get(idx, 0)
        ep = get_episode(ep_idx)
        if not (0 <= idx < len(ep.levels)):
            idx = 0
        gs.load_level(idx, keep_gear=True, episode=ep_idx)
        return gs
