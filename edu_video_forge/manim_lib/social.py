"""Other high-school subjects: history timelines, geography (compass, latitude/longitude), economics
(supply and demand), computer science (flowcharts, binary, sorting)."""
from __future__ import annotations

import math

import numpy as np
from manim import (UR, FadeOut, BOLD, DOWN, LEFT, ORIGIN, RIGHT, UP, Arrow, Circle, Create, DashedLine, Dot, Ellipse, FadeIn,
                   Indicate, Line, Polygon, Rectangle, RoundedRectangle, Square, Swap, Transform, VGroup, PI)

from .core import T, fit_width, template, wrap


@template("social.timeline", "social", "History timeline with dated events placed above and below the line.",
          {"title": "Timeline", "events": [{"year": "1857", "text": "Revolt of 1857"},
                                           {"year": "1885", "text": "Indian National Congress founded"},
                                           {"year": "1930", "text": "Dandi March"},
                                           {"year": "1947", "text": "Independence"}]})
def timeline(s, p):
    th = s.theme
    ev = list(p.get("events") or [])
    c = s.content_center
    W = 12.0
    line = Arrow(c + LEFT * W / 2, c + RIGHT * W / 2, buff=0, stroke_color=th.ink, stroke_width=5)
    s.play(Create(line), run_time=0.8)
    items = []
    n = max(1, len(ev))
    for i, e in enumerate(ev):
        x = -W / 2 + W * (i + 0.5) / n
        up = i % 2 == 0
        col = th.palette[i % len(th.palette)]
        dot = Dot(c + RIGHT * x, radius=0.12, color=col)
        stem = Line(c + RIGHT * x, c + RIGHT * x + (UP if up else DOWN) * 0.9, stroke_color=col, stroke_width=3)
        year = T(str(e.get("year", "")), 30, col, weight=BOLD)
        txt = T(wrap(e.get("text", ""), 18), 22, th.ink)
        card = VGroup(year, txt).arrange(DOWN, buff=0.1)
        card.next_to(stem, UP if up else DOWN, buff=0.15)
        items.append(VGroup(dot, stem, card))
    grp = VGroup(*items)
    if len(grp) and grp.width > 13:
        pass
    s.reveal_steps(items, anim=FadeIn, start=1.0)


@template("social.compass", "social", "Compass rose with cardinal and ordinal directions, revealed step by step.",
          {"title": "Directions", "ordinal": True, "language_labels": None})
def compass(s, p):
    th = s.theme
    c = s.content_center
    R = min(2.3, s.content_height / 2 - 0.5)
    ring = Circle(R, stroke_color=th.ink, stroke_width=4).move_to(c)
    inner = Circle(R * 0.12, fill_color=th.ink, fill_opacity=1, stroke_width=0).move_to(c)
    s.play(Create(ring), FadeIn(inner), run_time=0.7)
    lab = p.get("language_labels") or {"N": "North", "E": "East", "S": "South", "W": "West", "NE": "North-East",
                                       "SE": "South-East", "SW": "South-West", "NW": "North-West"}
    card = [("N", PI / 2), ("E", 0), ("S", -PI / 2), ("W", PI)]
    if p.get("ordinal", True):
        card += [("NE", PI / 4), ("SE", -PI / 4), ("SW", -3 * PI / 4), ("NW", 3 * PI / 4)]
    items = []
    for i, (k, a) in enumerate(card):
        d = np.array([math.cos(a), math.sin(a), 0])
        major = len(k) == 1
        tip = Polygon(c + d * R * 0.9, c + np.array([-d[1], d[0], 0]) * R * 0.12, c - d * R * 0.0,
                      fill_color=th.bad if k == "N" else (th.accent if major else th.muted), fill_opacity=1,
                      stroke_width=0)
        t = T(f"{k}", 34 if major else 24, th.ink, weight=BOLD).move_to(c + d * (R + 0.4))
        name = T(lab.get(k, ""), 20, th.muted).next_to(t, d, buff=0.08)
        items.append(VGroup(tip, t, name))
    s.reveal_steps(items[:4], anim=FadeIn, start=1.0)
    if len(items) > 4:
        s.reveal_steps(items[4:], anim=FadeIn, start=s.now + 0.3)


@template("social.latitude_longitude", "social", "Globe grid: Equator, Tropics, poles, latitudes and longitudes, Prime Meridian.",
          {"title": "Latitudes and longitudes", "highlight": "equator"})
def latitude_longitude(s, p):
    th = s.theme
    c = s.content_center + LEFT * 1.2
    R = min(2.6, s.content_height / 2 - 0.3)
    globe = Circle(R, fill_color="#4FC3F7", fill_opacity=0.35, stroke_color=th.ink, stroke_width=3).move_to(c)
    lats = VGroup()
    labels = {}
    for deg in (-66.5, -23.5, 0, 23.5, 66.5):
        y = R * math.sin(math.radians(deg))
        half = R * math.cos(math.radians(deg))
        col = th.bad if deg == 0 else th.muted
        ln = Line(c + [(-half), y, 0], c + [half, y, 0], stroke_color=col, stroke_width=4 if deg == 0 else 2)
        lats.add(ln)
        labels[deg] = ln
    lons = VGroup()
    for k in (-60, -30, 0, 30, 60):
        w = abs(R * math.sin(math.radians(k))) if k else 0
        if k == 0:
            lons.add(Line(c + UP * R, c + DOWN * R, stroke_color=th.accent2, stroke_width=3))
        else:
            e = Ellipse(width=2 * w, height=2 * R, stroke_color=th.muted, stroke_width=1.5).move_to(c)
            lons.add(e)
    s.play(FadeIn(globe), run_time=0.5)
    s.play(Create(lats), Create(lons), run_time=1.0)
    names = [(0, "Equator (0°)"), (23.5, "Tropic of Cancer (23½° N)"), (-23.5, "Tropic of Capricorn (23½° S)"),
             (66.5, "Arctic Circle (66½° N)"), (-66.5, "Antarctic Circle (66½° S)")]
    items = []
    for deg, nm in names:
        ln = labels[deg]
        items.append(VGroup(T(nm, 22, th.ink).next_to(c + RIGHT * R + UP * (R * math.sin(math.radians(deg))), RIGHT,
                                                     buff=0.3)))
    items.append(T("Prime Meridian (0°)", 22, th.accent2).next_to(c + DOWN * R, DOWN, buff=0.2))
    items.append(T("North Pole", 22, th.ink).next_to(c + UP * R, UP, buff=0.15))
    s.reveal_steps(items, anim=FadeIn, start=1.8)


@template("social.supply_demand", "social", "Supply and demand curves with equilibrium; optional demand/supply shift.",
          {"title": "Supply and demand", "shift": None})
def supply_demand(s, p):
    from manim import Axes
    th = s.theme
    ax = Axes(x_range=[0, 10, 2], y_range=[0, 10, 2], x_length=8, y_length=s.content_height - 0.8,
              axis_config={"color": th.ink, "stroke_width": 2.5, "include_tip": True, "tip_length": 0.18})
    xl = T("Quantity", 24, th.ink).next_to(ax.x_axis, DOWN, buff=0.3)
    yl = T("Price", 24, th.ink).rotate(PI / 2).next_to(ax.y_axis, LEFT, buff=0.3)
    s.fit_area(VGroup(ax, xl, yl))
    s.play(Create(ax), FadeIn(xl), FadeIn(yl), run_time=0.8)
    demand = ax.plot(lambda q: 9 - 0.8 * q, x_range=[0.5, 9.5], color=th.accent, stroke_width=5)
    supply = ax.plot(lambda q: 1 + 0.8 * q, x_range=[0.5, 9.5], color=th.accent2, stroke_width=5)
    dl = T("Demand", 24, th.accent).next_to(demand.get_end(), DOWN, buff=0.1)
    sl = T("Supply", 24, th.accent2).next_to(supply.get_end(), UP, buff=0.1)
    eq = ax.c2p(5, 5)
    dot = Dot(eq, radius=0.1, color=th.good)
    guides = VGroup(DashedLine(eq, ax.c2p(5, 0), stroke_color=th.good, stroke_width=2),
                    DashedLine(eq, ax.c2p(0, 5), stroke_color=th.good, stroke_width=2))
    eql = T("Equilibrium", 22, th.good).next_to(dot, UR, buff=0.1)
    s.reveal_steps([VGroup(demand, dl), VGroup(supply, sl), VGroup(dot, guides, eql)], anim=Create, start=1.2)
    if p.get("shift") == "demand_right":
        d2 = ax.plot(lambda q: 11 - 0.8 * q, x_range=[1.5, 9.8], color=th.accent, stroke_width=5)
        s.play(Transform(demand, d2), dl.animate.shift(RIGHT * 1.2), run_time=1.0)
        ne = ax.c2p(6.25, 6)
        s.play(dot.animate.move_to(ne), run_time=0.6)


@template("social.flowchart", "social", "Flowchart with start/end (oval), process (rectangle), decision (diamond) and arrows.",
          {"title": "Flowchart", "nodes": [{"id": "a", "text": "Start", "kind": "start"},
                                           {"id": "b", "text": "Read number n", "kind": "process"},
                                           {"id": "c", "text": "n mod 2 = 0?", "kind": "decision"},
                                           {"id": "d", "text": "Print Even", "kind": "process"},
                                           {"id": "e", "text": "Stop", "kind": "end"}],
           "edges": [["a", "b"], ["b", "c"], ["c", "d", "Yes"], ["d", "e"]]})
def flowchart(s, p):
    th = s.theme
    nodes = list(p.get("nodes") or [])
    drawn = {}
    col = VGroup()
    for i, n in enumerate(nodes):
        kind = n.get("kind", "process")
        t = T(n.get("text", ""), 24, th.ink)
        if kind in ("start", "end"):
            shape = Ellipse(width=max(2.2, t.width + 0.8), height=0.8, fill_color=th.good if kind == "start" else th.bad,
                            fill_opacity=0.85, stroke_width=0)
            t.set_color("#FFFFFF")
        elif kind == "decision":
            w, h = max(3.0, t.width + 1.4), 1.3
            shape = Polygon([0, h / 2, 0], [w / 2, 0, 0], [0, -h / 2, 0], [-w / 2, 0, 0], fill_color=th.accent2,
                            fill_opacity=0.85, stroke_width=0)
        elif kind in ("input", "output"):
            w, h = max(2.6, t.width + 0.8), 0.8
            shape = Polygon([-w / 2 + 0.3, h / 2, 0], [w / 2, h / 2, 0], [w / 2 - 0.3, -h / 2, 0], [-w / 2, -h / 2, 0],
                            fill_color=th.palette[4], fill_opacity=0.85, stroke_width=0)
        else:
            shape = Rectangle(width=max(2.6, t.width + 0.8), height=0.8, fill_color=th.accent, fill_opacity=0.85,
                              stroke_width=0)
            t.set_color("#FFFFFF")
        g = VGroup(shape, t.move_to(shape))
        drawn[n.get("id", str(i))] = g
        col.add(g)
    col.arrange(DOWN, buff=0.45)
    s.fit_area(col)
    arrows = []
    for e in p.get("edges") or []:
        a, b = drawn.get(e[0]), drawn.get(e[1])
        if a is None or b is None:
            continue
        arr = Arrow(a.get_bottom(), b.get_top(), buff=0.05, stroke_color=th.ink, stroke_width=3)
        g = VGroup(arr)
        if len(e) > 2:
            g.add(T(e[2], 20, th.muted).next_to(arr, RIGHT, buff=0.1))
        arrows.append((e[1], g))
    times = s.step_times(len(col), start=0.6)
    for i, (n, t) in enumerate(zip(nodes, times)):
        s.goto(t)
        nid = n.get("id", str(i))
        for to, g in arrows:
            if to == nid:
                s.play(Create(g), run_time=0.3)
        s.play(FadeIn(drawn[nid], shift=DOWN * 0.2), run_time=0.4)
        s.sfx("pop")


@template("social.binary", "social", "Binary numbers: place values 128..1 and conversion of a decimal number to binary, bit by bit.",
          {"title": "Binary numbers", "number": 77, "bits": 8})
def binary(s, p):
    th = s.theme
    n = int(p.get("number", 0))
    bits = int(p.get("bits", 8))
    cells, places, vals = VGroup(), VGroup(), VGroup()
    bstr = format(n, f"0{bits}b")[-bits:]
    for i in range(bits):
        sq = Square(0.9, fill_color=th.panel, fill_opacity=1, stroke_color=th.line, stroke_width=2)
        cells.add(sq)
        places.add(T(str(2 ** (bits - 1 - i)), 24, th.accent2).next_to(sq, UP, buff=0.2))
    cells.arrange(RIGHT, buff=0.08)
    for i, sq in enumerate(cells):
        places[i].next_to(sq, UP, buff=0.2)
        vals.add(T(bstr[i], 44, th.ink if bstr[i] == "1" else th.muted, weight=BOLD).move_to(sq))
    grp = VGroup(cells, places, vals)
    s.fit_area(grp, h=s.content_height - 1.0)
    s.play(FadeIn(cells), FadeIn(places), run_time=0.6)
    times = s.step_times(bits, start=1.0)
    total = 0
    running = T("", 30, th.ink)
    for i, t in enumerate(times):
        s.goto(t)
        if bstr[i] == "1":
            s.play(cells[i].animate.set_fill(th.accent, 0.8), FadeIn(vals[i]), run_time=0.35)
            total += 2 ** (bits - 1 - i)
        else:
            s.play(FadeIn(vals[i]), run_time=0.3)
    terms = [str(2 ** (bits - 1 - i)) for i in range(bits) if bstr[i] == "1"]
    res = T(f"{bstr}₂  =  {' + '.join(terms) or '0'}  =  {n}", 36, th.good, weight=BOLD).to_edge(DOWN, buff=0.4)
    fit_width(res, 12.5)
    s.play(FadeIn(res), run_time=0.5)


def _bubble_steps(arr):
    a = list(arr)
    steps = []
    n = len(a)
    for i in range(n):
        for j in range(n - 1 - i):
            swap = a[j] > a[j + 1]
            steps.append((j, swap, list(a)))
            if swap:
                a[j], a[j + 1] = a[j + 1], a[j]
    return steps, a


@template("social.sorting", "social", "Bubble sort animated: compare neighbours, swap if out of order.",
          {"title": "Bubble sort", "array": [5, 2, 8, 1, 4]})
def sorting(s, p):
    th = s.theme
    arr = [int(x) for x in (p.get("array") or [])]
    cells = VGroup()
    for v in arr:
        sq = Square(1.0, fill_color=th.panel, fill_opacity=1, stroke_color=th.accent, stroke_width=3)
        cells.add(VGroup(sq, T(str(v), 40, th.ink, weight=BOLD).move_to(sq)))
    cells.arrange(RIGHT, buff=0.12)
    s.fit_area(cells)
    s.play(FadeIn(cells), run_time=0.5)
    steps, _ = _bubble_steps(arr)
    order = list(cells)
    budget = max(0.5, s.D - s.now - 0.5)
    rt = max(0.15, min(0.5, budget / max(1, len(steps) * 2)))
    for j, swap, _ in steps:
        box = VGroup(SurroundRect(order[j], th.accent2), SurroundRect(order[j + 1], th.accent2))
        s.play(FadeIn(box), run_time=rt * 0.6)
        if swap:
            a, b = order[j], order[j + 1]
            pa, pb = a.get_center(), b.get_center()
            s.play(a.animate.move_to(pb), b.animate.move_to(pa), run_time=rt)
            order[j], order[j + 1] = b, a
            s.sfx("pop")
        s.play(FadeOut(box), run_time=rt * 0.4)
    s.play(*[c[0].animate.set_fill(th.good, 0.6) for c in order], run_time=0.5)


def SurroundRect(m, color):
    from manim import SurroundingRectangle
    return SurroundingRectangle(m, color=color, buff=0.06)
