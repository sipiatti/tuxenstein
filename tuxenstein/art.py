"""Original pastel Antarctic art for Tuxenstein: wall textures, characters, pickups, weapons.

All drawings are original procedural art in the Tuxo family pastel style.
"""
from __future__ import annotations

import math
import numpy as np
import pygame

from .levels import (
    TILE_CRYO,
    TILE_DOOR,
    TILE_DOOR_BLUE,
    TILE_DOOR_GOLD,
    TILE_EXIT,
    TILE_ICE,
    TILE_LAB,
    TILE_PUSH,
    TILE_SECRET_EXIT,
    TILE_STEEL,
)

TEX_SIZE = 128
JAMB_TEX = 90
SPRITE = 128


def _surf_to_rgb_array(surf: pygame.Surface) -> np.ndarray:
    arr = pygame.surfarray.array3d(surf)
    return np.ascontiguousarray(arr.transpose(1, 0, 2))


def _noise_dots(s: pygame.Surface, color, n: int, seed: int, r: int = 1) -> None:
    rng = np.random.default_rng(seed)
    w, h = s.get_size()
    for _ in range(n):
        pygame.draw.circle(s, color, (int(rng.integers(0, w)), int(rng.integers(0, h))), r)


def build_wall_textures() -> dict[int, np.ndarray]:
    T = TEX_SIZE
    textures: dict[int, np.ndarray] = {}

    # Glacial ice bricks with frost veins
    s = pygame.Surface((T, T))
    s.fill((150, 196, 230))
    bh, bw = 32, 64
    for row in range(4):
        y = row * bh
        offset = bw // 2 if row % 2 else 0
        for col in range(-1, 3):
            x = col * bw + offset
            shade = 8 if (row + col) % 2 == 0 else -6
            c = (186 + shade, 222 + shade, 246 + shade)
            pygame.draw.rect(s, c, (x + 2, y + 2, bw - 4, bh - 4), border_radius=3)
            pygame.draw.line(s, (236, 250, 255), (x + 5, y + 4), (x + bw - 6, y + 4), 2)
            pygame.draw.line(s, (214, 240, 255), (x + 5, y + 7), (x + 22, y + 7), 1)
            pygame.draw.line(s, (118, 162, 204), (x + 2, y + bh - 3), (x + bw - 3, y + bh - 3), 2)
            # frost vein
            pygame.draw.line(s, (168, 210, 240), (x + 14, y + 12), (x + 28, y + 20), 1)
            pygame.draw.line(s, (168, 210, 240), (x + 28, y + 20), (x + 24, y + 26), 1)
            pygame.draw.circle(s, (244, 252, 255), (x + 46, y + 18), 2)
    _noise_dots(s, (232, 246, 255), 40, 3)
    textures[TILE_ICE] = _surf_to_rgb_array(s)

    # Secret push-wall: visually identical to an ordinary wall (no distinguishing mark)
    textures[TILE_PUSH] = textures[TILE_ICE].copy()

    # Brushed steel panels with rivets, a blue stripe and a small vent
    s = pygame.Surface((T, T))
    s.fill((132, 154, 182))
    pygame.draw.rect(s, (162, 184, 210), (4, 4, 120, 120), border_radius=4)
    pygame.draw.rect(s, (96, 118, 148), (4, 4, 120, 120), 3, border_radius=4)
    pygame.draw.line(s, (118, 140, 170), (64, 6), (64, 122), 2)
    for y in range(10, 120, 6):
        pygame.draw.line(s, (174, 194, 218), (8, y), (120, y), 1)
    pygame.draw.rect(s, (96, 176, 236), (8, 54, 112, 18), border_radius=3)
    pygame.draw.rect(s, (226, 244, 255), (8, 57, 112, 3))
    pygame.draw.rect(s, (70, 140, 200), (8, 68, 112, 3))
    for rx, ry in ((12, 12), (58, 12), (70, 12), (116, 12), (12, 116), (58, 116), (70, 116), (116, 116)):
        pygame.draw.circle(s, (86, 104, 132), (rx, ry), 4)
        pygame.draw.circle(s, (220, 232, 246), (rx - 1, ry - 1), 2)
    # small warning plate
    pygame.draw.rect(s, (246, 214, 120), (46, 88, 36, 16), border_radius=2)
    pygame.draw.polygon(s, (90, 78, 60), [(64, 90), (74, 101), (54, 101)])
    textures[TILE_STEEL] = _surf_to_rgb_array(s)

    # Lab wall: white panels, glowing monitor, pipes and indicator lights
    s = pygame.Surface((T, T))
    s.fill((214, 230, 244))
    pygame.draw.rect(s, (236, 244, 252), (3, 3, 122, 96))
    pygame.draw.rect(s, (176, 200, 226), (0, 0, 128, 128), 3)
    pygame.draw.line(s, (186, 208, 230), (64, 3), (64, 98), 2)
    pygame.draw.rect(s, (132, 164, 200), (0, 100, 128, 28))
    pygame.draw.line(s, (168, 196, 226), (0, 102), (128, 102), 2)
    # monitor
    pygame.draw.rect(s, (62, 84, 120), (16, 16, 62, 46), border_radius=5)
    pygame.draw.rect(s, (92, 220, 232), (20, 20, 54, 38), border_radius=3)
    pts = [(22 + i * 4, 40 + int(9 * math.sin(i * 0.8))) for i in range(13)]
    pygame.draw.lines(s, (255, 255, 255), False, pts, 2)
    pygame.draw.lines(s, (255, 170, 190), False, [(22 + i * 4, 46 + int(5 * math.cos(i * 0.6))) for i in range(13)], 1)
    # side instruments
    pygame.draw.rect(s, (88, 110, 146), (86, 18, 28, 42), border_radius=3)
    for i, c in enumerate(((255, 130, 156), (255, 214, 102), (107, 214, 160), (120, 190, 255))):
        pygame.draw.circle(s, c, (94 + (i % 2) * 12, 28 + (i // 2) * 14), 4)
    # pipes along the base
    pygame.draw.rect(s, (150, 186, 220), (6, 108, 116, 8), border_radius=4)
    pygame.draw.rect(s, (206, 230, 248), (6, 109, 116, 2))
    for x in (24, 64, 104):
        pygame.draw.rect(s, (96, 128, 164), (x, 106, 6, 12), border_radius=2)
    textures[TILE_LAB] = _surf_to_rgb_array(s)

    # Cryo bulkhead: heavy plates, frost, hazard band, rivets
    s = pygame.Surface((T, T))
    s.fill((104, 132, 170))
    pygame.draw.rect(s, (126, 154, 190), (6, 6, 116, 80), border_radius=4)
    pygame.draw.rect(s, (74, 100, 136), (6, 6, 116, 80), 3, border_radius=4)
    pygame.draw.line(s, (84, 110, 146), (64, 8), (64, 84), 3)
    for y in range(18, 76, 10):
        pygame.draw.rect(s, (58, 82, 116), (16, y, 42, 5), border_radius=2)
        pygame.draw.rect(s, (58, 82, 116), (72, y, 42, 5), border_radius=2)
        pygame.draw.line(s, (186, 222, 246), (16, y + 5), (58, y + 5), 1)
        pygame.draw.line(s, (186, 222, 246), (72, y + 5), (114, y + 5), 1)
    # frost patches
    for fx, fy, fr in ((22, 14, 7), (100, 70, 9), (70, 12, 5)):
        pygame.draw.circle(s, (206, 232, 250), (fx, fy), fr)
        pygame.draw.circle(s, (236, 248, 255), (fx - 2, fy - 2), fr // 2)
    pygame.draw.rect(s, (244, 206, 104), (4, 92, 120, 28))
    for x in range(-20, 140, 22):
        pygame.draw.polygon(s, (72, 90, 122), [(x, 120), (x + 11, 120), (x + 23, 92), (x + 12, 92)])
    pygame.draw.rect(s, (80, 100, 132), (4, 92, 120, 28), 2)
    for rx, ry in ((12, 12), (116, 12), (12, 80), (116, 80)):
        pygame.draw.circle(s, (70, 90, 120), (rx, ry), 3)
    textures[TILE_CRYO] = _surf_to_rgb_array(s)

    # Exit elevator
    s = pygame.Surface((T, T))
    s.fill((146, 166, 194))
    pygame.draw.rect(s, (176, 194, 216), (6, 6, 116, 116), border_radius=4)
    pygame.draw.rect(s, (92, 114, 146), (6, 6, 116, 116), 4, border_radius=4)
    pygame.draw.line(s, (110, 132, 162), (64, 10), (64, 118), 3)
    pygame.draw.rect(s, (58, 78, 108), (30, 22, 68, 84), border_radius=8)
    pygame.draw.rect(s, (86, 214, 156), (36, 28, 56, 72), border_radius=6)
    pygame.draw.rect(s, (186, 246, 214), (40, 32, 48, 8), border_radius=3)
    pygame.draw.polygon(s, (255, 255, 255), [(64, 40), (86, 68), (72, 68), (72, 90), (56, 90), (56, 68), (42, 68)])
    for rx, ry in ((16, 16), (112, 16), (16, 112), (112, 112)):
        pygame.draw.circle(s, (80, 100, 130), (rx, ry), 4)
    textures[TILE_EXIT] = _surf_to_rgb_array(s)

    # Secret elevator
    s = pygame.Surface((T, T))
    s.fill((142, 134, 196))
    pygame.draw.rect(s, (170, 162, 216), (6, 6, 116, 116), border_radius=4)
    pygame.draw.rect(s, (92, 84, 146), (6, 6, 116, 116), 4, border_radius=4)
    pygame.draw.rect(s, (64, 56, 112), (26, 20, 76, 88), border_radius=8)
    pygame.draw.rect(s, (255, 208, 96), (32, 26, 64, 76), border_radius=6)
    # star
    star = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = 24 if i % 2 == 0 else 10
        star.append((64 + math.cos(ang) * rr, 64 + math.sin(ang) * rr))
    pygame.draw.polygon(s, (255, 248, 214), star)
    pygame.draw.polygon(s, (214, 146, 40), star, 2)
    textures[TILE_SECRET_EXIT] = _surf_to_rgb_array(s)

    # Sliding doors with frame trim, porthole, handle grooves
    for tile_id, trim, dark in (
        (TILE_DOOR, (118, 194, 248), (62, 120, 176)),
        (TILE_DOOR_BLUE, (66, 134, 246), (36, 78, 168)),
        (TILE_DOOR_GOLD, (246, 194, 62), (176, 128, 28)),
    ):
        s = pygame.Surface((T, T))
        s.fill((118, 140, 170))
        pygame.draw.rect(s, (150, 172, 200), (4, 4, 120, 120))
        pygame.draw.rect(s, (72, 92, 122), (0, 0, 128, 128), 5)
        pygame.draw.rect(s, (176, 196, 220), (10, 8, 108, 114), border_radius=3)
        pygame.draw.line(s, (70, 90, 118), (64, 6), (64, 122), 4)
        pygame.draw.line(s, (210, 226, 242), (62, 6), (62, 122), 1)
        pygame.draw.rect(s, trim, (12, 16, 104, 16), border_radius=3)
        pygame.draw.rect(s, trim, (12, 96, 104, 16), border_radius=3)
        pygame.draw.rect(s, dark, (12, 28, 104, 3))
        pygame.draw.rect(s, dark, (12, 93, 104, 3))
        # porthole
        pygame.draw.circle(s, (78, 98, 130), (64, 64), 22)
        pygame.draw.circle(s, (168, 220, 246), (64, 64), 17)
        pygame.draw.circle(s, (214, 242, 255), (64, 64), 17, 2)
        pygame.draw.arc(s, (255, 255, 255), (50, 50, 22, 22), 0.6, 2.4, 3)
        # rivets
        for rx in (18, 110):
            for ry in (12, 116):
                pygame.draw.circle(s, (80, 98, 126), (rx, ry), 3)
        if tile_id != TILE_DOOR:
            # keycard reader
            pygame.draw.rect(s, (50, 62, 86), (100, 52, 16, 26), border_radius=3)
            pygame.draw.rect(s, trim, (103, 56, 10, 8), border_radius=2)
            pygame.draw.circle(s, (255, 240, 180), (108, 72), 3)
        textures[tile_id] = _surf_to_rgb_array(s)

    # Door jamb / frame: darker metal with a vertical trim and bolts
    s = pygame.Surface((T, T))
    s.fill((78, 98, 128))
    pygame.draw.rect(s, (104, 126, 158), (8, 0, 112, 128))
    pygame.draw.rect(s, (58, 76, 104), (0, 0, 10, 128))
    pygame.draw.rect(s, (58, 76, 104), (118, 0, 10, 128))
    pygame.draw.rect(s, (132, 196, 240), (54, 0, 20, 128))
    pygame.draw.rect(s, (206, 236, 255), (58, 0, 5, 128))
    for y in (16, 48, 80, 112):
        pygame.draw.circle(s, (62, 80, 108), (28, y), 5)
        pygame.draw.circle(s, (190, 206, 226), (27, y - 1), 2)
        pygame.draw.circle(s, (62, 80, 108), (100, y), 5)
        pygame.draw.circle(s, (190, 206, 226), (99, y - 1), 2)
    textures[JAMB_TEX] = _surf_to_rgb_array(s)

    return textures


def _spr() -> pygame.Surface:
    s = pygame.Surface((SPRITE, SPRITE), pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    return s


SKIN = (252, 220, 198)
SKIN_SHADE = (232, 188, 166)
OUT = (58, 62, 96)


def _outline_rect(s, color, rect, radius=4, width=2):
    pygame.draw.rect(s, color, rect, border_radius=radius)
    pygame.draw.rect(s, OUT, rect, width, border_radius=radius)


def _draw_humanoid(kind: str, pose: str) -> pygame.Surface:
    s = _spr()
    boss = kind in ("boss", "boss2", "boss3")
    if pose == "dead":
        coat = {
            "researcher": (236, 242, 250),
            "guard": (92, 128, 180),
            "elite": (78, 146, 156),
            "boss": (138, 108, 206),
            "boss2": (76, 178, 198),
            "boss3": (94, 82, 168),
        }[kind]
        pygame.draw.ellipse(s, (40, 56, 82, 80), (18, 104, 92, 16))
        pygame.draw.ellipse(s, coat, (22, 86, 78, 28))
        pygame.draw.ellipse(s, OUT, (22, 86, 78, 28), 2)
        pygame.draw.circle(s, SKIN, (34, 96), 13)
        pygame.draw.circle(s, OUT, (34, 96), 13, 2)
        hat = {"researcher": (150, 168, 196), "guard": (70, 100, 146), "elite": (104, 86, 166), "boss": (86, 186, 236), "boss2": (130, 232, 252), "boss3": (244, 210, 118)}[kind]
        pygame.draw.ellipse(s, hat, (20, 84, 26, 14))
        for sx, sy in ((48, 70), (66, 62), (82, 74)):
            pygame.draw.circle(s, (255, 220, 90), (sx, sy), 4)
            pygame.draw.circle(s, (226, 160, 40), (sx, sy), 4, 1)
        # closed eyes
        pygame.draw.line(s, OUT, (28, 96), (34, 96), 2)
        pygame.draw.line(s, OUT, (38, 98), (44, 96), 2)
        return s

    cx = 64
    bob = 3 if pose == "walk" else 0
    hurt = pose == "hurt"
    scale = 1.08 if boss else 1.0

    pygame.draw.ellipse(s, (40, 56, 82, 90), (28, 114, 72, 12))

    # legs
    pants = {
        "researcher": (92, 108, 140),
        "guard": (58, 76, 108),
        "elite": (48, 78, 96),
        "boss": (72, 62, 122),
        "boss2": (52, 92, 118),
        "boss3": (56, 48, 102),
    }[kind]
    step = 6 if pose == "walk" else 0
    pygame.draw.rect(s, pants, (46, 86 - bob, 14, 28 - step), border_radius=5)
    pygame.draw.rect(s, pants, (68, 86 - bob, 14, 28 + step // 2), border_radius=5)
    pygame.draw.rect(s, OUT, (46, 86 - bob, 14, 28 - step), 2, border_radius=5)
    pygame.draw.rect(s, OUT, (68, 86 - bob, 14, 28 + step // 2), 2, border_radius=5)
    boot = (48, 52, 78)
    pygame.draw.ellipse(s, boot, (42, 108 - step, 22, 10))
    pygame.draw.ellipse(s, boot, (66, 110 + step // 2, 22, 10))

    # torso
    coats = {
        "researcher": (244, 248, 252),
        "guard": (98, 136, 188),
        "elite": (86, 154, 162),
        "boss": (150, 118, 216),
        "boss2": (92, 192, 212),
        "boss3": (106, 92, 182),
    }[kind]
    body = (255, 176, 186) if hurt else coats
    bw = 46 if not boss else 56
    top = 52 - bob
    _outline_rect(s, body, (cx - bw // 2, top, bw, 40), 10)

    if kind == "researcher":
        # lab coat lapels and buttons
        pygame.draw.polygon(s, (206, 220, 236), [(cx, top + 4), (cx - 10, top + 22), (cx - 4, top + 22)])
        pygame.draw.polygon(s, (206, 220, 236), [(cx, top + 4), (cx + 10, top + 22), (cx + 4, top + 22)])
        pygame.draw.line(s, (170, 190, 214), (cx, top + 8), (cx, top + 36), 2)
        for by in (top + 16, top + 26):
            pygame.draw.circle(s, (120, 150, 186), (cx + 7, by), 2)
        # pocket with pens
        pygame.draw.rect(s, (220, 232, 244), (cx - 18, top + 20, 12, 10), border_radius=2)
        pygame.draw.line(s, (255, 140, 160), (cx - 15, top + 16), (cx - 15, top + 24), 2)
        pygame.draw.line(s, (90, 160, 230), (cx - 11, top + 16), (cx - 11, top + 24), 2)
        # ID badge
        pygame.draw.rect(s, (255, 236, 170), (cx + 8, top + 18, 10, 8), border_radius=1)
    elif kind == "guard":
        # parka straps and belt
        pygame.draw.rect(s, (70, 98, 146), (cx - 16, top + 4, 6, 32), border_radius=2)
        pygame.draw.rect(s, (70, 98, 146), (cx + 10, top + 4, 6, 32), border_radius=2)
        pygame.draw.rect(s, (52, 64, 92), (cx - bw // 2, top + 30, bw, 6))
        pygame.draw.rect(s, (246, 206, 96), (cx - 4, top + 30, 8, 6), border_radius=1)
        # shoulder patches
        pygame.draw.circle(s, (150, 184, 224), (cx - bw // 2 + 4, top + 8), 6)
        pygame.draw.circle(s, (150, 184, 224), (cx + bw // 2 - 4, top + 8), 6)
    elif kind == "elite":
        pygame.draw.rect(s, (60, 110, 122), (cx - bw // 2 + 4, top + 8, bw - 8, 8), border_radius=3)
        pygame.draw.polygon(s, (255, 150, 176), [(cx, top + 18), (cx + 8, top + 28), (cx, top + 36), (cx - 8, top + 28)])
        pygame.draw.rect(s, (48, 70, 90), (cx - bw // 2, top + 30, bw, 6))
        pygame.draw.circle(s, (120, 96, 186), (cx - bw // 2 - 2, top + 6), 8)
        pygame.draw.circle(s, (120, 96, 186), (cx + bw // 2 + 2, top + 6), 8)
        pygame.draw.circle(s, OUT, (cx - bw // 2 - 2, top + 6), 8, 2)
        pygame.draw.circle(s, OUT, (cx + bw // 2 + 2, top + 6), 8, 2)
    elif kind == "boss2":
        # Prof. Jégcsapp: cryo-lab coat with frost coils, crystal core, icicle pauldrons
        pygame.draw.line(s, (54, 134, 156), (cx, top + 4), (cx, top + 38), 2)
        pygame.draw.polygon(s, (176, 246, 255), [(cx, top + 8), (cx + 10, top + 20), (cx, top + 32), (cx - 10, top + 20)])
        pygame.draw.polygon(s, OUT, [(cx, top + 8), (cx + 10, top + 20), (cx, top + 32), (cx - 10, top + 20)], 2)
        pygame.draw.circle(s, (240, 255, 255), (cx, top + 20), 4)
        # Cryo shoulder canisters
        pygame.draw.rect(s, (148, 226, 246), (cx - bw // 2 - 8, top - 2, 14, 18), border_radius=5)
        pygame.draw.rect(s, OUT, (cx - bw // 2 - 8, top - 2, 14, 18), 2, border_radius=5)
        pygame.draw.rect(s, (148, 226, 246), (cx + bw // 2 - 6, top - 2, 14, 18), border_radius=5)
        pygame.draw.rect(s, OUT, (cx + bw // 2 - 6, top - 2, 14, 18), 2, border_radius=5)
        pygame.draw.rect(s, (112, 232, 210), (cx - 16, top + 32, 32, 5), border_radius=2)
    elif kind == "boss3":
        # Director Frostmoon: royal indigo director coat, gold-frost epaulettes, lunar crest medallion
        pygame.draw.rect(s, (236, 214, 140), (cx - 10, 48 - bob, 20, 40), border_radius=3)
        pygame.draw.rect(s, (158, 142, 224), (cx - 7, 50 - bob, 14, 34), border_radius=2)
        for ex in (cx - 29, cx + 11):
            _outline_rect(s, (246, 212, 114), (ex, 46 - bob, 18, 9), 4)
        pygame.draw.circle(s, (250, 226, 134), (cx, 63 - bob), 7)
        pygame.draw.circle(s, (158, 142, 224), (cx + 3, 61 - bob), 5)
        pygame.draw.rect(s, (62, 54, 114), (cx - 24, 78 - bob, 48, 7), border_radius=2)
        pygame.draw.rect(s, (246, 214, 118), (cx - 6, 77 - bob, 12, 9), border_radius=2)
    else:
        # boss coat with glowing core and shoulder armour
        pygame.draw.line(s, (110, 84, 176), (cx, top + 4), (cx, top + 38), 2)
        pygame.draw.circle(s, (90, 230, 255), (cx, top + 20), 10)
        pygame.draw.circle(s, (220, 250, 255), (cx, top + 20), 5)
        pygame.draw.circle(s, OUT, (cx, top + 20), 10, 2)
        pygame.draw.circle(s, (96, 190, 236), (cx - bw // 2 - 2, top + 8), 11)
        pygame.draw.circle(s, (96, 190, 236), (cx + bw // 2 + 2, top + 8), 11)
        pygame.draw.circle(s, OUT, (cx - bw // 2 - 2, top + 8), 11, 2)
        pygame.draw.circle(s, OUT, (cx + bw // 2 + 2, top + 8), 11, 2)
        pygame.draw.rect(s, (255, 214, 102), (cx - 14, top + 32, 28, 5), border_radius=2)

    # arms
    arm = coats if not hurt else (255, 176, 186)
    if kind == "researcher":
        arm = (232, 238, 246)
    pygame.draw.rect(s, arm, (cx - bw // 2 - 8, top + 8, 12, 26), border_radius=5)
    pygame.draw.rect(s, OUT, (cx - bw // 2 - 8, top + 8, 12, 26), 2, border_radius=5)
    pygame.draw.rect(s, arm, (cx + bw // 2 - 4, top + 8, 12, 26), border_radius=5)
    pygame.draw.rect(s, OUT, (cx + bw // 2 - 4, top + 8, 12, 26), 2, border_radius=5)
    # hands
    pygame.draw.circle(s, SKIN, (cx - bw // 2 - 2, top + 34), 5)
    pygame.draw.circle(s, SKIN, (cx + bw // 2 + 2, top + 34), 5)

    # weapon
    gun = {
        "researcher": (110, 150, 196),
        "guard": (64, 78, 104),
        "elite": (70, 64, 120),
        "boss": (64, 150, 220),
        "boss2": (74, 196, 216),
        "boss3": (122, 104, 204),
    }[kind]
    gy = top + (16 if pose == "attack" else 26)
    gx = cx + bw // 2 - 2
    pygame.draw.rect(s, gun, (gx, gy, 26 if not boss else 32, 8), border_radius=3)
    pygame.draw.rect(s, OUT, (gx, gy, 26 if not boss else 32, 8), 2, border_radius=3)
    pygame.draw.rect(s, (180, 230, 255), (gx + 4, gy + 2, 12, 3), border_radius=1)
    if boss:
        pygame.draw.rect(s, gun, (cx - bw // 2 - 28, gy, 30, 8), border_radius=3)
        pygame.draw.rect(s, OUT, (cx - bw // 2 - 28, gy, 30, 8), 2, border_radius=3)
    if pose == "attack":
        mx = gx + (28 if not boss else 34)
        pygame.draw.circle(s, (170, 244, 255), (mx, gy + 4), 9)
        pygame.draw.circle(s, (255, 255, 255), (mx, gy + 4), 4)
        if boss:
            pygame.draw.circle(s, (170, 244, 255), (cx - bw // 2 - 32, gy + 4), 9)
            pygame.draw.circle(s, (255, 255, 255), (cx - bw // 2 - 32, gy + 4), 4)

    # head
    hy = 32 - bob
    hr = 18 if not boss else 20
    pygame.draw.circle(s, SKIN, (cx, hy), hr)
    pygame.draw.circle(s, OUT, (cx, hy), hr, 2)
    pygame.draw.ellipse(s, SKIN_SHADE, (cx - 6, hy + 8, 12, 5))

    if kind == "researcher":
        # grey hair + round glasses
        pygame.draw.arc(s, (120, 128, 150), (cx - hr, hy - hr - 2, hr * 2, hr * 2), 0.2, math.pi - 0.2, 8)
        pygame.draw.circle(s, (150, 156, 176), (cx - 14, hy - 8), 7)
        pygame.draw.circle(s, (150, 156, 176), (cx + 14, hy - 8), 7)
        pygame.draw.circle(s, (70, 90, 130), (cx - 7, hy + 1), 6, 2)
        pygame.draw.circle(s, (70, 90, 130), (cx + 7, hy + 1), 6, 2)
        pygame.draw.line(s, (70, 90, 130), (cx - 1, hy + 1), (cx + 1, hy + 1), 2)
        pygame.draw.circle(s, (50, 54, 86), (cx - 7, hy + 1), 2)
        pygame.draw.circle(s, (50, 54, 86), (cx + 7, hy + 1), 2)
        # small smile / frown
        pygame.draw.arc(s, (170, 100, 110), (cx - 6, hy + 6, 12, 8), math.pi + 0.3, 2 * math.pi - 0.3, 2)
    elif kind == "guard":
        # helmet
        pygame.draw.ellipse(s, (68, 100, 148), (cx - hr - 2, hy - hr - 4, hr * 2 + 4, hr + 8))
        pygame.draw.rect(s, (52, 78, 120), (cx - hr - 3, hy - 6, hr * 2 + 6, 6), border_radius=2)
        pygame.draw.rect(s, (255, 206, 96), (cx - 6, hy - hr - 1, 12, 5), border_radius=2)
        # eyes
        pygame.draw.circle(s, (255, 255, 255), (cx - 7, hy + 2), 4)
        pygame.draw.circle(s, (255, 255, 255), (cx + 7, hy + 2), 4)
        pygame.draw.circle(s, (46, 48, 78), (cx - 6, hy + 2), 2)
        pygame.draw.circle(s, (46, 48, 78), (cx + 8, hy + 2), 2)
        # chin strap
        pygame.draw.line(s, (52, 78, 120), (cx - 12, hy + 4), (cx - 6, hy + 16), 2)
        pygame.draw.line(s, (52, 78, 120), (cx + 12, hy + 4), (cx + 6, hy + 16), 2)
    elif kind == "elite":
        pygame.draw.ellipse(s, (108, 88, 170), (cx - hr - 2, hy - hr - 3, hr * 2 + 4, hr + 6))
        pygame.draw.rect(s, (255, 120, 156), (cx - 14, hy - 3, 28, 9), border_radius=4)
        pygame.draw.rect(s, (255, 210, 224), (cx - 10, hy - 1, 8, 3), border_radius=1)
        pygame.draw.rect(s, (78, 62, 130), (cx - hr - 1, hy - 8, hr * 2 + 2, 4))
    elif kind == "boss2":
        # Prof. Jégcsapp: crystalline icicle hair crown, glowing cyan cryo-visor, frosty beard
        for pts in (
            [(cx - 16, hy - 10), (cx - 22, hy - 28), (cx - 6, hy - 16)],
            [(cx - 8, hy - 14), (cx, hy - 34), (cx + 8, hy - 14)],
            [(cx + 6, hy - 16), (cx + 22, hy - 28), (cx + 16, hy - 10)],
        ):
            pygame.draw.polygon(s, (162, 238, 255), pts)
            pygame.draw.polygon(s, OUT, pts, 2)
        # Cryo-visor goggles
        pygame.draw.rect(s, (78, 226, 248), (cx - 16, hy - 5, 32, 10), border_radius=5)
        pygame.draw.rect(s, OUT, (cx - 16, hy - 5, 32, 10), 2, border_radius=5)
        pygame.draw.rect(s, (232, 254, 255), (cx - 12, hy - 3, 10, 4), border_radius=2)
        # Pointed frost beard
        beard = [(cx - 12, hy + 8), (cx + 12, hy + 8), (cx, hy + 24)]
        pygame.draw.polygon(s, (216, 244, 255), beard)
        pygame.draw.polygon(s, OUT, beard, 2)
    elif kind == "boss3":
        # Director Frostmoon: silver swept hair, gilded crescent-moon director crown, amber visor, goatee
        pygame.draw.ellipse(s, (214, 226, 246), (cx - hr - 5, hy - hr - 4, hr * 2 + 10, hr + 8))
        pygame.draw.ellipse(s, OUT, (cx - hr - 5, hy - hr - 4, hr * 2 + 10, hr + 8), 2)
        pygame.draw.rect(s, (96, 84, 166), (cx - 18, hy - hr - 6, 36, 10), border_radius=4)
        pygame.draw.rect(s, OUT, (cx - 18, hy - hr - 6, 36, 10), 2, border_radius=4)
        pygame.draw.circle(s, (252, 218, 112), (cx, hy - hr - 11), 10)
        pygame.draw.circle(s, OUT, (cx, hy - hr - 11), 10, 2)
        pygame.draw.circle(s, (106, 92, 182), (cx + 4, hy - hr - 13), 7)
        pygame.draw.rect(s, (255, 198, 92), (cx - 16, hy - 5, 32, 10), border_radius=5)
        pygame.draw.rect(s, OUT, (cx - 16, hy - 5, 32, 10), 2, border_radius=5)
        pygame.draw.rect(s, (255, 246, 204), (cx - 12, hy - 3, 10, 4), border_radius=2)
        pygame.draw.line(s, (86, 78, 134), (cx - 14, hy - 9), (cx - 4, hy - 6), 2)
        pygame.draw.line(s, (86, 78, 134), (cx + 14, hy - 9), (cx + 4, hy - 6), 2)
        goatee = [(cx - 7, hy + 10), (cx + 7, hy + 10), (cx, hy + 21)]
        pygame.draw.polygon(s, (216, 226, 244), goatee)
        pygame.draw.polygon(s, OUT, goatee, 2)
    else:
        # boss: wild blue hair, goggles, grin
        pygame.draw.circle(s, (92, 196, 240), (cx - 14, hy - 14), 10)
        pygame.draw.circle(s, (92, 196, 240), (cx + 12, hy - 16), 11)
        pygame.draw.circle(s, (120, 214, 248), (cx, hy - 20), 10)
        pygame.draw.circle(s, (92, 196, 240), (cx - 20, hy - 4), 7)
        pygame.draw.circle(s, (92, 196, 240), (cx + 20, hy - 6), 7)
        pygame.draw.rect(s, (255, 96, 136), (cx - 16, hy - 4, 32, 10), border_radius=5)
        pygame.draw.rect(s, (255, 220, 230), (cx - 12, hy - 2, 8, 4), border_radius=2)
        pygame.draw.arc(s, (150, 70, 96), (cx - 8, hy + 6, 16, 10), math.pi + 0.2, 2 * math.pi - 0.2, 2)
        # eyebrows
        pygame.draw.line(s, (70, 80, 130), (cx - 14, hy - 8), (cx - 4, hy - 5), 2)
        pygame.draw.line(s, (70, 80, 130), (cx + 14, hy - 8), (cx + 4, hy - 5), 2)

    if hurt:
        # impact sparkles
        for sx, sy in ((cx + 22, hy - 10), (cx + 28, hy + 4), (cx - 24, hy - 6)):
            pygame.draw.circle(s, (255, 230, 120), (sx, sy), 3)

    return s


def build_sprites() -> dict[str, pygame.Surface]:
    sprites: dict[str, pygame.Surface] = {}
    for kind in ("researcher", "guard", "elite", "boss", "boss2", "boss3"):
        for pose in ("idle", "walk", "attack", "hurt", "dead"):
            sprites[f"{kind}_{pose}"] = _draw_humanoid(kind, pose)

    # Small fish
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 70), (34, 104, 60, 12))
    pygame.draw.ellipse(s, (255, 164, 108), (30, 72, 56, 30))
    pygame.draw.ellipse(s, OUT, (30, 72, 56, 30), 2)
    pygame.draw.polygon(s, (240, 128, 78), [(82, 87), (104, 70), (104, 104)])
    pygame.draw.polygon(s, OUT, [(82, 87), (104, 70), (104, 104)], 2)
    pygame.draw.polygon(s, (255, 190, 140), [(52, 72), (64, 58), (72, 74)])
    pygame.draw.ellipse(s, (255, 222, 188), (40, 84, 28, 10))
    pygame.draw.circle(s, (255, 255, 255), (44, 82), 5)
    pygame.draw.circle(s, (50, 50, 84), (45, 82), 3)
    pygame.draw.arc(s, (200, 100, 70), (36, 86, 12, 8), 3.4, 5.6, 2)
    sprites["fish_small"] = s

    # Big fish on a plate
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 70), (18, 106, 92, 14))
    pygame.draw.ellipse(s, (226, 242, 255), (14, 88, 100, 26))
    pygame.draw.ellipse(s, (170, 200, 230), (14, 88, 100, 26), 2)
    pygame.draw.ellipse(s, (255, 126, 142), (22, 58, 72, 38))
    pygame.draw.ellipse(s, OUT, (22, 58, 72, 38), 2)
    pygame.draw.polygon(s, (232, 92, 118), [(90, 76), (114, 56), (114, 96)])
    pygame.draw.polygon(s, OUT, [(90, 76), (114, 56), (114, 96)], 2)
    pygame.draw.ellipse(s, (255, 206, 214), (36, 74, 36, 12))
    pygame.draw.circle(s, (255, 255, 255), (38, 70), 6)
    pygame.draw.circle(s, (50, 50, 84), (39, 70), 3)
    # lemon slice
    pygame.draw.circle(s, (255, 226, 110), (70, 60), 8)
    pygame.draw.circle(s, (240, 190, 60), (70, 60), 8, 2)
    sprites["fish_big"] = s

    def snowball(s, x, y, r):
        pygame.draw.circle(s, (246, 252, 255), (x, y), r)
        pygame.draw.circle(s, (168, 206, 238), (x, y), r, 2)
        pygame.draw.circle(s, (255, 255, 255), (x - r // 3, y - r // 3), max(2, r // 4))

    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 70), (28, 104, 72, 12))
    pygame.draw.ellipse(s, (176, 210, 240), (24, 92, 80, 20))
    for x, y, r in ((44, 90, 16), (78, 90, 16), (60, 74, 18), (52, 96, 12), (72, 96, 12)):
        snowball(s, x, y, r)
    sprites["snow_small"] = s

    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 70), (18, 106, 92, 12))
    pygame.draw.rect(s, (112, 164, 216), (24, 78, 80, 32), border_radius=6)
    pygame.draw.rect(s, (74, 118, 170), (24, 78, 80, 32), 3, border_radius=6)
    pygame.draw.rect(s, (160, 206, 240), (30, 84, 68, 6), border_radius=2)
    for x, y, r in ((42, 74, 16), (64, 68, 18), (86, 74, 16), (52, 56, 14), (76, 54, 14), (64, 44, 12)):
        snowball(s, x, y, r)
    sprites["snow_big"] = s

    # Ice rifle pickup
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 70), (20, 100, 88, 12))
    pygame.draw.rect(s, (78, 156, 226), (16, 62, 96, 18), border_radius=6)
    pygame.draw.rect(s, (190, 234, 255), (24, 66, 76, 6), border_radius=3)
    pygame.draw.rect(s, OUT, (16, 62, 96, 18), 2, border_radius=6)
    pygame.draw.rect(s, (64, 104, 160), (36, 78, 16, 22), border_radius=3)
    pygame.draw.rect(s, OUT, (36, 78, 16, 22), 2, border_radius=3)
    pygame.draw.rect(s, (96, 176, 236), (56, 74, 28, 14), border_radius=3)
    pygame.draw.polygon(s, (210, 242, 255), [(108, 64), (122, 71), (108, 78)])
    sprites["weapon_rifle"] = s

    # Spreader pickup
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 70), (18, 102, 92, 12))
    pygame.draw.rect(s, (124, 110, 214), (22, 58, 78, 36), border_radius=8)
    pygame.draw.rect(s, OUT, (22, 58, 78, 36), 2, border_radius=8)
    for yy in (64, 76):
        pygame.draw.rect(s, (186, 236, 255), (28, yy, 60, 6), border_radius=3)
    pygame.draw.circle(s, (255, 214, 102), (40, 76), 6)
    for ox in (100, 108):
        pygame.draw.rect(s, (150, 140, 230), (96, 60, 18, 10), border_radius=3)
        pygame.draw.rect(s, (150, 140, 230), (96, 80, 18, 10), border_radius=3)
    sprites["weapon_spreader"] = s

    for kname, kcol, mark in (("key_blue", (74, 148, 250), (210, 230, 255)), ("key_gold", (248, 198, 66), (255, 240, 190))):
        s = _spr()
        pygame.draw.ellipse(s, (40, 56, 82, 70), (36, 104, 56, 12))
        pygame.draw.rect(s, kcol, (38, 42, 52, 62), border_radius=8)
        pygame.draw.rect(s, OUT, (38, 42, 52, 62), 3, border_radius=8)
        pygame.draw.rect(s, mark, (46, 52, 36, 14), border_radius=3)
        pygame.draw.circle(s, (255, 255, 255), (64, 84), 9)
        pygame.draw.circle(s, OUT, (64, 84), 9, 2)
        pygame.draw.rect(s, (255, 255, 255), (60, 46, 8, 4), border_radius=1)
        sprites[kname] = s

    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 70), (36, 106, 56, 12))
    pts = [(64, 24), (96, 66), (64, 108), (32, 66)]
    pygame.draw.polygon(s, (126, 226, 255), pts)
    pygame.draw.polygon(s, (216, 248, 255), [(64, 34), (80, 66), (64, 96), (48, 66)])
    pygame.draw.polygon(s, (70, 156, 210), pts, 3)
    pygame.draw.line(s, (255, 255, 255), (54, 52), (62, 40), 2)
    sprites["treasure_crystal"] = s

    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 70), (30, 108, 68, 12))
    pygame.draw.rect(s, (186, 132, 36), (36, 96, 56, 16), border_radius=4)
    pygame.draw.rect(s, (226, 170, 56), (42, 90, 44, 10), border_radius=3)
    pygame.draw.ellipse(s, (250, 206, 70), (40, 36, 48, 58))
    pygame.draw.ellipse(s, OUT, (40, 36, 48, 58), 2)
    pygame.draw.ellipse(s, (255, 238, 168), (50, 54, 28, 32))
    pygame.draw.polygon(s, (238, 146, 48), [(64, 52), (72, 60), (56, 60)])
    pygame.draw.circle(s, (78, 56, 22), (56, 48), 3)
    pygame.draw.circle(s, (78, 56, 22), (72, 48), 3)
    pygame.draw.ellipse(s, (236, 176, 60), (28, 58, 16, 28))
    pygame.draw.ellipse(s, (236, 176, 60), (84, 58, 16, 28))
    sprites["treasure_trophy"] = s


    # ------------------------------------------------------------ decorative props (Episode 2+)
    # 1. Ice Penguin Statue (solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 75), (22, 110, 84, 14))
    # Tiered frost pedestal
    _outline_rect(s, (152, 198, 232), (24, 96, 80, 18), 5)
    _outline_rect(s, (176, 218, 246), (32, 84, 64, 14), 4)
    pygame.draw.line(s, (230, 248, 255), (36, 88), (90, 88), 2)
    # Sculpted crystal penguin body
    pygame.draw.ellipse(s, (168, 228, 252), (42, 36, 44, 52))
    pygame.draw.ellipse(s, (108, 174, 216), (42, 36, 44, 52), 2)
    # Translucent belly facet
    pygame.draw.ellipse(s, (226, 248, 255), (50, 48, 28, 34))
    # Sculpted wings
    pygame.draw.polygon(s, (144, 212, 246), [(44, 48), (28, 66), (42, 76)])
    pygame.draw.polygon(s, (108, 174, 216), [(44, 48), (28, 66), (42, 76)], 2)
    pygame.draw.polygon(s, (144, 212, 246), [(84, 48), (100, 66), (86, 76)])
    pygame.draw.polygon(s, (108, 174, 216), [(84, 48), (100, 66), (86, 76)], 2)
    # Head & ice beak
    pygame.draw.circle(s, (182, 236, 255), (64, 30), 17)
    pygame.draw.circle(s, (108, 174, 216), (64, 30), 17, 2)
    pygame.draw.polygon(s, (214, 246, 255), [(58, 32), (70, 32), (64, 41)])
    pygame.draw.polygon(s, (108, 174, 216), [(58, 32), (70, 32), (64, 41)], 2)
    # Crystal sparkles
    for sx, sy in ((46, 22), (82, 28), (56, 56), (76, 72)):
        pygame.draw.line(s, (255, 255, 255), (sx - 4, sy), (sx + 4, sy), 2)
        pygame.draw.line(s, (255, 255, 255), (sx, sy - 4), (sx, sy + 4), 2)
    sprites["prop_ice_statue"] = s

    # 2. Cryo-Lab Table with beakers (solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 70), (14, 108, 100, 14))
    # Table legs
    _outline_rect(s, (132, 158, 192), (22, 68, 10, 46), 3)
    _outline_rect(s, (132, 158, 192), (96, 68, 10, 46), 3)
    _outline_rect(s, (158, 184, 214), (30, 88, 68, 8), 2)
    # Frosted lab tabletop
    _outline_rect(s, (214, 232, 248), (12, 56, 104, 16), 5)
    pygame.draw.line(s, (246, 252, 255), (18, 60), (110, 60), 2)
    # Cyan bubbling flask
    pygame.draw.polygon(s, (134, 234, 248), [(28, 56), (48, 56), (42, 36), (34, 36)])
    pygame.draw.polygon(s, OUT, [(28, 56), (48, 56), (42, 36), (34, 36)], 2)
    pygame.draw.rect(s, (226, 244, 255), (35, 28, 6, 10), border_radius=2)
    pygame.draw.circle(s, (236, 255, 255), (38, 48), 3)
    # Pink/lavender test tube rack
    _outline_rect(s, (176, 194, 222), (56, 44, 28, 12), 2)
    for tx, col in ((61, (255, 154, 184)), (70, (148, 236, 186)), (79, (255, 216, 120))):
        pygame.draw.rect(s, col, (tx - 2, 30, 5, 18), border_radius=2)
        pygame.draw.rect(s, OUT, (tx - 2, 30, 5, 18), 1, border_radius=2)
    # Small microscope / notepad on right
    _outline_rect(s, (118, 150, 198), (90, 32, 14, 24), 3)
    pygame.draw.circle(s, (196, 236, 255), (97, 38), 4)
    sprites["prop_lab_table"] = s

    # 3. Pastel Lab Chair (non-solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 65), (34, 110, 60, 12))
    # Pedestal + casters
    pygame.draw.line(s, OUT, (64, 86), (64, 108), 5)
    pygame.draw.line(s, (130, 152, 186), (42, 112), (86, 112), 4)
    pygame.draw.circle(s, OUT, (42, 114), 4)
    pygame.draw.circle(s, OUT, (64, 114), 4)
    pygame.draw.circle(s, OUT, (86, 114), 4)
    # Seat cushion
    _outline_rect(s, (164, 144, 224), (36, 74, 56, 14), 6)
    # Backrest
    _outline_rect(s, (186, 166, 238), (42, 34, 44, 38), 10)
    pygame.draw.ellipse(s, (218, 204, 252), (50, 42, 28, 20))
    sprites["prop_chair"] = s

    # 4. Lab Filing & Specimen Cabinet (solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 75), (24, 110, 80, 14))
    _outline_rect(s, (156, 204, 214), (26, 20, 76, 94), 7)
    # Top glass specimen showcase
    _outline_rect(s, (218, 244, 252), (34, 28, 60, 32), 4)
    for jx, col in ((44, (130, 232, 248)), (64, (255, 168, 192)), (84, (160, 236, 188))):
        pygame.draw.rect(s, col, (jx - 6, 38, 12, 18), border_radius=3)
        pygame.draw.rect(s, OUT, (jx - 6, 38, 12, 18), 1, border_radius=3)
        pygame.draw.rect(s, (120, 148, 182), (jx - 5, 35, 10, 4), border_radius=1)
    # Three lower drawers
    for dy in (66, 82, 98):
        _outline_rect(s, (186, 224, 232), (34, dy, 60, 12), 3)
        pygame.draw.rect(s, (246, 214, 118), (56, dy + 4, 16, 4), border_radius=2)
    sprites["prop_cabinet"] = s

    # 5. Glowing Cryo-Pod Chamber (solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 80), (24, 112, 80, 14))
    # Metallic base & cap
    _outline_rect(s, (112, 150, 192), (26, 98, 76, 16), 6)
    _outline_rect(s, (112, 150, 192), (26, 14, 76, 16), 6)
    pygame.draw.rect(s, (116, 236, 212), (46, 103, 36, 6), border_radius=3)
    # Glowing glass cylinder
    _outline_rect(s, (132, 230, 250), (32, 28, 64, 72), 6)
    pygame.draw.rect(s, (194, 248, 255), (40, 32, 14, 64), border_radius=4)
    # Rising cryo bubbles & frost crystal inside
    for bx, by, br in ((56, 78, 6), (72, 62, 5), (62, 46, 7), (76, 82, 4)):
        pygame.draw.circle(s, (232, 254, 255), (bx, by), br)
        pygame.draw.circle(s, (92, 188, 220), (bx, by), br, 1)
    # Side struts
    pygame.draw.line(s, (82, 116, 156), (32, 30), (32, 98), 4)
    pygame.draw.line(s, (82, 116, 156), (96, 30), (96, 98), 4)
    sprites["prop_cryo_pod"] = s

    # 6. Archive Bookshelf (solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 75), (20, 110, 88, 14))
    _outline_rect(s, (178, 152, 134), (20, 18, 88, 96), 6)
    book_cols = [
        (134, 192, 246), (255, 160, 178), (146, 224, 182),
        (255, 218, 128), (186, 156, 236), (124, 216, 228),
    ]
    for si, sy in enumerate((26, 54, 82)):
        pygame.draw.rect(s, (124, 102, 92), (28, sy, 72, 22), border_radius=2)
        bx = 30
        for bi in range(7):
            bw = 8 + (bi + si) % 3
            bh = 16 + ((bi * 3 + si) % 5)
            col = book_cols[(bi + si * 2) % len(book_cols)]
            if bx + bw <= 98:
                pygame.draw.rect(s, col, (bx, sy + 22 - bh, bw, bh), border_radius=1)
                pygame.draw.rect(s, OUT, (bx, sy + 22 - bh, bw, bh), 1, border_radius=1)
            bx += bw + 1
    sprites["prop_bookshelf"] = s

    # 7. Free-standing Lab Console (solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 75), (26, 110, 76, 14))
    # Pedestal stand
    _outline_rect(s, (140, 168, 204), (44, 68, 40, 46), 6)
    # Angled control deck
    _outline_rect(s, (176, 204, 232), (24, 58, 80, 18), 5)
    for bx, col in ((34, (255, 134, 156)), (48, (132, 232, 184)), (62, (255, 218, 112)), (76, (128, 206, 255))):
        pygame.draw.rect(s, col, (bx, 63, 10, 7), border_radius=2)
    # Glowing monitor screen
    _outline_rect(s, (110, 142, 184), (26, 22, 76, 38), 6)
    pygame.draw.rect(s, (56, 108, 148), (33, 28, 62, 26), border_radius=4)
    # Cryo waveform graph
    pts = [(36, 44), (46, 36), (56, 46), (66, 32), (76, 42), (90, 35)]
    pygame.draw.lines(s, (132, 248, 232), False, pts, 3)
    sprites["prop_lab_console"] = s

    # 8. Frost-Flower Planter (non-solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 65), (34, 110, 60, 12))
    # Pastel ceramic pot
    pot = [(38, 76), (90, 76), (82, 112), (46, 112)]
    pygame.draw.polygon(s, (242, 188, 174), pot)
    pygame.draw.polygon(s, OUT, pot, 2)
    _outline_rect(s, (252, 208, 194), (34, 70, 60, 10), 4)
    # Crystalline frost leaves & ice blossoms
    for pts, col in (
        ([(64, 72), (42, 46), (56, 56)], (134, 224, 212)),
        ([(64, 72), (86, 46), (72, 56)], (134, 224, 212)),
        ([(64, 72), (34, 62), (52, 68)], (158, 236, 224)),
        ([(64, 72), (94, 62), (76, 68)], (158, 236, 224)),
        ([(64, 72), (54, 34), (64, 48), (74, 34)], (170, 236, 255)),
    ):
        pygame.draw.polygon(s, col, pts)
        pygame.draw.polygon(s, OUT, pts, 2)
    # Glowing crystal bloom
    pygame.draw.circle(s, (226, 248, 255), (64, 36), 8)
    pygame.draw.circle(s, (124, 204, 246), (64, 36), 8, 2)
    pygame.draw.circle(s, (255, 228, 140), (64, 36), 3)
    sprites["prop_snow_plant"] = s

    # ------------------------------------------------------------ fortress props (Episode 3)
    # 9. Carved Ice Citadel Column (solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 80), (24, 110, 80, 14))
    _outline_rect(s, (156, 186, 224), (26, 98, 76, 16), 4)
    _outline_rect(s, (182, 212, 244), (34, 88, 60, 12), 3)
    _outline_rect(s, (194, 228, 252), (40, 26, 48, 64), 4)
    for fx in (48, 58, 68, 78):
        pygame.draw.line(s, (148, 192, 232), (fx, 30), (fx, 86), 2)
    pygame.draw.line(s, (238, 250, 255), (44, 30), (44, 86), 3)
    _outline_rect(s, (176, 208, 242), (30, 14, 68, 14), 4)
    pygame.draw.rect(s, (242, 212, 134), (36, 24, 56, 4), border_radius=2)
    sprites["prop_ice_column"] = s

    # 10. Antarctic Citadel Hanging Banner (non-solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 60), (40, 110, 48, 12))
    _outline_rect(s, (172, 196, 228), (60, 18, 8, 96), 3)
    _outline_rect(s, (242, 206, 114), (26, 22, 76, 8), 4)
    pygame.draw.circle(s, (250, 224, 138), (64, 14), 7)
    pygame.draw.circle(s, OUT, (64, 14), 7, 2)
    banner_pts = [(34, 30), (94, 30), (94, 88), (64, 106), (34, 88)]
    pygame.draw.polygon(s, (132, 118, 208), banner_pts)
    pygame.draw.polygon(s, OUT, banner_pts, 2)
    inner_pts = [(40, 36), (88, 36), (88, 84), (64, 98), (40, 84)]
    pygame.draw.polygon(s, (244, 216, 132), inner_pts, 2)
    pygame.draw.circle(s, (218, 244, 255), (64, 62), 14)
    pygame.draw.circle(s, (132, 118, 208), (69, 59), 10)
    pygame.draw.circle(s, (255, 236, 160), (58, 63), 3)
    sprites["prop_banner"] = s

    # 11. Frost-Fire Brazier (solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 80), (26, 110, 76, 14))
    _outline_rect(s, (124, 148, 186), (48, 76, 32, 36), 5)
    _outline_rect(s, (152, 178, 216), (34, 102, 60, 12), 4)
    basin = [(24, 58), (104, 58), (90, 82), (38, 82)]
    pygame.draw.polygon(s, (148, 172, 212), basin)
    pygame.draw.polygon(s, OUT, basin, 2)
    _outline_rect(s, (240, 208, 126), (22, 54, 84, 8), 3)
    outer_flame = [(36, 54), (44, 30), (56, 44), (64, 18), (74, 42), (86, 28), (92, 54)]
    pygame.draw.polygon(s, (122, 224, 255), outer_flame)
    pygame.draw.polygon(s, (78, 168, 222), outer_flame, 2)
    inner_flame = [(48, 54), (54, 38), (64, 28), (74, 40), (80, 54)]
    pygame.draw.polygon(s, (220, 248, 255), inner_flame)
    pygame.draw.circle(s, (255, 246, 198), (64, 46), 7)
    sprites["prop_brazier"] = s

    # 12. Glacial Guard Armor Stand (solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 80), (26, 110, 76, 14))
    _outline_rect(s, (164, 140, 124), (32, 100, 64, 14), 4)
    _outline_rect(s, (148, 124, 108), (58, 72, 12, 30), 3)
    _outline_rect(s, (166, 202, 236), (40, 44, 48, 38), 8)
    pygame.draw.rect(s, (216, 238, 255), (48, 50, 32, 14), border_radius=4)
    pygame.draw.circle(s, (246, 212, 118), (64, 68), 5)
    for px in (28, 82):
        _outline_rect(s, (144, 182, 222), (px, 44, 18, 20), 6)
    pygame.draw.circle(s, (176, 212, 244), (64, 30), 15)
    pygame.draw.circle(s, OUT, (64, 30), 15, 2)
    pygame.draw.rect(s, (74, 104, 148), (52, 28, 24, 7), border_radius=3)
    plume = [(58, 16), (64, 6), (72, 16)]
    pygame.draw.polygon(s, (182, 148, 236), plume)
    pygame.draw.polygon(s, OUT, plume, 2)
    shield = [(76, 66), (100, 66), (98, 92), (88, 104), (78, 92)]
    pygame.draw.polygon(s, (132, 166, 218), shield)
    pygame.draw.polygon(s, OUT, shield, 2)
    pygame.draw.line(s, (246, 216, 128), (88, 70), (88, 98), 2)
    sprites["prop_armor_stand"] = s

    # 13. Citadel Ice Throne (solid)
    s = _spr()
    pygame.draw.ellipse(s, (40, 56, 82, 85), (18, 110, 92, 14))
    back_pts = [(32, 74), (36, 24), (50, 14), (64, 6), (78, 14), (92, 24), (96, 74)]
    pygame.draw.polygon(s, (164, 214, 246), back_pts)
    pygame.draw.polygon(s, OUT, back_pts, 2)
    velvet = [(42, 70), (45, 30), (64, 18), (83, 30), (86, 70)]
    pygame.draw.polygon(s, (148, 122, 214), velvet)
    pygame.draw.polygon(s, (246, 216, 126), velvet, 2)
    _outline_rect(s, (176, 220, 248), (26, 72, 76, 24), 5)
    pygame.draw.rect(s, (164, 136, 226), (36, 74, 56, 14), border_radius=4)
    _outline_rect(s, (148, 198, 236), (22, 62, 14, 48), 4)
    _outline_rect(s, (148, 198, 236), (92, 62, 14, 48), 4)
    pygame.draw.rect(s, (246, 216, 126), (22, 62, 14, 6), border_radius=2)
    pygame.draw.rect(s, (246, 216, 126), (92, 62, 14, 6), border_radius=2)
    _outline_rect(s, (138, 178, 218), (20, 96, 88, 18), 4)
    sprites["prop_throne"] = s

    return sprites


def build_tux_portraits() -> dict[str, pygame.Surface]:
    portraits: dict[str, pygame.Surface] = {}
    for mood in ("normal", "happy", "hurt", "low", "victory"):
        s = pygame.Surface((96, 96), pygame.SRCALPHA)
        bg = {
            "normal": (212, 236, 255),
            "happy": (204, 246, 224),
            "hurt": (255, 212, 222),
            "low": (255, 228, 204),
            "victory": (255, 242, 194),
        }[mood]
        pygame.draw.circle(s, bg, (48, 48), 44)
        pygame.draw.circle(s, (164, 196, 232), (48, 48), 44, 3)
        pygame.draw.ellipse(s, (52, 64, 98), (16, 18, 64, 72))
        pygame.draw.ellipse(s, (250, 252, 255), (26, 40, 44, 48))
        pygame.draw.ellipse(s, (236, 244, 252), (30, 46, 16, 20))
        pygame.draw.rect(s, (255, 134, 164), (22, 68, 52, 12), border_radius=6)
        pygame.draw.rect(s, (230, 100, 136), (58, 76, 10, 16), border_radius=3)

        if mood == "hurt":
            for ex in (38, 58):
                pygame.draw.line(s, (255, 255, 255), (ex - 5, 40), (ex + 5, 48), 3)
                pygame.draw.line(s, (255, 255, 255), (ex + 5, 40), (ex - 5, 48), 3)
        elif mood == "low":
            for ex in (38, 58):
                pygame.draw.circle(s, (255, 255, 255), (ex, 44), 8)
                pygame.draw.circle(s, (58, 52, 98), (ex, 47), 3)
                pygame.draw.line(s, (52, 64, 98), (ex - 8, 38), (ex + 8, 41), 3)
        elif mood == "happy":
            for ex in (38, 58):
                pygame.draw.arc(s, (255, 255, 255), (ex - 7, 38, 14, 12), 0.2, math.pi - 0.2, 3)
        else:
            for ex in (38, 58):
                pygame.draw.circle(s, (255, 255, 255), (ex, 44), 8)
                pygame.draw.circle(s, (46, 42, 78), (ex + 1, 44), 4)
                pygame.draw.circle(s, (255, 255, 255), (ex + 3, 42), 2)

        pygame.draw.ellipse(s, (255, 174, 194), (22, 52, 12, 7))
        pygame.draw.ellipse(s, (255, 174, 194), (62, 52, 12, 7))
        beak = [(48, 48), (60, 56), (48, 64), (36, 56)]
        pygame.draw.polygon(s, (255, 186, 78), beak)
        pygame.draw.polygon(s, (214, 136, 36), beak, 2)
        if mood == "victory":
            pygame.draw.polygon(s, (255, 214, 72), [(32, 22), (37, 6), (48, 16), (59, 6), (64, 22)])
            pygame.draw.circle(s, (255, 120, 150), (48, 16), 3)
        portraits[mood] = s
    return portraits


def _flipper(screen, x, y, w, h):
    pygame.draw.ellipse(screen, (48, 58, 90), (x, y, w, h))
    pygame.draw.ellipse(screen, (78, 92, 130), (x + 8, y + 8, max(8, w // 3), max(8, h // 3)))


def draw_weapon_viewmodel(screen, weapon_id, anim, bob_phase, muzzle, view_w, view_h) -> None:
    bob_x = int(math.sin(bob_phase) * 10)
    bob_y = int(abs(math.cos(bob_phase)) * 8)
    recoil = int(math.sin(anim * math.pi) * 34)
    cx = view_w // 2 + bob_x
    by = view_h + bob_y

    if weapon_id == 1:
        jx = cx + 70 - int(anim * 80)
        jy = by - 10 - int(anim * 55)
        _flipper(screen, jx - 10, jy - 70, 86, 110)
        pts = [(jx - 86, jy - 210), (jx + 18, jy - 46), (jx - 6, jy - 8), (jx - 34, jy - 40)]
        pygame.draw.polygon(screen, (146, 226, 252), pts)
        pygame.draw.polygon(screen, (226, 250, 255), [(jx - 74, jy - 190), (jx + 2, jy - 52), (jx - 12, jy - 36)])
        pygame.draw.line(screen, (255, 255, 255), (jx - 60, jy - 160), (jx - 28, jy - 90), 3)
        pygame.draw.polygon(screen, (64, 140, 200), pts, 4)
        pygame.draw.circle(screen, (255, 255, 255), (jx - 40, jy - 120), 4)

    elif weapon_id == 2:
        sy = by - 78 - recoil
        _flipper(screen, cx - 52, sy + 16, 104, 120)
        if anim < 0.65:
            pygame.draw.circle(screen, (244, 250, 255), (cx, sy), 56)
            pygame.draw.circle(screen, (176, 212, 242), (cx, sy), 56, 4)
            pygame.draw.circle(screen, (255, 255, 255), (cx - 18, sy - 18), 16)
            pygame.draw.circle(screen, (214, 234, 250), (cx + 16, sy + 14), 8)
        else:
            pygame.draw.circle(screen, (244, 250, 255), (cx, sy - 70), 30)
            pygame.draw.circle(screen, (176, 212, 242), (cx, sy - 70), 30, 3)

    elif weapon_id == 3:
        ry = by + recoil
        if muzzle:
            pygame.draw.circle(screen, (176, 244, 255), (cx, ry - 210), 48)
            pygame.draw.circle(screen, (255, 255, 255), (cx, ry - 210), 22)
            for i in range(6):
                ang = i * math.pi / 3
                pygame.draw.line(
                    screen, (210, 248, 255), (cx, ry - 210),
                    (cx + int(math.cos(ang) * 62), ry - 210 + int(math.sin(ang) * 62)), 3,
                )
        pygame.draw.rect(screen, (74, 136, 206), (cx - 20, ry - 206, 40, 150), border_radius=10)
        pygame.draw.rect(screen, (176, 228, 255), (cx - 8, ry - 198, 16, 126), border_radius=5)
        pygame.draw.rect(screen, (48, 82, 132), (cx - 20, ry - 206, 40, 150), 3, border_radius=10)
        pygame.draw.rect(screen, (96, 168, 236), (cx - 46, ry - 92, 92, 104), border_radius=14)
        pygame.draw.rect(screen, (48, 82, 132), (cx - 46, ry - 92, 92, 104), 3, border_radius=14)
        pygame.draw.rect(screen, (150, 214, 255), (cx - 34, ry - 78, 68, 16), border_radius=5)
        pygame.draw.circle(screen, (255, 214, 102), (cx + 24, ry - 40), 8)
        pygame.draw.rect(screen, (255, 214, 102), (cx - 5, ry - 218, 10, 16), border_radius=3)
        _flipper(screen, cx - 70, ry - 20, 54, 70)
        _flipper(screen, cx + 18, ry - 16, 58, 74)

    else:
        ry = by + recoil
        if muzzle:
            for ox in (-40, 0, 40):
                pygame.draw.circle(screen, (186, 246, 255), (cx + ox, ry - 200), 34)
                pygame.draw.circle(screen, (255, 255, 255), (cx + ox, ry - 200), 14)
        for ox in (-40, 0, 40):
            pygame.draw.rect(screen, (112, 100, 206), (cx + ox - 16, ry - 196, 32, 126), border_radius=8)
            pygame.draw.rect(screen, (196, 240, 255), (cx + ox - 7, ry - 188, 14, 108), border_radius=4)
            pygame.draw.rect(screen, (62, 56, 128), (cx + ox - 16, ry - 196, 32, 126), 3, border_radius=8)
            pygame.draw.rect(screen, (80, 72, 160), (cx + ox - 18, ry - 150, 36, 10), border_radius=3)
        pygame.draw.rect(screen, (146, 130, 232), (cx - 74, ry - 96, 148, 108), border_radius=16)
        pygame.draw.rect(screen, (62, 56, 128), (cx - 74, ry - 96, 148, 108), 3, border_radius=16)
        pygame.draw.rect(screen, (255, 212, 98), (cx - 60, ry - 80, 120, 16), border_radius=5)
        for ox in (-36, 0, 36):
            pygame.draw.circle(screen, (180, 240, 255), (cx + ox, ry - 40), 10)
        _flipper(screen, cx - 100, ry - 16, 56, 72)
        _flipper(screen, cx + 46, ry - 16, 56, 72)
