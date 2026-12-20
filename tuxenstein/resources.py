"""Asset paths and font helpers."""
from __future__ import annotations

from pathlib import Path
import pygame

PKG_DIR = Path(__file__).resolve().parent
ASSETS = PKG_DIR / "assets"
FONTS_DIR = ASSETS / "fonts"

_FONT_CACHE: dict[tuple[str, int], pygame.font.Font] = {}


def font(size: int, weight: str = "bold") -> pygame.font.Font:
    key = (weight, size)
    if key not in _FONT_CACHE:
        name = {
            "medium": "Baloo2-Medium.ttf",
            "bold": "Baloo2-Bold.ttf",
            "extrabold": "Baloo2-ExtraBold.ttf",
        }.get(weight, "Baloo2-Bold.ttf")
        path = FONTS_DIR / name
        if path.exists():
            _FONT_CACHE[key] = pygame.font.Font(str(path), size)
        else:
            _FONT_CACHE[key] = pygame.font.SysFont("dejavusans", size, bold=(weight != "medium"))
    return _FONT_CACHE[key]
