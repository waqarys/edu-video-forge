"""Physics templates: motion graphs, free-body diagrams, circuits, ray optics, waves and sound, magnetism, levers."""
from __future__ import annotations

import math

import numpy as np
from manim import (BOLD, DOWN, LEFT, ORIGIN, RIGHT, UP, Arc, Arrow, Circle, Create, DashedLine, Dot, Ellipse, FadeIn,
                   Line, MoveAlongPath, Polygon, Rectangle, RoundedRectangle, Square, VGroup, VMobject, PI)

from .core import T, fit_width, template
from .maths import _parse_fn


def _axes(s, xr, yr, xl, yl, x_len=8.5, y_len=None):
    from manim import Axes
    th = s.theme
    y_len = y_len or (s.content_height - 1.0)
    ax = Axes(x_range=xr, y_range=yr, x_length=x_len, y_length=y_len,
              axis_config={"color": th.ink, "stroke_width": 2.5, "include_tip": True, "tip_length": 0.18})
    labs = VGroup()
    stepx = xr[2] if len(xr) > 2 else 1
    stepy = yr[2] if len(yr) > 2 else 1
    v = stepx
    while v <= xr[1] + 1e-9:
        if v > xr[0]:
            labs.add(T(f"{v:g}", 18, th.muted).next_to(ax.c2p(v, yr[0]), DOWN, buff=0.12))
        v += stepx
    v = stepy
    while v <= yr[1] + 1e-9:
        if v > yr[0]:
            labs.add(T(f"{v:g}", 18, th.muted).next_to(ax.c2p(xr[0], v), LEFT, buff=0.12))
        v += stepy
    x_lab = T(xl, 24, th.ink).next_to(ax.x_axis, DOWN, buff=0.45)
    y_lab = T(yl, 24, th.ink).rotate(PI / 2).next_to(ax.y_axis, LEFT, buff=0.45)
    return ax, VGroup(labs, x_lab, y_lab)


def _motion(s, p, default_y):
    th = s.theme
    ax, labs = _axes(s, p["x_range"], p["y_range"], p.get("x_label", "Time (s)"), p.get("y_label", default_y))
    grp = VGroup(ax, labs)
    s.fit_area(grp)
    s.play(Create(ax), FadeIn(labs), run_time=0.9)
    series = p.get("series") or []
    times = s.step_times(len(series), start=1.2)
    for i, (sr, t) in enumerate(zip(series, times)):
        s.goto(t)
        col = th.palette[i % len(th.palette)]
        anims = []
        if sr.get("points"):
            pts = [ax.c2p(x, y) for x, y in sr["points"]]
            path = VMobject(stroke_color=col, stroke_width=5).set_points_as_corners(pts)
            anims += [Create(path), FadeIn(VGroup(*[Dot(q, radius=0.06, color=col) for q in pts]))]
            end = pts[-1]
        else:
            fn = _parse_fn(sr.get("expr", "x"))
            path = ax.plot(fn, x_range=[sr.get("x_min", p["x_range"][0]), sr.get("x_max", p["x_range"][1])], color=col,
                           stroke_width=5)
            anims.append(Create(path))
            end = path.get_end()
        if sr.get("label"):
            anims.append(FadeIn(T(sr["label"], 24, col).next_to(end, UP, buff=0.15)))
        if sr.get("shade") and p.get("shade_under", False):
            pass
        s.play(*anims, run_time=1.2)
        s.sfx("pop")
    if p.get("note"):
        s.play(FadeIn(fit_width(T(p["note"], 26, th.muted), 12).to_edge(DOWN, buff=0.3)), run_time=0.4)


@template("physics.distance_time", "physics", "Distance-time graph: one or more series (points or expression); slope = speed.",
          {"title": "Distance-time graph", "x_range": [0, 10, 2], "y_range": [0, 50, 10],
           "series": [{"points": [[0, 0], [2, 10], [4, 20], [6, 20], [8, 35], [10, 50]], "label": "cyclist"}],
           "note": "Slope = speed. A flat part means the cyclist is at rest."})
def distance_time(s, p):
    _motion(s, p, "Distance (m)")


@template("physics.velocity_time", "physics", "Velocity-time graph: slope = acceleration, area under graph = displacement.",
          {"title": "Velocity-time graph", "x_range": [0, 10, 2], "y_range": [0, 20, 5],
           "series": [{"points": [[0, 0], [4, 12], [7, 12], [10, 0]], "label": "car"}],
           "note": "Slope = acceleration. Area under the graph = distance travelled."})
def velocity_time(s, p):
    _motion(s, p, "Velocity (m/s)")


@template("physics.free_body", "physics", "Free-body diagram: object with force arrows (weight, normal, friction, applied, tension).",
          {"title": "Free-body diagram", "object": "block", "surface": "incline", "angle": 25,
           "forces": [{"name": "N", "dir": "normal", "len": 1.6}, {"name": "mg", "dir": "down", "len": 1.8},
                      {"name": "f", "dir": "friction", "len": 1.0}]})
def free_body(s, p):
    th = s.theme
    c = s.content_center
    ang = math.radians(float(p.get("angle", 0))) if p.get("surface") == "incline" else 0.0
    ground = VGroup()
    if p.get("surface") == "incline":
        ground.add(Polygon(c + LEFT * 3.5 + DOWN * 1.6, c + RIGHT * 3.5 + DOWN * 1.6,
                           c + RIGHT * 3.5 + DOWN * 1.6 + UP * 7 * math.tan(ang) * 0 + UP * (7 * math.tan(ang)),
                           fill_color=th.line, fill_opacity=0.8, stroke_width=0))
        # place block on incline
        base_left = c + LEFT * 3.5 + DOWN * 1.6
        along = np.array([math.cos(ang), math.sin(ang), 0])
        normal = np.array([-math.sin(ang), math.cos(ang), 0])
        bc = base_left + along * 3.6 + normal * 0.5
    elif p.get("surface") == "flat":
        ground.add(Line(c + LEFT * 4 + DOWN * 0.6, c + RIGHT * 4 + DOWN * 0.6, stroke_color=th.ink, stroke_width=4))
        bc = c
        normal = UP
        along = RIGHT
    else:
        bc = c
        normal = UP
        along = RIGHT
    if p.get("object") == "ball":
        obj = Circle(0.5, fill_color=th.accent, fill_opacity=0.9, stroke_width=0).move_to(bc)
    else:
        obj = Square(1.0, fill_color=th.accent, fill_opacity=0.9, stroke_color=th.ink, stroke_width=2).move_to(bc)
        if ang:
            obj.rotate(ang)
    s.play(FadeIn(ground), FadeIn(obj), run_time=0.7)
    dirs = {"down": DOWN, "up": UP, "left": LEFT, "right": RIGHT, "normal": normal, "friction": -along,
            "along": along, "against": -along}
    arrows = []
    for i, f in enumerate(p.get("forces") or []):
        d = f.get("dir", "down")
        vec = np.array(d, dtype=float) if isinstance(d, (list, tuple)) else np.array(dirs.get(d, DOWN), dtype=float)
        vec = vec / (np.linalg.norm(vec) + 1e-9)
        col = th.palette[(i + 1) % len(th.palette)]
        start = bc + vec * (0.5 if p.get("object") == "ball" else 0.5)
        arr = Arrow(bc, bc + vec * (0.55 + float(f.get("len", 1.5))), buff=0, stroke_color=col, stroke_width=6,
                    max_tip_length_to_length_ratio=0.18)
        lab = T(f.get("name", ""), 30, col, weight=BOLD).next_to(arr.get_end(), vec, buff=0.15)
        arrows.append(VGroup(arr, lab))
    dot = Dot(bc, radius=0.06, color=th.ink)
    s.add(dot)
    s.reveal_steps(arrows, anim=FadeIn, start=1.0)


@template("physics.circuit", "physics", "Simple circuit with standard symbols: cell/battery, switch, bulb/resistor, ammeter, voltmeter.",
          {"title": "Simple circuit", "components": ["battery", "switch", "bulb", "resistor"], "closed": True,
           "show_current": True})
def circuit(s, p):
    th = s.theme
    comps = list(p.get("components") or ["battery", "bulb"])
    c = s.content_center
    W, H = 9.0, 4.2
    x0, x1 = c[0] - W / 2, c[0] + W / 2
    yb, yt = c[1] - H / 2, c[1] + H / 2
    wire = th.ink
    sides = VGroup(Line([x0, yb, 0], [x0, yt, 0]), Line([x1, yb, 0], [x1, yt, 0]), Line([x0, yb, 0], [x1, yb, 0]))
    sides.set_stroke(wire, 4)
    # top side holds components
    n = len(comps)
    seg = W / n
    top = VGroup()
    symbols = []
    for i, comp in enumerate(comps):
        a = x0 + i * seg
        b = a + seg
        m = (a + b) / 2
        gap = 0.9
        top.add(Line([a, yt, 0], [m - gap / 2, yt, 0]), Line([m + gap / 2, yt, 0], [b, yt, 0]))
        g = VGroup()
        lab = comp
        if comp == "battery":
            g.add(Line([m - 0.12, yt - 0.45, 0], [m - 0.12, yt + 0.45, 0], stroke_color=wire, stroke_width=4),
                  Line([m + 0.12, yt - 0.22, 0], [m + 0.12, yt + 0.22, 0], stroke_color=wire, stroke_width=9))
            g.add(Line([m - gap / 2, yt, 0], [m - 0.12, yt, 0], stroke_color=wire, stroke_width=4),
                  Line([m + 0.12, yt, 0], [m + gap / 2, yt, 0], stroke_color=wire, stroke_width=4))
            lab = "Cell"
        elif comp == "switch":
            g.add(Dot([m - gap / 2, yt, 0], radius=0.06, color=wire), Dot([m + gap / 2, yt, 0], radius=0.06, color=wire))
            if p.get("closed", True):
                g.add(Line([m - gap / 2, yt, 0], [m + gap / 2, yt, 0], stroke_color=wire, stroke_width=4))
            else:
                g.add(Line([m - gap / 2, yt, 0], [m + gap / 2 - 0.1, yt + 0.4, 0], stroke_color=wire, stroke_width=4))
            lab = "Switch"
        elif comp == "bulb":
            g.add(Circle(0.32, stroke_color=th.accent2, stroke_width=4).move_to([m, yt, 0]))
            g.add(Line([m - 0.22, yt - 0.22, 0], [m + 0.22, yt + 0.22, 0], stroke_color=th.accent2, stroke_width=3),
                  Line([m - 0.22, yt + 0.22, 0], [m + 0.22, yt - 0.22, 0], stroke_color=th.accent2, stroke_width=3))
            lab = "Bulb"
        elif comp in ("ammeter", "voltmeter"):
            g.add(Circle(0.32, stroke_color=wire, stroke_width=3, fill_color=th.bg, fill_opacity=1).move_to([m, yt, 0]))
            g.add(T("A" if comp == "ammeter" else "V", 26, th.ink, weight=BOLD).move_to([m, yt, 0]))
            lab = comp.capitalize()
        else:   # resistor
            pts = [[m - gap / 2, yt, 0]]
            k = 6
            for j in range(k):
                pts.append([m - gap / 2 + gap * (j + 0.5) / k, yt + (0.2 if j % 2 == 0 else -0.2), 0])
            pts.append([m + gap / 2, yt, 0])
            g.add(VMobject(stroke_color=wire, stroke_width=4).set_points_as_corners(pts))
            lab = "Resistor"
        symbols.append(VGroup(g, T(lab, 24, th.muted).move_to([m, yt + 0.75, 0])))
    top.set_stroke(wire, 4)
    s.play(Create(sides), Create(top), run_time=0.9)
    s.reveal_steps(symbols, anim=FadeIn, start=1.2)
    if p.get("show_current") and p.get("closed", True):
        cur = Arrow([c[0] + 0.6, yb, 0], [c[0] - 0.6, yb, 0], buff=0, stroke_color=th.good, stroke_width=6)
        cl = T("current I", 24, th.good).next_to(cur, DOWN, buff=0.15)
        s.play(FadeIn(cur), FadeIn(cl), run_time=0.5)


def _optics_axis(s, half=6.0):
    th = s.theme
    c = s.content_center
    return c, DashedLine(c + LEFT * half, c + RIGHT * half, stroke_color=th.muted, stroke_width=2)


@template("physics.reflection", "physics", "Reflection of light: plane mirror, normal, incident and reflected rays, i = r.",
          {"title": "Reflection of light", "angle": 40, "mirror_label": "Plane mirror"})
def reflection(s, p):
    th = s.theme
    c, axis = _optics_axis(s)
    i = math.radians(float(p.get("angle", 40)))
    mirror = Line(c + LEFT * 3.2, c + RIGHT * 3.2, stroke_color=th.ink, stroke_width=7)
    hatch = VGroup(*[Line([x, 0, 0], [x - 0.25, -0.25, 0], stroke_color=th.muted, stroke_width=2)
                     for x in np.arange(-3.0, 3.3, 0.3)]).shift(c)
    normal = DashedLine(c, c + UP * 2.8, stroke_color=th.muted, stroke_width=3)
    L = 3.0
    inc = Arrow(c + L * np.array([-math.sin(i), math.cos(i), 0]), c, buff=0, stroke_color=th.accent, stroke_width=5)
    ref = Arrow(c, c + L * np.array([math.sin(i), math.cos(i), 0]), buff=0, stroke_color=th.accent2, stroke_width=5)
    ai = Arc(radius=0.9, start_angle=PI / 2, angle=i, arc_center=c, stroke_color=th.accent, stroke_width=3)
    ar = Arc(radius=0.9, start_angle=PI / 2 - i, angle=i, arc_center=c, stroke_color=th.accent2, stroke_width=3)
    li = T(f"i = {p.get('angle')}°", 26, th.accent).move_to(c + 1.35 * np.array([-math.sin(i / 2), math.cos(i / 2), 0]))
    lr = T(f"r = {p.get('angle')}°", 26, th.accent2).move_to(c + 1.35 * np.array([math.sin(i / 2), math.cos(i / 2), 0]))
    labs = VGroup(T("Incident ray", 24, th.accent).next_to(inc.get_start(), UP, buff=0.1),
                  T("Reflected ray", 24, th.accent2).next_to(ref.get_end(), UP, buff=0.1),
                  T("Normal", 22, th.muted).next_to(normal.get_end(), UP, buff=0.1),
                  T(p.get("mirror_label", ""), 24, th.muted).next_to(mirror, DOWN, buff=0.35))
    grp = VGroup(mirror, hatch, normal, inc, ref, ai, ar, li, lr, labs)
    s.fit_area(grp)
    s.play(Create(mirror), FadeIn(hatch), run_time=0.6)
    steps = [VGroup(normal, labs[2]), VGroup(inc, labs[0]), VGroup(ref, labs[1]), VGroup(ai, ar, li, lr), labs[3]]
    s.reveal_steps(steps, anim=FadeIn, start=1.0)
    law = T("Law of reflection:  ∠i = ∠r", 30, th.ink, weight=BOLD).to_edge(DOWN, buff=0.3)
    s.play(FadeIn(law), run_time=0.4)


@template("physics.refraction", "physics", "Refraction at a plane boundary (air -> glass/water): normal, angles of incidence and refraction.",
          {"title": "Refraction of light", "angle_i": 45, "angle_r": 28, "medium": "Glass"})
def refraction(s, p):
    th = s.theme
    c, _ = _optics_axis(s, 0)
    ai, ar = math.radians(float(p["angle_i"])), math.radians(float(p["angle_r"]))
    boundary = Line(c + LEFT * 4.5, c + RIGHT * 4.5, stroke_color=th.ink, stroke_width=3)
    glass = Rectangle(width=9.0, height=2.8, fill_color="#4FC3F7", fill_opacity=0.25, stroke_width=0).move_to(c + DOWN * 1.4)
    normal = DashedLine(c + UP * 2.8, c + DOWN * 2.8, stroke_color=th.muted, stroke_width=3)
    L = 2.8
    inc = Arrow(c + L * np.array([-math.sin(ai), math.cos(ai), 0]), c, buff=0, stroke_color=th.accent, stroke_width=5)
    refr = Arrow(c, c + L * np.array([math.sin(ar), -math.cos(ar), 0]), buff=0, stroke_color=th.accent2, stroke_width=5)
    a1 = Arc(radius=0.8, start_angle=PI / 2, angle=ai, arc_center=c, stroke_color=th.accent, stroke_width=3)
    a2 = Arc(radius=0.8, start_angle=-PI / 2, angle=ar, arc_center=c, stroke_color=th.accent2, stroke_width=3)
    labs = VGroup(T("Air", 24, th.muted).move_to(c + RIGHT * 3.8 + UP * 2.3),
                  T(p.get("medium", "Glass"), 24, th.muted).move_to(c + RIGHT * 3.6 + DOWN * 2.3),
                  T(f"i = {p['angle_i']}°", 26, th.accent).move_to(c + 1.25 * np.array([-math.sin(ai / 2), math.cos(ai / 2), 0])),
                  T(f"r = {p['angle_r']}°", 26, th.accent2).move_to(c + 1.25 * np.array([math.sin(ar / 2), -math.cos(ar / 2), 0])))
    grp = VGroup(glass, boundary, normal, inc, refr, a1, a2, labs)
    s.fit_area(grp)
    s.play(FadeIn(glass), Create(boundary), FadeIn(labs[:2]), run_time=0.7)
    s.reveal_steps([normal, inc, refr, VGroup(a1, a2, labs[2:])], anim=FadeIn, start=1.0)


def _lens(kind, h, color):
    if kind == "concave":
        pts = []
        left = VMobject()
        body = Polygon([-0.0, h, 0], [0.0, h, 0])
        shape = VMobject(stroke_color=color, stroke_width=4, fill_color=color, fill_opacity=0.25)
        shape.set_points_as_corners([[-0.35, h, 0], [0.35, h, 0], [0.15, 0, 0], [0.35, -h, 0], [-0.35, -h, 0],
                                     [-0.15, 0, 0], [-0.35, h, 0]])
        return shape
    lens = Ellipse(width=0.6, height=2 * h, stroke_color=color, stroke_width=4, fill_color=color, fill_opacity=0.25)
    return lens


@template("physics.lens", "physics", "Ray diagram for a convex or concave lens: object, F, 2F and image formed by principal rays.",
          {"title": "Convex lens", "kind": "convex", "object_at": 2.6, "focal": 1.6})
def lens(s, p):
    th = s.theme
    c, axis = _optics_axis(s, 6.3)
    kind = p.get("kind", "convex")
    f = float(p.get("focal", 1.6))
    u = float(p.get("object_at", 2.6))
    L = _lens(kind, 2.0, th.accent).move_to(c)
    marks = VGroup()
    for k, name in ((-2, "2F₁"), (-1, "F₁"), (1, "F₂"), (2, "2F₂")):
        x = c[0] + k * f
        marks.add(Line([x, c[1] - 0.12, 0], [x, c[1] + 0.12, 0], stroke_color=th.ink, stroke_width=3),
                  T(name, 20, th.muted).move_to([x, c[1] - 0.35, 0]))
    oh = 1.2
    obj = Arrow(c + LEFT * u, c + LEFT * u + UP * oh, buff=0, stroke_color=th.good, stroke_width=6)
    obj_l = T("Object", 22, th.good).next_to(obj, UP, buff=0.1)
    s.play(Create(axis), FadeIn(L), FadeIn(marks), run_time=0.8)
    s.play(FadeIn(obj), FadeIn(obj_l), run_time=0.5)
    tip = c + LEFT * u + UP * oh
    rays = VGroup()
    if kind == "convex":
        # ray 1: parallel to axis -> through F2
        hit1 = np.array([c[0], tip[1], 0])
        F2 = c + RIGHT * f
        d1 = F2 - hit1
        # ray 2: through optical centre -> straight
        d2 = c - tip
        # intersection of the two lines
        A = _intersect(hit1, d1, tip, d2)
        r1 = VGroup(Line(tip, hit1, stroke_color=th.accent2, stroke_width=3),
                    Line(hit1, A + (A - hit1) * 0.25, stroke_color=th.accent2, stroke_width=3))
        r2 = Line(tip, A + (A - tip) * 0.25, stroke_color=th.bad, stroke_width=3)
        img = Arrow([A[0], c[1], 0], A, buff=0, stroke_color=th.palette[4], stroke_width=6)
        img_l = T("Image", 22, th.palette[4]).next_to(img, DOWN if A[1] < c[1] else UP, buff=0.1)
        s.reveal_steps([r1, r2, VGroup(img, img_l)], anim=Create, start=1.6)
    else:
        hit1 = np.array([c[0], tip[1], 0])
        F1 = c + LEFT * f
        d1 = hit1 - F1
        r1 = VGroup(Line(tip, hit1, stroke_color=th.accent2, stroke_width=3),
                    Line(hit1, hit1 + d1 / np.linalg.norm(d1) * 3.0, stroke_color=th.accent2, stroke_width=3))
        back = DashedLine(hit1, F1, stroke_color=th.accent2, stroke_width=2)
        r2 = Line(tip, c + (c - tip) / np.linalg.norm(c - tip) * (u + 3.0), stroke_color=th.bad, stroke_width=3)
        A = _intersect(hit1, d1, tip, c - tip)
        img = Arrow([A[0], c[1], 0], A, buff=0, stroke_color=th.palette[4], stroke_width=6)
        img_l = T("Image (virtual)", 22, th.palette[4]).next_to(img, UP, buff=0.1)
        s.reveal_steps([VGroup(r1, back), r2, VGroup(img, img_l)], anim=Create, start=1.6)


def _intersect(p1, d1, p2, d2):
    A = np.array([[d1[0], -d2[0]], [d1[1], -d2[1]]], dtype=float)
    b = np.array([p2[0] - p1[0], p2[1] - p1[1]], dtype=float)
    try:
        t, _ = np.linalg.solve(A, b)
    except np.linalg.LinAlgError:
        t = 1.0
    return np.array([p1[0] + t * d1[0], p1[1] + t * d1[1], 0.0])


@template("physics.waves", "physics", "Transverse wave with wavelength, amplitude, crest and trough labels; optional travelling motion.",
          {"title": "Waves", "wavelengths": 2.5, "amplitude": 1.2, "labels": True, "travel": True,
           "longitudinal": False})
def waves(s, p):
    th = s.theme
    c = s.content_center
    A = float(p.get("amplitude", 1.2))
    n = float(p.get("wavelengths", 2.5))
    W = 11.0
    k = 2 * PI * n / W
    axis = DashedLine(c + LEFT * W / 2, c + RIGHT * W / 2, stroke_color=th.muted, stroke_width=2)
    if p.get("longitudinal"):
        cols = VGroup()
        for x in np.linspace(-W / 2, W / 2, 70):
            dx = 0.25 * math.sin(k * x)
            cols.add(Line([x + dx, -1.0, 0], [x + dx, 1.0, 0], stroke_color=th.accent, stroke_width=3))
        cols.move_to(c)
        s.play(Create(cols), run_time=1.0)
        labs = VGroup(T("Compression", 24, th.ink).move_to(c + LEFT * (W / n) * 0.75 + DOWN * 1.5),
                      T("Rarefaction", 24, th.ink).move_to(c + LEFT * (W / n) * 0.25 + DOWN * 1.5))
        s.play(FadeIn(labs), run_time=0.5)
        return
    wave = VMobject(stroke_color=th.accent, stroke_width=5)
    wave.set_points_smoothly([c + np.array([x, A * math.sin(k * (x + W / 2)), 0]) for x in np.linspace(-W / 2, W / 2, 200)])
    s.play(Create(axis), Create(wave), run_time=1.2)
    if p.get("labels", True):
        lam = W / n
        x_c1 = -W / 2 + lam / 4
        x_c2 = x_c1 + lam
        wl = VGroup(Arrow(c + [x_c1, A + 0.45, 0], c + [x_c2, A + 0.45, 0], buff=0, stroke_color=th.accent2, stroke_width=3),
                    Arrow(c + [x_c2, A + 0.45, 0], c + [x_c1, A + 0.45, 0], buff=0, stroke_color=th.accent2, stroke_width=3),
                    T("wavelength λ", 24, th.accent2).move_to(c + [(x_c1 + x_c2) / 2, A + 0.8, 0]))
        amp = VGroup(Arrow(c + [x_c1 + lam * 0.5, 0, 0], c + [x_c1 + lam * 0.5, -A, 0], buff=0, stroke_color=th.good,
                           stroke_width=3),
                     T("amplitude", 24, th.good).next_to(c + [x_c1 + lam * 0.5, -A / 2, 0], RIGHT, buff=0.15))
        crest = T("Crest", 22, th.ink).move_to(c + [x_c1, A + 0.25, 0])
        trough = T("Trough", 22, th.ink).move_to(c + [x_c1 + lam / 2, -A - 0.3, 0])
        s.reveal_steps([VGroup(crest, trough), wl, amp], anim=FadeIn, start=1.6)
    if p.get("travel") and s.D - s.now > 1.5:
        from manim import ValueTracker
        tr = ValueTracker(0.0)
        base = c.copy()
        wave.add_updater(lambda m: m.set_points_smoothly(
            [base + np.array([x, A * math.sin(k * (x + W / 2) - tr.get_value()), 0]) for x in np.linspace(-W / 2, W / 2, 200)]))
        s.play(tr.animate.set_value(2 * PI), run_time=min(3.0, s.D - s.now - 0.3), rate_func=lambda t: t)
        wave.clear_updaters()


@template("physics.magnetism", "physics", "Bar magnet with field lines from N to S and a compass needle.",
          {"title": "Magnetic field lines", "lines": 3, "compass": True})
def magnetism(s, p):
    th = s.theme
    c = s.content_center
    mag = VGroup(Rectangle(width=1.5, height=0.8, fill_color="#E53935", fill_opacity=1, stroke_width=0).shift(LEFT * 0.75),
                 Rectangle(width=1.5, height=0.8, fill_color="#1E88E5", fill_opacity=1, stroke_width=0).shift(RIGHT * 0.75))
    mag.move_to(c)
    nl = T("N", 34, "#FFFFFF", weight=BOLD).move_to(mag[0])
    sl = T("S", 34, "#FFFFFF", weight=BOLD).move_to(mag[1])
    s.play(FadeIn(mag), FadeIn(nl), FadeIn(sl), run_time=0.6)
    lines = VGroup()
    n_lines = int(p.get("lines", 3))
    for side in (1, -1):
        for j in range(n_lines):
            h = 0.9 + j * 0.75
            path = VMobject(stroke_color=th.accent2, stroke_width=3)
            pts = []
            for t in np.linspace(0, PI, 60):
                x = 2.2 * math.cos(t) * (1 + 0.25 * j)
                y = side * (h * math.sin(t) + 0.05)
                pts.append(c + np.array([x, y, 0]))
            path.set_points_smoothly(pts)
            tip_at = pts[len(pts) // 2]
            direction = -1 if True else 1
            arrow = Arrow(tip_at + RIGHT * 0.2, tip_at + LEFT * 0.2, buff=0, stroke_color=th.accent2, stroke_width=3,
                          max_tip_length_to_length_ratio=0.9)
            lines.add(VGroup(path, arrow))
    s.reveal_steps(lines, anim=Create, start=1.0)
    if p.get("compass", True):
        cc = c + UP * 2.3 + RIGHT * 3.6
        comp = VGroup(Circle(0.45, stroke_color=th.ink, stroke_width=3, fill_color=th.panel, fill_opacity=1).move_to(cc),
                      Polygon(cc + LEFT * 0.32, cc + UP * 0.08, cc + DOWN * 0.08, fill_color="#E53935", fill_opacity=1,
                              stroke_width=0),
                      Polygon(cc + RIGHT * 0.32, cc + UP * 0.08, cc + DOWN * 0.08, fill_color="#1E88E5", fill_opacity=1,
                              stroke_width=0))
        s.play(FadeIn(comp), run_time=0.5)
    note = T("Field lines go from N to S outside the magnet", 24, th.muted).to_edge(DOWN, buff=0.3)
    s.play(FadeIn(note), run_time=0.4)


@template("physics.lever", "physics", "Simple machines: lever (classes 1-3) with fulcrum, load and effort; moment balance.",
          {"title": "Levers", "lever_class": 1, "load": 60, "load_arm": 1.0, "effort_arm": 3.0, "unit": "N"})
def lever(s, p):
    th = s.theme
    c = s.content_center
    cls = int(p.get("lever_class", 1))
    beam = Rectangle(width=9.0, height=0.25, fill_color="#A1887F", fill_opacity=1, stroke_width=0).move_to(c)
    left, right = c + LEFT * 4.5, c + RIGHT * 4.5
    if cls == 1:
        ful, load_p, eff_p = c, c + LEFT * 3.2, c + RIGHT * 3.2
    elif cls == 2:
        ful, load_p, eff_p = left + RIGHT * 0.3, c + LEFT * 1.0, right + LEFT * 0.3
    else:
        ful, load_p, eff_p = left + RIGHT * 0.3, right + LEFT * 0.3, c + RIGHT * 0.5
    fulcrum = Polygon(ful + DOWN * 0.12 + LEFT * 0.45, ful + DOWN * 0.12 + RIGHT * 0.45, ful + DOWN * 0.9,
                      fill_color=th.muted, fill_opacity=1, stroke_width=0)
    load = Square(0.8, fill_color=th.bad, fill_opacity=0.9, stroke_width=0).next_to(load_p + UP * 0.12, UP, buff=0)
    load_l = T(f"Load {p.get('load')} {p.get('unit', 'N')}", 24, th.ink).next_to(load, UP, buff=0.15)
    eff_val = float(p.get("load", 60)) * float(p.get("load_arm", 1)) / float(p.get("effort_arm", 3))
    up = cls == 3
    if up:
        effort = Arrow(eff_p + DOWN * 1.8, eff_p + DOWN * 0.15, buff=0, stroke_color=th.good, stroke_width=6)
    else:
        effort = Arrow(eff_p + UP * 1.8, eff_p + UP * 0.15, buff=0, stroke_color=th.good, stroke_width=6)
    eff_l = T(f"Effort ≈ {eff_val:.0f} {p.get('unit', 'N')}", 24, th.good).next_to(effort, UP if not up else DOWN, buff=0.15)
    cls_l = T(f"Class {cls} lever", 30, th.accent, weight=BOLD).to_edge(DOWN, buff=0.9)
    s.play(FadeIn(beam), FadeIn(fulcrum), run_time=0.6)
    s.reveal_steps([VGroup(load, load_l), VGroup(effort, eff_l), cls_l], anim=FadeIn, start=1.0)
    law = T("Load × load arm = Effort × effort arm", 26, th.muted).to_edge(DOWN, buff=0.35)
    s.play(FadeIn(law), run_time=0.4)
