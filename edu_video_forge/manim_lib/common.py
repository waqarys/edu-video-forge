"""Shared lesson cards and effects: title, recap, quiz, handwriting reveal, pointer demo."""
from __future__ import annotations

from manim import (FadeOut, BOLD, DOWN, LEFT, RIGHT, UP, Circle, Create, FadeIn, GrowFromCenter, Line, RoundedRectangle,
                   Square, SurroundingRectangle, VGroup, Write)

from .core import T, fit_width, template, wrap


def card(scene, w, h, color=None, stroke=None):
    th = scene.theme
    return RoundedRectangle(width=w, height=h, corner_radius=0.18, fill_color=color or th.panel, fill_opacity=1,
                            stroke_color=stroke or th.line, stroke_width=2)


@template("common.title_card", "common", "Lesson title card with subtitle and a small badge (class / subject).",
          {"title": "Fractions", "subtitle": "Class 3 Maths", "badge": ""})
def title_card(s, p):
    th = s.theme
    t = fit_width(T(p["title"], 72, th.ink, th.display, BOLD), 12)
    sub = fit_width(T(p.get("subtitle", ""), 36, th.muted), 11)
    grp = VGroup(t, sub).arrange(DOWN, buff=0.4).move_to(s.content_center)
    rule = Line(LEFT * 1.6, RIGHT * 1.6, stroke_color=th.accent, stroke_width=6).next_to(t, DOWN, buff=0.18)
    s.play(Write(t), run_time=1.0)
    s.play(Create(rule), FadeIn(sub, shift=UP * 0.2), run_time=0.6)
    if p.get("badge"):
        b = T(p["badge"], 26, th.bg if th.dark else "#FFFFFF", weight=BOLD)
        pill = RoundedRectangle(width=b.width + 0.6, height=b.height + 0.3, corner_radius=0.25, fill_color=th.accent2,
                                fill_opacity=1, stroke_width=0)
        VGroup(pill, b.move_to(pill)).next_to(grp, DOWN, buff=0.5)
        s.play(GrowFromCenter(pill), FadeIn(b), run_time=0.5)
    s.sfx("whoosh")


@template("common.recap_card", "common", "Recap card: key points appear one by one with tick marks (Revise stage).",
          {"title": "Let's revise", "points": ["Numerator is on top", "Denominator is at the bottom",
                                               "Same denominator: add the numerators"]})
def recap_card(s, p):
    th = s.theme
    rows = VGroup()
    for i, pt in enumerate(p.get("points") or []):
        tick = T("✓", 34, th.good, weight=BOLD)
        txt = fit_width(T(wrap(pt, 60), 34, th.ink), 10.5)
        rows.add(VGroup(tick, txt).arrange(RIGHT, buff=0.35))
    rows.arrange(DOWN, buff=0.45, aligned_edge=LEFT)
    box = card(s, max(7.0, rows.width + 1.2), rows.height + 1.0)
    grp = VGroup(box, rows.move_to(box))
    s.fit_area(grp)
    s.play(FadeIn(box), run_time=0.4)
    s.reveal_steps(rows)


@template("common.quiz_card", "common", "Quiz card with question, options A-D, a pause prompt and the answer reveal.",
          {"title": "Quick quiz", "question": "What is 1/2 + 1/4?", "options": ["2/6", "3/4", "1/4", "2/4"],
           "answer": 1, "explanation": "1/2 = 2/4, so 2/4 + 1/4 = 3/4."})
def quiz_card(s, p):
    th = s.theme
    q = fit_width(T(wrap(p.get("question", ""), 55), 40, th.ink, weight=BOLD), 12)
    opts = VGroup()
    for i, o in enumerate(p.get("options") or []):
        lab = T(f"{'ABCD'[i] if i < 4 else i + 1}", 30, th.bg if th.dark else "#FFFFFF", weight=BOLD)
        circ = Circle(0.32, fill_color=th.accent, fill_opacity=1, stroke_width=0)
        txt = fit_width(T(o, 32, th.ink), 4.4)
        opts.add(VGroup(VGroup(circ, lab.move_to(circ)), txt).arrange(RIGHT, buff=0.25))
    opts.arrange_in_grid(rows=2 if len(opts) > 2 else 1, cols=2 if len(opts) > 1 else 1, buff=(1.0, 0.5),
                         cell_alignment=LEFT)
    pause = T(p.get("pause_text", "Pause the video and choose!"), 28, th.accent2, weight=BOLD)
    col = VGroup(q, opts, pause).arrange(DOWN, buff=0.55)
    s.fit_area(col)
    s.play(FadeIn(q, shift=DOWN * 0.2), run_time=0.6)
    s.play(FadeIn(opts, lag_ratio=0.2), run_time=0.8)
    s.play(FadeIn(pause), run_time=0.4)
    times = s.step_times(max(2, len(s.beats)))
    s.goto(max(s.now + 1.0, times[-1] if times else s.D - 2.5))
    ans = int(p.get("answer", 0))
    if 0 <= ans < len(opts):
        box = SurroundingRectangle(opts[ans], color=th.good, buff=0.15, corner_radius=0.1)
        s.play(Create(box), FadeOut(pause), run_time=0.6)
        s.sfx("ding")
    if p.get("explanation"):
        ex = fit_width(T(wrap(p["explanation"], 70), 28, th.muted), 12).next_to(col, DOWN, buff=0.3)
        if ex.get_bottom()[1] > -3.8:
            s.play(FadeIn(ex), run_time=0.5)


@template("common.handwriting", "common", "Handwriting / tablet reveal: lines appear as if written by a pen.",
          {"title": "", "lines": ["Area = length × breadth", "A = l × b"], "hand_font": ""})
def handwriting(s, p):
    th = s.theme
    font = p.get("hand_font") or th.font
    lines = VGroup(*[fit_width(T(x, 48, th.ink, font), 11.5) for x in (p.get("lines") or [])])
    lines.arrange(DOWN, buff=0.5, aligned_edge=LEFT)
    s.fit_area(lines)
    times = s.step_times(len(lines))
    for ln, t in zip(lines, times):
        s.goto(t)
        s.handwriting_reveal(ln, run_time=max(0.8, min(2.5, ln.width * 0.25)))


@template("common.pointer_demo", "common", "Teacher pointer + highlighter over a list of labelled items.",
          {"title": "Look here", "items": ["Numerator", "Vinculum (bar)", "Denominator"], "highlight": [1]})
def pointer_demo(s, p):
    th = s.theme
    items = VGroup(*[T(x, 44, th.ink) for x in (p.get("items") or [])]).arrange(DOWN, buff=0.6, aligned_edge=LEFT)
    s.fit_area(items)
    s.play(FadeIn(items), run_time=0.5)
    for i in p.get("highlight") or []:
        if 0 <= int(i) < len(items):
            s.point_at(items[int(i)])
            s.highlight(items[int(i)])
    s.hide_pointer()
