"""Keyboard helpers resilient to IBus/fcitx and Hungarian layouts on SDL2/pygame 2.

Calls pygame.key.stop_text_input() at startup and matches keys via
event.key, event.unicode, and physical scancodes.
"""
from __future__ import annotations

import pygame


def _scan(name: str):
    return getattr(pygame, f"KSCAN_{name.upper()}", None)


def is_key(event, key: int, letters: str = "", scancode_names: tuple[str, ...] = ()) -> bool:
    """True for a KEYDOWN matching key, any char in letters, or scancode_names."""
    if getattr(event, "type", None) != pygame.KEYDOWN:
        return False
    ekey = getattr(event, "key", 0)
    if ekey == key:
        return True
    uni = (getattr(event, "unicode", "") or "").lower()
    if uni and uni in letters.lower():
        return True
    sc = getattr(event, "scancode", 0)
    if sc:
        for ch in letters:
            expected = _scan(ch)
            if expected is not None and sc == expected:
                return True
        for nm in scancode_names:
            expected = _scan(nm)
            if expected is not None and sc == expected:
                return True
    return False


def pressed_any(keys, *key_codes: int) -> bool:
    """Check if any of the given pygame key constants are currently held."""
    for kc in key_codes:
        try:
            if keys[kc]:
                return True
        except IndexError:
            pass
    return False
