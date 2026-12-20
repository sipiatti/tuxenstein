"""Hidden classic id-style cheat detection (keyboard only, layout/IBus tolerant)."""
from __future__ import annotations

import pygame

_LETTERS = "idq"


def _letter(event) -> str | None:
    sc = getattr(event, "scancode", 0)
    for ch in _LETTERS:
        exp = getattr(pygame, "KSCAN_" + ch.upper(), None)
        if sc and exp is not None and sc == exp:
            return ch
    key = getattr(event, "key", 0)
    for ch in _LETTERS:
        if key == getattr(pygame, "K_" + ch):
            return ch
    uni = (getattr(event, "unicode", "") or "").lower()
    if uni in _LETTERS and uni:
        return uni
    if key and 32 <= key < 127 and chr(key).isalpha():
        return "#"
    if uni.isalpha():
        return "#"
    return None


class CheatDetector:
    """Detects i-d-d-q-d typed on KEYDOWN. TEXTINPUT is ignored.

    Duplicate KEYDOWNs for a key still held (no KEYUP yet) are ignored, and the
    matcher also tolerates doubled letters, so IBus duplicates cannot break the
    sequence or toggle twice. Other letters reset the sequence.
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.buf: list[str] = []
        self.held: set[str] = set()

    def feed(self, event) -> bool:
        et = getattr(event, "type", None)
        if et == pygame.KEYUP:
            ch = _letter(event)
            if ch:
                self.held.discard(ch)
            return False
        if et != pygame.KEYDOWN:
            return False
        ch = _letter(event)
        if ch is None:
            return False
        if ch == "#":
            self.buf.clear()
            return False
        if ch in self.held:
            return False
        self.held.add(ch)
        self.buf.append(ch)
        self.buf = self.buf[-16:]
        if self._match():
            self.buf.clear()
            return True
        return False

    def _match(self) -> bool:
        runs: list[list] = []
        for c in self.buf:
            if runs and runs[-1][0] == c:
                runs[-1][1] += 1
            else:
                runs.append([c, 1])
        if len(runs) < 4:
            return False
        a, b, c, d = runs[-4:]
        return a[0] == "i" and b[0] == "d" and b[1] >= 2 and c[0] == "q" and d[0] == "d"
