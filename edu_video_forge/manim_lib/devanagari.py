"""Hindi / Marathi (Devanagari) templates: varnamala grids, matra attachment, barakhadi tables, word formation,
stroke-order / handwriting reveal, karaoke for kahani and rhymes.

All text uses Manim `Text` / `MarkupText` with a Devanagari font (Noto Sans Devanagari by default), never LaTeX,
so Pango/HarfBuzz shapes conjuncts (क्ष, त्र, ज्ञ), matras (कि, की), reph (र्क) and anusvara correctly.
Strings are kept as whole syllables/words; never split a string between a consonant and its matra.
"""
from __future__ import annotations

import html
import unicodedata

from manim import (BOLD, DOWN, LEFT, ORIGIN, RIGHT, UP, Arrow, Create, FadeIn, FadeOut, Line, MarkupText, Rectangle,
                   RoundedRectangle, Square, SurroundingRectangle, Transform, VGroup, Write)

from .core import T, devanagari_font, fit_width, template

SWAR = ["अ", "आ", "इ", "ई", "उ", "ऊ", "ऋ", "ए", "ऐ", "ओ", "औ", "अं", "अः"]
VARG = [["क", "ख", "ग", "घ", "ङ"], ["च", "छ", "ज", "झ", "ञ"], ["ट", "ठ", "ड", "ढ", "ण"], ["त", "थ", "द", "ध", "न"],
        ["प", "फ", "ब", "भ", "म"]]
OTHER = ["य", "र", "ल", "व", "श", "ष", "स", "ह", "ळ", "क्ष", "ज्ञ"]
MATRAS = [("अ", ""), ("आ", "ा"), ("इ", "ि"), ("ई", "ी"), ("उ", "ु"), ("ऊ", "ू"), ("ऋ", "ृ"), ("ए", "े"), ("ऐ", "ै"),
          ("ओ", "ो"), ("औ", "ौ"), ("अं", "ं"), ("अः", "ः")]
MARATHI_MATRAS = MATRAS[:7] + [("ए", "े"), ("ऐ", "ै"), ("ओ", "ो"), ("औ", "ौ"), ("अं", "ं"), ("अः", "ः")]


def clusters(text: str) -> list[str]:
    """Split Devanagari text into user-perceived characters (akshara clusters): a base letter plus its matras,
    nukta, anusvara/chandrabindu and conjunct parts joined by virama stay together."""
    out: list[str] = []
    join_next = False
    for ch in unicodedata.normalize("NFC", text):
        cat = unicodedata.category(ch)
        combining = cat in ("Mn", "Mc") or ch in ("\u094d", "\u093c")
        if out and (combining or join_next or ch == "\u200d"):
            out[-1] += ch
        else:
            out.append(ch)
        join_next = ch in ("\u094d", "\u200d")
    return [c for c in out if c != "\u200d"]


def D(text, size=48, color="#FFFFFF", weight="NORMAL"):
    return T(text, size, color, devanagari_font(), weight)


def colored_clusters(text: str, highlight: set[int], color: str, base: str, size=72):
    parts = clusters(text)
    mk = "".join(f'<span foreground="{color if i in highlight else base}">{html.escape(c, quote=False)}</span>'
                 for i, c in enumerate(parts))
    return MarkupText(mk, font=devanagari_font(), font_size=size)


@template("devanagari.varnamala", "devanagari", "Varnamala grid: swar and vyanjan (varga rows), revealed row by row.",
          {"title": "वर्णमाला", "section": "all", "language": "hi"})
def varnamala(s, p):
    th = s.theme
    section = p.get("section", "all")
    rows = []
    if section in ("all", "swar"):
        rows.append(("स्वर", SWAR))
    if section in ("all", "vyanjan"):
        for i, v in enumerate(VARG):
            rows.append(("व्यंजन" if i == 0 else "", v))
        rows.append(("", OTHER))
    grid = VGroup()
    for name, letters in rows:
        cells = VGroup()
        for j, ch in enumerate(letters):
            sq = RoundedRectangle(width=0.78, height=0.78, corner_radius=0.1, fill_color=th.panel, fill_opacity=1,
                                  stroke_color=th.palette[j % len(th.palette)], stroke_width=2)
            cells.add(VGroup(sq, D(ch, 36, th.ink, BOLD).move_to(sq)))
        cells.arrange(RIGHT, buff=0.1)
        lab = D(name, 22, th.muted) if name else VGroup()
        grid.add(VGroup(lab, cells))
    cells_all = VGroup(*[r[1] for r in grid]).arrange(DOWN, buff=0.14, aligned_edge=LEFT)
    for r in grid:
        if len(r[0]):
            r[0].next_to(r[1], LEFT, buff=0.25)
    s.fit_area(grid)
    s.reveal_steps([r for r in grid], anim=FadeIn, start=0.6)


@template("devanagari.matra", "devanagari", "Matra attachment: consonant + vowel sign join to form a syllable, one matra per step.",
          {"title": "काना आणि मात्रा", "consonant": "क", "matras": ["ा", "ि", "ी", "ु", "ू", "े", "ै", "ो", "ौ"],
           "language": "mr"})
def matra(s, p):
    th = s.theme
    cons = p.get("consonant", "क")
    matras = list(p.get("matras") or [])
    rows = VGroup()
    for i, m in enumerate(matras):
        c1 = D(cons, 60, th.ink, BOLD)
        plus = T("+", 44, th.muted)
        c2 = D(m if m not in ("ि",) else "\u25cc" + m, 60, th.accent2, BOLD) if m else T("—", 44, th.muted)
        # show the matra on a dotted circle so the sign is visible by itself
        c2 = D("\u25cc" + m, 60, th.accent2, BOLD)
        eq = T("=", 44, th.muted)
        c3 = colored_clusters(cons + m, set(), th.good, th.good, 60)
        rows.add(VGroup(c1, plus, c2, eq, c3).arrange(RIGHT, buff=0.4))
    cols = 1 if len(rows) <= 5 else 2
    rows.arrange_in_grid(cols=cols, rows=(len(rows) + cols - 1) // cols, buff=(1.2, 0.3), flow_order="dr")
    s.fit_area(rows)
    times = s.step_times(len(rows), start=0.6)
    for r, t in zip(rows, times):
        s.goto(t)
        s.play(FadeIn(r[0]), FadeIn(r[1]), run_time=0.3)
        s.play(FadeIn(r[2], shift=LEFT * 0.5), run_time=0.4)
        s.play(FadeIn(r[3]), Transform(r[2].copy(), r[4]), FadeIn(r[4], scale=1.2), run_time=0.5)
        s.sfx("pop")


@template("devanagari.barakhadi", "devanagari", "Barakhadi table: consonants x vowel signs (क का कि की ...), row by row.",
          {"title": "बाराखडी", "consonants": ["क", "ख", "ग", "घ"], "language": "mr", "highlight_column": None})
def barakhadi(s, p):
    th = s.theme
    cons = list(p.get("consonants") or ["क"])
    mats = [m for _, m in MATRAS]
    heads = VGroup(*[D(v, 26, th.accent2, BOLD) for v, _ in MATRAS]).arrange(RIGHT, buff=0.0)
    table = VGroup()
    rows = []
    for c in cons:
        row = VGroup()
        for k, m in enumerate(mats):
            sq = Rectangle(width=0.86, height=0.8, fill_color=th.panel, fill_opacity=1, stroke_color=th.line,
                           stroke_width=1.5)
            if p.get("highlight_column") is not None and int(p["highlight_column"]) == k:
                sq.set_fill(th.accent2, 0.35)
            row.add(VGroup(sq, D(c + m, 32, th.ink).move_to(sq)))
        row.arrange(RIGHT, buff=0)
        rows.append(row)
    body = VGroup(*rows).arrange(DOWN, buff=0)
    s.fit_area(VGroup(body))
    s.play(FadeIn(body[0][0]), run_time=0.3)
    s.reveal_steps(rows, anim=FadeIn, start=0.6)


@template("devanagari.word_formation", "devanagari", "Word formation: letters/syllables fly in and join into a word, with meaning.",
          {"title": "शब्द तयार करूया", "parts": ["कि", "ता", "ब"], "word": "किताब", "meaning": "book", "language": "hi"})
def word_formation(s, p):
    th = s.theme
    parts = list(p.get("parts") or clusters(p.get("word", "")))
    tiles = VGroup()
    for i, part in enumerate(parts):
        box = RoundedRectangle(width=1.5, height=1.5, corner_radius=0.2, fill_color=th.palette[i % 6], fill_opacity=0.9,
                               stroke_width=0)
        tiles.add(VGroup(box, D(part, 64, "#FFFFFF", BOLD).move_to(box)))
    tiles.arrange(RIGHT, buff=0.6).move_to(s.content_center + UP * 0.6)
    s.reveal_steps(tiles, anim=FadeIn, start=0.6)
    word = D(p.get("word", "".join(parts)), 96, th.good, BOLD).move_to(s.content_center + UP * 0.4)
    s.play(FadeOut(VGroup(*[t[0] for t in tiles])), Transform(VGroup(*[t[1] for t in tiles]), word), run_time=1.0)
    s.sfx("ding")
    if p.get("meaning"):
        s.play(FadeIn(T(p["meaning"], 36, th.muted).next_to(word, DOWN, buff=0.5)), run_time=0.4)


@template("devanagari.stroke_reveal", "devanagari", "Handwriting / stroke-order reveal: letters or words written left to right with a pen.",
          {"title": "", "lines": ["कमल", "नमस्कार"], "language": "hi"})
def stroke_reveal(s, p):
    th = s.theme
    lines = VGroup(*[fit_width(D(x, 84, th.ink), 11.5) for x in (p.get("lines") or [])])
    lines.arrange(DOWN, buff=0.6, aligned_edge=LEFT)
    s.fit_area(lines)
    times = s.step_times(len(lines), start=0.6)
    for ln, t in zip(lines, times):
        s.goto(t)
        s.handwriting_reveal(ln, run_time=max(1.0, min(3.0, ln.width * 0.35)))


@template("devanagari.karaoke", "devanagari", "Kahani / rhyme lines with karaoke highlighting by akshara (syllable) or word.",
          {"title": "", "lines": ["चांदोमामा ये ना", "माझ्या दारी ये ना"], "unit": "word", "language": "mr"})
def karaoke(s, p):
    th = s.theme
    lines = [str(x) for x in (p.get("lines") or [])]
    unit = p.get("unit", "word")
    rows = VGroup()
    units = []
    for ln in lines:
        pieces = ln.split() if unit == "word" else [c for c in clusters(ln)]
        row = VGroup(*[D(w, 52, th.ink) for w in pieces]).arrange(RIGHT, buff=0.35 if unit == "word" else 0.02,
                                                                 aligned_edge=DOWN)
        rows.add(row)
        units += list(row)
    rows.arrange(DOWN, buff=0.5)
    s.fit_area(rows)
    s.play(FadeIn(rows), run_time=0.6)
    if not units:
        return
    t0, t1 = s.now + 0.2, max(s.now + 0.8, s.D - 0.6)
    each = (t1 - t0) / len(units)
    prev = None
    for i, w in enumerate(units):
        s.goto(t0 + each * i)
        h = s.highlighter(w, th.accent2, 0.5)
        anims = [FadeIn(h), w.animate.set_color(th.accent if th.dark else th.bad)]
        if prev is not None:
            anims.append(FadeOut(prev))
        s.play(*anims, run_time=min(0.25, each * 0.5))
        prev = h
