"""Procedural music beds (numpy) — adapted from waqarys/eduvid-pipeline-mac render/music.py.

Used only when brand/music/ has no licensed track. : no downloads, no licences, different per treatment (family, key, tempo, seed).

Families: warm_pad (slow chord pads), pluck_minimal (sparse plucked arpeggio), pulse_lofi (soft kick + chords
with vinyl noise), none (silence). The bed is a separate stem; the final mix ducks it under the voice.
"""
from __future__ import annotations

import numpy as np

SR = 48000
KEYS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "Bb": 10}
PROGS = [[0, 5, 9, 7], [0, 9, 5, 7], [0, 7, 9, 5], [9, 5, 0, 7]]   # I-IV-vi-V style degrees as semitone roots


def _freq(semi):
    return 220.0 * 2 ** (semi / 12)


def _chord(root, minor=False):
    return [root, root + (3 if minor else 4), root + 7, root + 12]


def bed(family: str, seconds: float, seed: int = 0) -> np.ndarray:
    n = int(seconds * SR)
    if family == "none":
        return np.zeros(n, np.float32)
    rng = np.random.default_rng(seed)
    key = list(KEYS.values())[seed % len(KEYS)]
    prog = PROGS[seed % len(PROGS)]
    bpm = {"warm_pad": 70, "pluck_minimal": 92, "pulse_lofi": 80}.get(family, 80) + int(rng.integers(-6, 7))
    bar = 4 * 60 / bpm
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for b in range(int(seconds / bar) + 1):
        s0 = int(b * bar * SR)
        if s0 >= n:
            break
        seg = slice(s0, min(n, int((b + 1) * bar * SR) + SR // 4))
        tt = t[seg] - b * bar
        root = key + prog[b % 4] - 12
        notes = _chord(root, minor=(prog[b % 4] == 9))
        if family == "warm_pad":
            env = np.minimum(1, tt / 0.8) * np.minimum(1, np.maximum(0, (bar + 0.25 - tt) / 0.6))
            for k, s in enumerate(notes):
                f = _freq(s)
                out[seg] += (0.12 / (k + 1) ** 0.3) * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2.003 * tt))
        elif family == "pluck_minimal":
            step = bar / 8
            for j in range(8):
                if rng.random() < 0.3:
                    continue
                st = j * step
                m = tt >= st
                f = _freq(notes[j % 4] + 12)
                out[seg] += m * 0.16 * np.exp(-(tt - st) * 6) * np.sin(2 * np.pi * f * (tt - st))
        else:  # pulse_lofi
            beat = bar / 4
            for j in range(4):
                st = j * beat
                m = tt >= st
                out[seg] += m * 0.35 * np.exp(-(tt - st) * 18) * np.sin(2 * np.pi * (55 + 60 * np.exp(-(tt - st) * 30)) * (tt - st))
            env = np.minimum(1, tt / 0.05) * np.exp(-tt * 0.6)
            for s in notes[:3]:
                out[seg] += 0.07 * env * np.sign(np.sin(2 * np.pi * _freq(s) * tt)) * 0.5
    if family == "pulse_lofi":
        out += 0.004 * rng.normal(0, 1, n).astype(np.float32)
    fade = min(n, int(1.5 * SR))
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    peak = np.abs(out).max() or 1
    return (out / peak * 0.5).astype(np.float32)


def sfx(events: list[dict], seconds: float, seed: int = 1) -> np.ndarray:
    """Light UI sound design on animation events: whoosh (scene in), pop (element in), tick (highlight),
    click (button), enter (terminal return), ding (answer found), typing (key clicks over `d` seconds)."""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    out = np.zeros(n, np.float32)

    def put(s, snd):
        if s >= n or s < 0:
            return
        e = min(n, s + len(snd))
        out[s:e] += snd[: e - s]

    def mixa(*xs):
        o = np.zeros(max(len(x) for x in xs), np.float32)
        for x in xs:
            o[: len(x)] += x
        return o

    def tone(f, L, dec, amp):
        t = np.arange(int(L * SR)) / SR
        return (amp * np.sin(2 * np.pi * f * t) * np.exp(-t * dec)).astype(np.float32)

    for e in events:
        s, k = int(e["t"] * SR), e["type"]
        if k == "whoosh":
            L = int(0.5 * SR)
            noise = rng.normal(0, 1, L).astype(np.float32)
            env = np.sin(np.linspace(0, np.pi, L)) ** 3
            put(s, np.convolve(noise, np.ones(30) / 30, "same") * env * 0.35)
        elif k == "pop":
            put(s, mixa(tone(880, 0.09, 45, 0.12), tone(1320, 0.06, 60, 0.05)))
        elif k == "tick":
            put(s, tone(2200, 0.03, 120, 0.08))
        elif k in ("click", "enter"):
            L = int(0.025 * SR)
            put(s, rng.normal(0, 1, L).astype(np.float32) * np.exp(-np.arange(L) / (0.004 * SR)) * (0.35 if k == "click" else 0.45))
        elif k == "ding":
            put(s, mixa(tone(1046.5, 0.8, 5, 0.10), tone(1568, 0.6, 7, 0.06)))
        elif k == "typing":
            t, end = e["t"], e["t"] + max(0.1, e.get("d", 0.5))
            while t < end:
                L = int(0.018 * SR)
                click = rng.normal(0, 1, L).astype(np.float32) * np.exp(-np.arange(L) / (0.003 * SR)) * rng.uniform(0.08, 0.16)
                put(int(t * SR), click)
                t += rng.uniform(0.055, 0.12)
    return out
