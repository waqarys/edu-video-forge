"""Chemistry templates: Bohr model, electron configuration, periodic-table snippet, equation balancing,
molecule/bond diagrams, pH scale, particle motion in states."""
from __future__ import annotations

import math

import numpy as np
from manim import (BOLD, DOWN, LEFT, ORIGIN, RIGHT, UP, Arrow, Circle, Create, Dot, Ellipse, FadeIn, FadeOut, Line,
                   Rectangle, RoundedRectangle, Square, SurroundingRectangle, Transform, VGroup, PI)

from .core import T, fit_width, template

ELEMENTS = {  # symbol: (name, atomic number) for the first 20 + common others
    "H": ("Hydrogen", 1), "He": ("Helium", 2), "Li": ("Lithium", 3), "Be": ("Beryllium", 4), "B": ("Boron", 5),
    "C": ("Carbon", 6), "N": ("Nitrogen", 7), "O": ("Oxygen", 8), "F": ("Fluorine", 9), "Ne": ("Neon", 10),
    "Na": ("Sodium", 11), "Mg": ("Magnesium", 12), "Al": ("Aluminium", 13), "Si": ("Silicon", 14),
    "P": ("Phosphorus", 15), "S": ("Sulphur", 16), "Cl": ("Chlorine", 17), "Ar": ("Argon", 18), "K": ("Potassium", 19),
    "Ca": ("Calcium", 20), "Fe": ("Iron", 26), "Cu": ("Copper", 29), "Zn": ("Zinc", 30),
}


def shells_for(z: int) -> list[int]:
    out, left = [], z
    for cap in (2, 8, 8, 18, 18, 32):
        if left <= 0:
            break
        # 3rd shell holds 8 for Z <= 20
        take = min(cap, left)
        out.append(take)
        left -= take
    return out


@template("chemistry.bohr_model", "chemistry", "Bohr model of an atom: nucleus (protons/neutrons) and electrons in shells, filled shell by shell.",
          {"title": "Atomic structure", "symbol": "Na", "protons": 11, "neutrons": 12, "shells": []})
def bohr_model(s, p):
    th = s.theme
    sym = p.get("symbol", "Na")
    z = int(p.get("protons") or ELEMENTS.get(sym, ("", 1))[1])
    shells = list(p.get("shells") or shells_for(z))
    c = s.content_center + LEFT * 1.5
    nucleus = Circle(0.55, fill_color=th.bad, fill_opacity=0.9, stroke_width=0).move_to(c)
    ntxt = T(f"{z}p\n{p.get('neutrons', '')}n" if p.get("neutrons") not in (None, "") else f"{z}p", 20, "#FFFFFF",
             weight=BOLD).move_to(c)
    s.play(FadeIn(nucleus, scale=0.5), FadeIn(ntxt), run_time=0.6)
    names = ["K", "L", "M", "N", "O", "P"]
    groups = []
    for i, cnt in enumerate(shells):
        r = 1.0 + i * 0.62
        ring = Circle(r, stroke_color=th.muted, stroke_width=2).move_to(c)
        els = VGroup(*[Dot(c + r * np.array([math.cos(PI / 2 + 2 * PI * k / cnt + i * 0.3),
                                             math.sin(PI / 2 + 2 * PI * k / cnt + i * 0.3), 0]),
                           radius=0.1, color=th.accent) for k in range(cnt)])
        groups.append(VGroup(ring, els))
    s.reveal_steps(groups, anim=FadeIn, start=1.0)
    info = VGroup(T(ELEMENTS.get(sym, (sym,))[0], 34, th.ink, weight=BOLD),
                  T(f"Symbol: {sym}", 28, th.muted),
                  T(f"Atomic number: {z}", 28, th.muted),
                  T("Configuration: " + ", ".join(str(x) for x in shells), 28, th.accent2))
    for i, cnt in enumerate(shells):
        info.add(T(f"{names[i]} shell: {cnt} e⁻", 24, th.muted))
    info.arrange(DOWN, buff=0.25, aligned_edge=LEFT).move_to([c[0] + 4.6, c[1], 0])
    fit_width(info, 4.2)
    s.play(FadeIn(info, shift=LEFT * 0.2), run_time=0.6)


@template("chemistry.electron_configuration", "chemistry", "Electron configuration written shell by shell (K, L, M) with orbital boxes for 1s 2s 2p.",
          {"title": "Electron configuration", "symbols": ["C", "O", "Na"]})
def electron_configuration(s, p):
    th = s.theme
    rows = VGroup()
    for i, sym in enumerate(p.get("symbols") or []):
        z = ELEMENTS.get(sym, (sym, 1))[1]
        sh = shells_for(z)
        boxes = VGroup()
        for j, cnt in enumerate(sh):
            b = RoundedRectangle(width=0.8, height=0.7, corner_radius=0.1, fill_color=th.palette[j % 6], fill_opacity=0.85,
                                 stroke_width=0)
            boxes.add(VGroup(b, T(str(cnt), 30, "#FFFFFF", weight=BOLD).move_to(b)))
        boxes.arrange(RIGHT, buff=0.15)
        name = T(f"{sym} ({z})", 32, th.ink, weight=BOLD)
        conf = T("  ".join(f"{n}{sup}" for n, sup in zip(("1s", "2s2p", "3s3p", "4s"),
                                                         ("²", "⁸" if z > 4 else "", "", "")))[:0] or
                 ", ".join(str(x) for x in sh), 28, th.accent2)
        rows.add(VGroup(name, boxes, conf).arrange(RIGHT, buff=0.6))
    rows.arrange(DOWN, buff=0.5, aligned_edge=LEFT)
    s.fit_area(rows)
    s.reveal_steps(rows, anim=FadeIn, start=0.6)


@template("chemistry.periodic_table", "chemistry", "Periodic-table snippet (first 20 elements or a chosen set) with groups/periods highlighted.",
          {"title": "Periodic table", "highlight": ["Na", "K"], "highlight_group": None, "highlight_period": None})
def periodic_table(s, p):
    th = s.theme
    layout = {  # symbol: (period, group)
        "H": (1, 1), "He": (1, 18),
        "Li": (2, 1), "Be": (2, 2), "B": (2, 13), "C": (2, 14), "N": (2, 15), "O": (2, 16), "F": (2, 17), "Ne": (2, 18),
        "Na": (3, 1), "Mg": (3, 2), "Al": (3, 13), "Si": (3, 14), "P": (3, 15), "S": (3, 16), "Cl": (3, 17), "Ar": (3, 18),
        "K": (4, 1), "Ca": (4, 2)}
    size, gap = 0.62, 0.05
    cells = {}
    grid = VGroup()
    hl = set(p.get("highlight") or [])
    for sym, (per, grp) in layout.items():
        x = (grp - 9.5) * (size + gap)
        y = (2.5 - per) * (size + gap)
        metal = grp <= 2 or sym in ("Al",)
        col = th.accent if sym in hl else (th.panel)
        sq = Square(size, fill_color=col, fill_opacity=1 if sym in hl else 0.9, stroke_color=th.line, stroke_width=1.5)
        t = T(sym, 22, (th.bg if th.dark else "#FFFFFF") if sym in hl else th.ink, weight=BOLD).move_to(sq)
        z = T(str(ELEMENTS[sym][1]), 11, th.muted if sym not in hl else t.color).move_to(sq).shift(UP * 0.2 + LEFT * 0.2)
        cell = VGroup(sq, t, z).move_to([x, y, 0])
        cells[sym] = cell
        grid.add(cell)
    heads = VGroup()
    for g in (1, 2, 13, 14, 15, 16, 17, 18):
        x = (g - 9.5) * (size + gap)
        heads.add(T(str(g), 14, th.muted).move_to([x, (2.5 - 0.3) * (size + gap), 0]))
    whole = VGroup(grid, heads)
    s.fit_area(whole)
    s.play(FadeIn(heads), FadeIn(grid, lag_ratio=0.03), run_time=1.2)
    marks = VGroup()
    if p.get("highlight_group"):
        g = int(p["highlight_group"])
        members = [cells[k] for k, (pp, gg) in layout.items() if gg == g]
        if members:
            marks.add(SurroundingRectangle(VGroup(*members), color=th.accent2, buff=0.04))
    if p.get("highlight_period"):
        per = int(p["highlight_period"])
        members = [cells[k] for k, (pp, gg) in layout.items() if pp == per]
        if members:
            marks.add(SurroundingRectangle(VGroup(*members), color=th.good, buff=0.04))
    if len(marks):
        s.play(Create(marks), run_time=0.7)


def _fmt_formula(f: str) -> str:
    sub = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
    return f.translate(sub)


def _equation(coefs, reactants, products):
    def side(cs, fs):
        return " + ".join((f"{c}" if c != 1 else "") + _fmt_formula(f) for c, f in zip(cs, fs))
    return side(coefs[:len(reactants)], reactants) + "  →  " + side(coefs[len(reactants):], products)


@template("chemistry.equation_balancing", "chemistry", "Balance a chemical equation step by step, showing atom counts on both sides.",
          {"title": "Balancing equations", "reactants": ["H2", "O2"], "products": ["H2O"],
           "steps": [{"coefs": [1, 1, 1], "note": "Count atoms: H 2 = 2, O 2 ≠ 1"},
                     {"coefs": [1, 1, 2], "note": "Put 2 before H2O: H 2 ≠ 4, O 2 = 2"},
                     {"coefs": [2, 1, 2], "note": "Put 2 before H2: H 4 = 4, O 2 = 2  ✓ balanced"}]})
def equation_balancing(s, p):
    th = s.theme
    R, P = list(p["reactants"]), list(p["products"])
    steps = list(p.get("steps") or [{"coefs": [1] * (len(R) + len(P)), "note": ""}])
    eq = T(_equation(steps[0]["coefs"], R, P), 60, th.ink).move_to(s.content_center + UP * 0.6)
    fit_width(eq, 12)
    note = T(steps[0].get("note", ""), 30, th.accent2).next_to(eq, DOWN, buff=0.8)
    fit_width(note, 12)
    s.play(FadeIn(eq), FadeIn(note), run_time=0.7)
    times = s.step_times(len(steps) - 1, start=1.6)
    for st, t in zip(steps[1:], times):
        s.goto(t)
        new = T(_equation(st["coefs"], R, P), 60, th.ink).move_to(eq)
        fit_width(new, 12)
        nn = T(st.get("note", ""), 30, th.accent2).move_to(note)
        fit_width(nn, 12)
        s.play(Transform(eq, new), Transform(note, nn), run_time=0.8)
        s.sfx("pop")
    if "balanced" in steps[-1].get("note", ""):
        s.play(eq.animate.set_color(th.good), run_time=0.4)


_ATOM_COLORS = {"H": "#E0E0E0", "O": "#E53935", "C": "#424242", "N": "#1E88E5", "Cl": "#43A047", "Na": "#8E24AA",
                "S": "#FDD835"}


@template("chemistry.molecule", "chemistry", "Molecule / bond diagram: atoms as coloured circles with single, double or triple bonds.",
          {"title": "Water molecule", "atoms": [{"el": "O", "x": 0, "y": 0}, {"el": "H", "x": -1.2, "y": -0.9},
                                                {"el": "H", "x": 1.2, "y": -0.9}],
           "bonds": [[0, 1, 1], [0, 2, 1]], "formula": "H2O", "bond_label": "covalent bonds"})
def molecule(s, p):
    th = s.theme
    atoms = list(p.get("atoms") or [])
    bonds = VGroup()
    for b in p.get("bonds") or []:
        i, j, order = b[0], b[1], (b[2] if len(b) > 2 else 1)
        a = np.array([atoms[i]["x"], atoms[i]["y"], 0.0])
        c = np.array([atoms[j]["x"], atoms[j]["y"], 0.0])
        d = c - a
        n = np.array([-d[1], d[0], 0.0]) / (np.linalg.norm(d) + 1e-9)
        offs = {1: [0], 2: [-0.07, 0.07], 3: [-0.12, 0, 0.12]}[int(order)]
        for o in offs:
            bonds.add(Line(a + n * o, c + n * o, stroke_color=th.ink, stroke_width=5))
    circles = VGroup()
    for a in atoms:
        el = a["el"]
        r = 0.38 if el == "H" else 0.55
        col = _ATOM_COLORS.get(el, th.accent)
        circ = Circle(r, fill_color=col, fill_opacity=1, stroke_color=th.ink, stroke_width=2).move_to([a["x"], a["y"], 0])
        circles.add(VGroup(circ, T(el, 30 if el != "H" else 24, "#111111" if el in ("H", "S") else "#FFFFFF",
                                   weight=BOLD).move_to(circ)))
    mol = VGroup(bonds, circles)
    s.fit_area(mol, h=s.content_height - 1.0)
    s.play(FadeIn(circles, lag_ratio=0.2), run_time=0.7)
    s.play(Create(bonds), run_time=0.8)
    if p.get("formula"):
        f = T(_fmt_formula(p["formula"]) + (f"   ({p['bond_label']})" if p.get("bond_label") else ""), 34, th.ink,
              weight=BOLD).to_edge(DOWN, buff=0.4)
        s.play(FadeIn(f), run_time=0.4)


@template("chemistry.ph_scale", "chemistry", "pH scale 0-14 coloured from acid to base with example substances.",
          {"title": "Acids, bases and the pH scale",
           "examples": {"1": "Stomach acid", "3": "Vinegar", "5": "Coffee", "7": "Pure water", "9": "Baking soda",
                        "11": "Soap", "13": "Bleach"}})
def ph_scale(s, p):
    th = s.theme
    cols = ["#D32F2F", "#E64A19", "#F57C00", "#FFA000", "#FBC02D", "#CDDC39", "#8BC34A", "#4CAF50", "#26A69A",
            "#00ACC1", "#039BE5", "#1E88E5", "#3949AB", "#5E35B1", "#8E24AA"]
    cells = VGroup()
    w = 0.82
    for i in range(15):
        r = Rectangle(width=w, height=0.8, fill_color=cols[i], fill_opacity=1, stroke_color=th.bg, stroke_width=1.5)
        cells.add(VGroup(r, T(str(i), 24, "#FFFFFF", weight=BOLD).move_to(r)))
    cells.arrange(RIGHT, buff=0)
    ex = p.get("examples") or {}
    labels = VGroup()
    for k, v in ex.items():
        i = int(k)
        up = i % 2 == 0
        t = T(v, 20, th.ink)
        x = cells[i].get_center()[0]
        y = cells.get_top()[1] + (0.9 if up else 0) + 0.0
        if up:
            t.move_to([x, cells.get_top()[1] + 0.75, 0])
            ln = Line([x, cells.get_top()[1], 0], [x, t.get_bottom()[1] - 0.05, 0], stroke_color=th.muted, stroke_width=2)
        else:
            t.move_to([x, cells.get_bottom()[1] - 0.75, 0])
            ln = Line([x, cells.get_bottom()[1], 0], [x, t.get_top()[1] + 0.05, 0], stroke_color=th.muted, stroke_width=2)
        labels.add(VGroup(ln, t))
    heads = VGroup(T("Acidic", 28, "#E64A19", weight=BOLD).next_to(cells, DOWN, buff=1.3).align_to(cells, LEFT),
                   T("Neutral", 28, th.ink, weight=BOLD).next_to(cells, DOWN, buff=1.3),
                   T("Basic", 28, "#5E35B1", weight=BOLD).next_to(cells, DOWN, buff=1.3).align_to(cells, RIGHT))
    grp = VGroup(cells, labels, heads)
    s.fit_area(grp)
    s.play(FadeIn(cells, lag_ratio=0.08), run_time=1.0)
    s.reveal_steps(labels, anim=FadeIn, start=1.4)
    s.play(FadeIn(heads), run_time=0.4)


@template("chemistry.particle_motion", "chemistry", "Particles in solid / liquid / gas with motion (vibrate, slide, fly).",
          {"title": "Particle motion", "state": "liquid", "seconds_motion": 3.0})
def particle_motion(s, p):
    th = s.theme
    state = p.get("state", "liquid")
    c = s.content_center
    box = Rectangle(width=7.0, height=4.2, stroke_color=th.ink, stroke_width=4).move_to(c)
    rng = np.random.default_rng(5)
    parts = VGroup()
    if state == "solid":
        homes = [c + np.array([-2.4 + i * 0.8, -1.4 + j * 0.8, 0]) for i in range(7) for j in range(4)]
    elif state == "liquid":
        homes = [c + np.array([rng.uniform(-3.2, 3.2), rng.uniform(-1.9, 0.2), 0]) for _ in range(26)]
    else:
        homes = [c + np.array([rng.uniform(-3.2, 3.2), rng.uniform(-1.9, 1.9), 0]) for _ in range(12)]
    for h in homes:
        parts.add(Dot(h, radius=0.18, color=th.accent))
    name = T({"solid": "Solid: particles vibrate in fixed positions", "liquid": "Liquid: particles slide past each other",
              "gas": "Gas: particles move freely and fast"}.get(state, state), 28, th.ink).to_edge(DOWN, buff=0.35)
    s.play(Create(box), FadeIn(parts), FadeIn(name), run_time=0.8)
    dur = min(float(p.get("seconds_motion", 3.0)), max(0.5, s.D - s.now - 0.3))
    from manim import ValueTracker
    tr = ValueTracker(0)
    homes_arr = [h.copy() for h in homes]
    vel = rng.uniform(-1, 1, size=(len(homes), 2))

    def upd(g):
        t = tr.get_value()
        for k, d in enumerate(g):
            h = homes_arr[k]
            if state == "solid":
                d.move_to(h + np.array([0.06 * math.sin(9 * t + k), 0.06 * math.cos(11 * t + k), 0]))
            else:
                amp = 0.25 if state == "liquid" else 1.0
                x = h[0] + amp * vel[k][0] * t * 2
                y = h[1] + amp * vel[k][1] * t * 2
                # bounce inside box
                def bounce(v, lo, hi):
                    span = hi - lo
                    v = (v - lo) % (2 * span)
                    return lo + (v if v < span else 2 * span - v)
                d.move_to([bounce(x, c[0] - 3.2, c[0] + 3.2), bounce(y, c[1] - 1.85, c[1] + 1.85), 0])
    parts.add_updater(upd)
    s.play(tr.animate.set_value(dur), run_time=dur, rate_func=lambda t: t)
    parts.clear_updaters()
