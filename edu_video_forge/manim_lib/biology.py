"""Biology templates: plant and animal cells, labelled organs, process flows (photosynthesis, digestion)."""
from __future__ import annotations

import math

import numpy as np
from manim import (Arc, BOLD, DOWN, LEFT, ORIGIN, RIGHT, UP, Arrow, Circle, Create, Dot, Ellipse, FadeIn, GrowArrow, Line,
                   Polygon, Rectangle, RoundedRectangle, VGroup, PI)

from .core import T, fit_width, template
from .science import label


def _nucleus(c, r=0.55, col="#7E57C2"):
    return VGroup(Circle(r, fill_color=col, fill_opacity=0.9, stroke_color="#4527A0", stroke_width=2).move_to(c),
                  Circle(r * 0.35, fill_color="#311B92", fill_opacity=1, stroke_width=0).move_to(c + RIGHT * 0.08))


@template("biology.plant_cell", "biology", "Labelled plant cell: cell wall, cell membrane, cytoplasm, nucleus, vacuole, chloroplasts.",
          {"title": "Plant cell", "labels": True})
def plant_cell(s, p):
    th = s.theme
    c = s.content_center + LEFT * 0.8
    wall = RoundedRectangle(width=7.2, height=4.6, corner_radius=0.25, fill_color="#A5D6A7", fill_opacity=1,
                            stroke_color="#2E7D32", stroke_width=10).move_to(c)
    membrane = RoundedRectangle(width=6.7, height=4.1, corner_radius=0.2, fill_color="#E8F5E9", fill_opacity=1,
                                stroke_color="#66BB6A", stroke_width=3).move_to(c)
    vac = Ellipse(width=3.0, height=2.2, fill_color="#B3E5FC", fill_opacity=0.9, stroke_color="#4FC3F7", stroke_width=2)\
        .move_to(c + RIGHT * 0.6)
    nuc = _nucleus(c + LEFT * 2.0 + UP * 0.7)
    chloro = VGroup(*[Ellipse(width=0.55, height=0.28, fill_color="#2E7D32", fill_opacity=1, stroke_width=0)
                      .move_to(c + np.array([x, y, 0])).rotate(a)
                      for x, y, a in ((-2.4, -0.9, 0.3), (-1.3, -1.4, -0.2), (2.4, 1.2, 0.4), (2.6, -1.1, -0.3),
                                      (-0.2, 1.5, 0.1), (1.2, -1.5, 0.2))])
    cell = VGroup(wall, membrane, vac, chloro, nuc)
    s.play(FadeIn(cell, lag_ratio=0.15), run_time=1.0)
    if p.get("labels", True):
        items = [label(s, "Cell wall", wall.get_corner(UP + LEFT) + RIGHT * 0.3 + DOWN * 0.05, LEFT, dist=1.0),
                 label(s, "Cell membrane", membrane.get_corner(DOWN + LEFT) + RIGHT * 0.4 + UP * 0.05, DOWN, dist=0.6),
                 label(s, "Nucleus", nuc.get_center(), UP, dist=1.6),
                 label(s, "Vacuole", vac.get_center(), DOWN, dist=2.0),
                 label(s, "Chloroplast", chloro[2].get_center(), RIGHT, dist=1.4),
                 label(s, "Cytoplasm", c + RIGHT * 2.2 + DOWN * 0.2, RIGHT, dist=2.4)]
        s.reveal_steps(items, anim=FadeIn, start=1.4)


@template("biology.animal_cell", "biology", "Labelled animal cell: cell membrane, cytoplasm, nucleus, mitochondria.",
          {"title": "Animal cell", "labels": True})
def animal_cell(s, p):
    th = s.theme
    c = s.content_center + LEFT * 0.6
    membrane = Ellipse(width=6.6, height=4.6, fill_color="#FFE0B2", fill_opacity=1, stroke_color="#FB8C00",
                       stroke_width=5).move_to(c)
    nuc = _nucleus(c + LEFT * 0.3, 0.8)
    mito = VGroup()
    for x, y, a in ((-2.0, -0.8, 0.4), (1.9, 0.9, -0.3), (1.6, -1.0, 0.2)):
        m = Ellipse(width=0.9, height=0.42, fill_color="#EF5350", fill_opacity=0.9, stroke_color="#B71C1C", stroke_width=2)
        inner = VGroup(*[Line([xx, -0.12, 0], [xx + 0.08, 0.12, 0], stroke_color="#B71C1C", stroke_width=2)
                         for xx in (-0.25, -0.05, 0.15)])
        mito.add(VGroup(m, inner).move_to(c + np.array([x, y, 0])).rotate(a))
    ribo = VGroup(*[Dot(c + np.array([x, y, 0]), radius=0.05, color="#5D4037")
                    for x, y in ((-1.8, 0.9), (-1.4, 1.2), (0.8, -1.4), (2.3, -0.2), (-2.3, 0.2), (0.4, 1.5))])
    cell = VGroup(membrane, mito, ribo, nuc)
    s.play(FadeIn(cell, lag_ratio=0.15), run_time=1.0)
    if p.get("labels", True):
        items = [label(s, "Cell membrane", membrane.get_left() + UP * 0.8, LEFT, dist=1.0),
                 label(s, "Nucleus", nuc.get_center(), UP, dist=1.9),
                 label(s, "Mitochondrion", mito[1].get_center(), RIGHT, dist=1.4),
                 label(s, "Cytoplasm", c + LEFT * 1.6 + DOWN * 0.4, LEFT, dist=2.4)]
        s.reveal_steps(items, anim=FadeIn, start=1.4)


@template("biology.organ", "biology", "Labelled organ diagram (heart, lungs, brain, kidney) drawn with simple shapes.",
          {"title": "Human heart", "organ": "heart"})
def organ(s, p):
    th = s.theme
    c = s.content_center
    kind = p.get("organ", "heart")
    items = []
    if kind == "lungs":
        left = Ellipse(width=2.2, height=3.4, fill_color="#F8BBD0", fill_opacity=1, stroke_color="#AD1457", stroke_width=3)\
            .move_to(c + LEFT * 1.4 + DOWN * 0.3)
        right = Ellipse(width=2.4, height=3.6, fill_color="#F8BBD0", fill_opacity=1, stroke_color="#AD1457", stroke_width=3)\
            .move_to(c + RIGHT * 1.4 + DOWN * 0.3)
        trachea = Rectangle(width=0.45, height=1.6, fill_color="#F48FB1", fill_opacity=1, stroke_color="#AD1457",
                            stroke_width=2).move_to(c + UP * 2.0)
        bron = VGroup(Line(c + UP * 1.3, c + LEFT * 1.2 + UP * 0.4, stroke_color="#AD1457", stroke_width=6),
                      Line(c + UP * 1.3, c + RIGHT * 1.2 + UP * 0.4, stroke_color="#AD1457", stroke_width=6))
        dia = Arc(radius=3.2, start_angle=PI * 1.15, angle=-PI * 0.3, stroke_color=th.muted, stroke_width=6)\
            .move_to(c + DOWN * 0.4)
        s.play(FadeIn(VGroup(left, right, trachea, bron, dia)), run_time=0.9)
        items = [("Trachea (windpipe)", trachea.get_center(), RIGHT), ("Bronchus", bron[1].get_center(), RIGHT),
                 ("Right lung", right.get_center(), RIGHT), ("Left lung", left.get_center(), LEFT),
                 ("Diaphragm", dia.get_bottom(), LEFT)]
    elif kind == "brain":
        brain = Ellipse(width=5.2, height=3.6, fill_color="#F8BBD0", fill_opacity=1, stroke_color="#AD1457", stroke_width=3)\
            .move_to(c + UP * 0.3)
        folds = VGroup(*[Arc(radius=0.5 + 0.1 * k, start_angle=0.3 + k, angle=2.2, stroke_color="#AD1457", stroke_width=2)
                         .move_to(c + np.array([-1.6 + 0.8 * k, 0.4 + 0.3 * math.sin(k), 0])) for k in range(5)])
        cereb = Ellipse(width=1.8, height=1.1, fill_color="#F48FB1", fill_opacity=1, stroke_color="#AD1457", stroke_width=3)\
            .move_to(c + RIGHT * 1.8 + DOWN * 1.3)
        stem = Rectangle(width=0.6, height=1.3, fill_color="#F48FB1", fill_opacity=1, stroke_color="#AD1457",
                         stroke_width=2).move_to(c + RIGHT * 0.6 + DOWN * 1.8)
        s.play(FadeIn(VGroup(brain, folds, cereb, stem)), run_time=0.9)
        items = [("Cerebrum", brain.get_center() + UP * 0.4, UP), ("Cerebellum", cereb.get_center(), RIGHT),
                 ("Brain stem", stem.get_center(), DOWN)]
    elif kind == "kidney":
        from manim import Annulus
        kid = Ellipse(width=3.2, height=4.4, fill_color="#B71C1C", fill_opacity=0.85, stroke_color="#7F0000",
                      stroke_width=3).move_to(c)
        inner = Ellipse(width=1.4, height=2.4, fill_color="#FFCDD2", fill_opacity=1, stroke_width=0).move_to(c + RIGHT * 0.5)
        ureter = Line(c + RIGHT * 0.9, c + RIGHT * 2.4 + DOWN * 2.2, stroke_color="#FFCDD2", stroke_width=10)
        s.play(FadeIn(VGroup(ureter, kid, inner)), run_time=0.9)
        items = [("Kidney", kid.get_left() + RIGHT * 0.5, LEFT), ("Renal pelvis", inner.get_center(), RIGHT),
                 ("Ureter", ureter.get_center(), RIGHT)]
    else:   # heart
        body = VGroup(Circle(1.5, fill_color="#E53935", fill_opacity=0.95, stroke_width=0).move_to(c + LEFT * 0.8 + UP * 0.3),
                      Circle(1.5, fill_color="#E53935", fill_opacity=0.95, stroke_width=0).move_to(c + RIGHT * 0.8 + UP * 0.3),
                      Polygon(c + LEFT * 2.25 + UP * 0.1, c + RIGHT * 2.25 + UP * 0.1, c + DOWN * 2.3,
                              fill_color="#E53935", fill_opacity=0.95, stroke_width=0))
        aorta = Arc(radius=0.7, start_angle=0, angle=PI, stroke_color="#C62828", stroke_width=14).move_to(c + UP * 1.9 + LEFT * 0.2)
        vena = Rectangle(width=0.45, height=1.4, fill_color="#1565C0", fill_opacity=1, stroke_width=0).move_to(c + RIGHT * 1.5 + UP * 1.8)
        pulm = Rectangle(width=0.45, height=1.3, fill_color="#1565C0", fill_opacity=1, stroke_width=0).move_to(c + LEFT * 1.3 + UP * 1.9)
        septum = Line(c + UP * 0.6, c + DOWN * 2.0, stroke_color="#FFCDD2", stroke_width=4)
        chambers = VGroup(Line(c + LEFT * 2.0 + DOWN * 0.2, c + RIGHT * 2.0 + DOWN * 0.2, stroke_color="#FFCDD2", stroke_width=4))
        s.play(FadeIn(VGroup(aorta, vena, pulm, body, septum, chambers)), run_time=0.9)
        items = [("Aorta", aorta.get_top(), UP), ("Right atrium", c + RIGHT * 1.2 + UP * 0.5, RIGHT),
                 ("Left atrium", c + LEFT * 1.2 + UP * 0.5, LEFT), ("Right ventricle", c + RIGHT * 0.8 + DOWN * 1.0, RIGHT),
                 ("Left ventricle", c + LEFT * 0.8 + DOWN * 1.0, LEFT)]
    labs = [label(s, n, pt, d, dist=1.8) for n, pt, d in items]
    s.reveal_steps(labs, anim=FadeIn, start=1.2)


@template("biology.process_flow", "biology", "Process flow with arrows: photosynthesis, digestion or any sequence of steps.",
          {"title": "Photosynthesis", "steps": ["Sunlight + chlorophyll", "Water from roots", "Carbon dioxide from air",
                                                "Glucose + oxygen"],
           "equation": "6CO2 + 6H2O  →  C6H12O6 + 6O2", "layout": "horizontal"})
def process_flow(s, p):
    th = s.theme
    steps = list(p.get("steps") or [])
    horiz = p.get("layout", "horizontal") == "horizontal" and len(steps) <= 5
    nodes = VGroup()
    for i, st in enumerate(steps):
        col = th.palette[i % len(th.palette)]
        t = T(st, 26, "#FFFFFF", weight=BOLD)
        box = RoundedRectangle(width=max(2.2, t.width + 0.6), height=max(1.0, t.height + 0.5), corner_radius=0.2,
                               fill_color=col, fill_opacity=0.9, stroke_width=0)
        nodes.add(VGroup(box, t.move_to(box)))
    nodes.arrange(RIGHT if horiz else DOWN, buff=0.9 if horiz else 0.5)
    if horiz and nodes.width > 12.5:
        nodes.scale_to_fit_width(12.5)
    grp = nodes
    s.fit_area(grp, h=s.content_height - (0.9 if p.get("equation") else 0.1))
    arrows = []
    for a, b in zip(nodes, nodes[1:]):
        arrows.append(Arrow(a.get_right() if horiz else a.get_bottom(), b.get_left() if horiz else b.get_top(), buff=0.08,
                            stroke_color=th.ink, stroke_width=4, max_tip_length_to_length_ratio=0.3))
    times = s.step_times(len(nodes), start=0.6)
    for i, t in enumerate(times):
        s.goto(t)
        s.play(FadeIn(nodes[i], scale=0.8), run_time=0.5)
        if i:
            s.play(GrowArrow(arrows[i - 1]), run_time=0.3)
        s.sfx("pop")
    if p.get("equation"):
        sub = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
        eq = fit_width(T(str(p["equation"]).translate(sub), 34, th.ink, weight=BOLD), 12).to_edge(DOWN, buff=0.4)
        s.play(FadeIn(eq), run_time=0.5)


@template("biology.photosynthesis", "biology", "Photosynthesis: leaf takes in CO2 and water, uses sunlight, gives out oxygen and makes glucose.",
          {"title": "Photosynthesis"})
def photosynthesis(s, p):
    th = s.theme
    c = s.content_center
    leaf = Ellipse(width=4.2, height=2.4, fill_color="#43A047", fill_opacity=1, stroke_color="#1B5E20", stroke_width=3)\
        .move_to(c).rotate(0.3)
    vein = Line(leaf.get_left(), leaf.get_right(), stroke_color="#A5D6A7", stroke_width=3)
    sun = Circle(0.5, fill_color="#FDD835", fill_opacity=1, stroke_width=0).move_to(c + UP * 2.3 + LEFT * 3.8)
    rays = Arrow(sun.get_center() + RIGHT * 0.6 + DOWN * 0.2, c + UP * 1.0 + LEFT * 1.2, buff=0.1, stroke_color="#FDD835",
                 stroke_width=5)
    co2 = Arrow(c + LEFT * 5.2 + UP * 0.3, leaf.get_left() + LEFT * 0.05, buff=0.05, stroke_color=th.muted, stroke_width=5)
    water = Arrow(c + DOWN * 2.6 + LEFT * 0.6, c + DOWN * 1.0 + LEFT * 0.4, buff=0.05, stroke_color="#1E88E5", stroke_width=5)
    o2 = Arrow(leaf.get_right(), c + RIGHT * 5.2 + UP * 0.6, buff=0.05, stroke_color="#29B6F6", stroke_width=5)
    gluc = Arrow(c + DOWN * 0.9 + RIGHT * 0.5, c + DOWN * 2.6 + RIGHT * 1.2, buff=0.05, stroke_color="#FB8C00", stroke_width=5)
    s.play(FadeIn(leaf), Create(vein), run_time=0.7)
    steps = [VGroup(sun, rays, T("Sunlight", 24, th.ink).next_to(sun, UP, buff=0.1)),
             VGroup(co2, T("Carbon dioxide", 24, th.ink).next_to(co2, LEFT, buff=0.1).shift(LEFT * 0.0 + UP * 0.4)),
             VGroup(water, T("Water", 24, "#1E88E5").next_to(water, DOWN, buff=0.1)),
             VGroup(o2, T("Oxygen", 24, "#29B6F6").next_to(o2.get_end(), RIGHT, buff=0.1)),
             VGroup(gluc, T("Glucose", 24, "#FB8C00").next_to(gluc.get_end(), DOWN, buff=0.1))]
    for st in steps[1:3]:
        pass
    s.reveal_steps(steps, anim=FadeIn, start=1.0)
    eq = T("6CO₂ + 6H₂O  →  C₆H₁₂O₆ + 6O₂", 32, th.ink, weight=BOLD).to_edge(DOWN, buff=0.3)
    s.play(FadeIn(eq), run_time=0.4)


@template("biology.digestion", "biology", "Digestion as a flow through the alimentary canal.",
          {"title": "Digestion", "steps": ["Mouth", "Food pipe", "Stomach", "Small intestine", "Large intestine"]})
def digestion(s, p):
    process_flow(s, {**p, "layout": "horizontal", "equation": p.get("equation", "")})
