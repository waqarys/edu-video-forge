"""Generate the tiny PLACEHOLDER assets for the manual/assist demo lessons.

Everything produced here is a stand-in so the demos run end to end on a clean machine:
  * slides  : a small PPTX deck (converted by evf import slides) labelled PLACEHOLDER
  * drawing : a PNG "tablet drawing" labelled PLACEHOLDER
  * voice   : per-line WAV files made with espeak-ng, standing in for Waqar's own recordings
Run from the repo root:  uv run python courses/manual-demos/make_placeholders.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
DEVA = "/usr/share/fonts/truetype/sand-box/google/Noto Sans Devanagari/NotoSansDevanagari-VariableFont_wdth,wght.ttf"


def font(size, deva=False):
    for f in ([DEVA] if deva else []) + [FONT, "C:/Windows/Fonts/Nirmala.ttc", "C:/Windows/Fonts/arialbd.ttf",
                                         "/System/Library/Fonts/Kohinoor.ttc"]:
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            continue
    return ImageFont.load_default()


def stamp(d, w, h):
    d.rectangle([w - 520, h - 100, w - 20, h - 30], fill="#D32F2F")
    d.text((w - 500, h - 88), "PLACEHOLDER ASSET", font=font(40), fill="white")


def make_slides(out: Path):
    """Three placeholder slides as a PDF deck (PowerPoint/Keynote/Google Slides export the same way)."""
    slides = [
        ("PLACEHOLDER SLIDE 1 - Ones first", ["47 = 4 tens + 7 ones", "26 = 2 tens + 6 ones", "Start with the ones: 7 + 6"]),
        ("PLACEHOLDER SLIDE 2 - Make a new ten", ["7 + 6 = 13 ones", "13 ones = 1 ten + 3 ones", "Write 3, carry 1 ten"]),
        ("PLACEHOLDER SLIDE 3 - Tens column", ["4 tens + 2 tens + 1 carried ten", "= 7 tens", "47 + 26 = 73"]),
    ]
    pages = []
    for i, (title, bullets) in enumerate(slides):
        im = Image.new("RGB", (1920, 1080), ["#FFF8E1", "#E8F5E9", "#E3F2FD"][i])
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 1920, 170], fill="#3949AB")
        d.text((80, 45), title, font=font(72), fill="white")
        for j, b in enumerate(bullets):
            d.ellipse([120, 300 + j * 200, 170, 350 + j * 200], fill="#FB8C00")
            d.text((220, 270 + j * 200), b, font=font(80), fill="#212121")
        d.rectangle([1420, 190, 1900, 260], fill="#D32F2F")
        d.text((1440, 200), "PLACEHOLDER ASSET", font=font(40), fill="white")
        pages.append(im)
    out.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(out, save_all=True, append_images=pages[1:])


def make_drawing(out: Path, lines, title, deva=False):
    w, h = 1920, 1080
    im = Image.new("RGB", (w, h), "#FFFDF5")
    d = ImageDraw.Draw(im)
    for y in range(140, h, 70):
        d.line([(0, y), (w, y)], fill="#D6E4F0", width=2)
    d.text((120, 40), title, font=font(64, deva), fill="#1F3A93")
    for i, ln in enumerate(lines):
        d.text((180, 170 + i * 140), ln, font=font(84, deva), fill="#263238")
    # a hand-drawn style arrow
    d.line([(1300, 760), (1500, 640)], fill="#E53935", width=10)
    d.polygon([(1500, 640), (1450, 640), (1490, 690)], fill="#E53935")
    stamp(d, w, h)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)


def voice_lines(lesson: Path, voice: str):
    spec = yaml.safe_load((lesson / "lesson.yaml").read_text(encoding="utf-8"))
    vdir = lesson / "voice" / "lines"
    vdir.mkdir(parents=True, exist_ok=True)
    n = 0
    for sc in spec["scenes"]:
        nar = sc.get("narration") or []
        if isinstance(nar, str):
            nar = [nar]
        for i, text in enumerate(nar, 1):
            if isinstance(text, dict):
                text = text.get("text", "")
            lid = f"{sc['id']}_L{i:02d}"
            subprocess.run(["espeak-ng", "-v", voice, "-s", "140", "-w", str(vdir / f"{lid}.wav"), str(text)], check=True)
            n += 1
    return n


def main():
    if not shutil.which("espeak-ng"):
        sys.exit("espeak-ng not found: install it (Linux: sudo apt install espeak-ng) or record your own voice files")
    maths = HERE / "lessons" / "maths-carrying-manual"
    marathi = HERE / "lessons" / "marathi-kana-matra-assist"
    src = HERE / "_sources"
    make_slides(src / "placeholder_slides.pdf")
    make_drawing(maths / "drawings" / "s05.png",
                 ["47", "+ 26", "----", "73"], "My tablet notes (PLACEHOLDER)")
    make_drawing(marathi / "drawings" / "s05.png",
                 ["क + ा = का", "क + ि = कि", "क + ी = की"], "माझ्या वहीतील नोंदी (PLACEHOLDER)", deva=True)
    print("maths voice lines:", voice_lines(maths, "en"))
    print("marathi voice lines:", voice_lines(marathi, "mr"))


if __name__ == "__main__":
    main()
