"""Brand tokens for the course studio. Single source for Manim, PIL and ffmpeg overlays.

Brand *profiles* live in brands/<name>/ (brand.yaml + logo.png + watermark.png [+ music/]). The active profile is
chosen by studio.yaml `brand:` <- course.yaml `brand:` <- lesson.yaml `brand:` <- CLI `--brand`, and handed to the
Manim subprocesses through the EVF_BRAND environment variable.

  practical_guide  The_Practical_Guide (teal on ink, Geist / Inter / Geist Mono)   <- studio default
  classic          the original edu-video-forge look (GitHub-dark, blue accent)    <- matches `generate`

The legacy `edu-video-forge generate` command does not read these profiles; its look is unchanged.
"""
from __future__ import annotations

import os
from pathlib import Path

import yaml

from ..config import ROOT

BRANDS = ROOT / "brands"
DEFAULT = "practical_guide"

# Tokens every profile must define (fallbacks = The_Practical_Guide palette).
_DEFAULTS = {
    "colors": {"ink_deep": "#040B1B", "ink": "#070C18", "surface": "#0E1524", "elevated": "#161E32", "line": "#243044",
               "muted": "#8A94A7", "soft": "#C4CCDA", "text": "#F3F6FB", "accent": "#2EE8D0",
               "accent_bright": "#5FF0DC", "accent_deep": "#10A898", "dim": "#4A5568", "string": "#9FF6EA",
               "number": "#E6EDF7", "name": "#DCE3EE"},
    "fonts": {"display": "Geist", "body": "Inter", "mono": "Geist Mono"},
    "channel": {},
}

NAME = DEFAULT


def available() -> list[str]:
    return sorted(p.name for p in BRANDS.iterdir() if (p / "brand.yaml").exists()) if BRANDS.exists() else []


def load_profile(name: str) -> dict:
    d = BRANDS / name
    if not (d / "brand.yaml").exists():
        raise ValueError(f"unknown brand profile {name!r} (have: {', '.join(available()) or 'none'})")
    raw = yaml.safe_load((d / "brand.yaml").read_text(encoding="utf-8")) or {}
    out = {k: {**v, **(raw.get(k) or {})} for k, v in _DEFAULTS.items()}
    out["dir"] = d
    out["name"] = name
    out["monogram"] = str(raw.get("monogram", "PG"))
    out["label"] = str(raw.get("label", name))
    return out


def apply(name: str | None = None) -> dict:
    """(Re)bind the module-level tokens to a profile. Also exported to EVF_BRAND for child processes."""
    global NAME, BRAND, LOGO, WATERMARK, MUSIC, INK_DEEP, INK, SURFACE, ELEVATED, LINE, MUTED, SOFT, TEXT
    global TEAL, TEAL_BRIGHT, TEAL_DEEP, GOOD, DIM, DISPLAY, BODY, MONO, CODE_COLORS, CHANNEL, MONOGRAM
    name = name or os.environ.get("EVF_BRAND") or DEFAULT
    p = load_profile(name)
    c, f = p["colors"], p["fonts"]
    NAME, BRAND = name, p["dir"]
    LOGO, WATERMARK, MUSIC = BRAND / "logo.png", BRAND / "watermark.png", BRAND / "music"
    INK_DEEP, INK, SURFACE, ELEVATED, LINE = c["ink_deep"], c["ink"], c["surface"], c["elevated"], c["line"]
    MUTED, SOFT, TEXT, DIM = c["muted"], c["soft"], c["text"], c["dim"]
    # "TEAL" is the historical name of the single accent colour; for other profiles it is just "the accent".
    TEAL, TEAL_BRIGHT, TEAL_DEEP = c["accent"], c["accent_bright"], c["accent_deep"]
    GOOD = TEAL
    DISPLAY, BODY, MONO = f["display"], f["body"], f["mono"]
    CHANNEL, MONOGRAM = p["channel"], p["monogram"]
    # Pygments token -> colour. One accent; the rest are tints of the ink/text ramp so code stays on-brand.
    CODE_COLORS = {
        "Keyword": TEAL, "Keyword.Type": TEAL_BRIGHT, "Name.Builtin": TEAL_BRIGHT, "Name.Function": TEXT,
        "Name.Class": TEXT, "Literal.String": c["string"], "Literal.Number": c["number"], "Comment": MUTED,
        "Operator": SOFT, "Punctuation": SOFT, "Name.Decorator": TEAL_DEEP, "Name": c["name"], "Text": c["name"],
    }
    os.environ["EVF_BRAND"] = name
    return p


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def code_color(tok_type) -> str:
    t = tok_type
    while t is not None:
        name = ".".join(t) if len(t) else "Text"
        if name in CODE_COLORS:
            return CODE_COLORS[name]
        t = t.parent if len(t) else None
    return CODE_COLORS["Text"]


apply()
