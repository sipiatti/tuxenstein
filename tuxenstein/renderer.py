"""Fast numpy-vectorized Wolfenstein-style DDA raycaster + z-buffered sprite renderer."""
from __future__ import annotations

import math
import numpy as np
import pygame

from .art import JAMB_TEX, TEX_SIZE, build_sprites, build_wall_textures, draw_weapon_viewmodel
from .engine import GameState
from .levels import DOOR_TILES, SOLID_TILES, TILE_EMPTY, TILE_ICE, TILE_PUSH, PROP_DEFS
from .theme import RENDER_H, RENDER_W, VIEW_HEIGHT, WIDTH

FOV = math.radians(66.0)
HALF_FOV = FOV * 0.5


class RaycastRenderer:
    def __init__(self):
        self.wall_tex = build_wall_textures()
        self.sprites = build_sprites()
        # Pre-allocate reusable framebuffer (RENDER_H, RENDER_W, 3) uint8
        self.fb = np.zeros((RENDER_H, RENDER_W, 3), dtype=np.uint8)
        self.zbuf = np.full(RENDER_W, 1e6, dtype=np.float64)
        self.ray_surface = pygame.Surface((RENDER_W, RENDER_H))
        # Precompute camera-space x in [-1, 1] for each column
        self.cam_x = 2.0 * (np.arange(RENDER_W, dtype=np.float64) + 0.5) / RENDER_W - 1.0
        self.plane_scale = math.tan(HALF_FOV)
        # Cache floor/ceiling gradient per level_index
        self._bg_cache: dict[int, np.ndarray] = {}
        self._door_orient: dict[tuple[int, int], bool] = {}
        self.col_tile = np.zeros(RENDER_W, dtype=np.int16)
        self.col_tex = np.zeros(RENDER_W, dtype=np.float32)


    @staticmethod
    def _solid_at(grid, gw, gh, x, y) -> bool:
        if x < 0 or y < 0 or x >= gw or y >= gh:
            return True
        return grid[y][x] in SOLID_TILES

    def _door_vertical(self, grid, gw, gh, x, y) -> bool:
        """True when the door slab is a vertical plane (passage runs east-west)."""
        key = (x, y)
        cached = self._door_orient.get(key)
        if cached is not None:
            return cached
        ns = self._solid_at(grid, gw, gh, x, y - 1) and self._solid_at(grid, gw, gh, x, y + 1)
        ew = self._solid_at(grid, gw, gh, x - 1, y) and self._solid_at(grid, gw, gh, x + 1, y)
        vertical = ns and not ew
        if not ns and not ew:
            vertical = True
        self._door_orient[key] = vertical
        return vertical

    def _get_bg(self, state: GameState) -> np.ndarray:
        idx = state.level_index
        if idx not in self._bg_cache:
            ld = state.level_def
            bg = np.zeros((RENDER_H, RENDER_W, 3), dtype=np.uint8)
            half = RENDER_H // 2
            t_c = np.linspace(0.0, 1.0, half, dtype=np.float32)[:, None]
            ceil = (1.0 - t_c) * np.array(ld.ceiling_top, dtype=np.float32) + t_c * np.array(ld.ceiling_bot, dtype=np.float32)
            bg[:half, :, :] = ceil[:, None, :].astype(np.uint8)
            t_f = np.linspace(0.0, 1.0, RENDER_H - half, dtype=np.float32)[:, None]
            flr = (1.0 - t_f) * np.array(ld.floor_top, dtype=np.float32) + t_f * np.array(ld.floor_bot, dtype=np.float32)
            bg[half:, :, :] = flr[:, None, :].astype(np.uint8)
            self._bg_cache[idx] = bg
        return self._bg_cache[idx]

    def render_view(self, target: pygame.Surface, state: GameState, flash_color=None, flash_alpha: float = 0.0, show_map: bool = False) -> None:
        # 1. Background (ceiling + floor gradient)
        np.copyto(self.fb, self._get_bg(state))
        self.zbuf.fill(1e6)
        self.col_tile.fill(0)

        px, py = state.px, state.py
        dir_x = math.cos(state.angle)
        dir_y = math.sin(state.angle)
        plane_x = -dir_y * self.plane_scale
        plane_y = dir_x * self.plane_scale

        # Build fast integer grid array (including moving pushwalls as temporary tiles)
        grid = state.grid
        gw, gh = state.w, state.h
        doors = state.doors
        wall_tex = self.wall_tex
        half_h = RENDER_H * 0.5
        fog_rgb = np.array(state.level_def.ceiling_bot, dtype=np.float32)

        # Active pushwall lookup
        pw_map = {}
        for pw in state.pushwalls:
            pw_map[(pw.x, pw.y)] = pw

        # 2. Cast 320 rays using DDA
        ray_dx = dir_x + plane_x * self.cam_x
        ray_dy = dir_y + plane_y * self.cam_x

        for col in range(RENDER_W):
            rdx = float(ray_dx[col])
            rdy = float(ray_dy[col])
            map_x = int(px)
            map_y = int(py)

            delta_x = abs(1.0 / rdx) if abs(rdx) > 1e-9 else 1e30
            delta_y = abs(1.0 / rdy) if abs(rdy) > 1e-9 else 1e30

            if rdx < 0:
                step_x = -1
                side_x = (px - map_x) * delta_x
            else:
                step_x = 1
                side_x = (map_x + 1.0 - px) * delta_x

            if rdy < 0:
                step_y = -1
                side_y = (py - map_y) * delta_y
            else:
                step_y = 1
                side_y = (map_y + 1.0 - py) * delta_y

            hit_tile = 0
            side = 0
            perp_dist = 1e6
            wall_x = 0.0

            for _ in range(36):
                if side_x < side_y:
                    side_x += delta_x
                    map_x += step_x
                    side = 0
                else:
                    side_y += delta_y
                    map_y += step_y
                    side = 1

                if map_x < 0 or map_y < 0 or map_x >= gw or map_y >= gh:
                    hit_tile = 1
                    perp_dist = (side_x - delta_x) if side == 0 else (side_y - delta_y)
                    break

                # Check moving push-wall in this cell
                if (map_x, map_y) in pw_map:
                    pw = pw_map[(map_x, map_y)]
                    perp_dist = (side_x - delta_x) if side == 0 else (side_y - delta_y)
                    perp_dist += pw.progress * 0.45
                    wall_x = (py + perp_dist * rdy) if side == 0 else (px + perp_dist * rdx)
                    wall_x -= math.floor(wall_x)
                    hit_tile = pw.texture
                    break

                cell = grid[map_y][map_x]
                if cell == TILE_EMPTY:
                    continue

                if cell in DOOR_TILES:
                    d = doors.get((map_x, map_y))
                    open_amt = d.open_amount if d else 0.0
                    # Door plane sits in the middle of the tile, perpendicular to the passage.
                    # Orientation comes from the neighbouring walls, NOT from which face the ray entered.
                    vertical = self._door_vertical(grid, gw, gh, map_x, map_y)
                    if vertical:
                        if abs(rdx) < 1e-9:
                            continue
                        dist_mid = (map_x + 0.5 - px) / rdx
                        along = py + dist_mid * rdy
                        in_cell = (map_y - 1e-4) <= along <= (map_y + 1.0 + 1e-4)
                        wx = along - map_y
                    else:
                        if abs(rdy) < 1e-9:
                            continue
                        dist_mid = (map_y + 0.5 - py) / rdy
                        along = px + dist_mid * rdx
                        in_cell = (map_x - 1e-4) <= along <= (map_x + 1.0 + 1e-4)
                        wx = along - map_x
                    # The plane intersection must lie inside this door tile and in front of the camera.
                    # Otherwise the ray left the tile through a side before reaching the door plane.
                    if dist_mid <= 0.01 or not in_cell:
                        continue
                    wx = min(1.0, max(0.0, wx))
                    if wx >= open_amt:
                        hit_tile = cell
                        perp_dist = dist_mid
                        wall_x = (wx - open_amt) / max(1e-6, 1.0 - open_amt) if open_amt < 0.999 else 0.0
                        side = 0 if vertical else 1
                        break
                    else:
                        continue

                if cell in SOLID_TILES:
                    hit_tile = state.push_disguise.get((map_x, map_y), TILE_ICE) if cell == TILE_PUSH else cell
                    perp_dist = (side_x - delta_x) if side == 0 else (side_y - delta_y)
                    wx = (py + perp_dist * rdy) if side == 0 else (px + perp_dist * rdx)
                    wall_x = wx - math.floor(wx)
                    # Door jamb: the wall face that looks into a doorway.
                    if side == 0:
                        prev_x, prev_y = map_x - step_x, map_y
                    else:
                        prev_x, prev_y = map_x, map_y - step_y
                    if 0 <= prev_x < gw and 0 <= prev_y < gh and grid[prev_y][prev_x] in DOOR_TILES:
                        hit_tile = JAMB_TEX
                    break

            if hit_tile == 0 or perp_dist <= 0.02:
                continue

            self.zbuf[col] = perp_dist
            self.col_tile[col] = hit_tile
            self.col_tex[col] = wall_x
            line_h = int(RENDER_H / perp_dist)
            draw_start = max(0, int(half_h - line_h * 0.5))
            draw_end = min(RENDER_H, int(half_h + line_h * 0.5))
            if draw_end <= draw_start:
                continue

            tex = wall_tex.get(hit_tile, wall_tex[1])
            tx = min(TEX_SIZE - 1, max(0, int(wall_x * TEX_SIZE)))
            # Vectorized vertical texture sampling for this column
            ys = np.arange(draw_start, draw_end, dtype=np.float32)
            v = ((ys - (half_h - line_h * 0.5)) * (TEX_SIZE / max(line_h, 1))).astype(np.int32)
            np.clip(v, 0, TEX_SIZE - 1, out=v)
            col_rgb = tex[v, tx].astype(np.float32)

            # Side lighting + cool distance fog
            shade = 0.84 if side == 1 else 1.0
            fog = min(0.58, perp_dist * 0.048)
            col_rgb = col_rgb * (shade * (1.0 - fog)) + fog_rgb * fog
            self.fb[draw_start:draw_end, col] = col_rgb.astype(np.uint8)

        # Blit low-res framebuffer to ray_surface and scale up to viewport
        pygame.surfarray.blit_array(self.ray_surface, self.fb.transpose(1, 0, 2))
        pygame.transform.scale(self.ray_surface, (WIDTH, VIEW_HEIGHT), target.subsurface((0, 0, WIDTH, VIEW_HEIGHT)))

        # 3. Z-buffered Sprites (enemies + uncollected items) drawn at full crisp viewport resolution
        self._render_sprites(target, state, px, py, dir_x, dir_y, plane_x, plane_y)

        # 4. First-person weapon & crosshair
        draw_weapon_viewmodel(
            target,
            state.weapon,
            state.weapon_anim,
            state.bob_phase,
            state.muzzle_flash > 0.0,
            WIDTH,
            VIEW_HEIGHT,
        )
        # Subtle pastel crosshair
        cx, cy = WIDTH // 2, VIEW_HEIGHT // 2
        pygame.draw.line(target, (255, 255, 255), (cx - 8, cy), (cx - 3, cy), 2)
        pygame.draw.line(target, (255, 255, 255), (cx + 3, cy), (cx + 8, cy), 2)
        pygame.draw.line(target, (255, 255, 255), (cx, cy - 8), (cx, cy - 3), 2)
        pygame.draw.line(target, (255, 255, 255), (cx, cy + 3), (cx, cy + 8), 2)

        # 5. Damage / pickup screen flash
        if flash_color is not None and flash_alpha > 0.01:
            ov = pygame.Surface((WIDTH, VIEW_HEIGHT), pygame.SRCALPHA)
            ov.fill((*flash_color, int(min(140, flash_alpha * 140))))
            target.blit(ov, (0, 0))

        # 6. Optional tactical minimap (Tab)
        if show_map:
            self._render_minimap(target, state)

    def _render_sprites(
        self,
        target: pygame.Surface,
        state: GameState,
        px: float,
        py: float,
        dir_x: float,
        dir_y: float,
        plane_x: float,
        plane_y: float,
    ) -> None:
        inv_det = 1.0 / (plane_x * dir_y - dir_x * plane_y)
        draw_list = []

        for it in state.items:
            if it.collected:
                continue
            dx = it.x - px
            dy = it.y - py
            draw_list.append((dx * dx + dy * dy, it.x, it.y, it.kind, 0.72, 0.16))

        for pr in state.props:
            dx = pr.x - px
            dy = pr.y - py
            pdef = PROP_DEFS.get(pr.kind)
            sc = pdef["scale"] if pdef else 0.90
            vs = pdef["vshift"] if pdef else 0.06
            draw_list.append((dx * dx + dy * dy, pr.x, pr.y, f"prop_{pr.kind}", sc, vs))

        for en in state.enemies:
            dx = en.x - px
            dy = en.y - py
            if en.state == "dead":
                pose = "dead"
            elif en.state == "hurt":
                pose = "hurt"
            elif en.state == "attack":
                pose = "attack"
            elif en.state == "chase":
                pose = "walk" if int(en.anim_t * 5) % 2 == 0 else "idle"
            else:
                pose = "idle"
            key = f"{en.kind}_{pose}"
            is_boss = en.kind in ("boss", "boss2", "boss3")
            scale = 1.15 if is_boss else 0.96
            vshift = 0.0 if is_boss else 0.04
            draw_list.append((dx * dx + dy * dy, en.x, en.y, key, scale, vshift))

        # Sort far-to-near
        draw_list.sort(key=lambda item: item[0], reverse=True)
        col_scale = WIDTH / RENDER_W

        for _, sx, sy, key, spr_scale, vshift in draw_list:
            spr = self.sprites.get(key)
            if spr is None:
                continue
            rx = sx - px
            ry = sy - py
            tx = inv_det * (dir_y * rx - dir_x * ry)
            ty = inv_det * (-plane_y * rx + plane_x * ry)
            if ty <= 0.18:
                continue

            screen_cx = int((RENDER_W * 0.5) * (1.0 + tx / ty))
            spr_h = int(abs(VIEW_HEIGHT / ty) * spr_scale)
            spr_w = spr_h
            if spr_w < 4 or spr_h < 4 or spr_w > WIDTH * 2:
                continue

            y_off = int(vshift * VIEW_HEIGHT / ty)
            top = VIEW_HEIGHT // 2 - spr_h // 2 + y_off

            # Determine visible columns in raycaster coordinates
            c_left = max(0, int((screen_cx - (spr_w / col_scale) * 0.5)))
            c_right = min(RENDER_W, int((screen_cx + (spr_w / col_scale) * 0.5)) + 1)
            if c_right <= c_left:
                continue

            # Check which columns pass z-buffer
            vis = self.zbuf[c_left:c_right] > ty
            if not np.any(vis):
                continue

            scaled = pygame.transform.scale(spr, (spr_w, spr_h))
            # Mild distance darkening for far sprites
            if ty > 3.5:
                dim = max(135, int(255 - (ty - 3.5) * 14))
                scaled.fill((dim, dim, dim, 255), special_flags=pygame.BLEND_RGBA_MULT)

            full_left = int(screen_cx * col_scale) - spr_w // 2
            # Blit contiguous visible spans (much faster than 1px slices!)
            in_span = False
            span_start = 0
            for i, ok in enumerate(vis):
                if ok and not in_span:
                    in_span = True
                    span_start = c_left + i
                elif not ok and in_span:
                    in_span = False
                    self._blit_span(target, scaled, full_left, top, span_start, c_left + i, col_scale, spr_w, spr_h)
            if in_span:
                self._blit_span(target, scaled, full_left, top, span_start, c_right, col_scale, spr_w, spr_h)

    @staticmethod
    def _blit_span(
        target: pygame.Surface,
        scaled: pygame.Surface,
        full_left: int,
        top: int,
        c0: int,
        c1: int,
        col_scale: float,
        spr_w: int,
        spr_h: int,
    ) -> None:
        dst_x0 = int(c0 * col_scale)
        dst_x1 = int(c1 * col_scale)
        src_x0 = max(0, dst_x0 - full_left)
        src_x1 = min(spr_w, dst_x1 - full_left)
        if src_x1 <= src_x0:
            return
        # Clip vertical to VIEW_HEIGHT
        src_y0 = max(0, -top)
        src_y1 = min(spr_h, VIEW_HEIGHT - top)
        if src_y1 <= src_y0:
            return
        target.blit(
            scaled,
            (full_left + src_x0, top + src_y0),
            area=pygame.Rect(src_x0, src_y0, src_x1 - src_x0, src_y1 - src_y0),
        )

    @staticmethod
    def _render_minimap(target: pygame.Surface, state: GameState) -> None:
        cell = max(6, min(11, 280 // max(1, state.w, state.h)))
        pad = 10
        mw = state.w * cell + pad * 2
        mh = state.h * cell + pad * 2
        ox = WIDTH - mw - 18
        oy = 18
        ov = pygame.Surface((mw, mh), pygame.SRCALPHA)
        ov.fill((28, 42, 68, 200))
        pygame.draw.rect(ov, (164, 208, 248, 230), (0, 0, mw, mh), 2, border_radius=8)

        for y in range(state.h):
            for x in range(state.w):
                if (x, y) not in state.explored:
                    continue
                t = state.grid[y][x]
                rx, ry = pad + x * cell, pad + y * cell
                if t == TILE_EMPTY:
                    col = (212, 230, 248, 170)
                elif t in DOOR_TILES:
                    col = (255, 208, 96, 230)
                elif t == 6:
                    col = (92, 224, 158, 240)
                elif t == 7:
                    col = (255, 168, 96, 240)
                else:
                    col = (96, 134, 178, 230)
                pygame.draw.rect(ov, col, (rx, ry, cell - 1, cell - 1))

        # Player marker & facing ray
        px = pad + int(state.px * cell)
        py = pad + int(state.py * cell)
        fx = px + int(math.cos(state.angle) * 10)
        fy = py + int(math.sin(state.angle) * 10)
        pygame.draw.line(ov, (255, 255, 255), (px, py), (fx, fy), 2)
        pygame.draw.circle(ov, (255, 118, 152), (px, py), 4)
        target.blit(ov, (ox, oy))
