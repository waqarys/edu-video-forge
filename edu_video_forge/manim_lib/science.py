"""Primary / middle science templates: labelled diagrams, life cycles, water cycle, states of matter, food chains,
solar system and day/night. Diagrams are original vector drawings made of simple shapes."""
from __future__ import annotations

import math

from manim import (BOLD, DOWN, LEFT, ORIGIN, RIGHT, UP, Arc, Arrow, Circle, Create, Dot, Ellipse, FadeIn, FadeOut,
                   GrowArrow, LaggedStart, Line, MoveAlongPath, Polygon, Rectangle, Rotate, RoundedRectangle, Square, VGroup,
                   always_redraw, PI)

from .core import T, fit_width, template


def label(scene, text, target, direction=RIGHT, color=None, size=26, dist=0.9):
    """Label with a leader line pointing at `target`."""
    th = scene.theme
    col = color or th.ink
    t = T(text, size, col)
    t.next_to(target, direction, buff=dist)
    end = t.get_edge_center(-direction)
    start = target if not hasattr(target, "get_center") else target
    ln = Line(end, start, stroke_color=th.muted, stroke_width=2, buff=0.05)
    return VGroup(ln, t)


def leaf(color, w=0.9, h=0.4, angle=0.0):
    e = Ellipse(width=w, height=h, fill_color=color, fill_opacity=1, stroke_width=0).rotate(angle)
    return e


@template("science.plant_parts", "science", "Labelled plant: roots, stem, leaf, flower, fruit, bud (labels appear one by one).",
          {"title": "Parts of a plant", "labels": {"flower": "Flower", "fruit": "Fruit", "leaf": "Leaf", "bud": "Bud",
                                                   "stem": "Stem", "roots": "Roots"}})
def plant_parts(s, p):
    th = s.theme
    L = p.get("labels") or {}
    base = s.content_center[1]
    soil = Rectangle(width=6.5, height=1.0, fill_color="#7A5230", fill_opacity=1, stroke_width=0).move_to([-1.2, base - 1.9, 0])
    stem = Line([-1.2, base - 1.5, 0], [-1.2, base + 1.9, 0], stroke_color="#3E8E41", stroke_width=10)
    roots = VGroup(*[Line([-1.2, base - 1.5, 0], [-1.2 + dx, base - 2.35, 0], stroke_color="#C8A27A", stroke_width=4)
                     for dx in (-1.2, -0.7, -0.2, 0.3, 0.8, 1.2)])
    roots.add(*[Line([-1.2 + dx, base - 2.0, 0], [-1.2 + dx * 1.5, base - 2.15, 0], stroke_color="#C8A27A", stroke_width=2)
                for dx in (-0.7, 0.3)])
    leaves = VGroup(leaf("#5CB85C", 1.4, 0.55, 0.5).move_to([-2.0, base + 0.2, 0]),
                    leaf("#5CB85C", 1.4, 0.55, -0.5).move_to([-0.4, base + 0.6, 0]),
                    leaf("#4CA64C", 1.2, 0.5, 0.4).move_to([-1.9, base + 1.1, 0]))
    petals = VGroup(*[Ellipse(width=0.45, height=0.8, fill_color="#F06292", fill_opacity=1, stroke_width=0)
                      .move_to([-1.2 + 0.38 * math.cos(a), base + 2.1 + 0.38 * math.sin(a), 0]).rotate(a - PI / 2)
                      for a in [k * PI / 3 for k in range(6)]])
    centre = Circle(0.22, fill_color="#FFD54F", fill_opacity=1, stroke_width=0).move_to([-1.2, base + 2.1, 0])
    bud = Ellipse(width=0.3, height=0.5, fill_color="#81C784", fill_opacity=1, stroke_width=0).move_to([-0.75, base + 1.45, 0])
    fruit = Circle(0.28, fill_color="#E53935", fill_opacity=1, stroke_width=0).move_to([-1.75, base + 1.55, 0])
    plant = VGroup(soil, roots, stem, leaves, bud, fruit, petals, centre)
    plant.shift(LEFT * 0.3)
    s.play(FadeIn(soil), Create(roots), run_time=0.8)
    s.play(Create(stem), FadeIn(leaves, lag_ratio=0.3), run_time=0.9)
    s.play(FadeIn(bud), FadeIn(fruit), FadeIn(petals, lag_ratio=0.2), FadeIn(centre), run_time=0.8)
    anchors = {
        "flower": (centre.get_center(), RIGHT),
        "fruit": (fruit.get_center(), LEFT),
        "bud": (bud.get_center(), RIGHT),
        "leaf": (leaves[1].get_center(), RIGHT),
        "stem": (stem.get_center() + DOWN * 0.6, RIGHT),
        "roots": (roots[4].get_center(), RIGHT),
    }
    items = []
    for key, (pt, d) in anchors.items():
        if key in L:
            items.append(label(s, L[key], pt, d, dist=1.6 if d is RIGHT else 1.2))
    s.reveal_steps(items, anim=FadeIn, start=2.6)


@template("science.body_systems", "science", "Human body outline with a chosen system highlighted and labelled "
          "(digestive, respiratory, circulatory).",
          {"title": "Digestive system", "system": "digestive"})
def body_systems(s, p):
    th = s.theme
    system = p.get("system", "digestive")
    c = s.content_center + LEFT * 0.5
    skin = "#F1C9A5"
    head = Circle(0.55, fill_color=skin, fill_opacity=1, stroke_color=th.muted, stroke_width=2).move_to(c + UP * 2.3)
    torso = RoundedRectangle(width=1.7, height=2.2, corner_radius=0.4, fill_color=skin, fill_opacity=1,
                             stroke_color=th.muted, stroke_width=2).move_to(c + UP * 0.75)
    arms = VGroup(*[RoundedRectangle(width=0.42, height=1.9, corner_radius=0.2, fill_color=skin, fill_opacity=1,
                                     stroke_color=th.muted, stroke_width=2).move_to(c + RIGHT * x + UP * 0.8).rotate(r)
                    for x, r in ((-1.15, -0.15), (1.15, 0.15))])
    legs = VGroup(*[RoundedRectangle(width=0.55, height=2.0, corner_radius=0.25, fill_color=skin, fill_opacity=1,
                                     stroke_color=th.muted, stroke_width=2).move_to(c + RIGHT * x + DOWN * 1.35)
                    for x in (-0.42, 0.42)])
    body = VGroup(legs, arms, torso, head)
    s.play(FadeIn(body), run_time=0.7)
    parts = []
    if system == "respiratory":
        nose = Dot(c + UP * 2.2, radius=0.05, color="#1565C0")
        windpipe = Line(c + UP * 2.0, c + UP * 1.3, stroke_color="#1565C0", stroke_width=6)
        lungs = VGroup(*[Ellipse(width=0.6, height=1.0, fill_color="#EF9A9A", fill_opacity=0.95, stroke_color="#C62828",
                                 stroke_width=2).move_to(c + RIGHT * x + UP * 1.0) for x in (-0.38, 0.38)])
        dia = Arc(radius=0.8, start_angle=PI, angle=PI, stroke_color="#6A1B9A", stroke_width=4).move_to(c + UP * 0.35)
        parts = [("Nose", nose, LEFT), ("Windpipe", windpipe, RIGHT), ("Lungs", lungs[0], LEFT), ("Diaphragm", dia, RIGHT)]
        organs = VGroup(nose, windpipe, lungs, dia)
    elif system == "circulatory":
        heart = VGroup(Circle(0.18, fill_color="#D32F2F", fill_opacity=1, stroke_width=0).move_to(c + LEFT * 0.08 + UP * 1.05),
                       Circle(0.18, fill_color="#D32F2F", fill_opacity=1, stroke_width=0).move_to(c + RIGHT * 0.12 + UP * 1.05),
                       Polygon(c + LEFT * 0.25 + UP * 1.0, c + RIGHT * 0.3 + UP * 1.0, c + RIGHT * 0.02 + UP * 0.65,
                               fill_color="#D32F2F", fill_opacity=1, stroke_width=0))
        from manim import VMobject
        vessels = VGroup()
        for x, col in ((-0.12, "#C62828"), (0.14, "#1565C0")):
            v = VMobject(stroke_color=col, stroke_width=4)
            v.set_points_as_corners([c + RIGHT * x + UP * 0.9, c + RIGHT * x + DOWN * 0.2, c + RIGHT * (x * 4) + DOWN * 1.2,
                                     c + RIGHT * (x * 4) + DOWN * 2.2])
            vessels.add(v)
        parts = [("Heart", heart, RIGHT), ("Arteries (red)", vessels[0], LEFT), ("Veins (blue)", vessels[1], RIGHT)]
        organs = VGroup(vessels, heart)
    else:
        mouth = Line(c + UP * 2.15 + LEFT * 0.15, c + UP * 2.15 + RIGHT * 0.15, stroke_color="#6D4C41", stroke_width=5)
        oeso = Line(c + UP * 2.05, c + UP * 0.75, stroke_color="#8D6E63", stroke_width=6)
        stomach = Ellipse(width=0.75, height=0.5, fill_color="#FFB74D", fill_opacity=1, stroke_color="#E65100",
                          stroke_width=2).move_to(c + LEFT * 0.15 + UP * 0.5).rotate(-0.4)
        from manim import VMobject
        small = VMobject(stroke_color="#F48FB1", stroke_width=7)
        pts = []
        for k in range(60):
            a = k / 59 * 4 * PI
            pts.append(c + RIGHT * (0.32 * math.cos(a)) + UP * (0.05 - 0.45 * k / 59))
        small.set_points_smoothly(pts)
        large = RoundedRectangle(width=1.15, height=0.95, corner_radius=0.3, stroke_color="#8D6E63", stroke_width=9,
                                 fill_opacity=0).move_to(c + DOWN * 0.15)
        liver = Polygon(c + RIGHT * 0.25 + UP * 0.85, c + RIGHT * 0.75 + UP * 0.8, c + RIGHT * 0.6 + UP * 0.5,
                        fill_color="#8E2424", fill_opacity=1, stroke_width=0)
        parts = [("Mouth", mouth, LEFT), ("Food pipe", oeso, RIGHT), ("Liver", liver, RIGHT), ("Stomach", stomach, LEFT),
                 ("Small intestine", small, RIGHT), ("Large intestine", large, LEFT)]
        organs = VGroup(mouth, oeso, liver, stomach, large, small)
    s.play(FadeIn(organs), run_time=0.8)
    items = [label(s, name, mob.get_center(), d, dist=2.0 if d is RIGHT else 1.6) for name, mob, d in parts]
    s.reveal_steps(items, anim=FadeIn, start=1.8)


@template("science.life_cycle", "science", "Life cycle as a circular diagram with arrows (butterfly, frog, plant...).",
          {"title": "Life cycle of a butterfly",
           "stages": ["Egg", "Caterpillar (larva)", "Pupa (chrysalis)", "Butterfly"],
           "colors": []})
def life_cycle(s, p):
    th = s.theme
    stages = list(p.get("stages") or [])
    n = max(1, len(stages))
    c = s.content_center
    R = min(2.3, s.content_height / 2 - 0.6)
    nodes = VGroup()
    for i, st in enumerate(stages):
        a = PI / 2 - i * 2 * PI / n
        pos = c + R * 1.55 * np.array([math.cos(a), math.sin(a), 0]) * np.array([1.25, 0.85, 1])
        col = th.palette[i % len(th.palette)]
        box = RoundedRectangle(width=2.6, height=0.9, corner_radius=0.3, fill_color=col, fill_opacity=0.9,
                               stroke_width=0)
        t = fit_width(T(st, 26, "#FFFFFF" if th.dark or col not in ("#FFE08A",) else th.ink, weight=BOLD), 2.3)
        nodes.add(VGroup(box, t.move_to(box)).move_to(pos))
    arrows = VGroup()
    for i in range(n):
        a, b = nodes[i], nodes[(i + 1) % n]
        arrows.add(Arrow(a.get_center(), b.get_center(), buff=1.25, stroke_color=th.muted, stroke_width=4,
                         max_tip_length_to_length_ratio=0.2))
    times = s.step_times(n, start=0.6)
    for i, t in enumerate(times):
        s.goto(t)
        s.play(FadeIn(nodes[i], scale=0.7), run_time=0.5)
        s.play(GrowArrow(arrows[i]), run_time=0.4)
        s.sfx("pop")


import numpy as np


@template("science.water_cycle", "science", "Water cycle: sun, sea, evaporation, condensation (cloud), precipitation, collection.",
          {"title": "The water cycle", "labels": {"evaporation": "Evaporation", "condensation": "Condensation",
                                                 "precipitation": "Precipitation", "collection": "Collection"}})
def water_cycle(s, p):
    th = s.theme
    L = p.get("labels") or {}
    c = s.content_center
    sea = Rectangle(width=13, height=1.1, fill_color="#1E88E5", fill_opacity=0.9, stroke_width=0).move_to([0, c[1] - 2.0, 0])
    mountain = Polygon([-7.2, c[1] - 1.5, 0], [-4.6, c[1] + 1.2, 0], [-2.2, c[1] - 1.5, 0], fill_color="#6D8B74",
                       fill_opacity=1, stroke_width=0)
    snow = Polygon([-5.2, c[1] + 0.55, 0], [-4.6, c[1] + 1.2, 0], [-4.0, c[1] + 0.55, 0], fill_color="#FFFFFF",
                   fill_opacity=1, stroke_width=0)
    sun = Circle(0.55, fill_color="#FFCA28", fill_opacity=1, stroke_width=0).move_to([5.8, c[1] + 2.0, 0])
    rays = VGroup(*[Line(sun.get_center() + 0.65 * np.array([math.cos(a), math.sin(a), 0]),
                         sun.get_center() + 0.9 * np.array([math.cos(a), math.sin(a), 0]), stroke_color="#FFCA28",
                         stroke_width=3) for a in np.linspace(0, 2 * PI, 12, endpoint=False)])
    cloud = VGroup(*[Circle(r, fill_color="#ECEFF1", fill_opacity=1, stroke_width=0).move_to([x, c[1] + y, 0])
                     for r, x, y in ((0.55, -0.6, 1.9), (0.75, 0.2, 2.1), (0.55, 1.0, 1.9), (0.45, 0.2, 1.6))])
    s.play(FadeIn(sea), FadeIn(mountain), FadeIn(snow), FadeIn(sun), Create(rays), run_time=0.9)
    evap = VGroup(*[Arrow([x, c[1] - 1.4, 0], [x - 0.3, c[1] + 1.2, 0], stroke_color="#90CAF9", stroke_width=4, buff=0)
                    for x in (2.6, 3.4, 4.2)])
    rain = VGroup(*[Line([x, c[1] + 1.3, 0], [x - 0.15, c[1] + 0.8, 0], stroke_color="#42A5F5", stroke_width=4)
                    for x in (-0.4, 0.2, 0.8)])
    river = Arrow([-4.3, c[1] + 0.3, 0], [-3.0, c[1] - 1.4, 0], stroke_color="#42A5F5", stroke_width=5, buff=0)
    steps = []
    if "evaporation" in L:
        steps.append(VGroup(evap, T(L["evaporation"], 26, th.ink).move_to([3.6, c[1] + 0.1, 0]).shift(RIGHT * 1.3)))
    if "condensation" in L:
        steps.append(VGroup(cloud, T(L["condensation"], 26, "#263238").move_to(cloud.get_center() + DOWN * 0.2)))
    if "precipitation" in L:
        steps.append(VGroup(rain, T(L["precipitation"], 26, th.ink).next_to(rain, DOWN, buff=0.2)))
    if "collection" in L:
        steps.append(VGroup(river, T(L["collection"], 26, th.ink).move_to([-2.3, c[1] - 0.9, 0])))
    s.reveal_steps(steps, anim=FadeIn, start=1.2)


@template("science.states_of_matter", "science", "Solid, liquid and gas as particle arrangements in containers, with changes of state.",
          {"title": "States of matter", "states": ["solid", "liquid", "gas"], "show_changes": True})
def states_of_matter(s, p):
    th = s.theme
    states = list(p.get("states") or ["solid", "liquid", "gas"])
    groups = VGroup()
    rng = np.random.default_rng(3)
    for st in states:
        jar = VGroup(Line([-1.1, 1.2, 0], [-1.1, -1.2, 0]), Line([-1.1, -1.2, 0], [1.1, -1.2, 0]),
                     Line([1.1, -1.2, 0], [1.1, 1.2, 0])).set_stroke(th.ink, 4)
        parts = VGroup()
        col = {"solid": th.accent, "liquid": th.accent2, "gas": th.good}.get(st, th.accent)
        if st == "solid":
            for i in range(5):
                for j in range(4):
                    parts.add(Dot([-0.8 + i * 0.4, -1.0 + j * 0.4, 0], radius=0.14, color=col))
        elif st == "liquid":
            fill = Rectangle(width=2.1, height=1.3, fill_color=col, fill_opacity=0.25, stroke_width=0).move_to([0, -0.55, 0])
            parts.add(fill)
            for k in range(18):
                parts.add(Dot([rng.uniform(-0.9, 0.9), rng.uniform(-1.05, 0.05), 0], radius=0.13, color=col))
        else:
            for k in range(9):
                parts.add(Dot([rng.uniform(-0.9, 0.9), rng.uniform(-1.0, 1.0), 0], radius=0.13, color=col))
        name = T(st.capitalize(), 30, th.ink, weight=BOLD)
        groups.add(VGroup(VGroup(jar, parts), name.next_to(jar, DOWN, buff=0.25)))
    groups.arrange(RIGHT, buff=1.0)
    s.fit_area(groups, h=s.content_height - 0.6)
    s.reveal_steps(groups, anim=FadeIn, start=0.6)
    if p.get("show_changes") and len(groups) == 3:
        ch = VGroup()
        for (a, b), txt in zip(zip(groups, groups[1:]), ("melting →", "evaporation →")):
            x = (a.get_right()[0] + b.get_left()[0]) / 2
            ch.add(T(txt, 20, th.accent2).move_to([x, groups[0][0].get_top()[1] + 0.3, 0]))
        s.play(FadeIn(ch), run_time=0.5)


@template("science.food_chain", "science", "Food chain with arrows showing energy flow (producer -> consumers) and role labels.",
          {"title": "Food chain", "chain": ["Grass", "Grasshopper", "Frog", "Snake", "Eagle"],
           "roles": ["Producer", "Primary consumer", "Secondary consumer", "Tertiary consumer", "Top consumer"]})
def food_chain(s, p):
    th = s.theme
    chain = list(p.get("chain") or [])
    roles = list(p.get("roles") or [])
    nodes = VGroup()
    for i, name in enumerate(chain):
        col = th.palette[i % len(th.palette)]
        box = RoundedRectangle(width=2.1, height=1.1, corner_radius=0.2, fill_color=col, fill_opacity=0.9, stroke_width=0)
        t = fit_width(T(name, 26, "#FFFFFF", weight=BOLD), 1.9)
        g = VGroup(box, t.move_to(box))
        if i < len(roles):
            g.add(fit_width(T(roles[i], 18, th.muted), 2.1).next_to(box, DOWN, buff=0.15))
        nodes.add(g)
    nodes.arrange(RIGHT, buff=0.75)
    s.fit_area(nodes)
    arrows = [Arrow(nodes[i][0].get_right(), nodes[i + 1][0].get_left(), buff=0.08, stroke_color=th.ink, stroke_width=4,
                    max_tip_length_to_length_ratio=0.35) for i in range(len(nodes) - 1)]
    times = s.step_times(len(nodes), start=0.6)
    for i, t in enumerate(times):
        s.goto(t)
        s.play(FadeIn(nodes[i], shift=RIGHT * 0.2), run_time=0.5)
        if i > 0:
            s.play(GrowArrow(arrows[i - 1]), run_time=0.3)
        s.sfx("pop")
    note = T("Arrows show the flow of energy", 24, th.muted).to_edge(DOWN, buff=0.35)
    s.play(FadeIn(note), run_time=0.4)


@template("science.solar_system", "science", "Sun and planets on orbits (sizes not to scale), labels, optional rotation.",
          {"title": "The solar system", "planets": [["Mercury", "#B0BEC5", 0.08], ["Venus", "#FFCC80", 0.13],
                                                    ["Earth", "#42A5F5", 0.14], ["Mars", "#EF5350", 0.11],
                                                    ["Jupiter", "#FFB74D", 0.3], ["Saturn", "#FFE082", 0.26],
                                                    ["Uranus", "#80DEEA", 0.2], ["Neptune", "#5C6BC0", 0.19]],
           "labels": True, "animate_orbits": False})
def solar_system(s, p):
    th = s.theme
    c = s.content_center + LEFT * 0.3
    sun = Circle(0.5, fill_color="#FDB813", fill_opacity=1, stroke_width=0).move_to(c)
    planets = list(p.get("planets") or [])
    n = len(planets)
    orbits, bodies, labels = VGroup(), VGroup(), VGroup()
    for i, (name, col, r) in enumerate(planets):
        rad = 0.85 + i * (5.6 / max(1, n))
        orbits.add(Circle(rad, stroke_color=th.line, stroke_width=1.5).move_to(c))
        a = PI * (0.15 + 0.23 * i) * (1 if i % 2 == 0 else -1) + (0.3 * i)
        pos = c + rad * np.array([math.cos(a), math.sin(a) * 0.92, 0])
        b = Circle(float(r), fill_color=col, fill_opacity=1, stroke_width=0).move_to(pos)
        if name == "Saturn":
            b = VGroup(b, Ellipse(width=float(r) * 3.2, height=float(r) * 0.9, stroke_color="#D7CCC8", stroke_width=2)
                       .move_to(pos).rotate(0.3))
        bodies.add(b)
        labels.add(T(name, 18, th.ink).next_to(b, UP, buff=0.08))
    grp = VGroup(orbits, sun, bodies, labels)
    s.fit_area(grp)
    s.play(FadeIn(sun, scale=0.5), Create(orbits, lag_ratio=0.1), run_time=1.0)
    s.play(FadeIn(bodies, lag_ratio=0.15), run_time=0.8)
    if p.get("labels", True):
        s.play(FadeIn(labels, lag_ratio=0.1), run_time=0.6)
    if p.get("animate_orbits", True) and s.D - s.now > 2.0:
        spin = bodies
        s.play(Rotate(spin, angle=0.35 * PI, about_point=sun.get_center()),
               run_time=min(4.0, max(1.0, s.D - s.now - 0.5)), rate_func=lambda t: t)


@template("science.day_and_night", "science", "Day and night: the Sun lights one half of the Earth while it spins on its tilted axis.",
          {"title": "Day and night", "spin": True, "labels": True})
def day_and_night(s, p):
    th = s.theme
    c = s.content_center
    sun_c = c + LEFT * 4.6
    earth_c = c + RIGHT * 1.6
    sun = Circle(0.75, fill_color="#FDB813", fill_opacity=1, stroke_width=0).move_to(sun_c)
    rays = VGroup(*[Arrow(sun_c + RIGHT * 0.95 + UP * dy, sun_c + RIGHT * 2.3 + UP * dy, buff=0,
                          color="#FDB813", stroke_width=5, max_tip_length_to_length_ratio=0.25)
                    for dy in (0.55, 0.0, -0.55)])
    sun_lbl = T("Sun", 28, th.ink, weight=BOLD).next_to(sun, DOWN, buff=0.25)
    R = 1.7
    day = Arc(R, start_angle=PI / 2, angle=PI, arc_center=earth_c, fill_color="#42A5F5", fill_opacity=1,
              stroke_width=0)
    night = Arc(R, start_angle=-PI / 2, angle=PI, arc_center=earth_c, fill_color="#1A237E", fill_opacity=1,
                stroke_width=0)
    outline = Circle(R, stroke_color=th.ink, stroke_width=3).move_to(earth_c)
    tilt = 23.5 * PI / 180
    axis = Line(earth_c - UP * (R + 0.6), earth_c + UP * (R + 0.6), stroke_color=th.accent2, stroke_width=4)
    axis.rotate(tilt, about_point=earth_c)
    axis_lbl = T("Axis", 24, th.accent2).next_to(axis.get_end(), UP, buff=0.1)
    spots = VGroup(*[Dot(earth_c + np.array([x, y, 0]), radius=0.13, color="#66BB6A")
                     for x, y in ((-0.8, 0.5), (0.7, 0.6), (0.9, -0.6), (-0.5, -0.8))])
    earth = VGroup(day, night, outline, spots)
    s.play(FadeIn(sun, scale=0.6), FadeIn(sun_lbl), run_time=0.6)
    s.play(LaggedStart(*[GrowArrow(a) for a in rays], lag_ratio=0.2), run_time=0.7)
    s.play(FadeIn(earth, scale=0.7), run_time=0.7)
    s.play(Create(axis), FadeIn(axis_lbl), run_time=0.6)
    if p.get("labels", True):
        dl = T("Day", 30, th.ink, weight=BOLD).move_to(earth_c + LEFT * 0.8 + DOWN * (R + 0.35))
        nl = T("Night", 30, th.ink, weight=BOLD).move_to(earth_c + RIGHT * 0.8 + DOWN * (R + 0.35))
        note = T("The Earth spins once a day: the side facing the Sun has day.", 26, th.muted)
        note.next_to(VGroup(dl, nl), DOWN, buff=0.35)
        fit_width(note, 12.5)
        s.play(FadeIn(dl), FadeIn(nl), run_time=0.5)
        s.play(FadeIn(note), run_time=0.5)
    if p.get("spin", True) and s.D - s.now > 1.5:
        s.play(Rotate(spots, angle=-PI, about_point=earth_c), run_time=min(4.0, s.D - s.now - 0.3),
               rate_func=lambda t: t)
