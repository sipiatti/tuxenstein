import os, unittest
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
from tuxenstein.cheats import CheatDetector
from tuxenstein.engine import GameState
from tuxenstein.keyinput import is_key


def kd(ch, uni=None):
    return pygame.event.Event(pygame.KEYDOWN, key=getattr(pygame, "K_" + ch), unicode=ch if uni is None else uni,
                              scancode=getattr(pygame, "KSCAN_" + ch.upper()), mod=0)


def ku(ch):
    return pygame.event.Event(pygame.KEYUP, key=getattr(pygame, "K_" + ch), unicode="",
                              scancode=getattr(pygame, "KSCAN_" + ch.upper()), mod=0)


def type_word(det, word, dup=False):
    hits = 0
    for ch in word:
        hits += det.feed(kd(ch))
        if dup:
            hits += det.feed(kd(ch))
            det.feed(pygame.event.Event(pygame.TEXTINPUT, text=ch))
        hits += det.feed(ku(ch))
    return hits


class TestIddqd(unittest.TestCase):
    def test_enable_disable(self):
        d = CheatDetector(); gs = GameState(difficulty="normal")
        self.assertEqual(type_word(d, "iddqd"), 1); gs.god_mode = not gs.god_mode
        self.assertTrue(gs.god_mode)
        self.assertEqual(type_word(d, "iddqd"), 1); gs.god_mode = not gs.god_mode
        self.assertFalse(gs.god_mode)

    def test_damage(self):
        gs = GameState(difficulty="hard"); gs.god_mode = True
        gs._damage_player(50); gs._damage_player(500)
        self.assertEqual(gs.hp, 100); self.assertEqual(gs.status, "playing")
        gs.god_mode = False; gs._damage_player(30)
        self.assertEqual(gs.hp, 70)

    def test_new_game_off(self):
        self.assertFalse(GameState(difficulty="normal").god_mode)
        self.assertNotIn("god_mode", GameState(difficulty="normal").to_save_dict())

    def test_unrelated(self):
        d = CheatDetector()
        self.assertEqual(type_word(d, "idqd"), 0)
        self.assertEqual(type_word(d, "idwdqd"), 0)
        self.assertEqual(type_word(d, "iddxqd"), 0)
        self.assertEqual(type_word(d, "wasdidkfa"), 0)
        self.assertEqual(type_word(d, "iddqd"), 1)

    def test_duplicates(self):
        d = CheatDetector()
        self.assertEqual(type_word(d, "iddqd", dup=True), 1)
        # duplicate down+up pairs (each letter twice) also toggles exactly once
        d2 = CheatDetector()
        self.assertEqual(type_word(d2, "iiddddqqdd"), 1)
        # key auto-repeat without keyup counts once
        d3 = CheatDetector(); hits = 0
        for ch in "iddqd":
            for _ in range(4): hits += d3.feed(kd(ch))
            d3.feed(ku(ch))
        self.assertEqual(hits, 1)

    def test_movement_keys_still_work(self):
        d = CheatDetector()
        ev = kd("d"); d.feed(ev)
        self.assertTrue(is_key(ev, pygame.K_d, "d"))
        self.assertTrue(is_key(kd("w"), pygame.K_w, "w"))


if __name__ == "__main__":
    unittest.main()
