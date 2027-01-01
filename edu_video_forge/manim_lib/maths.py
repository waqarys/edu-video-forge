"""Maths templates: number line, place value, fractions, carrying/borrowing, tables, long division, algebra,
coordinate graphs, geometry constructions, mensuration and data handling."""
from __future__ import annotations

import math

import numpy as np

from manim import (BOLD, DOWN, LEFT, ORIGIN, RIGHT, UP, Arc, Arrow, Brace, Circle, Create, DashedLine, Dot, FadeIn,
                   FadeOut, Indicate, Line, MathTex, Polygon, Rectangle, RoundedRectangle, Square, SurroundingRectangle,
                   Transform, VGroup, Write, DecimalNumber, AnnularSector, Sector, Angle, PI, Tex, UR, DL, GrowFromCenter)

from .core import T, fit_width, template

LATEX_OK: bool | None = None


def latex_ok() -> bool:
    global LATEX_OK
    if LATEX_OK is None:
        import shutil
        LATEX_OK = bool(shutil.which("latex") and shutil.which("dvisvgm"))
    return LATEX_OK


def M(tex, size=40, color="#FFFFFF", plain=None):
    """MathTex when LaTeX is installed, otherwise readable plain text (so templates render on any machine)."""
    if latex_ok():
        try:
            return MathTex(tex, font_size=size, color=color)
        except Exception:
            pass
    return T(plain if plain is not None else tex_to_plain(tex), size * 0.9, color)


def tex_to_plain(tex: str) -> str:
    import re
    s = tex
    s = re.sub(r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", s)
    s = re.sub(r"\^\{?2\}?", "²", s)
    s = re.sub(r"\^\{?3\}?", "³", s)
    s = s.replace("\\times", "×").replace("\\div", "÷").replace("\\pi", "π").replace("\\angle", "∠")
    s = s.replace("\\circ", "°").replace("\\sqrt", "√").replace("\\cdot", "·").replace("\\leq", "≤")
    s = s.replace("\\geq", "≥").replace("\\ne", "≠").replace("{", "").replace("}", "").replace("\\,", " ")
    s = s.replace("\\left", "").replace("\\right", "").replace("\\quad", "  ")
    return s.replace("\\", "")


def frac(n, d, size=44, color="#FFFFFF", ncolor=None, dcolor=None):
    """Stacked fraction built from Text (no LaTeX needed)."""
    nn = T(str(n), size, ncolor or color)
    dd = T(str(d), size, dcolor or color)
    w = max(nn.width, dd.width) + 0.2
    bar = Line(LEFT * w / 2, RIGHT * w / 2, stroke_color=color, stroke_width=4)
    g = VGroup(nn, bar, dd).arrange(DOWN, buff=0.1)
    g.num, g.den, g.bar = nn, dd, bar
    return g


# ------------------------------------------------------------------------------------------ number line
@template("maths.number_line", "maths", "Number line with jumps (counting, addition, subtraction, negatives).",
          {"title": "Number line", "start": 0, "end": 10, "step": 1,
           "jumps": [{"from": 0, "to": 3, "label": "+3"}, {"from": 3, "to": 7, "label": "+4"}],
           "marks": [], "highlight": []})
def number_line(s, p):
    from manim import CurvedArrow
    th = s.theme
    a, b, st = float(p["start"]), float(p["end"]), float(p.get("step") or 1)
    n = int(round((b - a) / st))
    width = 12.0
    y = s.content_center[1] - 0.3
    xs = lambda v: -width / 2 + (float(v) - a) / (b - a) * width
    axis = Arrow([-width / 2 - 0.5, y, 0], [width / 2 + 0.5, y, 0], buff=0, stroke_color=th.ink, stroke_width=4,
                 tip_length=0.2)
    ticks, labels = VGroup(), VGroup()
    for i in range(n + 1):
        v = a + i * st
        x = xs(v)
        ticks.add(Line([x, y - 0.15, 0], [x, y + 0.15, 0], stroke_color=th.ink, stroke_width=3))
        lab = T(f"{v:g}", 26, th.accent if v in (p.get("highlight") or []) else th.ink).move_to([x, y - 0.45, 0])
        labels.add(lab)
    s.play(Create(axis), run_time=0.8)
    s.play(FadeIn(ticks), FadeIn(labels), run_time=0.6)
    for m in p.get("marks") or []:
        v = m["value"] if isinstance(m, dict) else m
        d = Dot([xs(v), y, 0], radius=0.12, color=th.accent2)
        s.play(FadeIn(d, scale=0.5), run_time=0.4)
        if isinstance(m, dict) and m.get("label"):
            s.play(FadeIn(T(m["label"], 26, th.accent2).next_to(d, UP, buff=0.25)), run_time=0.3)
    jumps = p.get("jumps") or []
    times = s.step_times(len(jumps), start=2.0)
    dot = None
    for j, t in zip(jumps, times):
        s.goto(t)
        x1, x2 = xs(j["from"]), xs(j["to"])
        arc = CurvedArrow([x1, y + 0.2, 0], [x2, y + 0.2, 0], angle=-PI * 0.8 if x2 > x1 else PI * 0.8,
                          color=th.accent2, stroke_width=5, tip_length=0.2)
        anims = [Create(arc)]
        if j.get("label"):
            anims.append(FadeIn(T(j["label"], 28, th.accent2, weight=BOLD).next_to(arc, UP, buff=0.05)))
        s.play(*anims, run_time=0.8)
        if dot is None:
            dot = Dot([x2, y, 0], radius=0.14, color=th.good)
            s.play(FadeIn(dot), run_time=0.3)
        else:
            s.play(dot.animate.move_to([x2, y, 0]), run_time=0.4)
        s.sfx("pop")


# ------------------------------------------------------------------------------------------ place value
@template("maths.place_value", "maths", "Place-value blocks: thousands cubes, hundreds flats, tens rods, ones units.",
          {"title": "Place value", "number": 2347, "show_expanded": True})
def place_value(s, p):
    th = s.theme
    num = int(p["number"])
    digits = [int(c) for c in str(num)]
    places = ["Ones", "Tens", "Hundreds", "Thousands", "Ten thousands", "Lakhs", "Ten lakhs", "Crores"]
    cols = VGroup()
    pal = th.palette
    for i, dgt in enumerate(reversed(digits)):
        blocks = VGroup()
        col = pal[i % len(pal)]
        if i == 0:
            for k in range(dgt):
                blocks.add(Square(0.22, fill_color=col, fill_opacity=1, stroke_color=th.bg, stroke_width=1))
            blocks.arrange_in_grid(cols=2, buff=0.04)
        elif i == 1:
            for k in range(dgt):
                rod = VGroup(*[Square(0.16, fill_color=col, fill_opacity=1, stroke_color=th.bg, stroke_width=0.8)
                               for _ in range(10)]).arrange(UP, buff=0)
                blocks.add(rod)
            blocks.arrange(RIGHT, buff=0.08)
        else:
            for k in range(dgt):
                if i == 2:
                    blocks.add(VGroup(*[Square(0.1, fill_color=col, fill_opacity=1, stroke_color=th.bg, stroke_width=0.5)
                                        for _ in range(100)]).arrange_in_grid(rows=10, cols=10, buff=0))
                else:
                    blocks.add(Square(1.0, fill_color=col, fill_opacity=0.9, stroke_color=th.ink, stroke_width=2))
            blocks.arrange(RIGHT, buff=0.1)
        if dgt == 0:
            blocks = T("0", 30, th.muted)
        holder = Rectangle(width=2.6, height=2.4, stroke_width=0, fill_opacity=0)
        blocks.move_to(holder)
        if blocks.width > 2.4:
            blocks.scale_to_fit_width(2.4)
        dtxt = T(str(dgt), 54, col, weight=BOLD)
        name = T(places[i], 24, th.muted)
        cols.add(VGroup(VGroup(holder, blocks), dtxt, name).arrange(DOWN, buff=0.2))
    cols.arrange(RIGHT, buff=0.3, aligned_edge=DOWN)
    s.fit_area(cols, h=s.content_height - 1.0)
    cols.shift(UP * 0.4)
    s.reveal_steps(cols, anim=FadeIn, start=0.8)
    if p.get("show_expanded", True):
        parts = [f"{d} × {10 ** (len(digits) - 1 - i):,}".replace(",", " ") for i, d in enumerate(digits)]
        exp = T(f"{num:,}".replace(",", " ") + "  =  " + "  +  ".join(parts), 34, th.ink)
        fit_width(exp, 12.5).next_to(cols, DOWN, buff=0.35)
        s.play(Write(exp), run_time=1.0)


# ------------------------------------------------------------------------------------------ fractions
def _fraction_parts(p):
    return int(p.get("numerator", 3)), max(1, int(p.get("denominator", 4)))


@template("maths.fractions_pie", "maths", "Fraction as a pie: equal slices, numerator slices shaded, optional comparison.",
          {"title": "Fractions", "numerator": 3, "denominator": 4, "compare": None,
           "caption": ""})
def fractions_pie(s, p):
    th = s.theme
    def pie(n, d, r=1.9):
        g = VGroup()
        for k in range(d):
            sec = Sector(radius=r, start_angle=PI / 2 - (k + 1) * 2 * PI / d, angle=2 * PI / d,
                         fill_color=th.accent if k < n else th.panel, fill_opacity=1 if k < n else 0.9,
                         stroke_color=th.ink, stroke_width=2.5)
            g.add(sec)
        return g
    n, d = _fraction_parts(p)
    pies = VGroup()
    p1 = pie(n, d)
    lab1 = frac(n, d, 48, th.ink)
    pies.add(VGroup(p1, lab1.next_to(p1, DOWN, buff=0.4)))
    if p.get("compare"):
        n2, d2 = int(p["compare"][0]), int(p["compare"][1])
        p2 = pie(n2, d2)
        lab2 = frac(n2, d2, 48, th.ink)
        pies.add(VGroup(p2, lab2.next_to(p2, DOWN, buff=0.4)))
    pies.arrange(RIGHT, buff=1.6)
    s.fit_area(pies)
    steps = []
    for grp in pies:
        slices = grp[0]
        steps.append(grp)
    times = s.step_times(len(pies) + 1)
    for grp, t in zip(pies, times):
        s.goto(t)
        s.play(Create(grp[0]), run_time=1.0)
        s.play(FadeIn(grp[1]), run_time=0.4)
        s.sfx("pop")
    if p.get("caption"):
        s.play(FadeIn(fit_width(T(p["caption"], 30, th.muted), 12).to_edge(DOWN, buff=0.35)), run_time=0.4)


@template("maths.fractions_bar", "maths", "Fraction bars (strips) to compare or add fractions with like denominators.",
          {"title": "Fraction bars", "bars": [{"numerator": 1, "denominator": 2, "label": "1/2"},
                                              {"numerator": 1, "denominator": 4, "label": "1/4"}],
           "result": None})
def fractions_bar(s, p):
    th = s.theme
    bars = list(p.get("bars") or [])
    if p.get("result"):
        bars.append({**p["result"], "is_result": True})
    rows = VGroup()
    W = 8.5
    for i, b in enumerate(bars):
        n, d = int(b["numerator"]), max(1, int(b["denominator"]))
        cells = VGroup()
        for k in range(d):
            col = th.good if b.get("is_result") else th.palette[i % len(th.palette)]
            cells.add(Rectangle(width=W / d, height=0.8, fill_color=col if k < n else th.panel,
                                fill_opacity=1 if k < n else 0.8, stroke_color=th.ink, stroke_width=2))
        cells.arrange(RIGHT, buff=0)
        lab = frac(*str(b.get("label", f"{n}/{d}")).split("/")[:2], 36, th.ink) if "/" in str(b.get("label", f"{n}/{d}")) \
            else T(b.get("label"), 36, th.ink)
        rows.add(VGroup(lab, cells).arrange(RIGHT, buff=0.5))
    rows.arrange(DOWN, buff=0.45)
    for r in rows:
        r[1].align_to(rows[0][1], LEFT)
    s.fit_area(rows)
    s.reveal_steps(rows, anim=FadeIn, start=0.8)


# ------------------------------------------------------------------------------------------ carrying / borrowing
def _column_sum(s, p, op):
    th = s.theme
    a, b = int(p["a"]), int(p["b"])
    if op == "-" and b > a:
        a, b = b, a
    res = a + b if op == "+" else a - b
    A, B, R = str(a), str(b), str(res)
    w = max(len(A), len(B), len(R))
    A, B, R = A.zfill(w), B.zfill(w), R.zfill(w)
    cw, ch = 1.0, 1.1
    x0 = -1.0
    def pos(col_from_right, row):
        return [x0 + (w - 1 - col_from_right) * cw - (w - 1) * cw / 2 + 1.0, s.content_center[1] + 1.2 - row * ch, 0]
    grid = {}
    for row, txt in ((1, A), (2, B), (3, R)):
        for i, chd in enumerate(txt):
            cfr = w - 1 - i
            if row == 1 and chd == "0" and i == 0 and len(str(a)) < w:
                continue
            grid[(row, cfr)] = T(chd, 60, th.ink).move_to(pos(cfr, row))
    sign = T(op, 60, th.accent, weight=BOLD).move_to(pos(w - 1, 2) + LEFT * 1.2)
    line = Line(pos(w - 1, 2) + LEFT * 1.6 + DOWN * ch / 2, pos(0, 2) + RIGHT * 0.6 + DOWN * ch / 2,
                stroke_color=th.ink, stroke_width=4)
    heads = VGroup(*[T(h, 22, th.muted).move_to(pos(k, 0)) for k, h in enumerate(["Ones", "Tens", "Hundreds",
                                                                                  "Thousands"][:w])])
    s.play(FadeIn(heads), FadeIn(sign), run_time=0.4)
    s.play(FadeIn(VGroup(*[m for (r, _), m in grid.items() if r < 3])), Create(line), run_time=0.6)
    carries = {}
    steps = []
    carry = 0
    for k in range(w):
        da, db = int(A[w - 1 - k]), int(B[w - 1 - k])
        if op == "+":
            tot = da + db + carry
            note = f"{da} + {db}" + (f" + {carry}" if carry else "") + f" = {tot}"
            newcarry = tot // 10
        else:
            top = da - carry
            if top < db:
                tot = top + 10 - db
                note = f"{da}" + (f" − 1 = {top}" if carry else "") + f" → borrow: {top + 10} − {db} = {tot}"
                newcarry = 1
            else:
                tot = top - db
                note = (f"{da} − 1 = {top}, " if carry else "") + f"{top} − {db} = {tot}"
                newcarry = 0
        steps.append((k, tot % 10, newcarry, note))
        carry = newcarry
    times = s.step_times(len(steps), start=1.4)
    notes_anchor = [0, -3.45, 0]
    prev_note = None
    for (k, digit, newcarry, note), t in zip(steps, times):
        s.goto(t)
        box = SurroundingRectangle(VGroup(*[grid[(r, k)] for r in (1, 2)]), color=th.accent2, buff=0.12)
        s.play(Create(box), run_time=0.3)
        res = grid[(3, k)]
        if k == w - 1 and digit == 0 and len(R.lstrip("0")) < w and op == "-":
            res.set_opacity(0)
        s.play(FadeIn(res, shift=UP * 0.2), run_time=0.4)
        if op == "-" and "→" in note:
            note = note.split("→")[-1].replace("borrow:", "borrow").strip()
        nt = T(note, 30, th.accent2).move_to(notes_anchor)
        fit_width(nt, 12)
        s.play(*([FadeOut(prev_note)] if prev_note else []), FadeIn(nt), run_time=0.4)
        prev_note = nt
        if newcarry and k + 1 < w:
            c = T(str(newcarry) if op == "+" else "−1", 30, th.bad, weight=BOLD)
            tgt = grid[(1, k + 1)].get_top() + UP * 0.35
            c.move_to(tgt)
            s.play(FadeIn(c, shift=UP * 0.2), run_time=0.4)
            if op == "-":
                s.play(grid[(1, k + 1)].animate.set_color(th.bad), run_time=0.3)
        s.play(FadeOut(box), run_time=0.2)
        s.sfx("pop")


@template("maths.addition_carrying", "maths", "Column addition with carrying (regrouping), one column per step.",
          {"title": "Addition with carrying", "a": 47, "b": 38})
def addition_carrying(s, p):
    _column_sum(s, p, "+")


@template("maths.subtraction_borrowing", "maths", "Column subtraction with borrowing (regrouping), one column per step.",
          {"title": "Subtraction with borrowing", "a": 62, "b": 27})
def subtraction_borrowing(s, p):
    _column_sum(s, p, "-")


# ------------------------------------------------------------------------------------------ tables
@template("maths.multiplication_table", "maths", "Multiplication table of a number, revealed row by row.",
          {"title": "Times table", "number": 7, "upto": 10})
def multiplication_table(s, p):
    th = s.theme
    n, upto = int(p["number"]), int(p.get("upto", 10))
    rows = VGroup()
    for k in range(1, upto + 1):
        rows.add(T(f"{n}  ×  {k}  =  {n * k}", 36, th.palette[k % len(th.palette)] if k % 2 else th.ink))
    cols = 2 if upto > 6 else 1
    rows.arrange_in_grid(cols=cols, rows=math.ceil(upto / cols), buff=(1.4, 0.3), flow_order="dr", cell_alignment=LEFT)
    s.fit_area(rows)
    s.reveal_steps(rows, anim=FadeIn, start=0.6)


# ------------------------------------------------------------------------------------------ long division
@template("maths.long_division", "maths", "Long division laid out step by step (divide, multiply, subtract, bring down).",
          {"title": "Long division", "dividend": 972, "divisor": 4})
def long_division(s, p):
    th = s.theme
    dvd, dvs = int(p["dividend"]), max(1, int(p["divisor"]))
    ds = str(dvd)
    q = dvd // dvs
    size = 48
    cw = 0.55
    left = -1.0
    top = s.content_center[1] + 1.6
    digits = VGroup(*[T(c, size, th.ink) for c in ds])
    for i, d in enumerate(digits):
        d.move_to([left + 0.6 + i * cw, top, 0])
    bracket = VGroup(Line([left + 0.3, top + 0.4, 0], [left + 0.3 + len(ds) * cw + 0.1, top + 0.4, 0], stroke_color=th.ink,
                          stroke_width=3),
                     Arc(radius=0.4, start_angle=-PI / 2, angle=-PI / 1.2, stroke_color=th.ink, stroke_width=3)
                     .move_to([left + 0.3, top, 0]))
    dv = T(str(dvs), size, th.accent, weight=BOLD).move_to([left - 0.35, top, 0])
    s.play(FadeIn(dv), Create(bracket), FadeIn(digits), run_time=0.8)
    # compute steps
    steps = []
    cur = 0
    started = False
    for i, c in enumerate(ds):
        cur = cur * 10 + int(c)
        if cur >= dvs or started or i == len(ds) - 1:
            started = True
            qd = cur // dvs
            prod = qd * dvs
            steps.append({"i": i, "cur": cur, "qd": qd, "prod": prod, "rem": cur - prod})
            cur = cur - prod
    qdigits = VGroup()
    row = 0
    times = s.step_times(len(steps), start=1.2)
    y = top
    for st, t in zip(steps, times):
        s.goto(t)
        i = st["i"]
        qd = T(str(st["qd"]), size, th.good, weight=BOLD).move_to([left + 0.6 + i * cw, top + 0.85, 0])
        s.play(FadeIn(qd, shift=DOWN * 0.2), run_time=0.4)
        width_p = len(str(st["prod"]))
        prod = T(str(st["prod"]), size * 0.9, th.accent2)
        prod.move_to([left + 0.6 + i * cw - (width_p - 1) * cw / 2, y - 0.8, 0]).align_to(digits[i], RIGHT)
        minus = T("−", size * 0.8, th.accent2).next_to(prod, LEFT, buff=0.25)
        ul = Line(prod.get_left() + LEFT * 0.4 + DOWN * 0.35, prod.get_right() + RIGHT * 0.05 + DOWN * 0.35,
                  stroke_color=th.ink, stroke_width=3)
        s.play(FadeIn(prod), FadeIn(minus), Create(ul), run_time=0.6)
        rem_s = str(st["rem"]) + (ds[i + 1] if i + 1 < len(ds) else "")
        rem = T(rem_s, size * 0.9, th.ink)
        rem.move_to(prod).shift(DOWN * 0.75).align_to(digits[min(i + 1, len(ds) - 1)] if i + 1 < len(ds) else digits[i],
                                                     RIGHT)
        s.play(FadeIn(rem, shift=DOWN * 0.2), run_time=0.5)
        y = y - 1.55
        s.sfx("pop")
    rem_final = dvd % dvs
    res = T(f"{dvd} ÷ {dvs} = {q}" + (f" remainder {rem_final}" if rem_final else ""), 36, th.good, weight=BOLD)
    fit_width(res, 5.5).move_to([4.3, s.content_center[1], 0])
    s.play(Write(res), run_time=0.8)


# ------------------------------------------------------------------------------------------ algebra
@template("maths.algebra_steps", "maths", "Solve an equation step by step; each line shows the operation applied.",
          {"title": "Solving equations", "steps": [{"eq": "3x + 5 = 20", "op": ""},
                                                   {"eq": "3x = 15", "op": "subtract 5 from both sides"},
                                                   {"eq": "x = 5", "op": "divide both sides by 3"}]})
def algebra_steps(s, p):
    th = s.theme
    rows = VGroup()
    for i, st in enumerate(p.get("steps") or []):
        eq = st["eq"] if isinstance(st, dict) else str(st)
        op = st.get("op", "") if isinstance(st, dict) else ""
        e = M(eq, 52, th.good if i == len(p["steps"]) - 1 else th.ink, plain=eq)
        o = T(op, 28, th.accent2)
        rows.add(VGroup(e, o))
    left = min(r[0].get_left()[0] for r in rows) if rows else 0
    lines = VGroup()
    for r in rows:
        lines.add(r)
    col = VGroup(*[r[0] for r in rows]).arrange(DOWN, buff=0.55, aligned_edge=LEFT)
    for r in rows:
        r[1].next_to(r[0], RIGHT, buff=0.8)
    grp = VGroup(*rows)
    s.fit_area(grp)
    times = s.step_times(len(rows))
    for r, t in zip(rows, times):
        s.goto(t)
        self_anims = [Write(r[0])]
        if r[1].text if hasattr(r[1], "text") else True:
            pass
        s.play(Write(r[0]), run_time=0.7)
        if len(r[1]) and r[1].width > 0.01:
            arr_from = r[0].get_right()
            s.play(FadeIn(r[1], shift=LEFT * 0.2), run_time=0.4)
        s.sfx("pop")


# ------------------------------------------------------------------------------------------ coordinate geometry
@template("maths.coordinate_graph", "maths", "Cartesian plane with plotted points, lines joining them and function plots.",
          {"title": "Coordinate geometry", "x_range": [-5, 5], "y_range": [-4, 4],
           "points": [{"x": 1, "y": 2, "label": "A(1, 2)"}, {"x": -3, "y": -1, "label": "B(−3, −1)"}],
           "join": True, "functions": []})
def coordinate_graph(s, p):
    from manim import Axes
    th = s.theme
    xr, yr = p["x_range"], p["y_range"]
    ax = Axes(x_range=[xr[0], xr[1], 1], y_range=[yr[0], yr[1], 1], x_length=min(9.0, (xr[1] - xr[0]) * 0.9),
              y_length=min(s.content_height - 0.3, (yr[1] - yr[0]) * 0.75),
              axis_config={"color": th.ink, "stroke_width": 2.5, "include_tip": True, "tip_length": 0.18},
              tips=True)
    labels = VGroup()
    for v in range(int(xr[0]), int(xr[1]) + 1):
        if v:
            labels.add(T(str(v), 18, th.muted).next_to(ax.c2p(v, 0), DOWN, buff=0.12))
    for v in range(int(yr[0]), int(yr[1]) + 1):
        if v:
            labels.add(T(str(v), 18, th.muted).next_to(ax.c2p(0, v), LEFT, buff=0.12))
    xl = T("x", 26, th.ink).next_to(ax.x_axis.get_end(), RIGHT, buff=0.1)
    yl = T("y", 26, th.ink).next_to(ax.y_axis.get_end(), UP, buff=0.1)
    grp = VGroup(ax, labels, xl, yl)
    s.fit_area(grp)
    s.play(Create(ax), FadeIn(labels), FadeIn(xl), FadeIn(yl), run_time=1.0)
    pts = p.get("points") or []
    dots = []
    times = s.step_times(len(pts) + len(p.get("functions") or []), start=1.4)
    k = 0
    for pt in pts:
        s.goto(times[k] if k < len(times) else s.now)
        k += 1
        d = Dot(ax.c2p(pt["x"], pt["y"]), radius=0.09, color=th.accent2)
        guides = VGroup(DashedLine(ax.c2p(pt["x"], 0), ax.c2p(pt["x"], pt["y"]), stroke_color=th.muted, stroke_width=1.5),
                        DashedLine(ax.c2p(0, pt["y"]), ax.c2p(pt["x"], pt["y"]), stroke_color=th.muted, stroke_width=1.5))
        lab = T(pt.get("label", f"({pt['x']}, {pt['y']})"), 22, th.accent2).next_to(d, UR, buff=0.08)
        s.play(Create(guides), FadeIn(d, scale=0.4), FadeIn(lab), run_time=0.7)
        dots.append(d)
        s.sfx("pop")
    if p.get("join") and len(dots) > 1:
        s.play(*[Create(Line(a.get_center(), b.get_center(), stroke_color=th.accent, stroke_width=4))
                 for a, b in zip(dots, dots[1:])], run_time=0.8)
    for i, f in enumerate(p.get("functions") or []):
        s.goto(times[k] if k < len(times) else s.now)
        k += 1
        fn = _parse_fn(f.get("expr", "x"))
        col = th.palette[(i + 2) % len(th.palette)]
        graph = ax.plot(fn, x_range=[xr[0], xr[1]], color=col, stroke_width=4, use_smoothing=True)
        anims = [Create(graph)]
        if f.get("label"):
            anims.append(FadeIn(T(f["label"], 24, col).move_to(ax.c2p(xr[1] * 0.7, 0) + UP * 0.3 + RIGHT * 0.0)
                                .shift(UP * (1.2 + 0.4 * i))))
        s.play(*anims, run_time=1.2)


def _parse_fn(expr: str):
    import ast
    allowed = {k: getattr(math, k) for k in ("sin", "cos", "tan", "sqrt", "exp", "log", "pi", "fabs")}
    allowed["abs"] = abs
    expr = str(expr).replace("^", "**")
    tree = ast.parse(expr, mode="eval")
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in allowed and node.id != "x":
            raise ValueError(f"function uses unsupported name {node.id}")
        if not isinstance(node, (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Load, ast.Constant,
                                 ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub, ast.UAdd, ast.Mod)):
            raise ValueError("unsupported expression")
    code = compile(tree, "<fn>", "eval")

    def f(x):
        try:
            return float(eval(code, {"__builtins__": {}}, {**allowed, "x": x}))
        except Exception:
            return float("nan")
    return f


# ------------------------------------------------------------------------------------------ geometry
@template("maths.angles", "maths", "Angles: draw an angle with its measure, types (acute/right/obtuse), complementary / supplementary pairs.",
          {"title": "Angles", "angles": [{"degrees": 45, "label": "acute"}, {"degrees": 90, "label": "right"},
                                         {"degrees": 130, "label": "obtuse"}]})
def angles(s, p):
    th = s.theme
    items = VGroup()
    for i, a in enumerate(p.get("angles") or []):
        deg = float(a["degrees"])
        o = ORIGIN
        l1 = Line(o, RIGHT * 2.2, stroke_color=th.ink, stroke_width=5)
        l2 = Line(o, RIGHT * 2.2, stroke_color=th.ink, stroke_width=5).rotate(deg * PI / 180, about_point=o)
        if abs(deg - 90) < 1e-6:
            mark = VGroup(Line([0.3, 0, 0], [0.3, 0.3, 0]), Line([0.3, 0.3, 0], [0, 0.3, 0])).set_stroke(th.accent2, 3)
        else:
            mark = Angle(l1, l2, radius=0.55, color=th.accent2, stroke_width=4)
        dl = T(f"{deg:g}°", 26, th.accent2).move_to(o + 0.95 * np.array([math.cos(deg * PI / 360), math.sin(deg * PI / 360), 0]))
        g = VGroup(l1, l2, mark, dl, Dot(o, radius=0.05, color=th.ink))
        lab = T(a.get("label", ""), 28, th.muted)
        items.add(VGroup(g, lab.next_to(g, DOWN, buff=0.3)))
    items.arrange(RIGHT, buff=1.0, aligned_edge=DOWN)
    s.fit_area(items)
    times = s.step_times(len(items))
    for it, t in zip(items, times):
        s.goto(t)
        g = it[0]
        s.play(Create(g[0]), run_time=0.4)
        s.play(Create(g[1]), FadeIn(g[4]), run_time=0.5)
        s.play(Create(g[2]), FadeIn(g[3]), FadeIn(it[1]), run_time=0.5)
        s.sfx("pop")


@template("maths.triangles", "maths", "Triangle with labelled vertices, sides and angles; optional classification note.",
          {"title": "Triangles", "vertices": [[-2.5, -1.5], [2.5, -1.5], [0.3, 2.0]], "labels": ["A", "B", "C"],
           "sides": ["c", "a", "b"], "angles": ["", "", ""], "note": ""})
def triangles(s, p):
    th = s.theme
    vs = [np.array([x, y, 0.0]) for x, y in p["vertices"]]
    tri = Polygon(*vs, stroke_color=th.accent, stroke_width=5, fill_color=th.accent, fill_opacity=0.12)
    cen = sum(vs) / 3
    labs = VGroup()
    for v, name in zip(vs, p.get("labels") or []):
        d = v - cen
        labs.add(T(name, 34, th.ink, weight=BOLD).move_to(v + d / (np.linalg.norm(d) + 1e-6) * 0.45))
    sides = VGroup()
    for i, name in enumerate(p.get("sides") or []):
        if not name:
            continue
        a, b = vs[(i + 1) % 3], vs[(i + 2) % 3]
        mid = (a + b) / 2
        d = mid - cen
        sides.add(T(name, 28, th.accent2).move_to(mid + d / (np.linalg.norm(d) + 1e-6) * 0.4))
    angs = VGroup()
    for i, name in enumerate(p.get("angles") or []):
        if name:
            d = cen - vs[i]
            angs.add(T(name, 24, th.good).move_to(vs[i] + d / (np.linalg.norm(d) + 1e-6) * 0.7))
    grp = VGroup(tri, labs, sides, angs)
    s.fit_area(grp, h=s.content_height - (0.7 if p.get("note") else 0))
    s.play(Create(tri), run_time=1.2)
    s.reveal_steps([*labs, *sides, *angs], anim=FadeIn, start=1.6)
    if p.get("note"):
        s.play(FadeIn(fit_width(T(p["note"], 30, th.muted), 12).to_edge(DOWN, buff=0.35)), run_time=0.4)


@template("maths.circles", "maths", "Circle with centre, radius, diameter, chord, tangent and arc labelled step by step.",
          {"title": "Circle", "parts": ["radius", "diameter", "chord", "tangent"], "labels": True})
def circles(s, p):
    th = s.theme
    r = 2.2
    c = Circle(r, stroke_color=th.accent, stroke_width=5).move_to(s.content_center)
    o = c.get_center()
    O = Dot(o, radius=0.06, color=th.ink)
    Ol = T("O", 28, th.ink).next_to(O, DL, buff=0.08)
    s.play(Create(c), FadeIn(O), FadeIn(Ol), run_time=1.0)
    parts = {
        "radius": lambda: (Line(o, o + r * np.array([math.cos(0.6), math.sin(0.6), 0]), stroke_color=th.accent2, stroke_width=5),
                           "radius", o + r * 0.5 * np.array([math.cos(0.6), math.sin(0.6), 0]) + UP * 0.25),
        "diameter": lambda: (Line(o + r * LEFT, o + r * RIGHT, stroke_color=th.good, stroke_width=5).shift(DOWN * 0.0),
                             "diameter", o + DOWN * 0.3),
        "chord": lambda: (Line(o + r * np.array([math.cos(3.6), math.sin(3.6), 0]), o + r * np.array([math.cos(5.2), math.sin(5.2), 0]),
                               stroke_color=th.bad, stroke_width=5), "chord",
                          (o + r * np.array([math.cos(3.6), math.sin(3.6), 0]) + o + r * np.array([math.cos(5.2), math.sin(5.2), 0])) / 2 + DOWN * 0.3),
        "tangent": lambda: (Line(o + r * UP + LEFT * 2.2, o + r * UP + RIGHT * 2.2, stroke_color=th.palette[4], stroke_width=5),
                            "tangent", o + r * UP + RIGHT * 1.6 + UP * 0.3),
    }
    todo = [x for x in (p.get("parts") or []) if x in parts]
    times = s.step_times(len(todo), start=1.4)
    for name, t in zip(todo, times):
        s.goto(t)
        mob, lab, at = parts[name]()
        anims = [Create(mob)]
        if p.get("labels", True):
            anims.append(FadeIn(T(lab, 26, mob.get_color()).move_to(at)))
        if name == "tangent":
            anims.append(FadeIn(Dot(o + r * UP, radius=0.06, color=th.palette[4])))
        s.play(*anims, run_time=0.8)
        s.sfx("pop")


@template("maths.pythagoras", "maths", "Pythagoras theorem: right triangle with squares on each side and area labels.",
          {"title": "Pythagoras theorem", "a": 3, "b": 4, "unit": "cm"})
def pythagoras(s, p):
    th = s.theme
    a, b = float(p["a"]), float(p["b"])
    c = math.hypot(a, b)
    u = 0.55
    A = np.array([0, 0, 0.0])
    B = np.array([a * u, 0, 0.0])
    C = np.array([0, b * u, 0.0])
    tri = Polygon(A, B, C, stroke_color=th.ink, stroke_width=4, fill_color=th.accent, fill_opacity=0.25)
    right = VGroup(Line(A + RIGHT * 0.25, A + RIGHT * 0.25 + UP * 0.25), Line(A + RIGHT * 0.25 + UP * 0.25, A + UP * 0.25))
    right.set_stroke(th.ink, 3)
    sq_a = Square(a * u, stroke_color=th.accent2, stroke_width=3, fill_color=th.accent2, fill_opacity=0.35).move_to(
        (A + B) / 2 + DOWN * a * u / 2)
    sq_b = Square(b * u, stroke_color=th.good, stroke_width=3, fill_color=th.good, fill_opacity=0.35).move_to(
        (A + C) / 2 + LEFT * b * u / 2)
    d = C - B
    n = np.array([d[1], -d[0], 0.0])
    n = n / np.linalg.norm(n)
    if np.dot(n, (B + C) / 2 - A) < 0:
        n = -n
    sq_c = Polygon(B, C, C + n * c * u, B + n * c * u, stroke_color=th.bad, stroke_width=3, fill_color=th.bad,
                   fill_opacity=0.35)
    la = T(f"{a:g}{'' }", 28, th.ink).next_to(Line(A, B), DOWN, buff=0.1 + a * u).set_opacity(0)
    lab_a = T(f"a² = {a * a:g}", 28, th.ink).move_to(sq_a)
    lab_b = T(f"b² = {b * b:g}", 28, th.ink).move_to(sq_b)
    lab_c = T(f"c² = {c * c:g}", 28, th.ink).move_to(sq_c)
    side_a = T(f"{a:g}", 26, th.accent2).move_to((A + B) / 2 + UP * 0.25)
    side_b = T(f"{b:g}", 26, th.good).move_to((A + C) / 2 + RIGHT * 0.25)
    side_c = T(f"{c:g}", 26, th.bad).move_to((B + C) / 2 - n * 0.3)
    grp = VGroup(tri, right, sq_a, sq_b, sq_c, lab_a, lab_b, lab_c, side_a, side_b, side_c)
    s.fit_area(grp, h=s.content_height - 0.7)
    s.play(Create(tri), Create(right), FadeIn(side_a), FadeIn(side_b), FadeIn(side_c), run_time=1.0)
    times = s.step_times(3, start=1.4)
    for (sq, lab), t in zip(((sq_b, lab_b), (sq_a, lab_a), (sq_c, lab_c)), times):
        s.goto(t)
        s.play(Create(sq), FadeIn(lab), run_time=0.8)
        s.sfx("pop")
    eq = T(f"a² + b² = c²    →    {a * a:g} + {b * b:g} = {c * c:g},   c = {c:g} {p.get('unit', '')}", 32, th.ink,
           weight=BOLD)
    fit_width(eq, 12.5).to_edge(DOWN, buff=0.35)
    s.play(Write(eq), run_time=0.9)


# ------------------------------------------------------------------------------------------ mensuration
@template("maths.area", "maths", "Mensuration: rectangle / square / triangle / circle / parallelogram with dimensions and area formula.",
          {"title": "Area", "shape": "rectangle", "length": 6, "breadth": 4, "unit": "cm", "show_grid": True})
def area(s, p):
    th = s.theme
    shape = p.get("shape", "rectangle")
    L, B = float(p.get("length", 6)), float(p.get("breadth", 4))
    u = p.get("unit", "")
    grid = VGroup()
    if shape in ("rectangle", "square"):
        if shape == "square":
            B = L
        w, h = 5.0, 5.0 * B / L
        rect = Rectangle(width=w, height=h, stroke_color=th.accent, stroke_width=5, fill_color=th.accent, fill_opacity=0.18)
        if p.get("show_grid", True) and L == int(L) and B == int(B) and L <= 20 and B <= 20:
            for i in range(1, int(L)):
                grid.add(Line([(-w / 2 + i * w / L), -h / 2, 0], [(-w / 2 + i * w / L), h / 2, 0], stroke_color=th.line,
                              stroke_width=1.5))
            for j in range(1, int(B)):
                grid.add(Line([-w / 2, -h / 2 + j * h / B, 0], [w / 2, -h / 2 + j * h / B, 0], stroke_color=th.line,
                              stroke_width=1.5))
        dl = T(f"{L:g} {u}", 30, th.accent2).next_to(rect, DOWN, buff=0.2)
        db = T(f"{B:g} {u}", 30, th.accent2).next_to(rect, LEFT, buff=0.2)
        formula = f"Area = {'side × side' if shape == 'square' else 'length × breadth'} = {L:g} × {B:g} = {L * B:g} {u}²".replace("  ", " ")
        shape_m = VGroup(rect, grid)
        labels = VGroup(dl, db)
        per = 2 * (L + B)
        formula += f"      Perimeter = {per:g} {u}"
    elif shape == "triangle":
        w, h = 5.0, 3.2
        tri = Polygon([-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [-w / 6, h / 2, 0], stroke_color=th.accent, stroke_width=5,
                      fill_color=th.accent, fill_opacity=0.18)
        hgt = DashedLine([-w / 6, h / 2, 0], [-w / 6, -h / 2, 0], stroke_color=th.accent2, stroke_width=3)
        dl = T(f"b = {L:g} {u}", 30, th.accent2).next_to(tri, DOWN, buff=0.2)
        db = T(f"h = {B:g} {u}", 30, th.accent2).next_to(hgt, RIGHT, buff=0.1)
        shape_m, labels = VGroup(tri, hgt), VGroup(dl, db)
        formula = f"Area = ½ × b × h = ½ × {L:g} × {B:g} = {0.5 * L * B:g} {u}²"
    elif shape == "circle":
        r = L
        c = Circle(2.2, stroke_color=th.accent, stroke_width=5, fill_color=th.accent, fill_opacity=0.18)
        rad = Line(c.get_center(), c.get_center() + RIGHT * 2.2, stroke_color=th.accent2, stroke_width=4)
        dl = T(f"r = {r:g} {u}", 30, th.accent2).next_to(rad, UP, buff=0.1)
        shape_m, labels = VGroup(c, rad), VGroup(dl)
        formula = f"Area = πr² = 3.14 × {r:g}² = {3.14 * r * r:.2f} {u}²"
    else:   # parallelogram
        w, h, sk = 5.0, 3.0, 1.2
        par = Polygon([-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [w / 2 + sk, h / 2, 0], [-w / 2 + sk, h / 2, 0],
                      stroke_color=th.accent, stroke_width=5, fill_color=th.accent, fill_opacity=0.18)
        hgt = DashedLine([-w / 2 + sk, h / 2, 0], [-w / 2 + sk, -h / 2, 0], stroke_color=th.accent2, stroke_width=3)
        dl = T(f"b = {L:g} {u}", 30, th.accent2).next_to(par, DOWN, buff=0.2)
        db = T(f"h = {B:g} {u}", 30, th.accent2).next_to(hgt, RIGHT, buff=0.1)
        shape_m, labels = VGroup(par, hgt), VGroup(dl, db)
        formula = f"Area = b × h = {L:g} × {B:g} = {L * B:g} {u}²"
    grp = VGroup(shape_m, labels)
    s.fit_area(grp, h=s.content_height - 0.9)
    s.play(Create(shape_m[0]), run_time=1.0)
    if len(shape_m) > 1:
        s.play(Create(shape_m[1]), run_time=0.6)
    s.play(FadeIn(labels), run_time=0.5)
    f = fit_width(T(formula, 34, th.ink, weight=BOLD), 12.5).to_edge(DOWN, buff=0.35)
    times = s.step_times(2, start=1.8)
    s.goto(times[-1])
    s.play(Write(f), run_time=1.0)


# ------------------------------------------------------------------------------------------ data handling
@template("maths.bar_chart", "maths", "Bar chart built bar by bar with values and axis labels.",
          {"title": "Favourite fruit", "labels": ["Mango", "Apple", "Banana", "Guava"], "values": [8, 5, 6, 3],
           "x_label": "Fruit", "y_label": "Children", "horizontal": False})
def bar_chart(s, p):
    th = s.theme
    labels, values = list(p["labels"]), [float(v) for v in p["values"]]
    vmax = max(values + [1])
    step = max(1, math.ceil(vmax / 5))
    top = math.ceil(vmax / step) * step
    H, W = s.content_height - 1.4, 9.5
    ox, oy = -W / 2 + 0.6, -H / 2 - 0.6
    axes = VGroup(Line([ox, oy, 0], [ox, oy + H, 0], stroke_color=th.ink, stroke_width=3),
                  Line([ox, oy, 0], [ox + W, oy, 0], stroke_color=th.ink, stroke_width=3))
    yl = VGroup()
    for v in range(0, int(top) + 1, int(step)):
        y = oy + H * v / top
        yl.add(T(str(v), 20, th.muted).move_to([ox - 0.35, y, 0]))
        if v:
            yl.add(DashedLine([ox, y, 0], [ox + W, y, 0], stroke_color=th.line, stroke_width=1))
    bars, bl = VGroup(), VGroup()
    n = len(values)
    bw = W / n * 0.55
    for i, (lab, v) in enumerate(zip(labels, values)):
        x = ox + W * (i + 0.5) / n
        h = max(0.01, H * v / top)
        col = th.palette[i % len(th.palette)]
        bars.add(Rectangle(width=bw, height=h, fill_color=col, fill_opacity=0.9, stroke_color=col, stroke_width=2)
                 .move_to([x, oy + h / 2, 0]))
        bl.add(T(lab, 24, th.ink).move_to([x, oy - 0.35, 0]))
        bl.add(T(f"{v:g}", 22, th.ink, weight=BOLD).move_to([x, oy + h + 0.25, 0]))
    grp = VGroup(axes, yl, bars, bl)
    s.fit_area(grp)
    s.play(Create(axes), FadeIn(yl), run_time=0.7)
    times = s.step_times(n, start=1.2)
    for i, t in enumerate(times):
        s.goto(t)
        s.play(GrowFromEdgeV(bars[i]), FadeIn(bl[2 * i]), FadeIn(bl[2 * i + 1]), run_time=0.6)
        s.sfx("pop")


def GrowFromEdgeV(mob):
    from manim import GrowFromEdge, DOWN as D_
    return GrowFromEdge(mob, D_)


@template("maths.pie_chart", "maths", "Pie chart drawn slice by slice with legend and percentages.",
          {"title": "Pie chart", "labels": ["Study", "Play", "Sleep", "Other"], "values": [6, 3, 9, 6]})
def pie_chart(s, p):
    th = s.theme
    labels, values = list(p["labels"]), [float(v) for v in p["values"]]
    tot = sum(values) or 1
    r = 2.3
    start = PI / 2
    slices, legend = VGroup(), VGroup()
    for i, (lab, v) in enumerate(zip(labels, values)):
        ang = -2 * PI * v / tot
        col = th.palette[i % len(th.palette)]
        slices.add(Sector(radius=r, start_angle=start + ang, angle=-ang, fill_color=col, fill_opacity=0.9,
                          stroke_color=th.bg, stroke_width=2))
        start += ang
        sw = Square(0.3, fill_color=col, fill_opacity=1, stroke_width=0)
        legend.add(VGroup(sw, T(f"{lab}  ({v / tot * 100:.0f}%)", 26, th.ink)).arrange(RIGHT, buff=0.2))
    legend.arrange(DOWN, buff=0.3, aligned_edge=LEFT)
    grp = VGroup(slices, legend).arrange(RIGHT, buff=1.0)
    s.fit_area(grp)
    times = s.step_times(len(slices), start=0.6)
    for i, t in enumerate(times):
        s.goto(t)
        s.play(GrowFromCenter(slices[i]), FadeIn(legend[i]), run_time=0.6)
        s.sfx("pop")
