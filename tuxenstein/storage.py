"""Persist settings, high scores, and campaign progress as JSON.

Location: $TUXENSTEIN_DATA_DIR, else $XDG_DATA_HOME/tuxenstein, else ~/.local/share/tuxenstein
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

MAX_SCORES = 10


def data_dir() -> Path:
    env = os.environ.get("TUXENSTEIN_DATA_DIR")
    if env:
        return Path(env)
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / "tuxenstein"


def default_save() -> dict:
    return {
        "version": 1,
        "scores": [],
        "current": None,
        "settings": {
            "lang": "hu",
            "fullscreen": False,
            "music_volume": 0.22,
            "sfx_volume": 1.0,
            "music_muted": False,
            "sfx_muted": False,
            "difficulty": "normal",
            "mouse_look": False,
            "mouse_sensitivity": 0.0028,
            "audio_mix": 2,
            "difficulty_scale": 2,
        },
    }


class Store:
    def __init__(self, path: Path | None = None):
        self.path = path or (data_dir() / "save.json")
        self.data = default_save()
        self.load()

    def load(self) -> None:
        try:
            if self.path.exists():
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    base = default_save()
                    if isinstance(raw.get("settings"), dict):
                        base["settings"].update(raw["settings"])
                        # v0.1.0 shipped louder music and quieter effects. If the
                        # saved values are still those defaults, move to the new mix.
                        if raw["settings"].get("audio_mix") != 2:
                            if abs(float(raw["settings"].get("music_volume", 0.45)) - 0.45) < 1e-6:
                                base["settings"]["music_volume"] = 0.22
                            if abs(float(raw["settings"].get("sfx_volume", 0.80)) - 0.80) < 1e-6:
                                base["settings"]["sfx_volume"] = 1.0
                            base["settings"]["audio_mix"] = 2
                        # v0.1.2 shifted difficulties up (old normal -> easy, old hard -> normal).
                        # Migrate saved scale-1 difficulty so existing players keep the same challenge
                        # until they opt into the new harder Hard.
                        if raw["settings"].get("difficulty_scale") != 2:
                            old_d = raw["settings"].get("difficulty", "normal")
                            base["settings"]["difficulty"] = {
                                "easy": "easy",
                                "normal": "easy",
                                "hard": "normal",
                            }.get(old_d, "normal")
                            base["settings"]["difficulty_scale"] = 2
                    if isinstance(raw.get("scores"), list):
                        base["scores"] = raw["scores"][:MAX_SCORES]
                    if isinstance(raw.get("current"), dict):
                        base["current"] = raw["current"]
                    self.data = base
        except Exception:
            self.data = default_save()

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.path)
        except Exception:
            pass

    @property
    def settings(self) -> dict:
        return self.data["settings"]

    def add_score(self, score: int, level_name: str, difficulty: str, won: bool) -> None:
        entry = {
            "score": int(score),
            "level": level_name,
            "difficulty": difficulty,
            "won": bool(won),
            "date": time.strftime("%Y-%m-%d"),
        }
        scores = self.data["scores"]
        scores.append(entry)
        scores.sort(key=lambda e: (-e.get("score", 0), e.get("date", "")))
        self.data["scores"] = scores[:MAX_SCORES]
        self.save()
