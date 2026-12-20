"""Main pygame application for Tuxenstein."""
from __future__ import annotations

import argparse
import math
import sys
import pygame

from .art import build_tux_portraits
from .audio import Audio
from .engine import GameState, WEAPON_DEFS
from .i18n import tr
from .keyinput import is_key, pressed_any
from . import __version__
from .cheats import CheatDetector
from .levels import EPISODES, LEVELS, get_episode
from .renderer import RaycastRenderer
from .resources import font
from .storage import Store
from .theme import (
    BG_BOTTOM,
    BG_TOP,
    BTN_BLUE,
    BTN_GREY,
    BTN_MINT,
    BTN_ORANGE,
    BTN_PINK,
    BTN_PURPLE,
    BTN_YELLOW,
    CARD,
    CARD_BORDER,
    FPS,
    GOLD,
    GOOD,
    HEIGHT,
    HUD_BG,
    HUD_BORDER,
    HUD_HEIGHT,
    HUD_WELL,
    HUD_WELL_BORDER,
    ICE_BLUE,
    SHADOW,
    TEXT,
    TEXT_SOFT,
    TITLE_COLORS,
    VIEW_HEIGHT,
    WARN,
    WHITE,
    WIDTH,
)


def draw_gradient(surf: pygame.Surface, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> None:
    h = surf.get_height()
    w = surf.get_width()
    for y in range(0, h, 4):
        t = y / max(1, h - 1)
        col = (
            int(top[0] + (bottom[0] - top[0]) * t),
            int(top[1] + (bottom[1] - top[1]) * t),
            int(top[2] + (bottom[2] - top[2]) * t),
        )
        pygame.draw.rect(surf, col, (0, y, w, 4))


class Button:
    def __init__(self, rect: pygame.Rect, label: str, colors: tuple, action: str, size: int = 24):
        self.rect = rect
        self.label = label
        self.colors = colors
        self.action = action
        self.size = size

    def draw(self, surf: pygame.Surface, mouse_pos: tuple[int, int]) -> None:
        face, edge = self.colors
        hover = self.rect.collidepoint(mouse_pos)
        if hover:
            face = tuple(min(255, c + 14) for c in face)
        shadow_rect = self.rect.move(0, 4)
        pygame.draw.rect(surf, edge, shadow_rect, border_radius=14)
        pygame.draw.rect(surf, face, self.rect, border_radius=14)
        pygame.draw.rect(surf, WHITE, self.rect.inflate(-4, -4), 2, border_radius=12)
        txt = font(self.size, "bold").render(self.label, True, WHITE)
        surf.blit(txt, txt.get_rect(center=self.rect.center))


class TuxensteinApp:
    def __init__(self, fullscreen: bool = False, mute: bool = False, headless: bool = False):
        pygame.init()
        self.store = Store()
        self.settings = self.store.settings
        if fullscreen:
            self.settings["fullscreen"] = True
        if mute:
            self.settings["music_muted"] = True
            self.settings["sfx_muted"] = True

        flags = pygame.FULLSCREEN | pygame.SCALED if (self.settings.get("fullscreen") and not headless) else 0
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
        pygame.display.set_caption("Tuxenstein")
        # Prevent IBus/fcitx from swallowing keys on Linux Mint / Hungarian keyboard
        try:
            pygame.key.stop_text_input()
        except Exception:
            pass

        self.clock = pygame.time.Clock()
        self.audio = Audio(self.settings, enable=(not headless))
        self.renderer = RaycastRenderer()
        self.portraits = build_tux_portraits()

        self.scene = "menu"   # menu | controls | playing | paused | level_clear | victory | gameover
        self.prev_scene = "menu"
        self.state: GameState | None = None
        cur_save = self.store.data.get("current")
        init_ep = int(cur_save.get("episode", 0)) if isinstance(cur_save, dict) else 0
        self.selected_episode: int = init_ep if 0 <= init_ep < len(EPISODES) else 0
        self.show_map = False
        self.mouse_captured = False

        # Banner message & flash feedback
        self.banner_text = ""
        self.cheat = CheatDetector()
        self.banner_timer = 0.0
        self.flash_color = None
        self.flash_alpha = 0.0
        self.portrait_mood = "normal"
        self.portrait_timer = 0.0
        self.running = True
        self.buttons: list[Button] = []

        self.audio.play_music("menu")

    @property
    def lang(self) -> str:
        return self.settings.get("lang", "hu")

    def t(self, key: str, **kwargs) -> str:
        return tr(self.lang, key, **kwargs)

    # ------------------------------------------------------------ mouse & display helpers
    def set_mouse_capture(self, on: bool) -> None:
        self.mouse_captured = on and bool(self.settings.get("mouse_look", False)) and self.scene == "playing"
        try:
            pygame.mouse.set_visible(not self.mouse_captured)
            pygame.event.set_grab(self.mouse_captured)
            if self.mouse_captured:
                pygame.mouse.get_rel()
        except Exception:
            pass

    def toggle_fullscreen(self) -> None:
        self.settings["fullscreen"] = not self.settings.get("fullscreen", False)
        self.store.save()
        flags = pygame.FULLSCREEN | pygame.SCALED if self.settings["fullscreen"] else 0
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
        try:
            pygame.key.stop_text_input()
        except Exception:
            pass

    # ------------------------------------------------------------ game lifecycle
    def start_new_game(self, episode: int | None = None) -> None:
        diff = self.settings.get("difficulty", "normal")
        ep = self.selected_episode if episode is None else episode
        self.selected_episode = ep if 0 <= ep < len(EPISODES) else 0
        self.state = GameState(difficulty=diff, episode=self.selected_episode)
        self.store.data["current"] = self.state.to_save_dict()
        self.store.save()
        self.scene = "playing"
        self.banner_text = self.t(self.state.level_def.name_key)
        self.banner_timer = 2.6
        self.audio.play_music(self.state.level_def.music)
        self.set_mouse_capture(True)

    def continue_game(self) -> None:
        cur = self.store.data.get("current")
        if not isinstance(cur, dict):
            self.start_new_game()
            return
        self.state = GameState.from_save_dict(cur)
        self.scene = "playing"
        self.banner_text = self.t(self.state.level_def.name_key)
        self.banner_timer = 2.6
        self.audio.play_music(self.state.level_def.music)
        self.set_mouse_capture(True)

    def advance_next_level(self) -> None:
        if self.state is None:
            return
        nxt = self.state.next_level_target
        ep_levels = self.state.episode_def.levels
        if nxt is None or not (0 <= nxt < len(ep_levels)):
            self.scene = "victory"
            self.audio.play_music("menu")
            self.set_mouse_capture(False)
            return
        self.state.load_level(nxt, keep_gear=True)
        self.store.data["current"] = self.state.to_save_dict()
        self.store.save()
        self.scene = "playing"
        self.banner_text = self.t(self.state.level_def.name_key)
        self.banner_timer = 2.8
        self.audio.play_music(self.state.level_def.music)
        self.set_mouse_capture(True)

    def restart_current_level(self) -> None:
        if self.state is None:
            return
        self.state.load_level(self.state.level_index, keep_gear=True)
        self.state.hp = 100
        self.scene = "playing"
        self.banner_text = self.t(self.state.level_def.name_key)
        self.banner_timer = 2.4
        self.audio.play_music(self.state.level_def.music)
        self.set_mouse_capture(True)

    # ------------------------------------------------------------ event processing
    def _process_engine_events(self) -> None:
        if self.state is None:
            return
        for ev in self.state.drain_events():
            if ev.kind == "sfx":
                self.audio.play(ev.value)
            elif ev.kind == "msg":
                self.banner_text = self.t(ev.value, **ev.extra)
                self.banner_timer = 2.6
            elif ev.kind == "flash":
                if ev.value == "hurt":
                    self.flash_color = (255, 76, 108)
                    self.flash_alpha = 0.75
                    self.portrait_mood = "hurt"
                    self.portrait_timer = 0.55
                elif ev.value == "good":
                    self.flash_color = (96, 224, 158)
                    self.flash_alpha = 0.45
                    self.portrait_mood = "happy"
                    self.portrait_timer = 0.7
                elif ev.value == "gold":
                    self.flash_color = (255, 214, 96)
                    self.flash_alpha = 0.45
                    self.portrait_mood = "happy"
                    self.portrait_timer = 0.7
                else:
                    self.flash_color = (146, 218, 255)
                    self.flash_alpha = 0.35
            elif ev.kind in ("level_clear", "secret_clear"):
                self.scene = "level_clear"
                self.set_mouse_capture(False)
                # Save progress pointing to next floor
                save = self.state.to_save_dict()
                if self.state.next_level_target is not None:
                    save["level_index"] = self.state.next_level_target
                self.store.data["current"] = save
                self.store.save()
            elif ev.kind == "victory":
                self.scene = "victory"
                self.set_mouse_capture(False)
                self.store.data["current"] = None
                self.store.add_score(self.state.score, self.t(self.state.level_def.name_key), self.state.difficulty, True)
                self.audio.play_music("menu")
            elif ev.kind == "gameover":
                self.scene = "gameover"
                self.set_mouse_capture(False)
                self.store.add_score(self.state.score, self.t(self.state.level_def.name_key), self.state.difficulty, False)

    def handle_action(self, action: str) -> None:
        self.audio.play("click")
        if action == "new_game":
            self.start_new_game()
        elif action.startswith("ep_"):
            try:
                ep_idx = int(action.split("_", 1)[1])
                if 0 <= ep_idx < len(EPISODES):
                    self.selected_episode = ep_idx
            except ValueError:
                pass
        elif action == "next_episode":
            nxt_ep = (self.state.episode_index + 1) if self.state is not None else 1
            if 0 <= nxt_ep < len(EPISODES):
                self.start_new_game(episode=nxt_ep)
        elif action == "continue":
            self.continue_game()
        elif action == "controls":
            self.prev_scene = self.scene
            self.scene = "controls"
        elif action == "settings":
            self.prev_scene = self.scene
            self.scene = "settings"
        elif action == "back":
            self.scene = self.prev_scene
        elif action == "quit":
            self.running = False
        elif action == "lang":
            self.settings["lang"] = "en" if self.lang == "hu" else "hu"
            self.store.save()
        elif action == "diff_easy":
            self.settings["difficulty"] = "easy"
            self.settings["difficulty_scale"] = 2
            self.store.save()
        elif action == "diff_normal":
            self.settings["difficulty"] = "normal"
            self.settings["difficulty_scale"] = 2
            self.store.save()
        elif action == "diff_hard":
            self.settings["difficulty"] = "hard"
            self.settings["difficulty_scale"] = 2
            self.store.save()
        elif action == "toggle_music":
            self.audio.toggle_music()
            self.store.save()
        elif action == "toggle_sfx":
            self.audio.toggle_sfx()
            self.store.save()
        elif action == "sens_down":
            self.adjust_sensitivity(-10)
        elif action == "sens_up":
            self.adjust_sensitivity(10)
        elif action == "music_down":
            self.audio.nudge_music(-0.05)
            self.settings["audio_mix"] = 2
            self.store.save()
        elif action == "music_up":
            self.audio.nudge_music(0.05)
            self.settings["audio_mix"] = 2
            self.store.save()
        elif action == "sfx_down":
            self.audio.nudge_sfx(-0.05)
            self.settings["audio_mix"] = 2
            self.store.save()
        elif action == "sfx_up":
            self.audio.nudge_sfx(0.05)
            self.settings["audio_mix"] = 2
            self.store.save()
        elif action == "toggle_mouse":
            self.settings["mouse_look"] = not self.settings.get("mouse_look", False)
            self.store.save()
        elif action == "resume":
            self.scene = "playing"
            self.set_mouse_capture(True)
        elif action == "restart":
            self.restart_current_level()
        elif action == "save_exit":
            if self.state is not None:
                self.store.data["current"] = self.state.to_save_dict()
                self.store.save()
            self.scene = "menu"
            self.set_mouse_capture(False)
            self.audio.play_music("menu")
        elif action == "next_level":
            self.advance_next_level()
        elif action == "to_menu":
            self.scene = "menu"
            self.set_mouse_capture(False)
            self.audio.play_music("menu")

    def handle_events(self) -> None:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.running = False
                return

            if ev.type == pygame.KEYUP:
                self.cheat.feed(ev)
                continue
            if ev.type == pygame.KEYDOWN and self.scene == "playing" and self.state is not None:
                if self.cheat.feed(ev):
                    self.state.god_mode = not getattr(self.state, "god_mode", False)
                    self.banner_text = self.t("god_on" if self.state.god_mode else "god_off")
                    self.banner_timer = 2.2
            elif ev.type == pygame.KEYDOWN:
                self.cheat.reset()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_F11:
                    self.toggle_fullscreen()
                    continue
                if ev.key == pygame.K_F5 or is_key(ev, pygame.K_m, "m"):
                    self.audio.toggle_music()
                    self.store.save()
                    continue
                if ev.key == pygame.K_F6 or (self.scene != "playing" and is_key(ev, pygame.K_s, "s")):
                    self.audio.toggle_sfx()
                    self.store.save()
                    continue

                if self.scene == "playing" and self.state is not None:
                    if ev.key == pygame.K_ESCAPE:
                        self.scene = "paused"
                        self.set_mouse_capture(False)
                    elif ev.key == pygame.K_TAB:
                        self.show_map = not self.show_map
                    elif is_key(ev, pygame.K_g, "g"):
                        self.settings["mouse_look"] = not self.settings.get("mouse_look", False)
                        self.store.save()
                        self.set_mouse_capture(self.settings["mouse_look"])
                    elif ev.key == pygame.K_SPACE or is_key(ev, pygame.K_e, "e"):
                        self.state.interact()
                    elif ev.key in (pygame.K_LCTRL, pygame.K_RCTRL) or is_key(ev, pygame.K_f, "f"):
                        self.state.fire_weapon()
                    elif is_key(ev, pygame.K_1, "1"):
                        self.state.select_weapon(1)
                    elif is_key(ev, pygame.K_2, "2"):
                        self.state.select_weapon(2)
                    elif is_key(ev, pygame.K_3, "3"):
                        self.state.select_weapon(3)
                    elif is_key(ev, pygame.K_4, "4"):
                        self.state.select_weapon(4)
                    elif ev.key in (pygame.K_LEFTBRACKET, pygame.K_MINUS, pygame.K_KP_MINUS) or (getattr(ev, "unicode", "") == "-"):
                        self.adjust_sensitivity(-10)
                    elif ev.key in (pygame.K_RIGHTBRACKET, pygame.K_EQUALS, pygame.K_KP_PLUS) or (getattr(ev, "unicode", "") in ("+", "=")):
                        self.adjust_sensitivity(10)
                elif self.scene == "paused":
                    if ev.key == pygame.K_ESCAPE:
                        self.handle_action("resume")
                    elif ev.key in (pygame.K_LEFTBRACKET, pygame.K_MINUS, pygame.K_KP_MINUS) or (getattr(ev, "unicode", "") == "-"):
                        self.adjust_sensitivity(-10)
                    elif ev.key in (pygame.K_RIGHTBRACKET, pygame.K_EQUALS, pygame.K_KP_PLUS) or (getattr(ev, "unicode", "") in ("+", "=")):
                        self.adjust_sensitivity(10)
                elif self.scene in ("controls", "settings"):
                    if ev.key == pygame.K_ESCAPE:
                        self.handle_action("back")
                    elif self.scene == "settings" and ev.key in (pygame.K_LEFT, pygame.K_MINUS, pygame.K_KP_MINUS):
                        self.adjust_sensitivity(-10)
                    elif self.scene == "settings" and ev.key in (pygame.K_RIGHT, pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                        self.adjust_sensitivity(10)
                elif self.scene == "level_clear":
                    if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.handle_action("next_level")
                elif self.scene == "gameover":
                    if ev.key == pygame.K_RETURN:
                        self.handle_action("restart")
                    elif ev.key == pygame.K_ESCAPE:
                        self.handle_action("to_menu")
                elif self.scene == "victory":
                    if ev.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                        self.handle_action("to_menu")

            elif ev.type == pygame.MOUSEBUTTONDOWN:
                if self.scene == "playing" and self.state is not None:
                    if ev.button == 1:
                        if self.settings.get("mouse_look") and not self.mouse_captured:
                            self.set_mouse_capture(True)
                        self.state.fire_weapon()
                    elif ev.button == 3:
                        self.state.interact()
                    elif ev.button == 4:
                        self.state.cycle_weapon(1)
                    elif ev.button == 5:
                        self.state.cycle_weapon(-1)
                elif ev.button == 1:
                    for b in self.buttons:
                        if b.rect.collidepoint(ev.pos):
                            self.handle_action(b.action)
                            break

    # ------------------------------------------------------------ per-frame update
    def update(self, dt: float) -> None:
        if self.banner_timer > 0.0:
            self.banner_timer = max(0.0, self.banner_timer - dt)
        if self.flash_alpha > 0.0:
            self.flash_alpha = max(0.0, self.flash_alpha - dt * 1.9)
        if self.portrait_timer > 0.0:
            self.portrait_timer = max(0.0, self.portrait_timer - dt)

        if self.scene == "playing" and self.state is not None:
            keys = pygame.key.get_pressed()
            fwd = 0.0
            strafe = 0.0
            turn = 0.0
            if pressed_any(keys, pygame.K_w, pygame.K_UP):
                fwd += 1.0
            if pressed_any(keys, pygame.K_s, pygame.K_DOWN):
                fwd -= 1.0
            if pressed_any(keys, pygame.K_d):
                strafe += 1.0
            if pressed_any(keys, pygame.K_a):
                strafe -= 1.0
            if pressed_any(keys, pygame.K_RIGHT):
                turn += 2.35
            if pressed_any(keys, pygame.K_LEFT):
                turn -= 2.35

            if self.mouse_captured:
                rel_x, _ = pygame.mouse.get_rel()
                if rel_x:
                    sens = float(self.settings.get("mouse_sensitivity", 0.0028))
                    self.state.angle = (self.state.angle + rel_x * sens) % (2.0 * math.pi)

            sprint = pressed_any(keys, pygame.K_LSHIFT, pygame.K_RSHIFT)
            self.state.move_player(fwd, strafe, turn, dt, sprint=sprint)

            # Automatic fire when holding Ctrl/F/Left mouse for auto weapons (3 & 4)
            wdef = WEAPON_DEFS[self.state.weapon]
            if wdef["auto"]:
                firing = pressed_any(keys, pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_f) or pygame.mouse.get_pressed()[0]
                if firing:
                    self.state.fire_weapon()

            self.state.update(dt)
            self._process_engine_events()


    def sensitivity_percent(self) -> int:
        base = 0.0028
        try:
            sens = float(self.settings.get("mouse_sensitivity", base))
        except (TypeError, ValueError):
            sens = base
        return int(round(sens / base * 100))

    def adjust_sensitivity(self, delta_pct: int) -> None:
        pct = max(30, min(300, self.sensitivity_percent() + delta_pct))
        self.settings["mouse_sensitivity"] = round(0.0028 * pct / 100.0, 6)
        self.store.save()
        self.banner_text = self.t("sens_banner", n=pct)
        self.banner_timer = 1.6

    def _draw_settings(self, mpos: tuple[int, int]) -> None:
        draw_gradient(self.screen, BG_TOP, BG_BOTTOM)
        card = pygame.Rect(230, 70, 820, 580)
        pygame.draw.rect(self.screen, SHADOW, card.move(0, 5), border_radius=22)
        pygame.draw.rect(self.screen, CARD, card, border_radius=22)
        pygame.draw.rect(self.screen, CARD_BORDER, card, 2, border_radius=22)
        ttl = font(42, "extrabold").render(self.t("settings_title"), True, TEXT)
        self.screen.blit(ttl, ttl.get_rect(center=(WIDTH // 2, 124)))

        def row(y, label, value, down, up):
            ls = font(24, "bold").render(label, True, TEXT)
            self.screen.blit(ls, (card.x + 48, y + 8))
            bm = Button(pygame.Rect(card.x + 430, y, 64, 48), "−", BTN_BLUE, down, 28)
            bp = Button(pygame.Rect(card.x + 700, y, 64, 48), "+", BTN_MINT, up, 28)
            bm.draw(self.screen, mpos)
            bp.draw(self.screen, mpos)
            self.buttons.extend([bm, bp])
            vs = font(26, "extrabold").render(value, True, TEXT)
            self.screen.blit(vs, vs.get_rect(center=(card.x + 597, y + 24)))

        row(176, self.t("sens_label"), f"{self.sensitivity_percent()}%", "sens_down", "sens_up")
        mv = int(round(float(self.settings.get("music_volume", 0.22)) * 100))
        sv = int(round(float(self.settings.get("sfx_volume", 1.0)) * 100))
        row(246, self.t("music_vol"), f"{mv}%", "music_down", "music_up")
        row(316, self.t("sfx_vol"), f"{sv}%", "sfx_down", "sfx_up")

        hint = font(18, "medium").render(self.t("sens_hint"), True, TEXT_SOFT)
        self.screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 400)))
        hint2 = font(18, "medium").render(self.t("audio_hint"), True, TEXT_SOFT)
        self.screen.blit(hint2, hint2.get_rect(center=(WIDTH // 2, 432)))

        mouse_lbl = self.t("mouse_on" if self.settings.get("mouse_look") else "mouse_off")
        b_mouse = Button(pygame.Rect(card.x + 80, 470, 300, 50), mouse_lbl, BTN_PURPLE, "toggle_mouse", 20)
        b_mouse.draw(self.screen, mpos)
        self.buttons.append(b_mouse)
        b = Button(pygame.Rect(card.x + 440, 470, 300, 50), self.t("back"), BTN_BLUE, "back", 22)
        b.draw(self.screen, mpos)
        self.buttons.append(b)

    # ------------------------------------------------------------ drawing
    def draw(self) -> None:
        self.buttons = []
        mpos = pygame.mouse.get_pos()

        if self.scene == "menu":
            self._draw_menu(mpos)
        elif self.scene == "controls":
            self._draw_controls(mpos)
        elif self.scene == "settings":
            self._draw_settings(mpos)
        elif self.scene == "playing":
            self._draw_playing()
        elif self.scene == "paused":
            self._draw_playing()
            self._draw_pause_overlay(mpos)
        elif self.scene == "level_clear":
            self._draw_level_clear(mpos)
        elif self.scene == "victory":
            self._draw_end_screen(mpos, won=True)
        elif self.scene == "gameover":
            self._draw_end_screen(mpos, won=False)

        pygame.display.flip()

    def _draw_title_letters(self, title: str, cy: int, size: int = 72) -> None:
        f = font(size, "extrabold")
        surfs = [f.render(ch, True, TITLE_COLORS[i % len(TITLE_COLORS)]) for i, ch in enumerate(title)]
        shadows = [f.render(ch, True, SHADOW) for ch in title]
        total_w = sum(s.get_width() for s in surfs)
        x = (WIDTH - total_w) // 2
        for s, sh in zip(surfs, shadows):
            y = cy - s.get_height() // 2
            self.screen.blit(sh, (x + 3, y + 4))
            self.screen.blit(s, (x, y))
            x += s.get_width()

    def _draw_menu(self, mpos: tuple[int, int]) -> None:
        draw_gradient(self.screen, BG_TOP, BG_BOTTOM)
        # Decorative snow hills at bottom
        pygame.draw.ellipse(self.screen, (232, 245, 255), (-120, 560, 760, 260))
        pygame.draw.ellipse(self.screen, (242, 250, 255), (540, 580, 860, 240))

        self._draw_title_letters(self.t("title"), 88, 76)
        sub = font(26, "bold").render(self.t("subtitle"), True, TEXT_SOFT)
        self.screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 146)))

        # Center card
        card = pygame.Rect(140, 178, 580, 492)
        pygame.draw.rect(self.screen, SHADOW, card.move(0, 5), border_radius=22)
        pygame.draw.rect(self.screen, CARD, card, border_radius=22)
        pygame.draw.rect(self.screen, CARD_BORDER, card, 2, border_radius=22)

        # Tux portrait & selected episode blurb
        ep_def = get_episode(self.selected_episode)
        self.screen.blit(self.portraits["normal"], (card.x + 24, card.y + 16))
        ep = font(21, "extrabold").render(self.t(ep_def.name_key), True, TEXT)
        self.screen.blit(ep, (card.x + 136, card.y + 20))
        story = self.t(ep_def.story_key)
        # Word-wrap story cleanly to 2 lines
        words = story.split()
        line1, line2 = "", ""
        for w in words:
            if len(line1) + len(w) + 1 <= 52 and not line2:
                line1 = f"{line1} {w}".strip()
            else:
                line2 = f"{line2} {w}".strip()
        self.screen.blit(font(16, "medium").render(line1, True, TEXT_SOFT), (card.x + 136, card.y + 52))
        if line2:
            self.screen.blit(font(16, "medium").render(line2, True, TEXT_SOFT), (card.x + 136, card.y + 73))

        # Episode selector pills
        ep_w = (508 - (len(EPISODES) - 1) * 14) // max(1, len(EPISODES))
        ep_cols = (BTN_BLUE, BTN_PURPLE, BTN_MINT)
        for i, edef in enumerate(EPISODES):
            r = pygame.Rect(card.x + 36 + i * (ep_w + 14), card.y + 114, ep_w, 38)
            lbl = self.t(edef.short_key) if len(EPISODES) >= 3 else self.t(edef.name_key)
            b = Button(r, lbl, ep_cols[i % len(ep_cols)] if self.selected_episode == i else BTN_GREY, f"ep_{i}", 17)
            b.draw(self.screen, mpos)
            self.buttons.append(b)

        # Difficulty pills
        cur_diff = self.settings.get("difficulty", "normal")
        diffs = [("easy", "diff_easy", BTN_MINT), ("normal", "diff_normal", BTN_BLUE), ("hard", "diff_hard", BTN_PINK)]
        for i, (dk, lk, col) in enumerate(diffs):
            r = pygame.Rect(card.x + 36 + i * 174, card.y + 164, 160, 42)
            b = Button(r, self.t(lk), col if cur_diff == dk else BTN_GREY, f"diff_{dk}", 19)
            b.draw(self.screen, mpos)
            self.buttons.append(b)

        # Main action buttons
        y = card.y + 220
        has_save = isinstance(self.store.data.get("current"), dict)
        if has_save:
            b_cont = Button(pygame.Rect(card.x + 36, y, 508, 50), self.t("continue"), BTN_MINT, "continue", 24)
            b_cont.draw(self.screen, mpos)
            self.buttons.append(b_cont)
            y += 60

        b_new = Button(pygame.Rect(card.x + 36, y, 508, 50), self.t("new_game"), BTN_BLUE, "new_game", 24)
        b_new.draw(self.screen, mpos)
        self.buttons.append(b_new)
        y += 60

        b_ctrl = Button(pygame.Rect(card.x + 36, y, 160, 48), self.t("controls_btn"), BTN_PURPLE, "controls", 20)
        b_set = Button(pygame.Rect(card.x + 208, y, 164, 48), self.t("settings_btn"), BTN_YELLOW, "settings", 20)
        b_quit = Button(pygame.Rect(card.x + 384, y, 160, 48), self.t("quit"), BTN_PINK, "quit", 20)
        b_set.draw(self.screen, mpos)
        self.buttons.append(b_set)
        b_ctrl.draw(self.screen, mpos)
        b_quit.draw(self.screen, mpos)
        self.buttons.extend([b_ctrl, b_quit])

        # Right card: Settings & High Scores
        rcard = pygame.Rect(752, 178, 388, 492)
        pygame.draw.rect(self.screen, SHADOW, rcard.move(0, 5), border_radius=22)
        pygame.draw.rect(self.screen, CARD, rcard, border_radius=22)
        pygame.draw.rect(self.screen, CARD_BORDER, rcard, 2, border_radius=22)

        # Toggle buttons
        toggles = [
            (self.t("lang_toggle"), BTN_YELLOW, "lang"),
            (self.t("music_off" if self.settings.get("music_muted") else "music_on"), BTN_BLUE, "toggle_music"),
            (self.t("sfx_off" if self.settings.get("sfx_muted") else "sfx_on"), BTN_MINT, "toggle_sfx"),
            (self.t("mouse_on" if self.settings.get("mouse_look") else "mouse_off"), BTN_PURPLE, "toggle_mouse"),
        ]
        for i, (lbl, col, act) in enumerate(toggles):
            r = pygame.Rect(rcard.x + 24 + (i % 2) * 174, rcard.y + 24 + (i // 2) * 56, 166, 44)
            b = Button(r, lbl, col, act, 18)
            b.draw(self.screen, mpos)
            self.buttons.append(b)

        # High scores
        hs_title = font(22, "extrabold").render(self.t("high_scores"), True, TEXT)
        self.screen.blit(hs_title, (rcard.x + 28, rcard.y + 150))
        scores = self.store.data.get("scores", [])
        if not scores:
            ns = font(18, "medium").render(self.t("no_scores"), True, TEXT_SOFT)
            self.screen.blit(ns, (rcard.x + 28, rcard.y + 190))
        else:
            for idx, sc in enumerate(scores[:7]):
                line = f"{idx + 1}.  {sc.get('score', 0):>6}  •  {sc.get('level', '')[:16]}"
                row_s = font(18, "bold").render(line, True, TEXT if idx == 0 else TEXT_SOFT)
                self.screen.blit(row_s, (rcard.x + 28, rcard.y + 188 + idx * 32))

        foot = font(16, "medium").render(f"MIT © 2026 Siposs Attila  •  v{__version__}", True, TEXT_SOFT)
        self.screen.blit(foot, foot.get_rect(center=(WIDTH // 2, HEIGHT - 28)))

    def _draw_controls(self, mpos: tuple[int, int]) -> None:
        draw_gradient(self.screen, BG_TOP, BG_BOTTOM)
        card = pygame.Rect(210, 80, 860, 560)
        pygame.draw.rect(self.screen, SHADOW, card.move(0, 5), border_radius=22)
        pygame.draw.rect(self.screen, CARD, card, border_radius=22)
        pygame.draw.rect(self.screen, CARD_BORDER, card, 2, border_radius=22)

        ttl = font(42, "extrabold").render(self.t("controls_title"), True, TEXT)
        self.screen.blit(ttl, ttl.get_rect(center=(WIDTH // 2, 134)))

        lines = self.t("controls_lines").split("\n")
        for i, ln in enumerate(lines):
            s = font(21, "medium").render(ln, True, TEXT)
            self.screen.blit(s, (card.x + 56, 184 + i * 36))

        b = Button(pygame.Rect(WIDTH // 2 - 120, 566, 240, 52), self.t("back"), BTN_BLUE, "back", 24)
        b.draw(self.screen, mpos)
        self.buttons.append(b)

    def _draw_playing(self) -> None:
        assert self.state is not None
        self.renderer.render_view(
            self.screen,
            self.state,
            flash_color=self.flash_color,
            flash_alpha=self.flash_alpha,
            show_map=self.show_map,
        )

        # Boss HP bar if Dr. Frost is alive & alerted
        for en in self.state.enemies:
            if en.kind == "boss" and en.alerted and en.state != "dead":
                bw = 420
                bx = (WIDTH - bw) // 2
                by = 18
                pygame.draw.rect(self.screen, (42, 48, 82), (bx - 4, by - 4, bw + 8, 30), border_radius=10)
                ratio = max(0.0, en.hp / max(1, en.max_hp))
                pygame.draw.rect(self.screen, WARN, (bx, by, int(bw * ratio), 22), border_radius=8)
                blbl = font(18, "extrabold").render(f"Dr. Fagyos  {en.hp}/{en.max_hp}", True, WHITE)
                self.screen.blit(blbl, blbl.get_rect(center=(WIDTH // 2, by + 11)))
                break

        # Top banner message
        if self.banner_timer > 0.0 and self.banner_text:
            txt = font(26, "extrabold").render(self.banner_text, True, TEXT)
            pill = txt.get_rect(center=(WIDTH // 2, 68)).inflate(44, 18)
            ov = pygame.Surface(pill.size, pygame.SRCALPHA)
            pygame.draw.rect(ov, (255, 255, 255, 232), ov.get_rect(), border_radius=16)
            pygame.draw.rect(ov, (*ICE_BLUE, 255), ov.get_rect(), 3, border_radius=16)
            self.screen.blit(ov, pill.topleft)
            self.screen.blit(txt, txt.get_rect(center=pill.center))

        # Bottom Tuxo-style pastel HUD bar
        self._draw_hud()

    def _draw_hud(self) -> None:
        assert self.state is not None
        hy = VIEW_HEIGHT
        pygame.draw.rect(self.screen, HUD_BG, (0, hy, WIDTH, HUD_HEIGHT))
        pygame.draw.line(self.screen, HUD_BORDER, (0, hy), (WIDTH, hy), 4)

        # Helper to draw a HUD stat box
        def box(x: int, w: int, label: str, value: str, val_col=TEXT, val_size: int = 34):
            r = pygame.Rect(x, hy + 14, w, 86)
            pygame.draw.rect(self.screen, HUD_WELL, r, border_radius=14)
            pygame.draw.rect(self.screen, HUD_WELL_BORDER, r, 2, border_radius=14)
            ls = font(15, "bold").render(label, True, TEXT_SOFT)
            cur_sz = val_size
            vs = font(cur_sz, "extrabold").render(value, True, val_col)
            while vs.get_width() > w - 14 and cur_sz > 13:
                cur_sz -= 1
                vs = font(cur_sz, "extrabold").render(value, True, val_col)
            self.screen.blit(ls, ls.get_rect(center=(r.centerx, r.y + 20)))
            self.screen.blit(vs, vs.get_rect(center=(r.centerx, r.y + 56)))

        # Floor & Score
        box(18, 220, self.t("level"), self.t(self.state.level_def.name_key), TEXT, val_size=20)
        box(252, 168, self.t("score"), str(self.state.score), TEXT)

        # Reactive Tux Portrait in center-left
        if self.portrait_timer > 0.0:
            mood = self.portrait_mood
        elif self.state.hp <= 25:
            mood = "low"
        else:
            mood = "normal"
        self.screen.blit(self.portraits[mood], (436, hy + 10))

        # Health & Snow Ammo
        hp_col = WARN if self.state.hp <= 25 else (GOOD if self.state.hp >= 70 else TEXT)
        box(548, 150, self.t("hp"), f"{self.state.hp}%", hp_col)
        box(712, 140, self.t("ammo"), str(self.state.ammo), ICE_BLUE if self.state.ammo > 0 else WARN)

        # Keys
        kr = pygame.Rect(866, hy + 14, 114, 86)
        pygame.draw.rect(self.screen, HUD_WELL, kr, border_radius=14)
        pygame.draw.rect(self.screen, HUD_WELL_BORDER, kr, 2, border_radius=14)
        kl = font(15, "bold").render(self.t("keys"), True, TEXT_SOFT)
        self.screen.blit(kl, kl.get_rect(center=(kr.centerx, kr.y + 20)))
        bc = (74, 148, 250) if "blue" in self.state.keys_owned else (218, 226, 238)
        gc = (248, 198, 66) if "gold" in self.state.keys_owned else (218, 226, 238)
        pygame.draw.rect(self.screen, bc, (kr.x + 20, kr.y + 38, 30, 36), border_radius=6)
        pygame.draw.rect(self.screen, gc, (kr.x + 64, kr.y + 38, 30, 36), border_radius=6)

        # Weapon selector box (shows 1..4 owned & active)
        wr = pygame.Rect(994, hy + 14, 268, 86)
        pygame.draw.rect(self.screen, HUD_WELL, wr, border_radius=14)
        pygame.draw.rect(self.screen, HUD_WELL_BORDER, wr, 2, border_radius=14)
        wname = self.t(WEAPON_DEFS[self.state.weapon]["name_key"])
        wl = font(18, "extrabold").render(wname, True, TEXT)
        self.screen.blit(wl, wl.get_rect(center=(wr.centerx, wr.y + 22)))
        for idx, wid in enumerate((1, 2, 3, 4)):
            pill = pygame.Rect(wr.x + 14 + idx * 62, wr.y + 44, 54, 30)
            if wid == self.state.weapon:
                col = ICE_BLUE
                tcol = WHITE
            elif wid in self.state.weapons_owned:
                col = (218, 236, 255)
                tcol = TEXT
            else:
                col = (238, 240, 246)
                tcol = (180, 186, 200)
            pygame.draw.rect(self.screen, col, pill, border_radius=8)
            ns = font(18, "extrabold").render(str(wid), True, tcol)
            self.screen.blit(ns, ns.get_rect(center=pill.center))

        # Subtle bottom hint line
        hint = font(14, "medium").render(self.t("hint_bar"), True, TEXT_SOFT)
        self.screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT - 13)))

    def _draw_pause_overlay(self, mpos: tuple[int, int]) -> None:
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((46, 56, 92, 140))
        self.screen.blit(ov, (0, 0))

        card = pygame.Rect(WIDTH // 2 - 220, 96, 440, 500)
        pygame.draw.rect(self.screen, CARD, card, border_radius=22)
        pygame.draw.rect(self.screen, CARD_BORDER, card, 3, border_radius=22)
        ttl = font(42, "extrabold").render(self.t("paused"), True, TEXT)
        self.screen.blit(ttl, ttl.get_rect(center=(WIDTH // 2, card.y + 46)))

        items = [
            (self.t("resume"), BTN_MINT, "resume"),
            (self.t("restart_level"), BTN_ORANGE, "restart"),
            (self.t("controls_btn"), BTN_PURPLE, "controls"),
            (self.t("settings_btn"), BTN_YELLOW, "settings"),
            (self.t("mouse_on" if self.settings.get("mouse_look") else "mouse_off"), BTN_BLUE, "toggle_mouse"),
            (self.t("save_exit"), BTN_PINK, "save_exit"),
        ]
        for i, (lbl, col, act) in enumerate(items):
            b = Button(pygame.Rect(card.x + 40, card.y + 94 + i * 62, 360, 50), lbl, col, act, 22)
            b.draw(self.screen, mpos)
            self.buttons.append(b)

    def _draw_level_clear(self, mpos: tuple[int, int]) -> None:
        assert self.state is not None
        draw_gradient(self.screen, BG_TOP, BG_BOTTOM)
        card = pygame.Rect(WIDTH // 2 - 300, 110, 600, 500)
        pygame.draw.rect(self.screen, SHADOW, card.move(0, 6), border_radius=24)
        pygame.draw.rect(self.screen, CARD, card, border_radius=24)
        pygame.draw.rect(self.screen, CARD_BORDER, card, 2, border_radius=24)

        self.screen.blit(self.portraits["happy"], (WIDTH // 2 - 48, card.y + 24))
        key = "secret_clear" if self.state.status == "secret_clear" else "level_clear"
        ttl = font(42, "extrabold").render(self.t(key), True, GOOD)
        self.screen.blit(ttl, ttl.get_rect(center=(WIDTH // 2, card.y + 150)))
        sub = font(24, "bold").render(self.t(self.state.level_def.name_key), True, TEXT_SOFT)
        self.screen.blit(sub, sub.get_rect(center=(WIDTH // 2, card.y + 190)))

        def pct(a: int, b: int) -> str:
            return f"{a} / {b}  ({int(round(100 * a / b)) if b else 100}%)"

        rows = [
            (self.t("kills"), pct(self.state.kills, self.state.kills_total)),
            (self.t("secrets"), pct(self.state.secrets_found, self.state.secrets_total)),
            (self.t("treasures"), pct(self.state.treasures_found, self.state.treasures_total)),
            (self.t("score"), str(self.state.score)),
        ]
        for i, (k, v) in enumerate(rows):
            ry = card.y + 236 + i * 44
            ks = font(22, "bold").render(k, True, TEXT)
            vs = font(22, "extrabold").render(v, True, ICE_BLUE if i < 3 else GOLD)
            self.screen.blit(ks, (card.x + 64, ry))
            self.screen.blit(vs, (card.right - 64 - vs.get_width(), ry))

        b = Button(pygame.Rect(card.x + 70, card.bottom - 76, 460, 54), self.t("next_level"), BTN_MINT, "next_level", 24)
        b.draw(self.screen, mpos)
        self.buttons.append(b)

    def _draw_end_screen(self, mpos: tuple[int, int], won: bool) -> None:
        assert self.state is not None
        draw_gradient(self.screen, BG_TOP, BG_BOTTOM)
        card = pygame.Rect(WIDTH // 2 - 310, 120, 620, 480)
        pygame.draw.rect(self.screen, SHADOW, card.move(0, 6), border_radius=24)
        pygame.draw.rect(self.screen, CARD, card, border_radius=24)
        pygame.draw.rect(self.screen, CARD_BORDER, card, 2, border_radius=24)

        self.screen.blit(self.portraits["victory" if won else "hurt"], (WIDTH // 2 - 48, card.y + 28))
        ep_def = self.state.episode_def
        v_ttl_key = ep_def.victory_title_key if won else "gameover_title"
        v_sub_key = ep_def.victory_sub_key if won else "gameover_sub"
        ttl = font(42, "extrabold").render(self.t(v_ttl_key), True, GOOD if won else WARN)
        self.screen.blit(ttl, ttl.get_rect(center=(WIDTH // 2, card.y + 158)))
        sub = font(22, "medium").render(self.t(v_sub_key), True, TEXT_SOFT)
        self.screen.blit(sub, sub.get_rect(center=(WIDTH // 2, card.y + 204)))

        sc = font(34, "extrabold").render(f"{self.t('score')}: {self.state.score}", True, TEXT)
        self.screen.blit(sc, sc.get_rect(center=(WIDTH // 2, card.y + 278)))

        if not won:
            b1 = Button(pygame.Rect(card.x + 80, card.y + 338, 460, 52), self.t("retry"), BTN_MINT, "restart", 24)
            b2 = Button(pygame.Rect(card.x + 80, card.y + 402, 460, 48), self.t("to_menu"), BTN_BLUE, "to_menu", 22)
            b1.draw(self.screen, mpos)
            b2.draw(self.screen, mpos)
            self.buttons.extend([b1, b2])
        elif self.state.episode_index + 1 < len(EPISODES):
            nxt_ep = EPISODES[self.state.episode_index + 1]
            b1 = Button(
                pygame.Rect(card.x + 80, card.y + 336, 460, 52),
                self.t("next_episode_btn", ep=self.t(nxt_ep.name_key)),
                BTN_MINT,
                "next_episode",
                21,
            )
            b2 = Button(pygame.Rect(card.x + 80, card.y + 400, 460, 48), self.t("to_menu"), BTN_BLUE, "to_menu", 22)
            b1.draw(self.screen, mpos)
            b2.draw(self.screen, mpos)
            self.buttons.extend([b1, b2])
        else:
            b2 = Button(pygame.Rect(card.x + 80, card.y + 372, 460, 54), self.t("to_menu"), BTN_BLUE, "to_menu", 24)
            b2.draw(self.screen, mpos)
            self.buttons.append(b2)

    # ------------------------------------------------------------ main loop
    def run(self) -> int:
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self.handle_events()
            self.update(dt)
            self.draw()
        self.set_mouse_capture(False)
        pygame.quit()
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tuxenstein", description="Tuxenstein – Antarctic raycasting game")
    parser.add_argument("--fullscreen", action="store_true", help="Start in fullscreen mode")
    parser.add_argument("--mute", action="store_true", help="Start with music and sound muted")
    args = parser.parse_args(argv)
    app = TuxensteinApp(fullscreen=args.fullscreen, mute=args.mute)
    return app.run()