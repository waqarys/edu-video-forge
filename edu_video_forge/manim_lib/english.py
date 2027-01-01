"""English templates: phonics (letter-sound reveal, blending), word building, parts of speech, tense changes,
vocabulary cards, karaoke-style reading."""
from __future__ import annotations

import html

from manim import (BOLD, DOWN, LEFT, ORIGIN, RIGHT, UP, Arrow, Create, FadeIn, FadeOut, Line, MarkupText,
                   RoundedRectangle, SurroundingRectangle, Transform, VGroup, Write)

from .core import T, fit_width, template, wrap


def colored_word(parts, size=72, default="#FFFFFF", font="Inter"):
    """parts: list of (text, color or None). One shaped text object with coloured spans."""
    mk = "".join(f'<span foreground="{c or default}">{html.escape(t, quote=False)}</span>' for t, c in parts)
    return MarkupText(mk, font=font, font_size=size)


@template("english.phonics_reveal", "english", "Letter-sound reveal: each letter (or digraph) pops in with its sound.",
          {"title": "Letter sounds", "items": [{"letters": "s", "sound": "/s/", "word": "sun"},
                                               {"letters": "a", "sound": "/a/", "word": "ant"},
                                               {"letters": "sh", "sound": "/sh/", "word": "ship"}]})
def phonics_reveal(s, p):
    th = s.theme
    cards = VGroup()
    for i, it in enumerate(p.get("items") or []):
        col = th.palette[i % len(th.palette)]
        box = RoundedRectangle(width=3.0, height=3.2, corner_radius=0.25, fill_color=th.panel, fill_opacity=1,
                               stroke_color=col, stroke_width=4)
        letters = T(it["letters"], 96, col, weight=BOLD).move_to(box).shift(UP * 0.6)
        sound = T(it.get("sound", ""), 40, th.ink).move_to(box).shift(DOWN * 0.55)
        word = T(it.get("word", ""), 30, th.muted).move_to(box).shift(DOWN * 1.2)
        cards.add(VGroup(box, letters, sound, word))
    cards.arrange(RIGHT, buff=0.5)
    s.fit_area(cards)
    times = s.step_times(len(cards), start=0.6)
    for c, t in zip(cards, times):
        s.goto(t)
        s.play(FadeIn(c[0]), Write(c[1]), run_time=0.6)
        s.play(FadeIn(c[2], scale=1.3), FadeIn(c[3]), run_time=0.5)
        s.sfx("pop")


@template("english.blending", "english", "Blending: sounds shown apart, then slide together to make the word.",
          {"title": "Blend the sounds", "sounds": ["c", "a", "t"], "word": "cat", "picture_word": ""})
def blending(s, p):
    th = s.theme
    sounds = list(p.get("sounds") or list(p.get("word", "")))
    parts = VGroup(*[T(x, 110, th.palette[i % len(th.palette)], weight=BOLD) for i, x in enumerate(sounds)])
    parts.arrange(RIGHT, buff=1.0).move_to(s.content_center + UP * 0.3)
    s.reveal_steps(parts, anim=FadeIn, start=0.6)
    together = colored_word([(x, th.palette[i % len(th.palette)]) for i, x in enumerate(sounds)], 120).move_to(parts)
    times = s.step_times(len(sounds) + 1)
    s.goto(max(s.now + 0.4, times[-1]))
    s.play(Transform(parts, together), run_time=1.0)
    s.sfx("ding")
    w = T(p.get("word", "".join(sounds)), 48, th.ink).next_to(parts, DOWN, buff=0.6)
    s.play(Write(w), run_time=0.6)


@template("english.word_building", "english", "Word building: a word family built by changing the onset (c/h/m + at).",
          {"title": "Word building", "rime": "at", "onsets": ["c", "h", "m", "b", "r"]})
def word_building(s, p):
    th = s.theme
    rime = p.get("rime", "at")
    rows = VGroup()
    for i, o in enumerate(p.get("onsets") or []):
        on = T(o, 60, th.accent2, weight=BOLD)
        ri = T(rime, 60, th.ink, weight=BOLD)
        rows.add(VGroup(on, ri).arrange(RIGHT, buff=0.08, aligned_edge=DOWN))
    cols = 1 if len(rows) <= 5 else 2
    rows.arrange_in_grid(cols=cols, buff=(1.5, 0.35), flow_order="dr")
    s.fit_area(rows)
    times = s.step_times(len(rows), start=0.6)
    for r, t in zip(rows, times):
        s.goto(t)
        s.play(FadeIn(r[1]), run_time=0.2)
        s.play(FadeIn(r[0], shift=RIGHT * 0.4), run_time=0.5)
        s.sfx("pop")


POS_COLORS = {"noun": "#1E88E5", "verb": "#E53935", "adjective": "#43A047", "adverb": "#FB8C00", "pronoun": "#8E24AA",
              "preposition": "#00897B", "conjunction": "#6D4C41", "article": "#546E7A", "determiner": "#546E7A",
              "interjection": "#D81B60"}


@template("english.parts_of_speech", "english", "Parts of speech: words of a sentence highlighted and labelled by type.",
          {"title": "Parts of speech", "words": [["The", "article"], ["little", "adjective"], ["cat", "noun"],
                                                 ["sat", "verb"], ["quietly", "adverb"]]})
def parts_of_speech(s, p):
    th = s.theme
    words = list(p.get("words") or [])
    items = VGroup()
    for w, pos in words:
        col = POS_COLORS.get(str(pos).lower(), th.accent)
        t = T(w, 60, col, weight=BOLD)
        lab = T(pos, 24, col)
        items.add(VGroup(t, lab.next_to(t, DOWN, buff=0.3)))
    items.arrange(RIGHT, buff=0.55, aligned_edge=UP)
    s.fit_area(items)
    base = Line(items.get_left() + DOWN * 0.55, items.get_right() + DOWN * 0.55, stroke_color=th.line, stroke_width=3)
    times = s.step_times(len(items), start=0.6)
    for it, t in zip(items, times):
        s.goto(t)
        s.play(FadeIn(it[0], shift=UP * 0.2), run_time=0.4)
        s.play(FadeIn(it[1]), run_time=0.3)
        s.sfx("pop")
    legend = VGroup()
    seen = []
    for _, pos in words:
        if pos not in seen:
            seen.append(pos)
    for pos in seen:
        col = POS_COLORS.get(str(pos).lower(), th.accent)
        legend.add(T("■ " + pos, 22, col))
    legend.arrange(RIGHT, buff=0.5).to_edge(DOWN, buff=0.35)
    s.play(FadeIn(legend), run_time=0.4)


@template("english.tense_change", "english", "Grammar transformation: tense change shown as before -> after with the changed verb highlighted.",
          {"title": "Tense change", "pairs": [{"from": "She walks to school.", "to": "She walked to school.",
                                               "label": "present → past"},
                                              {"from": "They play cricket.", "to": "They will play cricket.",
                                               "label": "present → future"}]})
def tense_change(s, p):
    th = s.theme
    rows = VGroup()
    for pr in p.get("pairs") or []:
        a = T(pr["from"], 40, th.ink)
        b = T(pr["to"], 40, th.accent2, weight=BOLD)
        arr = Arrow(LEFT * 0.5, RIGHT * 0.5, buff=0, stroke_color=th.muted, stroke_width=4)
        lab = T(pr.get("label", ""), 22, th.muted).next_to(arr, UP, buff=0.1)
        rows.add(VGroup(a, VGroup(arr, lab), b).arrange(RIGHT, buff=0.5))
    rows.arrange(DOWN, buff=0.7, aligned_edge=LEFT)
    s.fit_area(rows)
    times = s.step_times(len(rows) * 2, start=0.6)
    for i, r in enumerate(rows):
        s.goto(times[2 * i] if 2 * i < len(times) else s.now)
        s.play(FadeIn(r[0]), run_time=0.5)
        s.goto(times[2 * i + 1] if 2 * i + 1 < len(times) else s.now)
        s.play(FadeIn(r[1]), FadeIn(r[2], shift=RIGHT * 0.3), run_time=0.6)
        s.sfx("pop")


@template("english.vocabulary_card", "english", "Vocabulary cards: word, meaning, example sentence (and optional synonym).",
          {"title": "New words", "cards": [{"word": "brave", "meaning": "ready to face danger",
                                            "example": "The brave girl saved the puppy.", "synonym": "courageous"},
                                           {"word": "tiny", "meaning": "very small", "example": "A tiny ant.",
                                            "synonym": "small"}]})
def vocabulary_card(s, p):
    th = s.theme
    cards = VGroup()
    for i, c in enumerate(p.get("cards") or []):
        col = th.palette[i % len(th.palette)]
        box = RoundedRectangle(width=5.2, height=3.6, corner_radius=0.25, fill_color=th.panel, fill_opacity=1,
                               stroke_color=col, stroke_width=4)
        w = T(c["word"], 56, col, weight=BOLD)
        m = T(wrap(c.get("meaning", ""), 30), 28, th.ink)
        e = T("“" + wrap(c.get("example", ""), 34) + "”", 24, th.muted)
        parts = VGroup(w, m, e)
        if c.get("synonym"):
            parts.add(T("synonym: " + c["synonym"], 22, th.accent2))
        parts.arrange(DOWN, buff=0.25).move_to(box)
        fit_width(parts, 4.8)
        cards.add(VGroup(box, parts))
    cards.arrange_in_grid(cols=min(2, len(cards)) or 1, buff=0.5)
    s.fit_area(cards)
    s.reveal_steps(cards, anim=FadeIn, start=0.6)


@template("english.reading_karaoke", "english", "Reading passage with karaoke-style word highlighting, one word at a time.",
          {"title": "Let's read", "text": "The sun is up. The birds sing in the trees. We walk to school together.",
           "words_per_line": 6})
def reading_karaoke(s, p):
    karaoke(s, p, font=s.theme.font)


def karaoke(s, p, font="Inter"):
    th = s.theme
    words = str(p.get("text", "")).split()
    per = int(p.get("words_per_line", 6))
    lines = VGroup()
    allw = []
    for k in range(0, len(words), per):
        row = VGroup(*[T(w, 44, th.ink, font) for w in words[k:k + per]]).arrange(RIGHT, buff=0.28, aligned_edge=DOWN)
        lines.add(row)
        allw += list(row)
    lines.arrange(DOWN, buff=0.45, aligned_edge=LEFT)
    s.fit_area(lines)
    s.play(FadeIn(lines), run_time=0.6)
    if not allw:
        return
    t0 = s.now + 0.2
    t1 = max(t0 + 0.5, s.D - 0.6)
    each = (t1 - t0) / len(allw)
    prev = None
    for w in allw:
        s.goto(t0 + each * allw.index(w))
        h = s.highlighter(w, th.accent2, 0.5)
        anims = [FadeIn(h), w.animate.set_color(th.accent if th.dark else th.bad)]
        if prev is not None:
            anims.append(FadeOut(prev))
        s.play(*anims, run_time=min(0.25, each * 0.5))
        prev = h
