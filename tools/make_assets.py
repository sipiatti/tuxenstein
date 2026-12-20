#!/usr/bin/env python3
"""Generate original synthesized WAV sound effects and music tracks for Tuxenstein."""
from __future__ import annotations

import math
import wave
from pathlib import Path
import numpy as np

SR = 22050
OUT_SFX = Path(__file__).resolve().parent.parent / "tuxenstein" / "assets" / "sounds"
OUT_MUS = Path(__file__).resolve().parent.parent / "tuxenstein" / "assets" / "music"


def save_wav(path: Path, samples: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def env_exp(n: int, decay: float = 6.0) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    attack = np.minimum(1.0, t * 40.0)
    return attack * np.exp(-decay * t)


def tone(freq: float, dur: float, wave_type: str = "sine", decay: float = 5.0, vol: float = 0.5) -> np.ndarray:
    n = max(1, int(SR * dur))
    t = np.linspace(0.0, dur, n, endpoint=False)
    phase = 2.0 * np.pi * freq * t
    if wave_type == "square":
        w = np.sign(np.sin(phase)) * 0.6
    elif wave_type == "tri":
        w = 2.0 * np.abs(2.0 * (freq * t - np.floor(freq * t + 0.5))) - 1.0
    elif wave_type == "saw":
        w = 2.0 * (freq * t - np.floor(freq * t + 0.5)) * 0.7
    else:
        w = np.sin(phase)
    return w * env_exp(n, decay) * vol


def sweep(f0: float, f1: float, dur: float, wave_type: str = "sine", decay: float = 4.5, vol: float = 0.5) -> np.ndarray:
    n = max(1, int(SR * dur))
    t = np.linspace(0.0, dur, n, endpoint=False)
    freqs = np.linspace(f0, f1, n)
    phase = 2.0 * np.pi * np.cumsum(freqs) / SR
    if wave_type == "square":
        w = np.sign(np.sin(phase)) * 0.55
    elif wave_type == "saw":
        w = (2.0 * ((phase / (2.0 * np.pi)) % 1.0) - 1.0) * 0.65
    else:
        w = np.sin(phase)
    return w * env_exp(n, decay) * vol


def noise(dur: float, decay: float = 8.0, vol: float = 0.4, seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = max(1, int(SR * dur))
    raw = rng.uniform(-1.0, 1.0, n)
    # gentle lowpass via moving average
    k = np.ones(4) / 4.0
    filt = np.convolve(raw, k, mode="same")
    return filt * env_exp(n, decay) * vol


def seq(notes: list[tuple[float, float]], wave_type: str = "tri", vol: float = 0.45) -> np.ndarray:
    parts = [tone(f, d, wave_type, decay=4.0, vol=vol) for f, d in notes]
    return np.concatenate(parts)


def build_sfx() -> None:
    save_wav(OUT_SFX / "click.wav", tone(780, 0.055, "tri", 10.0, 0.4))
    save_wav(OUT_SFX / "icicle.wav", sweep(920, 320, 0.12, "sine", 7.0, 0.45) + noise(0.12, 9.0, 0.3, 2))
    save_wav(OUT_SFX / "snowball.wav", sweep(520, 190, 0.14, "sine", 6.0, 0.45) + noise(0.14, 10.0, 0.32, 3))
    save_wav(OUT_SFX / "rifle.wav", sweep(760, 160, 0.11, "square", 8.0, 0.42) + noise(0.11, 11.0, 0.35, 4))
    save_wav(OUT_SFX / "spreader.wav", sweep(640, 120, 0.09, "saw", 8.0, 0.44) + noise(0.09, 9.0, 0.38, 5))
    save_wav(OUT_SFX / "door.wav", sweep(160, 290, 0.32, "tri", 2.5, 0.4) + noise(0.32, 3.0, 0.18, 6))
    dc = sweep(280, 145, 0.32, "tri", 2.4, 0.4) + noise(0.32, 3.0, 0.18, 11)
    thud = tone(92, 0.08, "sine", 18.0, 0.35)
    dc[-len(thud):] += thud
    save_wav(OUT_SFX / "door_close.wav", dc)
    save_wav(OUT_SFX / "secret.wav", sweep(110, 75, 0.55, "saw", 1.8, 0.38) + noise(0.55, 2.2, 0.25, 7))
    save_wav(OUT_SFX / "locked.wav", seq([(220, 0.08), (170, 0.12)], "square", 0.35))
    save_wav(OUT_SFX / "pickup_fish.wav", seq([(523, 0.07), (659, 0.07), (784, 0.11)], "tri", 0.45))
    save_wav(OUT_SFX / "pickup_snow.wav", seq([(440, 0.06), (587, 0.09)], "sine", 0.42))
    save_wav(OUT_SFX / "pickup_key.wav", seq([(659, 0.07), (880, 0.07), (1046, 0.14)], "tri", 0.46))
    save_wav(OUT_SFX / "pickup_weapon.wav", seq([(392, 0.07), (523, 0.07), (659, 0.07), (784, 0.14)], "square", 0.38))
    save_wav(OUT_SFX / "pickup_treasure.wav", seq([(784, 0.06), (988, 0.06), (1175, 0.12)], "sine", 0.45))
    save_wav(OUT_SFX / "enemy_alert.wav", seq([(330, 0.07), (440, 0.10)], "square", 0.34))
    save_wav(OUT_SFX / "enemy_shot.wav", sweep(420, 110, 0.13, "saw", 7.5, 0.4) + noise(0.13, 9.0, 0.3, 8))
    save_wav(OUT_SFX / "enemy_die.wav", sweep(360, 90, 0.28, "saw", 4.0, 0.42))
    save_wav(OUT_SFX / "player_hurt.wav", sweep(240, 110, 0.18, "square", 5.5, 0.45))
    save_wav(OUT_SFX / "boss_alert.wav", seq([(196, 0.14), (233, 0.14), (175, 0.26)], "saw", 0.48))
    save_wav(OUT_SFX / "boss_die.wav", sweep(440, 65, 0.75, "saw", 2.2, 0.5) + noise(0.75, 2.5, 0.28, 9))
    save_wav(OUT_SFX / "elevator.wav", seq([(440, 0.10), (554, 0.10), (659, 0.18)], "sine", 0.48))
    save_wav(OUT_SFX / "victory.wav", seq([(523, 0.10), (659, 0.10), (784, 0.10), (1046, 0.28)], "tri", 0.5))
    save_wav(OUT_SFX / "defeat.wav", seq([(392, 0.14), (349, 0.14), (311, 0.14), (261, 0.32)], "tri", 0.45))


def midi_hz(m: int) -> float:
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def synth_loop(melody: list[int], bass: list[int], bpm: float, lead_wave: str = "tri") -> np.ndarray:
    step = 60.0 / bpm / 2.0  # 8th notes
    n_step = int(SR * step)
    total = n_step * len(melody)
    buf = np.zeros(total, dtype=np.float64)
    for i, m in enumerate(melody):
        s0 = i * n_step
        if m > 0:
            n_dur = int(n_step * 0.92)
            t = np.linspace(0.0, n_dur / SR, n_dur, endpoint=False)
            f = midi_hz(m)
            if lead_wave == "square":
                w = np.sign(np.sin(2.0 * np.pi * f * t)) * 0.16
            else:
                w = (2.0 * np.abs(2.0 * (f * t - np.floor(f * t + 0.5))) - 1.0) * 0.24
            buf[s0:s0 + n_dur] += w * env_exp(n_dur, 3.2)
        b = bass[i % len(bass)]
        if b > 0:
            n_dur = int(n_step * 0.95)
            t = np.linspace(0.0, n_dur / SR, n_dur, endpoint=False)
            f = midi_hz(b)
            w = np.sin(2.0 * np.pi * f * t) * 0.26
            buf[s0:s0 + n_dur] += w * env_exp(n_dur, 2.8)
    return buf


def build_music() -> None:
    # Menu: breezy pastel Antarctic theme (C major / A minor)
    menu_mel = [
        72, 0, 76, 79, 76, 0, 72, 0,
        74, 0, 77, 81, 79, 0, 74, 0,
        76, 0, 79, 84, 83, 0, 79, 0,
        74, 76, 72, 0, 67, 0, 0, 0,
    ]
    menu_bass = [48, 0, 55, 0, 53, 0, 55, 0, 50, 0, 57, 0, 55, 0, 50, 0]
    save_wav(OUT_MUS / "menu.wav", synth_loop(menu_mel, menu_bass, bpm=118, lead_wave="tri"))

    # Game: upbeat stealth-march Antarctic synth (D minor)
    game_mel = [
        62, 0, 65, 69, 67, 0, 65, 64,
        62, 0, 69, 0, 67, 65, 64, 0,
        65, 0, 69, 72, 70, 0, 69, 67,
        69, 0, 64, 65, 62, 0, 0, 0,
    ]
    game_bass = [38, 45, 38, 45, 41, 48, 41, 48, 43, 50, 43, 50, 45, 52, 45, 43]
    save_wav(OUT_MUS / "game.wav", synth_loop(game_mel, game_bass, bpm=132, lead_wave="square"))

    # Boss: driving cryo-lab tension (E minor)
    boss_mel = [
        64, 64, 67, 64, 71, 0, 70, 67,
        64, 64, 67, 64, 62, 0, 64, 0,
        67, 67, 71, 67, 74, 0, 72, 71,
        69, 67, 66, 64, 63, 0, 64, 0,
    ]
    boss_bass = [40, 40, 47, 40, 43, 43, 47, 43, 45, 45, 52, 45, 47, 46, 45, 43]
    save_wav(OUT_MUS / "boss.wav", synth_loop(boss_mel, boss_bass, bpm=146, lead_wave="square"))


if __name__ == "__main__":
    build_sfx()
    build_music()
    print("Generated SFX and music assets.")
