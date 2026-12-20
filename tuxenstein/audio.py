"""Sound effects and background music with graceful headless fallback."""
from __future__ import annotations

import pygame

from .resources import ASSETS

SOUND_NAMES = (
    "click", "icicle", "snowball", "rifle", "spreader",
    "door", "door_close", "secret", "locked", "pickup_fish", "pickup_snow",
    "pickup_key", "pickup_weapon", "pickup_treasure",
    "enemy_alert", "enemy_shot", "enemy_die", "player_hurt",
    "boss_alert", "boss_die", "elevator", "victory", "defeat",
)

MUSIC_TRACKS = {
    "menu": "music/menu.wav",
    "game": "music/game.wav",
    "boss": "music/boss.wav",
}

# Gameplay music is mixed quieter than the menu track so shots stay on top.
GAMEPLAY_MUSIC_GAIN = 0.72

DEFAULT_AUDIO_SETTINGS = {
    "music_volume": 0.22,
    "sfx_volume": 1.0,
    "music_muted": False,
    "sfx_muted": False,
}

OLD_MUSIC_DEFAULT = 0.45
OLD_SFX_DEFAULT = 0.80


def clamp01(v) -> float:
    try:
        return max(0.0, min(1.0, float(v)))
    except (TypeError, ValueError):
        return 0.0


class Audio:
    def __init__(self, settings: dict, enable: bool = True):
        self.settings = settings
        for k, v in DEFAULT_AUDIO_SETTINGS.items():
            settings.setdefault(k, v)
        self.available = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.track: str | None = None
        if enable:
            self._init_mixer()

    def _init_mixer(self) -> None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.available = True
        except Exception:
            self.available = False
            return
        for name in SOUND_NAMES:
            p = ASSETS / "sounds" / f"{name}.wav"
            if p.exists():
                try:
                    self.sounds[name] = pygame.mixer.Sound(str(p))
                except Exception:
                    pass
        self.apply_volumes()

    def music_gain(self) -> float:
        if self.settings.get("music_muted"):
            return 0.0
        base = clamp01(self.settings.get("music_volume", DEFAULT_AUDIO_SETTINGS["music_volume"]))
        if self.track in ("game", "boss"):
            base *= GAMEPLAY_MUSIC_GAIN
        return base

    def sfx_gain(self) -> float:
        if self.settings.get("sfx_muted"):
            return 0.0
        return clamp01(self.settings.get("sfx_volume", DEFAULT_AUDIO_SETTINGS["sfx_volume"]))

    def apply_volumes(self) -> None:
        if not self.available:
            return
        sv = self.sfx_gain()
        for s in self.sounds.values():
            s.set_volume(sv)
        try:
            pygame.mixer.music.set_volume(self.music_gain())
        except Exception:
            pass

    def play(self, name: str) -> None:
        if not self.available or self.settings.get("sfx_muted"):
            return
        s = self.sounds.get(name)
        if s is not None:
            try:
                s.play()
            except Exception:
                pass

    def play_music(self, track: str) -> None:
        if not self.available:
            return
        if track == self.track:
            return
        rel = MUSIC_TRACKS.get(track)
        if not rel:
            return
        p = ASSETS / rel
        if not p.exists():
            return
        try:
            pygame.mixer.music.load(str(p))
            self.track = track
            self.apply_volumes()
            pygame.mixer.music.play(-1)
        except Exception:
            pass

    def toggle_music(self) -> bool:
        self.settings["music_muted"] = not self.settings.get("music_muted", False)
        self.apply_volumes()
        return not self.settings["music_muted"]

    def toggle_sfx(self) -> bool:
        self.settings["sfx_muted"] = not self.settings.get("sfx_muted", False)
        self.apply_volumes()
        return not self.settings["sfx_muted"]

    def nudge_music(self, delta: float) -> None:
        self.settings["music_volume"] = round(clamp01(self.settings.get("music_volume", 0.22) + delta), 2)
        self.apply_volumes()

    def nudge_sfx(self, delta: float) -> None:
        self.settings["sfx_volume"] = round(clamp01(self.settings.get("sfx_volume", 1.0) + delta), 2)
        self.apply_volumes()
