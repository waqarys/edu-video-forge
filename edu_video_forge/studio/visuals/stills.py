"""PIL stills: YouTube thumbnail (1280x720), B-roll headline lower-third, watermark sizing."""
from __future__ import annotations

import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import theme as T


@lru_cache(None)
def font_path(family: str) -> str | None:
    try:
        p = subprocess.run(["fc-match", "-f", "%{file}", family], capture_output=True, text=True).stdout.strip()
        if p and family.split(":")[0].replace(" ", "").lower() in Path(p).name.replace(" ", "").lower():
            return p
    except FileNotFoundError:
        pass
    import os
    dirs = [Path.home() / "Library/Fonts", Path("/Library/Fonts"), Path("/usr/share/fonts"), Path.home() / ".fonts",
            Path.home() / ".local/share/fonts"]
    if os.name == "nt":   # per-user installs (scripts/windows_setup.ps1) and system fonts
        dirs = [Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts",
                Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"]
    for d in dirs:
        for f in sorted(d.rglob("*.[ot]tf")) if d.exists() else []:
            if f.name.replace(" ", "").lower().startswith(family.split(":")[0].replace(" ", "").lower()):
                return str(f)
    return None


def font(family: str, size: int, weight: str = "Bold") -> ImageFont.FreeTypeFont:
    p = font_path(family)
    if not p:
        return ImageFont.load_default(size)
    f = ImageFont.truetype(p, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def _wrap(draw, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur] if cur else lines


def thumbnail(out: Path, title: str, kicker: str, highlight: str | None = None, frame: Path | None = None) -> Path:
    W, H = 1280, 720
    im = Image.new("RGBA", (W, H), (*T.hex_rgb(T.INK), 255))
    d = ImageDraw.Draw(im)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([700, -250, 1500, 500], fill=(*T.hex_rgb(T.TEAL), 55))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120)))
    if frame and Path(frame).exists():
        fr = Image.open(frame).convert("RGBA")
        fr.thumbnail((540, 310))
        x, y = W - fr.width - 40, H - fr.height - 50
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x - 6, y + 4, x + fr.width + 6, y + fr.height + 16], 22, fill=(0, 0, 0, 200))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
        mask = Image.new("L", fr.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, fr.width, fr.height], 18, fill=255)
        im.paste(fr, (x, y), mask)
        d.rounded_rectangle([x - 2, y - 2, x + fr.width + 2, y + fr.height + 2], 20, outline=T.TEAL, width=4)
    fk = font(T.DISPLAY, 30, "Bold")
    kw = d.textlength(kicker.upper(), font=fk)
    d.rounded_rectangle([56, 56, 56 + kw + 36, 104], 10, fill=T.TEAL)
    d.text((74, 63), kicker.upper(), font=fk, fill=T.INK)
    size = 118
    maxw = 600 if frame and Path(frame).exists() else 1160
    while size > 60:
        ft = font(T.DISPLAY, size, "ExtraBold")
        lines = _wrap(d, title, ft, maxw)
        if len(lines) <= 3 and all(d.textlength(l, font=ft) <= maxw for l in lines):
            break
        size -= 8
    y = 140
    for ln in lines:
        x = 56
        for w in ln.split():
            col = T.TEAL if highlight and w.strip(":,.").lower() in highlight.lower().split() else T.TEXT
            d.text((x, y), w, font=ft, fill=col, stroke_width=2, stroke_fill=T.INK_DEEP)
            x += d.textlength(w + " ", font=ft)
        y += int(size * 1.05)
    d.rectangle([56, y + int(size * 0.22), 236, y + int(size * 0.22) + 8], fill=T.TEAL)
    logo = Image.open(T.WATERMARK).convert("RGBA")
    logo.thumbnail((92, 92))
    im.alpha_composite(logo, (56, H - 92 - 40))
    ch = T.CHANNEL or {}
    d.text((160, H - 104), ch.get("name") or "", font=font(T.DISPLAY, 34, "Bold"), fill=T.TEXT)
    d.text((160, H - 62), ch.get("youtube_handle") or "", font=font(T.MONO, 22, "Medium"), fill=T.SOFT)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(out, quality=92)
    return out


def headline_png(out: Path, W: int, H: int, label: str, headline: str, source: str = "") -> Path:
    """Lower-third over B-roll footage: teal label pill + headline on a dark band (alpha PNG)."""
    s = H / 1080
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle([0, int(H * 0.74), W, H], fill=(*T.hex_rgb(T.INK_DEEP), 215))
    im.alpha_composite(band)
    d = ImageDraw.Draw(im)
    fl, fh, fs = font(T.DISPLAY, int(28 * s), "Bold"), font(T.DISPLAY, int(56 * s), "Bold"), font(T.MONO, int(24 * s), "Medium")
    x, y = int(80 * s), int(H * 0.77)
    lw = d.textlength(label.upper(), font=fl)
    d.rounded_rectangle([x, y, x + lw + 30 * s, y + 46 * s], 8, fill=T.TEAL)
    d.text((x + 15 * s, y + 7 * s), label.upper(), font=fl, fill=T.INK)
    d.text((x, y + 62 * s), headline, font=fh, fill=T.TEXT)
    if source:
        d.text((x, y + 136 * s), source, font=fs, fill=T.MUTED)
    im.save(out)
    return out
