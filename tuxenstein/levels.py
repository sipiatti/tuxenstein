"""Original Antarctic under-ice base levels for Tuxenstein.

Episode structure is prepared for 3 episodes (each 8 normal levels + 1 secret level):
  - Episode 1 ("Szökés a Mélyből"): 9 playable levels (8 normal + secret Fish Vault)
  - Episode 2 ("A Kriolabor"): planned (not yet built)
  - Episode 3 ("Az Antarktiszi Fellegvár"): planned (not yet built)

All maps are 100% original layouts designed for Tuxenstein.
Legend:
  # = Ice brick wall (1)          = = Glacial steel wall (2)
  L = Lab console wall (3)        W = Cryo bulkhead wall (4)
  P = Secret push-wall (5)        X = Exit elevator switch (6)
  Z = Secret elevator switch (7)  D = Sliding door (8)
  B = Blue locked door (9)        G = Gold locked door (10)
  . / space = Empty floor
Entities:
  @ = Player start
  r = Researcher   g = Guard soldier   e = Elite trooper   M = Dr. Frost (Boss)
  f = Small fish (+10 HP)   F = Big fish (+25 HP)
  a = Small snow pile (+8)  A = Big snow pile (+20)
  3 = Ice Rifle             4 = Ice-Cube Spreader
  k = Blue keycard          K = Gold keycard
  t = Ice crystal (+250)    T = Golden Penguin Trophy (+1000)
"""
from __future__ import annotations

from dataclasses import dataclass

TILE_EMPTY = 0
TILE_ICE = 1
TILE_STEEL = 2
TILE_LAB = 3
TILE_CRYO = 4
TILE_PUSH = 5
TILE_EXIT = 6
TILE_SECRET_EXIT = 7
TILE_DOOR = 8
TILE_DOOR_BLUE = 9
TILE_DOOR_GOLD = 10

WALL_TILES = (TILE_ICE, TILE_STEEL, TILE_LAB, TILE_CRYO)
DOOR_TILES = (TILE_DOOR, TILE_DOOR_BLUE, TILE_DOOR_GOLD)
SOLID_TILES = (TILE_ICE, TILE_STEEL, TILE_LAB, TILE_CRYO, TILE_PUSH, TILE_EXIT, TILE_SECRET_EXIT)

CHAR_TO_TILE = {
    "#": TILE_ICE,
    "=": TILE_STEEL,
    "L": TILE_LAB,
    "W": TILE_CRYO,
    "P": TILE_PUSH,
    "X": TILE_EXIT,
    "Z": TILE_SECRET_EXIT,
    "D": TILE_DOOR,
    "B": TILE_DOOR_BLUE,
    "G": TILE_DOOR_GOLD,
}

CHAR_TO_ENEMY = {
    "r": "researcher",
    "g": "guard",
    "e": "elite",
    "M": "boss",
    "J": "boss2",
    "H": "boss3",
}

CHAR_TO_ITEM = {
    "f": "fish_small",
    "F": "fish_big",
    "a": "snow_small",
    "A": "snow_big",
    "3": "weapon_rifle",
    "4": "weapon_spreader",
    "k": "key_blue",
    "K": "key_gold",
    "t": "treasure_crystal",
    "T": "treasure_trophy",
}

CHAR_TO_PROP = {
    "i": "ice_statue",
    "u": "lab_table",
    "c": "chair",
    "b": "cabinet",
    "v": "cryo_pod",
    "s": "bookshelf",
    "o": "lab_console",
    "p": "snow_plant",
    "y": "ice_column",
    "n": "banner",
    "z": "brazier",
    "m": "armor_stand",
    "h": "throne",
}

PROP_DEFS: dict[str, dict] = {
    "ice_statue":  {"solid": True,  "radius": 0.30, "scale": 1.02, "vshift": 0.01},
    "lab_table":   {"solid": True,  "radius": 0.32, "scale": 0.84, "vshift": 0.09},
    "chair":       {"solid": False, "radius": 0.00, "scale": 0.74, "vshift": 0.14},
    "cabinet":     {"solid": True,  "radius": 0.32, "scale": 0.98, "vshift": 0.02},
    "cryo_pod":    {"solid": True,  "radius": 0.32, "scale": 1.06, "vshift": 0.00},
    "bookshelf":   {"solid": True,  "radius": 0.32, "scale": 1.02, "vshift": 0.01},
    "lab_console": {"solid": True,  "radius": 0.30, "scale": 0.88, "vshift": 0.07},
    "snow_plant":  {"solid": False, "radius": 0.00, "scale": 0.72, "vshift": 0.15},
    "ice_column":  {"solid": True,  "radius": 0.30, "scale": 1.08, "vshift": 0.00},
    "banner":      {"solid": False, "radius": 0.00, "scale": 1.04, "vshift": 0.00},
    "brazier":     {"solid": True,  "radius": 0.28, "scale": 0.88, "vshift": 0.06},
    "armor_stand": {"solid": True,  "radius": 0.30, "scale": 1.02, "vshift": 0.01},
    "throne":      {"solid": True,  "radius": 0.34, "scale": 1.06, "vshift": 0.00},
}


@dataclass(frozen=True)
class LevelDef:
    index: int            # 0..7 main, 8 secret within episode
    name_key: str         # i18n key
    start_angle: float    # radians
    ceiling_top: tuple[int, int, int]
    ceiling_bot: tuple[int, int, int]
    floor_top: tuple[int, int, int]
    floor_bot: tuple[int, int, int]
    music: str            # "game" or "boss"
    next_level: int | None
    secret_next: int | None
    layout: tuple[str, ...]
    episode: int = 0
    is_secret: bool = False


@dataclass(frozen=True)
class EpisodeDef:
    index: int
    code: str
    name_key: str
    boss_key: str
    levels: tuple[LevelDef, ...]
    short_key: str = "ep1_short"
    story_key: str = "story_note"
    boss_wake_key: str = "msg_boss_wake"
    boss_dead_key: str = "msg_boss_dead"
    secret_exit_key: str = "msg_secret_exit"
    victory_title_key: str = "victory_title"
    victory_sub_key: str = "victory_sub"


EPISODE_1_LEVELS: tuple[LevelDef, ...] = (
    # ------------------------------------------------------------------
    # E1L1: 1. Mélybörtön / Deep Brig (16x16) — No keys, 2 secrets
    # ------------------------------------------------------------------
    LevelDef(
        index=0,
        name_key="lvl_1",
        start_angle=0.0,
        ceiling_top=(118, 152, 194),
        ceiling_bot=(166, 198, 228),
        floor_top=(192, 212, 232),
        floor_bot=(146, 174, 204),
        music="game",
        next_level=1,
        secret_next=None,
        episode=0,
        is_secret=False,
        layout=(
            "################",
            "#@..#..r..#..T.#",
            "#..aD.....#..t.#",
            "#...#..f..P..r.#",
            "###D#######====#",
            "#..a..#.g.D..g.#",
            "#.r...#..a#..F.#",
            "#...r.D...#....#",
            "###P###===###D##",
            "#.3...#..r..#..#",
            "#.F.A.#.g...D.g#",
            "#..f..#..t..#..#",
            "#######===###D##",
            "#.r...D..g..#.X#",
            "#..f..#..a..D..#",
            "################",
        ),
    ),

    # ------------------------------------------------------------------
    # E1L2: 2. Kutatófolyosók / Research Corridors (20x18)
    # Keys: Blue -> Blue door -> Exit | 3 secrets | Ice Rifle
    # ------------------------------------------------------------------
    LevelDef(
        index=1,
        name_key="lvl_2",
        start_angle=0.0,
        ceiling_top=(126, 162, 202),
        ceiling_bot=(178, 208, 236),
        floor_top=(202, 220, 238),
        floor_bot=(152, 180, 210),
        music="game",
        next_level=2,
        secret_next=None,
        episode=0,
        is_secret=False,
        layout=(
            "LLLLLLLLLLLLLLLLLLLL",
            "L@..L..r...L..T.F..L",
            "L..aD......L..t....L",
            "L...L..f...P..r....L",
            "LLLDLLLLLL=LLLLLLLLL",
            "L.r...D..g..L..g...L",
            "L..a..L.....D...f..L",
            "L.....L.r.a.L..3.A.L",
            "LLLDLLL==DLLLLLLPLLL",
            "L..g..L.....L..t...L",
            "L.F...D..e..L..F.A.L",
            "L..k..L..g..L..r...L",
            "LLLLLLLL=DLLLLLLLLLL",
            "L.T...P..g..B..e...L",
            "L.f.A.L.....L...g..L",
            "L..r..L.a.f.L..a..XL",
            "L.....L..g..L......L",
            "LLLLLLLLLLLLLLLLLLLL",
        ),
    ),

    # ------------------------------------------------------------------
    # E1L3: 3. Hűtőkamrák / Cryo Chambers (22x20)
    # Keys: Blue -> Blue door -> Gold -> Gold door -> Exit | 3 secrets
    # ------------------------------------------------------------------
    LevelDef(
        index=2,
        name_key="lvl_3",
        start_angle=0.0,
        ceiling_top=(104, 148, 188),
        ceiling_bot=(152, 194, 226),
        floor_top=(184, 212, 234),
        floor_bot=(132, 168, 200),
        music="game",
        next_level=3,
        secret_next=None,
        episode=0,
        is_secret=False,
        layout=(
            "WWWWWWWWWWWWWWWWWWWWWW",
            "W@..W..r....W..T..A..W",
            "W..aD....g..W..4.....W",
            "W...W..f....P..F.....W",
            "WWWDWWWWWWWWWWWWWWWWWW",
            "W.r....D..g..W..g..r.W",
            "W..a...W.....D....f..W",
            "W....g.W.r.a.W..k..A.W",
            "WWWWWWWWWWBWWWWWWWWWWW",
            "W..t...P..e..W..g....W",
            "W..F.A.W.....D....e..W",
            "W..f...W..g..W..a..f.W",
            "WWWWWWWWWWWWWWDWWWWWWW",
            "W..K...D..e..W..g....W",
            "W..F...W..r..W....e..W",
            "W..A...W..f..P..T..t.W",
            "WWWWWWWWWWGWWWWWWWWWWW",
            "W..e...D..g..D..e...XW",
            "W..a.F.W..f..W..A....W",
            "WWWWWWWWWWWWWWWWWWWWWW",
        ),
    ),

    # ------------------------------------------------------------------
    # E1L4: 4. Szellőzőaknák / Ventilation Shafts (24x22)
    # Ducts & central fan chamber | Blue -> Gold -> Exit | 3 secrets
    # ------------------------------------------------------------------
    LevelDef(
        index=3,
        name_key="lvl_4",
        start_angle=0.0,
        ceiling_top=(112, 144, 178),
        ceiling_bot=(162, 192, 220),
        floor_top=(190, 208, 226),
        floor_bot=(138, 162, 190),
        music="game",
        next_level=4,
        secret_next=None,
        episode=0,
        is_secret=False,
        layout=(
            "========================",
            "=@..=..r.......g..=..T.=",
            "=..aD.....==......=..F.=",
            "=...=..f..==..a...P..A.=",
            "===D====D====D==========",
            "=.r...=...g...=...g....=",
            "=..a..=...==..D.....r..=",
            "=..g..D...==..=..f..k..=",
            "===P===WWWWW=B=WWWW=====",
            "=.F.A.=..g....=..e.....=",
            "=.t...=..WW...D.....g..=",
            "=.3...=..WW...=..a..f..=",
            "======W========WW===D===",
            "=.g...D....r..=..e.....=",
            "=..f..=..e....D.....g..=",
            "=..a..=..g..F.=..e..a..=",
            "===D======D=====WWWWP===",
            "=.K.e.=..g..=....T..F..=",
            "=.F.A.D..f..=....t..A..=",
            "=.r...=..a..============",
            "=.....=.....G..e.F.A.gX=",
            "========================",
        ),
    ),

    # ------------------------------------------------------------------
    # E1L5: 5. Jégcsarnok / Glacial Hall (26x24)
    # Grand pillared ice hall + side galleries | Blue -> Gold -> Exit
    # Secret Elevator (Z) behind pushwall -> E1L9 (index 8, Halraktár)
    # 4 secrets
    # ------------------------------------------------------------------
    LevelDef(
        index=4,
        name_key="lvl_5",
        start_angle=0.0,
        ceiling_top=(108, 154, 204),
        ceiling_bot=(164, 204, 238),
        floor_top=(196, 218, 240),
        floor_bot=(140, 174, 210),
        music="game",
        next_level=5,
        secret_next=8,
        episode=0,
        is_secret=False,
        layout=(
            "##########################",
            "#@..#..r.........g...#T..#",
            "#..aD....##...##..f..#A..#",
            "#...#..g.##...##..a..P...#",
            "###D#############D########",
            "#.r...#.....g.....#..r...#",
            "#..a..D..#..e..#..D...k..#",
            "#..f..#..#..F..#..#..g...#",
            "###P###WW###B###WW########",
            "#.F.A.#..g.....e..#..f...#",
            "#.t...#.....#.....D...g..#",
            "#.4...#..r..#..a..#..e...#",
            "######W##D#####D##WW###P##",
            "#.g...D.....e.....#..t...#",
            "#..f..#..#..g..#..#..F...#",
            "#..a..#..#..F..#..#..Z...#",
            "###D######################",
            "#.e...#..g.....e..#..g...#",
            "#..F..D..r..#..K..D..A.f.#",
            "#..a..#..f..#..A..#..e...#",
            "###P#####WWWWWWWWG########",
            "#.T...#..e.....g..D..e..X#",
            "#.F.A.#..f..F.....#..A...#",
            "##########################",
        ),
    ),

    # ------------------------------------------------------------------
    # E1L6: 6. Generátortermek / Generator Rooms (28x26)
    # Concentric turbine halls & control vaults
    # Multi-door chain: Blue key -> 2 Blue doors -> Gold key -> 2 Gold doors -> Exit
    # 3 secrets
    # ------------------------------------------------------------------
    LevelDef(
        index=5,
        name_key="lvl_6",
        start_angle=0.0,
        ceiling_top=(122, 146, 198),
        ceiling_bot=(172, 194, 232),
        floor_top=(198, 212, 236),
        floor_bot=(146, 166, 202),
        music="game",
        next_level=6,
        secret_next=None,
        episode=0,
        is_secret=False,
        layout=(
            "LLLLLLLLLLLLLLLLLLLLLLLLLLLL",
            "L@..L..r.....==....g..L..T.L",
            "L..aD....f...==...r...L..A.L",
            "L...L..g..........a...P....L",
            "LLLDLLLL==D======D==LLLLLLLL",
            "L.r...L.....g.....L...g....L",
            "L..a..D..=..e..=..D.....r..L",
            "L..f..L..=..F..=..L..k..A..L",
            "LLLPLLL=====BLLLLLLLLLLLLLLL",
            "L.F.A.L..g.....e..L...g....L",
            "L.t...L.....L.....D.....f..L",
            "L.3...L..r..L..a..L..e..a..L",
            "LLLLLL===D=====B==LLLLLLLLLL",
            "L.g...D.....e.....L...g....L",
            "L..f..L..=..g..=..D.....e..L",
            "L..a..L..=..F..=..L..K..A..L",
            "LLLDLLLL====D=====LLLLLLLLLL",
            "L.e...L..g.....e..L...t....L",
            "L..F..D.....L..g..P...F....L",
            "L..a..L..f..L..a..L...T....L",
            "LLLLLLLL======G===LLLLLLLLLL",
            "L.e...D..g.....e..L...g....L",
            "L..F..L..=..f..=..G.....e..L",
            "L..A..L..=..F..=..L..A..X..L",
            "L.....L..e.....g..L........L",
            "LLLLLLLLLLLLLLLLLLLLLLLLLLLL",
        ),
    ),

    # ------------------------------------------------------------------
    # E1L7: 7. Őrség Barakkja / Guard Barracks (30x28)
    # Dormitory cells, mess hall, armory & bastion
    # Multi-door chain: Blue key -> 2 Blue doors -> Gold key -> 2 Gold doors -> Exit
    # 4 secrets
    # ------------------------------------------------------------------
    LevelDef(
        index=6,
        name_key="lvl_7",
        start_angle=0.0,
        ceiling_top=(104, 134, 174),
        ceiling_bot=(154, 184, 218),
        floor_top=(186, 204, 224),
        floor_bot=(132, 156, 186),
        music="game",
        next_level=7,
        secret_next=None,
        episode=0,
        is_secret=False,
        layout=(
            "==============================",
            "=@..=..r..=..g..=..r....=..T.=",
            "=..aD.....D..f..D....g..=..A.=",
            "=...=..g..=..a..=..f....P....=",
            "===D==========================",
            "=.r...=...g....e...=..g......=",
            "=..a..D...==..==...D....r..k.=",
            "=..f..=...==..==...=..F..A...=",
            "===P===WWWW=B=====WWWW========",
            "=.F.A.=..g......e..=..g......=",
            "=.t...=....====....D....f..e.=",
            "=.4...=..r.====.a..=..a......=",
            "======W==D======B==WWWW=======",
            "=.g...D.....e......=..g..=T..=",
            "=..f..=..=..g..=...D..e..P.F.=",
            "=..a..=..=..F..=...=..K..=.A.=",
            "===D======D===D===WWWW========",
            "=.e...=..g......e..=..g......=",
            "=..F..D..r..==..g..D....e..f.=",
            "=..a..=..f..==..a..=..A......=",
            "===P====WWG===WWWWWWWW========",
            "=.T...=..e......g..=..e......=",
            "=.F.A.=....====....G....g..f.=",
            "=.....=..f.====.F..=..A......=",
            "======W===D======D============",
            "=.e...D..g......e..D..g...X..=",
            "=..F..=..a..F...A..=..F......=",
            "==============================",
        ),
    ),

    # ------------------------------------------------------------------
    # E1L8: 8. Dr. Fagyos Laborja / Dr. Frost's Lab (32x32) — BOSS
    # Security wings, specimen bays, cryo core & pillared Boss Sanctum
    # Multi-door chain: Blue key -> 2 Blue doors -> Gold key -> 2 Gold doors -> Dr. Frost (M)
    # 4 secrets
    # ------------------------------------------------------------------
    LevelDef(
        index=7,
        name_key="lvl_8",
        start_angle=0.0,
        ceiling_top=(96, 126, 174),
        ceiling_bot=(146, 178, 222),
        floor_top=(182, 204, 232),
        floor_bot=(126, 152, 192),
        music="boss",
        next_level=None,
        secret_next=None,
        episode=0,
        is_secret=False,
        layout=(
            "================================",
            "=@..=..r......=..g.......=..T..=",
            "=..aD.....f...D......r...=..F..=",
            "=...=..g......=..a.......P..A..=",
            "===D=======D====================",
            "=.r...=...g......e...=..g......=",
            "=..a..D...LL....LL...D.....r.k.=",
            "=..f..=...LL....LL...=..F..A...=",
            "===P===LLLL===B===LLLL==========",
            "=.F.A.=..g........e..=..g......=",
            "=.t...=.....LLLL.....D....f..e.=",
            "=.3...=..r..LLLL..a..=..a......=",
            "======L===D======B===LLLL=======",
            "=.g...D......e.......=..g.=..t.=",
            "=..f..=..L...g...L...D..e.P..F.=",
            "=..a..=..L...F...L...=..K.=..A.=",
            "===D=======D===D====WWWW========",
            "=.e...=..g........e..=..g......=",
            "=..F..D..r...WW...g..D....e..f.=",
            "=..a..=..f...WW...a..=..A......=",
            "===P======GWWWW===WWWW==========",
            "=.T...=..e........g..=..e......=",
            "=.F.A.=....WWWW......G....g..F.=",
            "=.4...=..f.WWWW..A...=..F..A...=",
            "======W=======WWWWWWWWWD========",
            "=.F...D..e....=..e....g..=..F..=",
            "=..A..=.......D..........D..A..=",
            "=.....=..g....=..F...M...=.....=",
            "======W===D===W..W....W..W======",
            "=.T.F.=..a....=..e....e..=..F..=",
            "=.A...D..F....=..A....F..D..A..=",
            "================================",
        ),
    ),

    # ------------------------------------------------------------------
    # E1L9 (Secret): Titkos: Halraktár / Secret: Fish Vault (22x18)
    # Reached via Secret Elevator (Z) on E1L5; Exit returns to E1L6 (5)
    # 3 secrets
    # ------------------------------------------------------------------
    LevelDef(
        index=8,
        name_key="lvl_9",
        start_angle=0.0,
        ceiling_top=(134, 174, 212),
        ceiling_bot=(188, 218, 244),
        floor_top=(208, 226, 244),
        floor_bot=(156, 188, 218),
        music="game",
        next_level=5,
        secret_next=None,
        episode=0,
        is_secret=True,
        layout=(
            "######################",
            "#@..#..r....#..T..T..#",
            "#..aD....F..#..F..F..#",
            "#...#..g....P..4..A..#",
            "###D#####D#######====#",
            "#.F...#.....#..g....r#",
            "#.A.r.D..g..D.....e..#",
            "#..f..#..F..#..t.....#",
            "###P###=====######D###",
            "#.T...#..e..#..g.....#",
            "#.F.A.#.....D.....e..#",
            "#.t...#..r..#..F..A..#",
            "######===D############",
            "#.g...D.....#..T..F..#",
            "#..F..#..g..P..t..A..#",
            "#..a..#..e..#........#",
            "#.....#..r.X#........#",
            "######################",
        ),
    ),
)


EPISODE_2_LEVELS: tuple[LevelDef, ...] = (
    LevelDef(
        index=0,
        name_key='e2_lvl_1',
        start_angle=1.5708,
        ceiling_top=(112, 166, 206),
        ceiling_bot=(170, 212, 238),
        floor_top=(196, 224, 240),
        floor_bot=(144, 184, 214),
        music='game',
        next_level=1,
        secret_next=None,
        episode=1,
        is_secret=False,
        layout=(
            '##################',
            '#####.@..####..T.#',
            '##WW.a.f..WW#t..A#',
            '##W........W#LPLL#',
            '##..=.r..=..#...a#',
            '##.f.i..i.a.Df..b#',
            '##.p....r.p.#.r.o#',
            '##.r..uu.r..#..g.#',
            '##...gcc..F.#....#',
            '##..=....=..##D###',
            '##W........W#....#',
            '##WW......WW#r.u.#',
            '######D=#####a.c.#',
            '#####..L.o..#.g.v#',
            '#F..#.rD...rD...g#',
            '#t..P..L.g..#F...#',
            '#A3.#.fLa.p.###X##',
            '##################',
        ),
    ),
    LevelDef(
        index=1,
        name_key='e2_lvl_2',
        start_angle=0.0,
        ceiling_top=(104, 162, 198),
        ceiling_bot=(158, 208, 232),
        floor_top=(188, 218, 234),
        floor_bot=(138, 178, 206),
        music='game',
        next_level=2,
        secret_next=None,
        episode=1,
        is_secret=False,
        layout=(
            'LLLLLLLLLLLLLLLLLLLLLL',
            'L....bL..o...u...W.3.L',
            'L.@.f.L.r....cag.P..FL',
            'L....oL.....f....WA.TL',
            'L..ar.LLLLDLLLLLLLWLLL',
            'Lp....W........WL....L',
            'LLLDLL...r..g...Lar.bL',
            'L....L..v..F.v..D....L',
            'Luc..La.........L.ug.L',
            'L.r..D.r..i...p.LFc.kL',
            'L...fL.p...o....L..e.L',
            'Lb.g.L...f....g.LLWLLL',
            'L....L..v.r..v.aL....L',
            'LLDLLL......g...L.v.iL',
            'L..L..W........WL....L',
            'Lt.L.cuLLLLBLLLLLoF..L',
            'L..L.r.LT.L.....L..e.L',
            'L..P..sL..P..g..D.a..L',
            'LfAL.f.L.AL...A.L...XL',
            'LLLLLLLLLLLLLLLLLLLLLL',
        ),
    ),
    LevelDef(
        index=2,
        name_key='e2_lvl_3',
        start_angle=0.0,
        ceiling_top=(108, 152, 196),
        ceiling_bot=(162, 198, 228),
        floor_top=(190, 214, 234),
        floor_bot=(142, 172, 204),
        music='game',
        next_level=3,
        secret_next=None,
        episode=1,
        is_secret=False,
        layout=(
            '========================',
            '=FT.================t.T=',
            '=...P....W=..=W....P...=',
            '=3.A=.r.a.=i.=.r.a.=..A=',
            '=====...r.=.a=..v.g=====',
            '=.af.u.o..............b=',
            '=.@..c.....g.D.F..o..gA=',
            '=...r...............u..=',
            '=.p...g...=..=..v...c.F=',
            '=..b...vf.=f.=...r.f.k.=',
            '=W.......W=..=W.....e.W=',
            '===========.r===========',
            '=L........=..=........L=',
            '=.e.rf..g.=..=...W..gv.=',
            '=..v...v..=g.=.u.W.i...=',
            '=.K.a.....B..G.c.D.F.A.=',
            '=..f.i..F.=..=...W.e..X=',
            '=LLLL.g...=..=.g.W.....=',
            '=A..L..r.A=.i=.o...ie..=',
            '=...P..bs.=..=a.F....v.=',
            '=Tf.L.....====........L=',
            '========================',
        ),
    ),
    LevelDef(
        index=3,
        name_key='e2_lvl_4',
        start_angle=0.0,
        ceiling_top=(96, 148, 194),
        ceiling_bot=(154, 204, 236),
        floor_top=(198, 226, 244),
        floor_bot=(140, 182, 216),
        music='game',
        next_level=4,
        secret_next=8,
        episode=1,
        is_secret=False,
        layout=(
            '##########################',
            '########T....Z.###=======#',
            '#.....##.g.....###=....k.#',
            '#.@..a##......A###=r.u.o.#',
            '#...r.#####P######=..c..a#',
            '#.......#.......##=.r.g..#',
            '#..f......r...g...=.....b#',
            '###...r.a....i....=.v.f..#',
            '###......#......p.D....e.#',
            '###....f....g..#..=Fa....#',
            '#T...#..i...F....g=======#',
            '#F...P....p..e.....#....F#',
            '#.3..#..r.....#.ia.P.....#',
            '######.....#.......#...e.#',
            '#LLLLLLBLLF....rf.##..t.A#',
            '#..f.....L..p...WWWWWWWWW#',
            '#a..r..o.L......G.a......#',
            '#.v...g..L###.g.W.g..e.f.#',
            '#.f..u...L###...W..i..i..#',
            '#..g.c..AL###P##W.......X#',
            '#.v....e.L#....#WF..g..e.#',
            '#...r.F.sL#A...#W.v...o..#',
            '#K.......L#.4.T#W....A...#',
            '##########################',
        ),
    ),
    LevelDef(
        index=4,
        name_key='e2_lvl_5',
        start_angle=0.0,
        ceiling_top=(120, 168, 214),
        ceiling_bot=(178, 216, 244),
        floor_top=(204, 226, 246),
        floor_bot=(150, 184, 220),
        music='game',
        next_level=5,
        secret_next=None,
        episode=1,
        is_secret=False,
        layout=(
            'WWWWWWWWWWWWWWWWWWWWWWWWWWWW',
            'WW..a....F.LT..f......kW..TW',
            'WW.s.s..g..L....s.s.be.W.A.W',
            'WW..r..u...P...r.......P...W',
            'WW.....c...L.....u.g...W.g.W',
            'WW.b.....r.L.A..gc...oFW...W',
            'WWf........LLL.....a...WWWWW',
            'WWWWWWDWWWWWWWWWWWDWWWWWWWWW',
            'WWWW.......a......a...W....W',
            'WWWW.f=....=....=...p.W..i.W',
            'W4.W....i....i....i..fWag..W',
            'W..P.@p..r..f.g.p..e..G....W',
            'W.TW...r...p........g.W..e.W',
            'WF.W....i.g..i.r..i...W..v.W',
            'WWWWa.=....=....=F..p.WF...W',
            'WWWW..................WLDLLW',
            'WWWWWWWBWWWWWWWWWWWWWWW....W',
            'WWWWW...a....W.f......W.g..W',
            'W..AWfu..v.e.W..i..i..Wo..sW',
            'W.F.W.c...g..B...A..g.W..e.W',
            'W...P..r.....W.g..e...W...fW',
            'W...W...i..b.W..v..o..WAe..W',
            'WT..W.r.....FW...e..FKW..X.W',
            'WWWWWWWWWWWWWWWWWWWWWWWWWWWW',
        ),
    ),
    LevelDef(
        index=5,
        name_key='e2_lvl_6',
        start_angle=0.0,
        ceiling_top=(94, 146, 182),
        ceiling_bot=(148, 196, 224),
        floor_top=(182, 210, 228),
        floor_bot=(132, 168, 196),
        music='game',
        next_level=6,
        secret_next=None,
        episode=1,
        is_secret=False,
        layout=(
            '============================',
            '============================',
            '============================',
            '=====...p...g.Wa...p.=======',
            '====..ag...r..D.r..g.=======',
            '===......f....W..f...=======',
            '=o..r.WPWWWWW..WWWWWP==r=..=',
            '=.....A.TWWWWD=WWWW..T....u=',
            '=.@...F..WWWW..WWWW4.F..Fc.=',
            '=.....WWW..........WWW.g.e.=',
            '=.a...WWW.r...f..g.WWW....o=',
            '=b...rWWW..v.o..v..WWW..a.k=',
            '===.f.WWWf..g..e.aFWWWg..===',
            '===....D..i..LL.....B..f.===',
            '===WWW.=.....LL..i..=.WBW===',
            '===...WWW.A.g..r...WWW...===',
            '=...g.WWW..v..o.v..WWW.g.r.=',
            '=i.f..WWW.g..F...e.WWWA...v=',
            '=.e...WWW..........WWW..Fc.=',
            '=X..e.WWWWWWW..WWWWF...e.u.=',
            '=i...FWWWWWWWG=WWWWA.T....b=',
            '=.ga..WWWWWWW..WWWWWPW....K=',
            '===..g...A....W..a....g..===',
            '====....e..g..G.g.e.....====',
            '=====...p.f...WF...pf..=====',
            '============================',
            '============================',
            '============================',
        ),
    ),
    LevelDef(
        index=6,
        name_key='e2_lvl_7',
        start_angle=0.0,
        ceiling_top=(106, 154, 192),
        ceiling_bot=(162, 204, 232),
        floor_top=(192, 216, 236),
        floor_bot=(140, 174, 204),
        music='game',
        next_level=7,
        secret_next=None,
        episode=1,
        is_secret=False,
        layout=(
            'LLLLLLLLLLLLLLLLLLLLLLLLLLLLLL',
            'L.....f...s..s.......L.X.W..TL',
            'L.s.s..g....F..g.s.b.Lv..P.F.L',
            'L..A....a..r.......a.L.e.WA..L',
            'L...e................L...WWWWL',
            'L.s..u..LLLPLL...u.g.L.i.F.i.L',
            'L..g.cr.L...AL..rc...L..e.g.AL',
            'LkF.....LTF..L....f..L.......L',
            'LLLLLLLLLLLLLLLDLLLLLLWWWGWWWL',
            'LLLLLLLWW.......WWLLLL.......L',
            'LLLLLLLW....g....WLLLL.v.e.v.L',
            'Lb....L...i...i...LLLL......fL',
            'L..a..L.fr...a.gF......e.....L',
            'L.@...D.p...p.....G.g....o.g.L',
            'L...r.L.....p...p.....a.F....L',
            'L.f...L..g.....e..LLLL.......L',
            'L...o.L...i.r.i...LLLLLLLLLLLL',
            'LLLLLLLW...f.....WLL........AL',
            'LLLLLLLWW.......WWLL..v..v.v.L',
            'LLLLLLLLLLLLBLLLLLLL.g..e..g.L',
            'L.F....f.=...r.....L........KL',
            'L.uc..uc.=.u..fu...L..o.a.u..L',
            'L..e...r.=.c...c...B.f....cF.L',
            'L====....D......g..L...e.WWWWL',
            'L.A.=g...=g......F.L....rW.T.L',
            'L...P.A.g=.a.e...b.L.g.f.P...L',
            'LT..=....=.........L.....W..4L',
            'LLLLLLLLLLLLLLLLLLLLLLLLLLLLLL',
        ),
    ),
    LevelDef(
        index=7,
        name_key='e2_lvl_8',
        start_angle=-1.5708,
        ceiling_top=(88, 132, 178),
        ceiling_bot=(144, 188, 222),
        floor_top=(180, 208, 230),
        floor_bot=(126, 162, 196),
        music='boss',
        next_level=None,
        secret_next=None,
        episode=1,
        is_secret=False,
        layout=(
            'WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW',
            'WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW',
            'WWWWWWW........Ff........WWWWWWW',
            'WWWWWW.....A.i.oo.i.A.....WWWWWW',
            'WWWWW..v.e............e.v..WWWWW',
            'W4..W.....=....J.....=.....W..TW',
            'W.F.W.F..................F.W.F.W',
            'W...W...g...g......g...g...W...W',
            'W...P......................P...W',
            'W..AW.....=...e..e...=.....W3..W',
            'WT..W..v.....F.e..F.....v..W..AW',
            'WWWWW.f.A...g......g...A.f.WWWWW',
            'WWWWW......................WWWWW',
            'WWWWWWWWWWWWWWWGWWWWWWWWWWWWWWWW',
            'WWWWWWWWWWW..........WWWWWWWWWWW',
            'Wk..F.....W.i..e...i.W.....F..KW',
            'W..g....e.WF.g....e.FW.g....e..W',
            'W.v...o...W.o...g..o.W...o...v.W',
            'W..A.r.e..W...A..A...W..g...A..W',
            'W.......s.WWWWWGWWWWWW.i..e....W',
            'W.v.g....fW..........WF....e.v.W',
            'W.........W.v...e..v.W.........W',
            'WLLLLDLLLLW..=.g..=..WLLLLBLLLLW',
            'W......g..W..........W....r....W',
            'W.uc...b..W.i..F...i.W..u....b.W',
            'W.r..F....D...r..g...B..c.f.g..W',
            'WWWWW.a.r.W..=....=..W.g.A.WWWWW',
            'W...W.....W......f...W.....W...W',
            'W...P.g...W.p.f....p.W...e.P...W',
            'W.A.W...f.W..a.@..a..W.F...W.A.W',
            'WT..W.....W..........W.....W..TW',
            'WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW',
        ),
    ),
    LevelDef(
        index=8,
        name_key='e2_lvl_9',
        start_angle=0.0,
        ceiling_top=(132, 168, 208),
        ceiling_bot=(188, 216, 240),
        floor_top=(210, 226, 242),
        floor_bot=(162, 186, 214),
        music='game',
        next_level=4,
        secret_next=None,
        episode=1,
        is_secret=True,
        layout=(
            '########################',
            '#F.T####T....4.F########',
            '#.A.####.g....T.########',
            '#T..LL..LLLPLLLL..LL####',
            '#...L..............L####',
            '#...P.s..g....g..s..####',
            '####....=..i...=F...####',
            '####.r.F..A.e...g...####',
            '#.a#..s...uF.....s.A#b.#',
            '#@.D......cp..e...g.#Ae#',
            '#..#.a...g..pu.....fD.X#',
            '#.f#..s.....Fc...sr.#o.#',
            '####.r.F...g.A..e...####',
            '####....=...i..=F...####',
            '####..s...g...e..s..####',
            '####L..............L####',
            '####LL..LLLLPLLL..LL####',
            '########.t....e.########',
            '########F.3....T########',
            '########################',
        ),
    ),
)

EPISODE_3_LEVELS: tuple[LevelDef, ...] = (
    LevelDef(
        index=0, name_key='e3_lvl_1', start_angle=0.0000,
        ceiling_top=(174, 198, 236), ceiling_bot=(206, 224, 248),
        floor_top=(188, 206, 232), floor_bot=(160, 182, 214),
        music='game', next_level=1, secret_next=None, episode=2, is_secret=False,
        layout=(
            '####################',
            '####################',
            '##########F#########',
            '#########g..########',
            '###T..##.....#######',
            '###AF.#.=..=..######',
            '###...P.m.rm...#####',
            '####=.#..fz..g.=####',
            '#..n=.ry...gy..=f..#',
            '#.@.Dfn.g.iafnA=e..#',
            '#.a.=.nag....n3D.gX#',
            '#..n=.ry...gy..=r..#',
            '####=....fz..g.=.###',
            '#####...m.rm....####',
            '######..=..=..#...##',
            '#######.......P.FA##',
            '########..g..##.t.##',
            '#########.F.########',
            '##########.#########',
            '####################',
        ),
    ),
    LevelDef(
        index=1, name_key='e3_lvl_2', start_angle=1.5708,
        ceiling_top=(168, 194, 230), ceiling_bot=(200, 220, 246),
        floor_top=(184, 202, 228), floor_bot=(156, 178, 210),
        music='game', next_level=2, secret_next=None, episode=2, is_secret=False,
        layout=(
            '######################',
            '###############X######',
            '##....LLLL###.....####',
            '##.@a.P.AL##...h...###',
            '##mucaLTFL#..y.g.y..##',
            '##..r.LLLL#...e.e...##',
            '##===..r..#.n..i..n.##',
            '##.uc.....#...AF..g.##',
            '##.f...===#..y...y..##',
            '##b..g..m.##.fg.gf.###',
            '##......r.###.....####',
            '##===D====#====B====##',
            '##.g..f...=.........##',
            '##.z...y3.=.mr.fzek.##',
            '##....g...=f....g...##',
            '##......n.D.g.==....##',
            '##====....=..n==.#####',
            '##=..P.y..=.r...FP..##',
            '##=TF=..r.=.mA.ga#Ft##',
            '##====....=......#####',
            '######################',
            '######################',
        ),
    ),
    LevelDef(
        index=2, name_key='e3_lvl_3', start_angle=0.0000,
        ceiling_top=(170, 188, 236), ceiling_bot=(208, 218, 248),
        floor_top=(190, 204, 234), floor_bot=(162, 180, 216),
        music='game', next_level=3, secret_next=None, episode=2, is_secret=False,
        layout=(
            '##########################',
            '###########....###########',
            '##########..hkA.##########',
            '###T..###.m.e..m.##.T.####',
            '###.FA###..g.Fg..P..F.####',
            '###...####.f....###..A####',
            '####P####===D====#########',
            '####.####........#########',
            '###...#=.f.r..r.f.=#...###',
            '##...n.=..y.g..y..=.....##',
            '#...a..=n..z.Az..n=.eyF..#',
            '#..@.r.D.g..i...e.=.n.g..#',
            '#....fr=.g...i..g.G.n.g.X#',
            '#...a..=n..z3.z..n=.ey...#',
            '##...n.=..y..g.y..=.....##',
            '###...#=.f.g..g.f.=#...###',
            '#########........#########',
            '#########====B===#########',
            '###...####.f....##########',
            '###.Ft.P...g.re..#########',
            '###T..###.o.gF.v.#########',
            '##########..zK4.##########',
            '###########....###########',
            '##########################',
        ),
    ),
    LevelDef(
        index=3, name_key='e3_lvl_4', start_angle=0.0000,
        ceiling_top=(162, 186, 232), ceiling_bot=(198, 216, 246),
        floor_top=(182, 200, 230), floor_bot=(152, 174, 208),
        music='game', next_level=4, secret_next=None, episode=2, is_secret=False,
        layout=(
            '############################',
            '#############.F.############',
            '###.....#####A.T####.....###',
            '##.......=####P###=.f..g..##',
            '#........D.g......=..m..b..#',
            '#...f.r..=.f...g..D.g.eAk..#',
            '#....y...=########=...F.r..#',
            '#......r..###..###=========#',
            '#........=##.z..##=........#',
            '#...a..z.=.n..3Fn.=.y.Az...#',
            '#..@..f..D..gi..g.G.e.geh.X#',
            '#...a....=....e...=.efgFge.#',
            '#.....gz.=.n.f..n.=.y..z...#',
            '#........=##..z.##=........#',
            '#....y....###..###=========#',
            '#......g..########=4..g....#',
            '#.##P#......g.f.r.B.gK.#####',
            '#.#T.#.........g..=fue.P.A##',
            '###.F#...#########=.ocF#TF##',
            '######..############...#####',
            '############################',
            '############################',
        ),
    ),
    LevelDef(
        index=4, name_key='e3_lvl_5', start_angle=-0.7854,
        ceiling_top=(176, 186, 238), ceiling_bot=(212, 218, 250),
        floor_top=(194, 204, 236), floor_bot=(166, 178, 216),
        music='game', next_level=5, secret_next=None, episode=2, is_secret=False,
        layout=(
            '############################',
            '#############=##############',
            '##.A.#####...=....#####.A.##',
            '##TF.###...f.=...f..###.FT##',
            '##...P..g.r..D.g..g...P...##',
            '######..zA.g.=..3..z..######',
            '####.......======...e...####',
            '####..r..===.=..===.....####',
            '###..a..==.WWWXWW.==..k..###',
            '###.@..==..W.hFmW..==..mf###',
            '##...nf=...We.e.W...=.g...##',
            '##....==...WWGWWW...==..r.##',
            '##....=....g.e..g....=....##',
            '#=======..y.z..z.y..===B===#',
            '##....=..e.f.ii.f.e..=....##',
            '##...uc.....gF.g.....=.g..##',
            '##..e.==...yn..ny...=f..A.##',
            '##..m.g=.....eg.....=..m..##',
            '###..K.==....A.....==.e..###',
            '###..F.A==........==...F.###',
            '####..g..=G=.=..===.4...####',
            '####.......======..g....####',
            '######..y....=.r......######',
            '##...P..e..g.B..g.z...P...##',
            '##TF.###.f...=...f..###.FT##',
            '##...#####...=....#####...##',
            '#############=##############',
            '############################',
        ),
    ),
    LevelDef(
        index=5, name_key='e3_lvl_6', start_angle=0.0000,
        ceiling_top=(178, 188, 230), ceiling_bot=(214, 222, 246),
        floor_top=(192, 200, 228), floor_bot=(166, 176, 208),
        music='game', next_level=6, secret_next=8, episode=2, is_secret=False,
        layout=(
            '##############################',
            '##............################',
            '##..r.g..eFkg.#L###......#.A.#',
            '##...f........#L##.......P.FT#',
            '##LLLLLDLLLLLL#L#...e..g.#...#',
            '###...........#L...y..F.y.####',
            '##......r...3..L..f..e...e..##',
            '##...fs...s..y.L.gz..o..A...##',
            '##..p...g.....nB......i..z..##',
            '##....s...s....L.g..4.g...F.##',
            '##.........g...L...y....yg..##',
            '##...a..u...u..L#....r.f...###',
            '##..@...cf..cg.L##........####',
            '##...a.........LLLLLLLBLLLLLL#',
            '##......r..e...L##.........###',
            '##....s...s..f.L#g.e.n..ef..##',
            '##..p..A.......L..s.u...A.g..#',
            '##....s...s..y.L.f..cg.......#',
            '##...g..g...r..L.g.K..WWWWWWW#',
            '##.........f...L..b..FWe.We.W#',
            '###...........#L....e.G.FWm.W#',
            '####P##.##P####LLLPL..WfeG.eW#',
            '##....###....##LLF.L..WzAWgFW#',
            '##.FT.###AF.T##LL.TL..W..W..W#',
            '##....#####Z###LLLLL..WWWWWXW#',
            '##############################',
        ),
    ),
    LevelDef(
        index=6, name_key='e3_lvl_7', start_angle=-1.5708,
        ceiling_top=(160, 178, 228), ceiling_bot=(196, 210, 244),
        floor_top=(180, 194, 226), floor_bot=(150, 168, 204),
        music='game', next_level=7, secret_next=None, episode=2, is_secret=False,
        layout=(
            '##############################',
            '#######.......=........#######',
            '######........=.........######',
            '###.......zg..=...ez.......###',
            '###TFA..g.3...D.g........FT###',
            '###...#..f..r.=..f...g.#...###',
            '##..#P#...==========...#P#..##',
            '#........============........#',
            '#.......===........===...e...#',
            '#...e..===..e.Fg.e..===.k....#',
            '#..m..===.y...i.m..y.===..m..#',
            '#.....==...gWWWWWWfe..==..F..#',
            '#..g..==.e.fWWXWWWe...==..g..#',
            '#.f...==.n..WheFeW.An.==...f.#',
            '#===D===.K.zWWWGWWz.g.===B===#',
            '#..A..==.eF.We.FeW.F..==.....#',
            '#....r==.n..W.f..W..n.==.eA..#',
            '#..g..==.g.fWWGWWW.e..==.....#',
            '#.....==...e.....f....B......#',
            '#..m..===.y..m.i..gy.===..m..#',
            '#...g..===...gA.e...===...g..#',
            '#....f..===........===.F.....#',
            '#........============........#',
            '##..#P#...==========...#P#..##',
            '###...#.......=.....4.e#...###',
            '###TF.r.n.....=.g....f..AFT###',
            '###......@a...=...gz.......###',
            '######........=.........######',
            '#######.......=........#######',
            '##############################',
        ),
    ),
    LevelDef(
        index=7, name_key='e3_lvl_8', start_angle=-1.5708,
        ceiling_top=(156, 164, 224), ceiling_bot=(198, 202, 244),
        floor_top=(184, 188, 226), floor_bot=(152, 158, 202),
        music='boss', next_level=None, secret_next=None, episode=2, is_secret=False,
        layout=(
            '################################',
            '################################',
            '#########..............#########',
            '########.......hh.......########',
            '##...##...F..i....i..F...##...##',
            '##.F.#...y...e.H..e...y...#.F.##',
            '##.T.P.....Az......zA.....P.T.##',
            '##.A.#....n....ee....n....#.A.##',
            '######.....g..F..F..g.....######',
            '######.mfy............yfm.######',
            '######..F..F.e....e.F..F..######',
            '#########=n.z......z.n=#########',
            '###....#.y....Ag.A....y.#....###',
            '##..zke.#=...WWWGWW...=#.oFKv.##',
            '#..m.FmWWWWWWW....WWWWWWeeeeg..#',
            '#..g.g...=WWWW.F.eWWWW=....A...#',
            '#..e.A...=...We.F.W...====B====#',
            '#...f.g..=.f.WWGWWW...=........#',
            '#..m.....=...g....g...=.eo..g..#',
            '#...e..g.=..y.A.e..y..=...4..f.#',
            '#........D.n........n.B.g...v..#',
            '#....g...=.g..i..i..g.=...e....#',
            '#....cuf.=.....e......=..s..b..#',
            '#........=..yg..3.gy..=..f.g...#',
            '##......#=.....f......=#......##',
            '###....##======D=======##....###',
            '##########....n..n....##########',
            '###....##.f.z......z...##....###',
            '###.FT..P..r..a.a...r..P..TF.###',
            '###....###.....@......###....###',
            '###########..........###########',
            '################################',
        ),
    ),
    LevelDef(
        index=8, name_key='e3_lvl_9', start_angle=0.0000,
        ceiling_top=(184, 194, 242), ceiling_bot=(222, 226, 252),
        floor_top=(202, 210, 240), floor_bot=(176, 186, 222),
        music='game', next_level=6, secret_next=None, episode=2, is_secret=True,
        layout=(
            '########################',
            '###################...##',
            '##########....#####TFT##',
            '####...###T..t###..#P###',
            '###.....##.F..##.....###',
            '##.......#....#.......##',
            '#...Fy...##.###.Fgy....#',
            '#.....g..=#P##=.....F..#',
            '#..T.r.z.=....=.z.gt...#',
            '#...a.f.A=.nA.=.....e..#',
            '#..@i..e.D.e.f=.em.h.T.#',
            '#...4...g=..e.D.em.A.TX#',
            '#....r...=.gn.=A....e..#',
            '#..T...z.=....=.z.gt...#',
            '#.....g..=##P#=....rF..#',
            '#...Fy...###.##.Fgy....#',
            '##.......#....#.......##',
            '###.....##..F.##.....###',
            '####...###T..t###...####',
            '##########....##########',
            '########################',
            '########################',
        ),
    ),
)

EPISODES: list[EpisodeDef] = [
    EpisodeDef(
        index=0,
        code="E1",
        name_key="ep1_name",
        boss_key="ep1_boss",
        levels=EPISODE_1_LEVELS,
        short_key="ep1_short",
        story_key="story_note",
        boss_wake_key="msg_boss_wake",
        boss_dead_key="msg_boss_dead",
        secret_exit_key="msg_secret_exit",
        victory_title_key="victory_title",
        victory_sub_key="victory_sub",
    ),
    EpisodeDef(
        index=1,
        code="E2",
        name_key="ep2_name",
        boss_key="ep2_boss",
        levels=EPISODE_2_LEVELS,
        short_key="ep2_short",
        story_key="ep2_story_note",
        boss_wake_key="msg_boss2_wake",
        boss_dead_key="msg_boss2_dead",
        secret_exit_key="msg_secret_exit_e2",
        victory_title_key="victory_title_e2",
        victory_sub_key="victory_sub_e2",
    ),
    EpisodeDef(
        index=2,
        code="E3",
        name_key="ep3_name",
        boss_key="ep3_boss",
        levels=EPISODE_3_LEVELS,
        short_key="ep3_short",
        story_key="ep3_story_note",
        boss_wake_key="msg_boss3_wake",
        boss_dead_key="msg_boss3_dead",
        secret_exit_key="msg_secret_exit_e3",
        victory_title_key="victory_title_e3",
        victory_sub_key="victory_sub_e3",
    ),
]

# Active flat level list for Episode 1 (kept as LEVELS for compatibility)
LEVELS: list[LevelDef] = list(EPISODES[0].levels)


def get_episode(index: int = 0) -> EpisodeDef:
    if 0 <= index < len(EPISODES):
        return EPISODES[index]
    return EPISODES[0]


def get_level(level_index: int, episode_index: int = 0) -> LevelDef:
    ep = get_episode(episode_index)
    if 0 <= level_index < len(ep.levels):
        return ep.levels[level_index]
    return ep.levels[0]


def parse_level(level_def: LevelDef):
    """Parse a LevelDef into grid, player start, enemies, items, and secret wall count."""
    h = len(level_def.layout)
    w = len(level_def.layout[0])
    grid = [[TILE_EMPTY for _ in range(w)] for _ in range(h)]
    start = (1.5, 1.5)
    enemies = []
    items = []
    secrets_total = 0

    for y, row in enumerate(level_def.layout):
        assert len(row) == w, f"Row {y} length mismatch in {level_def.name_key}: {len(row)} != {w}"
        for x, ch in enumerate(row):
            if ch in CHAR_TO_TILE:
                tile = CHAR_TO_TILE[ch]
                grid[y][x] = tile
                if tile == TILE_PUSH:
                    secrets_total += 1
            elif ch == "@":
                start = (x + 0.5, y + 0.5)
            elif ch in CHAR_TO_ENEMY:
                enemies.append((CHAR_TO_ENEMY[ch], x + 0.5, y + 0.5))
            elif ch in CHAR_TO_ITEM:
                items.append((CHAR_TO_ITEM[ch], x + 0.5, y + 0.5))
    return grid, start, enemies, items, secrets_total


def pushwall_disguise_tile(grid: list[list[int]], x: int, y: int) -> int:
    """Choose the ordinary wall texture that makes a secret push-wall blend in."""
    h = len(grid)
    w = len(grid[0]) if h else 0
    counts: dict[int, int] = {}
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < w and 0 <= ny < h and grid[ny][nx] in WALL_TILES:
            t = grid[ny][nx]
            counts[t] = counts.get(t, 0) + 1
    if not counts:
        return TILE_ICE
    best_n = max(counts.values())
    tied = [t for t, n in counts.items() if n == best_n]
    if len(tied) == 1:
        return tied[0]
    overall: dict[int, int] = {t: 0 for t in tied}
    for row in grid:
        for cell in row:
            if cell in overall:
                overall[cell] += 1
    return max(tied, key=lambda t: (overall[t], -WALL_TILES.index(t)))


def parse_level_props(level_def: LevelDef) -> list[tuple[str, float, float]]:
    """Parse decorative props from a LevelDef without changing parse_level()'s 5-tuple API."""
    props: list[tuple[str, float, float]] = []
    for y, row in enumerate(level_def.layout):
        for x, ch in enumerate(row):
            if ch in CHAR_TO_PROP:
                props.append((CHAR_TO_PROP[ch], x + 0.5, y + 0.5))
    return props
