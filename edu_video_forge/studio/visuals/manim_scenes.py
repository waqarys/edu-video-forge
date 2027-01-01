"""Branded Manim scene templates. Run as:  python -m forge.visuals.manim_scenes params.json

Every template is timed to narration *beats* (one beat per narration line: start + duration relative to the scene),
so the same template re-times itself to TTS, your own read, or a camera take. Each scene also writes the
moments where something pops/types/whooshes (events.json) so the SFX layer lands exactly on the animation.
"""
from __future__ import annotations

import html
import json
import math
import sys
import textwrap
from pathlib import Path

import numpy as np
from manim import (BOLD, DOWN, LEFT, ORIGIN, RIGHT, UP, UL, UR, DL, DR, AnimationGroup, Arrow, Circle, Create,
                   CurvedArrow, Dot, FadeIn, FadeOut, Flash, GrowArrow, GrowFromCenter, ImageMobject, Indicate,
                   LaggedStart, Line, MarkupText, MathTex, Polygon, Rectangle, RoundedRectangle, Scene,
                   ShowIncreasingSubsets, Square, Succession, Text, Transform, VGroup, VMobject, Write, config,
                   rate_functions, smooth, there_and_back, AnimatedBoundary, Group, Circumscribe, ReplacementTransform,
                   Arc, AnnularSector, ValueTracker, always_redraw)

from . import theme as T

FW, FH = 14.222, 8.0


# ----------------------------------------------------------------------------------------------- helpers
def txt(s, size=32, color=T.TEXT, font=T.BODY, weight="NORMAL", **kw):
    return Text(str(s), font=font, font_size=size, color=color, weight=weight, **kw)


def wrap(s: str, width: int) -> str:
    return "\n".join(textwrap.wrap(str(s), width)) or str(s)


def panel(w, h, color=T.SURFACE, stroke=T.LINE, r=0.18, op=1.0):
    return RoundedRectangle(width=w, height=h, corner_radius=r, fill_color=color, fill_opacity=op,
                            stroke_color=stroke, stroke_width=1.5)


def window(w, h, title="", url=False):
    """macOS-style window chrome (code editor, terminal, browser). Windows chrome: win_window()."""
    body = panel(w, h, T.SURFACE)
    bar = RoundedRectangle(width=w, height=0.46, corner_radius=0.18, fill_color=T.ELEVATED, fill_opacity=1,
                           stroke_width=0).align_to(body, UP)
    bar_fix = Rectangle(width=w, height=0.2, fill_color=T.ELEVATED, fill_opacity=1, stroke_width=0).align_to(bar, DOWN)
    dots = VGroup(*[Circle(0.07, fill_color=c, fill_opacity=1, stroke_width=0) for c in (T.LINE, T.LINE, T.LINE)])
    dots.arrange(RIGHT, buff=0.12).move_to(bar).align_to(bar, LEFT).shift(RIGHT * 0.25)
    g = VGroup(body, bar, bar_fix, dots)
    if title:
        if url:
            pill = RoundedRectangle(width=min(w * 0.55, 6.5), height=0.3, corner_radius=0.15, fill_color=T.INK,
                                    fill_opacity=1, stroke_width=0).move_to(bar)
            g.add(pill, txt(title, 15, T.MUTED, T.MONO).move_to(pill))
        else:
            g.add(txt(title, 16, T.MUTED, T.MONO).move_to(bar))
    g.bar = bar
    return g


def code_lines(src: str, lang: str, size: float):
    """Syntax-highlighted code as one MarkupText per line, left-aligned by true monospace indent."""
    from pygments import lex
    from pygments.lexers import get_lexer_by_name, guess_lexer
    try:
        lexer = get_lexer_by_name(lang)
    except Exception:
        lexer = guess_lexer(src)
    src = src.expandtabs(4).rstrip("\n")
    rows, cur = [], []
    for tok, val in lex(src, lexer):
        parts = val.split("\n")
        for k, p in enumerate(parts):
            if k:
                rows.append(cur)
                cur = []
            if p:
                cur.append((T.code_color(tok), p))
    rows.append(cur)
    rows = rows[: len(src.split("\n"))]
    probe = Text("M" * 20, font=T.MONO, font_size=size)
    cw = probe.width / 20
    lh = Text("Ag|", font=T.MONO, font_size=size).height * 1.32
    out = []
    for i, row in enumerate(rows):
        line = "".join(p for _, p in row)
        if not line.strip():
            out.append(None)
            continue
        indent = len(line) - len(line.lstrip(" "))
        markup, eaten = "", 0
        for col, p in row:
            if eaten < indent:                      # drop the leading indent; we place it by column instead
                cut = min(len(p), indent - eaten)
                eaten += cut
                p = p[cut:]
                if not p:
                    continue
            markup += f'<span foreground="{col}">{html.escape(p, quote=False)}</span>'
        m = MarkupText(markup, font=T.MONO, font_size=size)
        m.indent = indent
        out.append(m)
    return out, cw, lh


class Base(Scene):
    header = True

    def __init__(self, p: dict, **kw):
        self.p = p
        self.D = float(p["duration"])
        self.pad = float(p.get("pad", 0))
        self.beats = p.get("beats") or [{"t": 0.3, "d": max(1.0, self.D - 0.6)}]
        self.data = p.get("data") or {}
        self.events: list[dict] = []
        super().__init__(**kw)

    # ---- timing
    @property
    def now(self) -> float:
        return self.renderer.time

    def goto(self, t: float):
        if t - self.now > 1e-3:
            self.wait(t - self.now)

    def beat_t(self, i: int) -> float:
        i = max(0, min(i, len(self.beats) - 1))
        return self.beats[i]["t"]

    def schedule(self, n: int, align: str = "end", start: float | None = None) -> list[float]:
        """Times for n visual steps. Enough beats -> steps sit on beats (last n, or first n); else spread evenly."""
        nb = len(self.beats)
        explicit = self.data.get("step_beats")
        if explicit and len(explicit) >= n:
            return [self.beat_t(b) for b in explicit[:n]]
        if n <= nb:
            idx = range(nb - n, nb) if align == "end" else range(n)
            return [self.beat_t(i) for i in idx]
        t0 = self.beats[0]["t"] if start is None else start
        t1 = self.D - 0.8
        return [t0 + k * (t1 - t0) / n for k in range(n)]

    def fit(self, want: float, until: float | None) -> float:
        if until is None:
            return want
        return max(0.12, min(want, until - self.now - 0.05))

    def sfx(self, kind: str, at: float | None = None, dur: float = 0.0):
        self.events.append({"t": round(self.now if at is None else at, 3), "type": kind, "d": round(dur, 3)})

    # ---- chrome
    def chrome(self):
        grid = VGroup()
        for x in np.arange(-7, 7.5, 1.0):
            grid.add(Line([x, -4, 0], [x, 4, 0], stroke_color=T.LINE, stroke_width=0.6, stroke_opacity=0.35))
        for y in np.arange(-4, 4.5, 1.0):
            grid.add(Line([-7.2, y, 0], [7.2, y, 0], stroke_color=T.LINE, stroke_width=0.6, stroke_opacity=0.35))
        self.add(grid)
        p0, p1 = self.p.get("progress", [0, 0])
        base = Line([-FW / 2, -FH / 2 + 0.03, 0], [FW / 2, -FH / 2 + 0.03, 0], stroke_color=T.LINE, stroke_width=5)
        D = max(self.D, 0.1)

        def bar():
            f = p0 + (p1 - p0) * min(1.0, self.now / D)
            x1 = -FW / 2 + FW * max(f, 0.001)
            return Line([-FW / 2, -FH / 2 + 0.03, 0], [x1, -FH / 2 + 0.03, 0], stroke_color=T.TEAL, stroke_width=5)
        self.add(base, always_redraw(bar))
        if self.header:
            kick = self.p.get("kicker") or ""
            sq = Square(0.16, fill_color=T.TEAL, fill_opacity=1, stroke_width=0)
            k = txt(kick.upper(), 17, T.MUTED, T.DISPLAY, weight=BOLD)
            hk = VGroup(sq, k).arrange(RIGHT, buff=0.18).to_corner(UL, buff=0.45)
            title = txt(self.p.get("title", ""), 44, T.TEXT, T.DISPLAY, weight=BOLD).next_to(hk, DOWN, buff=0.22).align_to(hk, LEFT)
            if title.width > FW - 1.2:
                title.scale_to_fit_width(FW - 1.2).align_to(hk, LEFT)
            rule = Line(title.get_corner(DL) + DOWN * 0.14, title.get_corner(DL) + DOWN * 0.14 + RIGHT * 1.2,
                        stroke_color=T.TEAL, stroke_width=4)
            self.add(hk)
            self.play(FadeIn(title, shift=RIGHT * 0.3), Create(rule), run_time=self.fit(0.5, self.beat_t(0) + 0.6))
            self.sfx("whoosh", 0.0)
            self.head = VGroup(hk, title, rule)
            self.top = rule.get_bottom()[1] - 0.25
        else:
            self.top = FH / 2 - 0.5

    def construct(self):
        self.chrome()
        self.body()
        self.goto(self.D + self.pad)
        Path(self.p["events_out"]).write_text(json.dumps(self.events), encoding="utf-8")

    def body(self):
        pass

    def callout(self, s: str, w: float = 10.5):
        bar = Rectangle(width=0.08, height=0.62, fill_color=T.TEAL, fill_opacity=1, stroke_width=0)
        t = txt(s, 26, T.TEXT, T.BODY)
        box = panel(max(w, t.width + 1.0), 0.86, T.ELEVATED, T.TEAL, 0.14)
        bar.move_to(box).align_to(box, LEFT).shift(RIGHT * 0.2)
        t.next_to(bar, RIGHT, buff=0.3)
        return VGroup(box, bar, t)


# ----------------------------------------------------------------------------------------------- templates
class TitleScene(Base):
    header = False

    def body(self):
        d = self.data
        logo = ImageMobject(str(T.WATERMARK)).scale_to_fit_height(1.9).move_to(UP * 1.95)
        ring = Circle(radius=1.15, stroke_color=T.TEAL, stroke_width=3, stroke_opacity=0.5).move_to(logo)
        kicker = txt((d.get("kicker") or self.p.get("kicker", "")).upper(), 22, T.TEAL, T.DISPLAY, weight=BOLD)
        title = txt(d.get("title") or self.p["title"], 92, T.TEXT, T.DISPLAY, weight=BOLD)
        if title.width > 12.5:
            title.scale_to_fit_width(12.5)
        sub = txt(d.get("subtitle", ""), 34, T.SOFT, T.BODY)
        if sub.width > 12:
            sub.scale_to_fit_width(12)
        kicker.move_to(UP * 0.55)
        title.next_to(kicker, DOWN, buff=0.3)
        rule = Line(LEFT * 2.2, RIGHT * 2.2, stroke_color=T.TEAL, stroke_width=5).next_to(title, DOWN, buff=0.3)
        sub.next_to(rule, DOWN, buff=0.32)
        nb = self.beat_t(1) if len(self.beats) > 1 else self.D * 0.5
        self.play(FadeIn(logo, scale=0.6), Create(ring), run_time=0.7)
        self.sfx("pop", 0.1)
        self.play(ring.animate.scale(1.25).set_stroke(opacity=0), run_time=0.5)
        self.play(Write(kicker), run_time=0.5)
        self.sfx("whoosh")
        words = title.submobjects
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.35) for c in words], lag_ratio=0.06), run_time=0.9)
        self.play(GrowFromCenter(rule), FadeIn(sub, shift=UP * 0.2), run_time=0.6)
        # lower third: presenter + handle
        self.goto(min(max(self.now + 0.3, nb - 0.2), self.D - 3.2))
        lt = self.lower_third()
        self.play(FadeIn(lt, shift=RIGHT * 0.6), run_time=0.45)
        self.sfx("pop")
        self.goto(min(self.now + 3.4, self.D - 0.5))
        self.play(FadeOut(lt, shift=LEFT * 0.4), run_time=0.35)

    def lower_third(self):
        ch = self.p.get("channel", {})
        name = txt(ch.get("presenter", ""), 28, T.TEXT, T.DISPLAY, weight=BOLD)
        handle = txt(f"{ch.get('name', 'The_Practical_Guide')}  ·  {ch.get('youtube_handle', '@The_Practical_Guide')}", 19, T.TEAL, T.MONO)
        g = VGroup(name, handle).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        box = panel(g.width + 0.9, g.height + 0.45, T.SURFACE, T.LINE, 0.12)
        bar = Rectangle(width=0.09, height=box.height, fill_color=T.TEAL, fill_opacity=1, stroke_width=0)
        bar.align_to(box, LEFT)
        g.move_to(box).align_to(box, LEFT).shift(RIGHT * 0.42)
        return VGroup(box, bar, g).to_corner(DL, buff=0.6).shift(UP * 0.15)


class AgendaScene(Base):
    def body(self):
        items = self.data.get("items") or []
        rows = VGroup()
        for i, it in enumerate(items, 1):
            num = VGroup(Circle(0.3, stroke_color=T.TEAL, stroke_width=3, fill_color=T.INK, fill_opacity=1),
                         txt(f"{i:02d}", 20, T.TEAL, T.MONO, weight=BOLD))
            num[1].move_to(num[0])
            label = txt(it, 32, T.TEXT)
            rows.add(VGroup(num, label).arrange(RIGHT, buff=0.4))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.42)
        rows.next_to([-FW / 2 + 1.2, self.top, 0], DOWN, aligned_edge=LEFT, buff=0.35)
        if rows.height > self.top + FH / 2 - 0.7:
            rows.scale_to_fit_height(self.top + FH / 2 - 0.7).align_to([-FW / 2 + 1.2, 0, 0], LEFT)
        hl = panel(FW - 2.0, rows[0].height + 0.28 if len(rows) else 1, T.ELEVATED, T.TEAL, 0.14, op=0.9)
        times = self.schedule(len(items), "end")
        shown = False
        for k, (r, t) in enumerate(zip(rows, times)):
            self.goto(t)
            nxt = times[k + 1] if k + 1 < len(times) else None
            anims = [FadeIn(r, shift=RIGHT * 0.4)]
            hl_target = hl.copy().move_to(r).align_to(r, LEFT).shift(LEFT * 0.25)
            if not shown:
                hl.become(hl_target)
                anims.append(FadeIn(hl))
                self.add_foreground_mobjects(*rows) if False else None
                shown = True
            else:
                anims.append(hl.animate.move_to(hl_target))
                anims.append(rows[k - 1][1].animate.set_color(T.SOFT))
            self.bring_to_back(hl)
            self.play(*anims, run_time=self.fit(0.55, nxt))
            self.bring_to_front(r)
            self.sfx("pop", t)
        self.bring_to_back(hl)


class ConceptScene(Base):
    def body(self):
        d = self.data
        right = d.get("diagram") or d.get("image")
        width = 6.4 if right else 12.4
        x0 = -FW / 2 + 0.9
        steps = []
        y = self.top - 0.25
        for b in d.get("bullets") or []:
            dot = Dot(radius=0.07, color=T.TEAL)
            t = txt(wrap(b, 34 if right else 62), 30, T.TEXT, line_spacing=0.9)
            g = VGroup(dot, t).arrange(RIGHT, buff=0.3, aligned_edge=UP)
            dot.shift(DOWN * 0.12)
            g.move_to([x0, y, 0], aligned_edge=UL)
            y -= g.height + 0.38
            steps.append(("bullet", g))
        if d.get("formula"):
            try:
                f = MathTex(d["formula"], color=T.TEXT, font_size=46)
            except Exception:       # no LaTeX on this machine -> plain text
                f = txt(d["formula"].replace("\\", ""), 32, T.TEXT, T.MONO)
            card = panel(min(width, max(f.width + 1, 4)), f.height + 0.6, T.SURFACE, T.LINE, 0.14)
            f.move_to(card)
            g = VGroup(card, f).move_to([x0, y - 0.1, 0], aligned_edge=UL)
            y -= g.height + 0.4
            steps.append(("formula", g))
        if d.get("callout"):
            c = self.callout(d["callout"], w=min(width, 11.5))
            if c.width > FW - 1.6:
                c.scale_to_fit_width(FW - 1.6)
            c.move_to([x0, max(y - 0.1, -FH / 2 + 0.6 + c.height), 0], aligned_edge=UL)
            steps.append(("callout", c))
        if isinstance(d.get("diagram"), list):
            nodes = VGroup()
            for s in d["diagram"]:
                t = txt(wrap(s, 18), 24, T.TEXT)
                b = panel(max(2.6, t.width + 0.6), t.height + 0.5, T.SURFACE, T.TEAL, 0.14)
                nodes.add(VGroup(b, t.move_to(b)))
            nodes.arrange(DOWN, buff=0.55).move_to([FW / 4 + 0.3, (self.top - FH / 2) / 2, 0])
            if nodes.height > self.top + FH / 2 - 0.6:
                nodes.scale_to_fit_height(self.top + FH / 2 - 0.6)
            for i, n in enumerate(nodes):
                arr = Arrow(nodes[i - 1].get_bottom(), n.get_top(), buff=0.08, color=T.TEAL, stroke_width=3) if i else None
                steps.append(("node", VGroup(arr, n) if arr else n))
        elif d.get("image") and Path(self.p["lesson_dir"], d["image"]).exists():
            im = ImageMobject(str(Path(self.p["lesson_dir"], d["image"])))
            im.scale_to_fit_width(6).move_to([FW / 4 + 0.2, (self.top - FH / 2) / 2, 0])
            steps.append(("image", im))
        times = self.schedule(len(steps), "start")
        for k, ((kind, m), t) in enumerate(zip(steps, times)):
            self.goto(t)
            nxt = times[k + 1] if k + 1 < len(times) else None
            if kind == "formula":
                self.play(FadeIn(m[0]), Write(m[1]), run_time=self.fit(1.0, nxt))
            elif kind == "callout":
                self.play(FadeIn(m, shift=UP * 0.2), run_time=self.fit(0.5, nxt))
                self.play(Circumscribe(m, color=T.TEAL, buff=0.06), run_time=self.fit(0.8, nxt))
            else:
                self.play(FadeIn(m, shift=RIGHT * 0.3), run_time=self.fit(0.5, nxt))
            self.sfx("pop", t)


# ---------------------------------------------------------------------------- DSA visualisations
def cell(v, s=1.0, color=T.SURFACE):
    sq = Square(s, fill_color=color, fill_opacity=1, stroke_color=T.LINE, stroke_width=2.5)
    return VGroup(sq, txt(v, 34 * s, T.TEXT, T.MONO, weight=BOLD).move_to(sq))


class DSAScene(Base):
    def body(self):
        d = self.data
        kind = d.get("structure", "array")
        steps = d.get("steps") or generate_steps(d)
        getattr(self, f"_{kind}")(d, steps)

    def note_box(self):
        self.note = VMobject()
        self.add(self.note)

    def set_note(self, s):
        new = txt(wrap(s, 70), 26, T.SOFT, T.BODY).move_to([0, -FH / 2 + 0.75, 0])
        anim = Transform(self.note, new) if len(self.note.submobjects) else FadeIn(new)
        if not len(self.note.submobjects):
            self.note = new
        return anim

    # ---------------- array (+ hashmap / variables panel)
    def _array(self, d, steps):
        arr = d.get("array", [])
        s = min(1.15, 8.0 / max(1, len(arr)))
        cells = VGroup(*[cell(v, s) for v in arr]).arrange(RIGHT, buff=0)
        cells.move_to([-2.2 if d.get("algorithm") or any("map_put" in st for st in steps) else 0, 0.35, 0])
        idx = VGroup(*[txt(i, 20, T.MUTED, T.MONO).next_to(c, DOWN, buff=0.14) for i, c in enumerate(cells)])
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.3) for c in cells], lag_ratio=0.1), FadeIn(idx),
                  run_time=self.fit(0.9, self.beat_t(1)))
        self.sfx("pop")
        ptrs, mp_rows, vars_ = {}, {}, {}
        side_x = cells.get_right()[0] + 1.0
        mp_title = txt(d.get("map_title", "seen  (value → index)"), 22, T.TEAL, T.MONO)
        mp_title.move_to([side_x, cells.get_top()[1] + 0.6, 0], aligned_edge=LEFT)
        mp_box = panel(3.6, 2.6, T.SURFACE, T.LINE, 0.12).next_to(mp_title, DOWN, buff=0.12, aligned_edge=LEFT)
        var_panel = VGroup()
        self.note = VGroup()
        times = self.schedule(len(steps), "end")
        map_shown = False
        for k, (st, t) in enumerate(zip(steps, times)):
            self.goto(t)
            nxt = times[k + 1] if k + 1 < len(times) else None
            anims = []
            if ("map_put" in st or st.get("show_map")) and not map_shown:
                anims += [FadeIn(mp_title), FadeIn(mp_box)]
                map_shown = True
            for name, i in (st.get("pointer") or {}).items():
                tgt = cells[i].get_top() + UP * 0.08
                if name not in ptrs:
                    a = Arrow(tgt + UP * 0.9, tgt, buff=0, color=T.TEAL, stroke_width=5, max_tip_length_to_length_ratio=0.3)
                    lab = txt(name, 24, T.TEAL, T.MONO, weight=BOLD).next_to(a, UP, buff=0.08)
                    ptrs[name] = VGroup(a, lab)
                    anims.append(FadeIn(ptrs[name], shift=DOWN * 0.3))
                else:
                    anims.append(ptrs[name].animate.move_to(tgt + UP * (ptrs[name].height / 2)))
            for i in st.get("highlight") or []:
                anims.append(cells[i][0].animate.set_stroke(T.TEAL, 5))
            for i in st.get("unhighlight") or []:
                anims.append(cells[i][0].animate.set_stroke(T.LINE, 2.5))
            if "swap" in st:
                i, j = st["swap"]
                anims.append(cells[i][1].animate.move_to(cells[j][0]))
                anims.append(cells[j][1].animate.move_to(cells[i][0]))
                cells[i].submobjects[1], cells[j].submobjects[1] = cells[j][1], cells[i][1]
            for i, v in (st.get("set") or {}).items():
                i = int(i)
                anims.append(Transform(cells[i][1], txt(v, 34 * s, T.TEXT, T.MONO, weight=BOLD).move_to(cells[i][0])))
            if st.get("vars"):
                vars_.update(st["vars"])
                new = VGroup(*[txt(f"{a} = {b}", 26, T.TEXT, T.MONO) for a, b in vars_.items()]).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
                new.next_to(cells, DOWN, buff=0.9).align_to(cells, LEFT)
                anims.append(Transform(var_panel, new) if len(var_panel) else FadeIn(new))
                if not len(var_panel):
                    var_panel = new
            if "map_put" in st:
                kk, vv = st["map_put"]
                row = VGroup(txt(kk, 26, T.TEXT, T.MONO), txt("→", 26, T.MUTED, T.MONO), txt(vv, 26, T.TEAL, T.MONO)).arrange(RIGHT, buff=0.3)
                row.move_to(mp_box.get_corner(UL) + RIGHT * 0.35 + DOWN * (0.45 + 0.5 * len(mp_rows)), aligned_edge=LEFT)
                mp_rows[str(kk)] = row
                anims.append(FadeIn(row, shift=LEFT * 0.3))
            if st.get("note"):
                new = txt(wrap(st["note"], 70), 26, T.SOFT, T.BODY).move_to([0, -FH / 2 + 0.8, 0])
                anims.append(Transform(self.note, new) if len(self.note) else FadeIn(new))
                if not len(self.note):
                    self.note = new
            if anims:
                self.play(*anims, run_time=self.fit(0.6, nxt))
                self.sfx("pop", t)
            if "map_hit" in st and str(st["map_hit"]) in mp_rows:
                self.play(Indicate(mp_rows[str(st["map_hit"])], color=T.TEAL, scale_factor=1.25), run_time=self.fit(0.7, nxt))
            if "found" in st:
                self.play(*[c[0].animate.set_fill(T.TEAL, 1).set_stroke(T.TEAL_BRIGHT, 5) for i, c in enumerate(cells) if i in st["found"]],
                          *[c[1].animate.set_color(T.INK) for i, c in enumerate(cells) if i in st["found"]],
                          run_time=self.fit(0.5, nxt))
                self.play(*[Flash(cells[i], color=T.TEAL_BRIGHT, line_length=0.3, flash_radius=0.8 * s) for i in st["found"]],
                          run_time=self.fit(0.6, nxt))
                self.sfx("ding")

    # ---------------- linked list
    def _linked_list(self, d, steps):
        vals = d.get("list", [])
        nodes = VGroup()
        for v in vals:
            b = RoundedRectangle(width=1.2, height=0.85, corner_radius=0.14, fill_color=T.SURFACE, fill_opacity=1,
                                 stroke_color=T.LINE, stroke_width=2.5)
            nodes.add(VGroup(b, txt(v, 30, T.TEXT, T.MONO, weight=BOLD).move_to(b)))
        nodes.arrange(RIGHT, buff=0.9).move_to(UP * 0.3)
        if nodes.width > FW - 1.5:
            nodes.scale_to_fit_width(FW - 1.5)
        links = {i: Arrow(nodes[i].get_right(), nodes[i + 1].get_left(), buff=0.06, color=T.SOFT, stroke_width=3)
                 for i in range(len(nodes) - 1)}
        null = txt("null", 22, T.MUTED, T.MONO).next_to(nodes[-1], RIGHT, buff=0.5) if len(nodes) else VMobject()
        self.play(LaggedStart(*[FadeIn(n, shift=UP * 0.3) for n in nodes], lag_ratio=0.12), *[GrowArrow(a) for a in links.values()],
                  FadeIn(null), run_time=self.fit(1.0, self.beat_t(1)))
        self._generic_steps(steps, nodes, links)

    def _generic_steps(self, steps, nodes, links=None, edge_of=None):
        ptrs, self.note = {}, VGroup()
        times = self.schedule(len(steps), "end")
        for k, (st, t) in enumerate(zip(steps, times)):
            self.goto(t)
            nxt = times[k + 1] if k + 1 < len(times) else None
            anims = []
            for name, i in (st.get("pointer") or {}).items():
                tgt = nodes[i].get_top() + UP * 0.08
                if name not in ptrs:
                    a = Arrow(tgt + UP * 0.8, tgt, buff=0, color=T.TEAL, stroke_width=5)
                    ptrs[name] = VGroup(a, txt(name, 22, T.TEAL, T.MONO, weight=BOLD).next_to(a, UP, buff=0.06))
                    anims.append(FadeIn(ptrs[name], shift=DOWN * 0.3))
                else:
                    anims.append(ptrs[name].animate.move_to(tgt + UP * ptrs[name].height / 2))
            for i in st.get("highlight") or st.get("visit") or []:
                anims.append(nodes[i][0].animate.set_stroke(T.TEAL, 5).set_fill(T.ELEVATED, 1))
            for i in st.get("done") or []:
                anims.append(nodes[i][0].animate.set_fill(T.TEAL, 1))
                anims.append(nodes[i][1].animate.set_color(T.INK))
            for i, v in (st.get("set") or {}).items():
                i = int(i)
                anims.append(Transform(nodes[i][1], txt(v, 28, T.TEXT, T.MONO, weight=BOLD).move_to(nodes[i][0])))
            if links is not None and "relink" in st:
                i, j = st["relink"]
                old = links.pop(i, None)
                if old is not None:
                    anims.append(FadeOut(old))
                if j is not None:
                    links[i] = CurvedArrow(nodes[i].get_bottom(), nodes[j].get_bottom(), color=T.TEAL, angle=-1.2 if j > i else 1.2)
                    anims.append(Create(links[i]))
            if edge_of is not None:
                for e in st.get("edge") or []:
                    ln = edge_of(tuple(e))
                    if ln is not None:
                        anims.append(ln.animate.set_stroke(T.TEAL, 6))
            if st.get("queue") is not None:
                q = VGroup(txt(st.get("queue_label", "queue"), 20, T.MUTED, T.MONO),
                           *[cell(v, 0.6) for v in st["queue"]]).arrange(RIGHT, buff=0.08).to_corner(DR, buff=0.9).shift(UP * 0.5)
                anims.append(Transform(self._q, q) if hasattr(self, "_q") else FadeIn(q))
                if not hasattr(self, "_q"):
                    self._q = q
            if st.get("note"):
                new = txt(wrap(st["note"], 70), 26, T.SOFT, T.BODY).move_to([0, -FH / 2 + 0.8, 0])
                anims.append(Transform(self.note, new) if len(self.note) else FadeIn(new))
                if not len(self.note):
                    self.note = new
            if anims:
                self.play(*anims, run_time=self.fit(0.6, nxt))
                self.sfx("pop", t)
            if "found" in st:
                i = st["found"]
                for j in (i if isinstance(i, list) else [i]):
                    self.play(Flash(nodes[j], color=T.TEAL_BRIGHT), run_time=self.fit(0.6, nxt))
                self.sfx("ding")

    # ---------------- binary tree (level order with nulls)
    def _tree(self, d, steps):
        vals = d.get("tree", [])
        depth = max(1, math.ceil(math.log2(len(vals) + 1)))
        top = self.top - 0.5
        lvl_h = min(1.25, (top + FH / 2 - 1.6) / max(1, depth - 1)) if depth > 1 else 1
        nodes, pos = VGroup(), {}
        node_at = {}
        for i, v in enumerate(vals):
            if v is None:
                continue
            lvl = int(math.log2(i + 1))
            k = i - (2 ** lvl - 1)
            span = FW - 2.0
            x = -span / 2 + span * (k + 0.5) / 2 ** lvl
            pos[i] = np.array([x, top - lvl * lvl_h, 0])
            c = Circle(0.38, fill_color=T.SURFACE, fill_opacity=1, stroke_color=T.LINE, stroke_width=2.5).move_to(pos[i])
            n = VGroup(c, txt(v, 26, T.TEXT, T.MONO, weight=BOLD).move_to(c))
            node_at[i] = n
            nodes.add(n)
        edges = VGroup(*[Line(pos[(i - 1) // 2], pos[i], stroke_color=T.LINE, stroke_width=3, buff=0.38)
                         for i in pos if i and (i - 1) // 2 in pos])
        self.play(Create(edges), LaggedStart(*[FadeIn(n, scale=0.7) for n in nodes], lag_ratio=0.08),
                  run_time=self.fit(1.2, self.beat_t(1)))
        idx_nodes = [node_at.get(i) for i in range(len(vals))]
        self._generic_steps(steps, idx_nodes)

    # ---------------- graph
    def _graph(self, d, steps):
        names = [str(n) for n in d.get("nodes", [])]
        edges = [tuple(map(str, e)) for e in d.get("edges", [])]
        lay = d.get("layout") or {}
        nodes, pos = VGroup(), {}
        cy = (self.top - FH / 2) / 2 + 0.3
        auto = layered_layout(names, edges, str(d.get("start", names[0] if names else "")), x_span=8.5,
                              y_top=self.top - 0.6, y_bot=-FH / 2 + 1.6, x_off=-1.6)
        for k, n in enumerate(names):
            xy = lay.get(n) or auto[n]
            pos[n] = np.array([xy[0], xy[1], 0.0])
            c = Circle(0.4, fill_color=T.SURFACE, fill_opacity=1, stroke_color=T.LINE, stroke_width=2.5).move_to(pos[n])
            nodes.add(VGroup(c, txt(n, 26, T.TEXT, T.MONO, weight=BOLD).move_to(c)))
        lines = {}
        for a, b in edges:
            lines[(a, b)] = Line(pos[a], pos[b], stroke_color=T.LINE, stroke_width=3, buff=0.4)
        self.play(*[Create(l) for l in lines.values()], LaggedStart(*[FadeIn(n, scale=0.7) for n in nodes], lag_ratio=0.08),
                  run_time=self.fit(1.2, self.beat_t(1)))
        ix = {n: i for i, n in enumerate(names)}
        st2 = []
        for st in steps:   # accept node names in steps
            st = dict(st)
            for key in ("visit", "done", "highlight"):
                if key in st:
                    st[key] = [ix[str(v)] for v in st[key]]
            st2.append(st)
        self._generic_steps(st2, nodes, edge_of=lambda e: lines.get((str(e[0]), str(e[1]))) or lines.get((str(e[1]), str(e[0]))))

    # ---------------- DP table
    def _dp_table(self, d, steps):
        rows, cols = d.get("rows", []), d.get("cols", [])
        R, C = max(1, len(rows)), max(1, len(cols))
        s = min(0.85, (FW - 3) / (C + 1), (self.top + FH / 2 - 1.8) / (R + 1))
        grid = VGroup()
        cells_ = {}
        for r in range(R):
            for c in range(C):
                sq = Square(s, fill_color=T.SURFACE, fill_opacity=1, stroke_color=T.LINE, stroke_width=2)
                sq.move_to([c * s, -r * s, 0])
                cells_[(r, c)] = VGroup(sq)
                grid.add(cells_[(r, c)])
        hdr_c = VGroup(*[txt(v, 22, T.TEAL, T.MONO).move_to([c * s, s, 0]) for c, v in enumerate(cols)])
        hdr_r = VGroup(*[txt(v, 22, T.TEAL, T.MONO).move_to([-s, -r * s, 0]) for r, v in enumerate(rows)])
        allg = VGroup(grid, hdr_c, hdr_r).move_to([0, (self.top - FH / 2) / 2 + 0.25, 0])
        self.play(FadeIn(grid, lag_ratio=0.02), FadeIn(hdr_c), FadeIn(hdr_r), run_time=self.fit(1.0, self.beat_t(1)))
        self.note = VGroup()
        times = self.schedule(len(steps), "end")
        for k, (st, t) in enumerate(zip(steps, times)):
            self.goto(t)
            nxt = times[k + 1] if k + 1 < len(times) else None
            anims, fills = [], st.get("fill") or []
            if fills and isinstance(fills[0], (int, float)):
                fills = [fills]
            for r, c, v in fills:
                g = cells_[(r, c)]
                val = txt(v, 24 * s / 0.85, T.TEXT, T.MONO, weight=BOLD).move_to(g[0])
                anims += [g[0].animate.set_fill(T.ELEVATED, 1).set_stroke(T.TEAL, 3), FadeIn(val, scale=0.6)]
                g.add(val)
            for r, c in st.get("highlight") or []:
                anims.append(Indicate(cells_[(r, c)], color=T.TEAL))
            if st.get("note"):
                new = txt(wrap(st["note"], 70), 26, T.SOFT, T.BODY).move_to([0, -FH / 2 + 0.8, 0])
                anims.append(Transform(self.note, new) if len(self.note) else FadeIn(new))
                if not len(self.note):
                    self.note = new
            if anims:
                self.play(*anims, run_time=self.fit(0.6, nxt))
                self.sfx("pop", t)


def layered_layout(names, edges, start, x_span, y_top, y_bot, x_off=0.0) -> dict:
    """BFS levels from `start` as rows -> few crossings for tree-like graphs; unreachable nodes go last."""
    adj = {n: [] for n in names}
    for a, b in edges:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    level, order = {start: 0} if start in adj else {}, [start] if start in adj else []
    for u in order:
        for v in adj[u]:
            if v not in level:
                level[v] = level[u] + 1
                order.append(v)
    mx = max(level.values(), default=0)
    for n in names:
        if n not in level:
            mx += 1
            level[n] = mx
    rows: dict = {}
    for n in order + [n for n in names if n not in order]:
        rows.setdefault(level[n], []).append(n)
    nl = max(rows) + 1 if rows else 1
    out = {}
    for lv, ns in rows.items():
        y = y_top - (y_top - y_bot) * (lv / max(1, nl - 1)) if nl > 1 else (y_top + y_bot) / 2
        for k, n in enumerate(ns):
            out[n] = (x_off - x_span / 2 + x_span * (k + 0.5) / len(ns), y)
    return out


def generate_steps(d: dict) -> list[dict]:
    """Built-in step generators so a lesson can just say `algorithm: two_sum_hashmap` / `bfs` / `fib_dp`."""
    algo = d.get("algorithm")
    if algo == "two_sum_hashmap":
        nums, target = d["array"], d["target"]
        steps, seen = [{"note": f"target = {target}.  Walk once; remember value → index.", "show_map": True}], {}
        for i, v in enumerate(nums):
            need = target - v
            if need in seen:
                steps.append({"pointer": {"i": i}, "highlight": [i], "vars": {"i": i, "need": f"{target} - {v} = {need}"},
                              "map_hit": need, "note": f"need {need} is already in the map at index {seen[need]}!"})
                steps.append({"found": [seen[need], i], "note": f"answer = [{seen[need]}, {i}]  ·  one pass, O(n)"})
                return steps
            steps.append({"pointer": {"i": i}, "highlight": [i], "unhighlight": [i - 1] if i else [],
                          "vars": {"i": i, "need": f"{target} - {v} = {need}"}, "map_put": [v, i],
                          "note": f"need {need} is not in the map → store {v} → {i}"})
            seen[v] = i
        return steps
    if algo == "bfs":
        adj: dict = {}
        for a, b in d.get("edges", []):
            adj.setdefault(str(a), []).append(str(b))
            adj.setdefault(str(b), []).append(str(a))
        start = str(d.get("start", d["nodes"][0]))
        q, seen, steps = [start], {start}, [{"visit": [start], "queue": [start], "note": f"start at {start}"}]
        while q:
            u = q.pop(0)
            new = [v for v in adj.get(u, []) if v not in seen]
            for v in new:
                seen.add(v)
                q.append(v)
            steps.append({"done": [u], "visit": new, "edge": [[u, v] for v in new], "queue": list(q),
                          "note": f"pop {u}; enqueue {', '.join(new) or 'nothing new'}"})
        return steps
    if algo == "fib_dp":
        n = int(d.get("n", 8))
        f = [0, 1]
        for i in range(2, n + 1):
            f.append(f[-1] + f[-2])
        return [{"fill": [[0, i, f[i]]], "note": f"dp[{i}] = " + ("base case" if i < 2 else f"dp[{i-1}] + dp[{i-2}] = {f[i]}")}
                for i in range(n + 1)]
    return []


# ---------------------------------------------------------------------------- code + run scenes
class CodeScene(Base):
    MAX_LINES = 17

    def body(self):
        d = self.data
        src = self.p["code"]["text"]
        lang = self.p["code"].get("lang", "java")
        win_w, win_h = FW - 1.2, self.top + FH / 2 - 0.45
        win = window(win_w, win_h, self.p["code"].get("name", ""))
        win.move_to([0, (self.top - FH / 2) / 2 + 0.1, 0])
        n_total = len(src.rstrip("\n").split("\n"))
        maxl = min(self.MAX_LINES, n_total)
        size = 22 if maxl > 14 else 26
        lines, cw, lh = code_lines(src, lang, size)
        area_top = win.bar.get_bottom()[1] - 0.25
        gutter_x = win.get_left()[0] + 0.35
        x0 = gutter_x + 0.75
        maxl = min(maxl, int((area_top - win.get_bottom()[1] - 0.2) / lh))
        nums, slots = [], []
        for i in range(n_total):
            y = area_top - (i + 0.5) * lh
            nums.append(txt(i + 1, size * 0.8, T.DIM, T.MONO).move_to([gutter_x + 0.25, y, 0], aligned_edge=RIGHT))
            m = lines[i] if i < len(lines) else None
            if m is not None:
                m.move_to([x0 + m.indent * cw, y, 0], aligned_edge=LEFT)
            slots.append(m)
        body = VGroup(*[n for n in nums], *[m for m in slots if m is not None])
        self.play(FadeIn(win, shift=UP * 0.3), run_time=0.5)
        self.sfx("whoosh")
        focus = [f if isinstance(f, dict) else {"lines": f} for f in (d.get("focus") or [])]
        w0 = 0
        if focus:
            a = focus[0]["lines"][0]
            w0 = max(0, min(a - 2, n_total - maxl))
        self.window_shift(nums, slots, w0, lh, maxl, instant=True)
        visible = [i for i in range(w0, min(n_total, w0 + maxl))]
        # typing pass (beat 0) — speed set by the beat length
        t_end = self.beat_t(1) if len(self.beats) > 1 else self.D * 0.6
        typing = [slots[i] for i in visible if slots[i] is not None]
        nchar = sum(len(m.submobjects) for m in typing) or 1
        budget = max(1.0, min(nchar / 38.0, (t_end - self.now) * 0.9))
        self.add(*[nums[i] for i in visible])
        self.sfx("typing", dur=budget)
        self.play(Succession(*[ShowIncreasingSubsets(m, run_time=budget * len(m.submobjects) / nchar) for m in typing]),
                  rate_func=rate_functions.linear, run_time=budget)
        cursor = Rectangle(width=cw * 0.9, height=lh * 0.8, fill_color=T.TEAL, fill_opacity=0.9, stroke_width=0)
        if typing:
            cursor.next_to(typing[-1], RIGHT, buff=0.04)
            self.add(cursor)
        hl = Rectangle(width=win_w - 0.5, height=lh, fill_color=T.TEAL, fill_opacity=0.16, stroke_width=0)
        hl_bar = Rectangle(width=0.06, height=lh, fill_color=T.TEAL, fill_opacity=1, stroke_width=0)
        self.cur_w0 = w0
        times = self.schedule(len(focus), "end") if focus else []
        note = VGroup()
        for k, (f, t) in enumerate(zip(focus, times)):
            if k == 0 and t < self.now:
                t = self.now
            self.goto(t)
            nxt = times[k + 1] if k + 1 < len(times) else None
            a, b = f["lines"][0] - 1, f["lines"][-1] - 1
            if b - a + 1 <= maxl and (a < self.cur_w0 or b >= self.cur_w0 + maxl):
                nw = max(0, min(a - 1, n_total - maxl))
                self.window_shift(nums, slots, nw, lh, maxl, cursor=cursor)
            shift = (self.cur_w0) * lh
            ya = area_top - (a + 0.5) * lh + shift
            yb = area_top - (b + 0.5) * lh + shift
            hgt = (b - a + 1) * lh
            new_hl = hl.copy().stretch_to_fit_height(hgt).move_to([win.get_center()[0], (ya + yb) / 2, 0])
            new_bar = hl_bar.copy().stretch_to_fit_height(hgt).move_to([win.get_left()[0] + 0.12, (ya + yb) / 2, 0])
            anims = []
            if k == 0:
                anims += [FadeIn(new_hl), FadeIn(new_bar), FadeOut(cursor)]
                hl, hl_bar = new_hl, new_bar
                self.add(hl, hl_bar)
            else:
                anims += [Transform(hl, new_hl), Transform(hl_bar, new_bar)]
            for i, m in enumerate(slots):
                if m is None or not (self.cur_w0 <= i < self.cur_w0 + maxl):
                    continue
                anims.append(m.animate.set_opacity(1.0 if a <= i <= b else 0.38))
            if f.get("note"):
                nn = self.callout(f["note"], 6).scale(0.8).to_corner(DR, buff=0.6).shift(UP * 0.1)
                anims.append(Transform(note, nn) if len(note) else FadeIn(nn, shift=LEFT * 0.3))
                if not len(note):
                    note = nn
            self.bring_to_back(hl)
            self.play(*anims, run_time=self.fit(0.5, nxt))
            self.sfx("tick", t)
        if focus and len(self.beats) >= len(focus):  # last beat: bring the full window back
            pass

    def window_shift(self, nums, slots, nw, lh, maxl, instant=False, cursor=None):
        cur = getattr(self, "cur_w0", 0)
        dy = (nw - cur) * lh
        anims = []
        for i, (n, m) in enumerate(zip(nums, slots)):
            vis = nw <= i < nw + maxl
            for mob in (n, m):
                if mob is None:
                    continue
                if instant:
                    mob.shift(UP * dy)
                    mob.set_opacity(1 if vis else 0)
                else:
                    anims.append(mob.animate.shift(UP * dy).set_opacity(1 if vis else 0))
        if not instant:
            for i, (n, m) in enumerate(zip(nums, slots)):   # make sure newly visible lines are on screen
                for mob in (n, m):
                    if mob is not None and mob not in self.mobjects:
                        self.add(mob)
            self.play(*anims, run_time=0.45)
        self.cur_w0 = nw


def win_window(w, h, title="", tabs: list[str] | None = None):
    """Windows 11-style window chrome: title (or Windows Terminal tab strip) left, minimise / maximise / close right."""
    body = panel(w, h, T.SURFACE, r=0.12)
    bar = RoundedRectangle(width=w, height=0.5, corner_radius=0.12, fill_color=T.INK_DEEP, fill_opacity=1,
                           stroke_width=0).align_to(body, UP)
    bar_fix = Rectangle(width=w, height=0.2, fill_color=T.INK_DEEP, fill_opacity=1, stroke_width=0).align_to(bar, DOWN)
    g = VGroup(body, bar, bar_fix)
    ctr = VGroup(*[txt(c, 16, T.MUTED, T.BODY) for c in ("—", "☐", "✕")]).arrange(RIGHT, buff=0.42)
    ctr.move_to(bar).align_to(bar, RIGHT).shift(LEFT * 0.3)
    g.add(ctr)
    if tabs:
        x = bar.get_left()[0] + 0.18
        for i, name in enumerate(tabs):
            lab = txt(name, 15, T.TEXT if i == 0 else T.MUTED, T.BODY)
            icon = RoundedRectangle(width=0.2, height=0.16, corner_radius=0.03, fill_color=T.TEAL if i == 0 else T.LINE,
                                    fill_opacity=1, stroke_width=0)
            close = txt("✕", 11, T.MUTED, T.BODY)
            row = VGroup(icon, lab, close).arrange(RIGHT, buff=0.16)
            tab = RoundedRectangle(width=row.width + 0.5, height=0.4, corner_radius=0.08,
                                   fill_color=T.SURFACE if i == 0 else T.INK_DEEP, fill_opacity=1, stroke_width=0)
            tab.move_to([x + tab.width / 2, bar.get_center()[1] - 0.04, 0])
            row.move_to(tab)
            g.add(tab, row)
            x += tab.width + 0.06
        plus = txt("+   ⌄", 16, T.MUTED, T.BODY).move_to([x + 0.45, bar.get_center()[1], 0])
        g.add(plus)
    elif title:
        g.add(txt(title, 15, T.SOFT, T.BODY).move_to(bar).align_to(bar, LEFT).shift(RIGHT * 0.3))
    g.bar = bar
    return g


def terminal_look(p: dict, cwd: str) -> dict:
    """Prompt / title / chrome for the chosen shell style (bash, zsh, powershell, wt = Windows Terminal, cmd)."""
    t = p.get("terminal") or {}
    style = t.get("style", "bash")
    user, host = t.get("user", "you"), t.get("host", "laptop")
    lesson = p.get("lesson_id", "lesson")
    sub = (Path(cwd).name or "")
    folder = f"{lesson}/{sub}" if sub else lesson
    if style in ("powershell", "wt"):
        path = "C:\\Users\\" + user + "\\" + folder.replace("/", "\\")
        return {"style": style, "windows": True, "prompt": f"PS {path}>", "title": "Windows PowerShell",
                "tabs": ["PowerShell"] if style == "wt" else None, "prompt_color": T.SOFT, "cmd_color": T.TEXT}
    if style == "cmd":
        path = "C:\\Users\\" + user + "\\" + folder.replace("/", "\\")
        return {"style": style, "windows": True, "prompt": f"{path}>", "title": "Command Prompt", "tabs": None,
                "prompt_color": T.SOFT, "cmd_color": T.TEXT}
    if style == "zsh":
        return {"style": style, "windows": False, "prompt": f"{user}@{host} {sub or '~'} %", "title": f"zsh — ~/{folder}",
                "tabs": None, "prompt_color": T.TEAL, "cmd_color": T.TEXT}
    return {"style": "bash", "windows": False, "prompt": f"{user}@{host}:~/{folder}$", "title": f"{user}@{host}: ~/{folder}",
            "tabs": None, "prompt_color": T.TEAL, "cmd_color": T.TEXT}


class TerminalScene(Base):
    def body(self):
        runs = self.p.get("exec", {}).get("commands") or []
        cwd = self.data.get("cwd", "code")
        look = terminal_look(self.p, cwd)
        win_w, win_h = FW - 1.2, self.top + FH / 2 - 0.45
        if look["windows"]:
            win = win_window(win_w, win_h, look["title"], look["tabs"])
        else:
            win = window(win_w, win_h, look["title"])
        win.move_to([0, (self.top - FH / 2) / 2 + 0.1, 0])
        self.play(FadeIn(win, shift=UP * 0.3), run_time=0.5)
        self.sfx("whoosh")
        size = 24 if len(look["prompt"]) < 34 else 21
        lh = Text("Ag|", font=T.MONO, font_size=size).height * 1.45
        x0 = win.get_left()[0] + 0.4
        y = win.bar.get_bottom()[1] - 0.35
        bottom = win.get_bottom()[1] + 0.3
        shown = VGroup()
        if look["style"] in ("powershell", "wt"):        # PowerShell banner line, like a fresh window
            ban = txt("PowerShell 7.4.6", size * 0.85, T.MUTED, T.MONO).move_to([x0, y, 0], aligned_edge=LEFT)
            self.add(ban)
            shown.add(ban)
            y -= lh * 1.3
        times = self.schedule(len(runs), "start")
        prompt_s = look["prompt"]
        max_w = win_w - 0.8
        for k, (r, t) in enumerate(zip(runs, times)):
            self.goto(max(t, self.now))
            nxt = times[k + 1] if k + 1 < len(times) else self.D - 0.3
            pr = txt(prompt_s, size, look["prompt_color"], T.MONO)
            cmd = txt(r["cmd"], size, look["cmd_color"], T.MONO)
            row = VGroup(pr, cmd).arrange(RIGHT, buff=0.22)
            if row.width > max_w:
                row.scale_to_fit_width(max_w)
            out_lines = (r.get("output") or "").rstrip("\n").split("\n") if r.get("output") else []
            out_lines = out_lines[-14:]
            bad = r.get("code", 0) != 0
            block = [row] + [txt(l if l.strip() else " ", size, (T.MUTED if bad else T.SOFT), T.MONO) for l in out_lines]
            for m in block[1:]:
                if m.width > max_w:
                    m.scale_to_fit_width(max_w)
            for m in block:
                m.move_to([x0, y, 0], aligned_edge=LEFT)
                y -= lh
            overflow = (bottom - y)
            if overflow > 0:          # scroll everything up
                self.play(VGroup(shown, *block).animate.shift(UP * overflow), run_time=0.25) if len(shown) else None
                for m in block:
                    if not len(shown):
                        m.shift(UP * overflow)
                y += overflow
            self.add(pr)
            tt = max(0.4, min(len(r["cmd"]) / 22, (nxt - self.now) * 0.4))
            self.sfx("typing", dur=tt)
            self.play(ShowIncreasingSubsets(cmd), run_time=tt, rate_func=rate_functions.linear)
            self.sfx("enter")
            self.wait(min(0.35, max(0.05, nxt - self.now - 0.6)))
            if len(block) > 1:
                self.play(LaggedStart(*[FadeIn(m) for m in block[1:]], lag_ratio=0.15),
                          run_time=self.fit(0.25 + 0.06 * len(block), nxt))
            shown.add(*block)
        # trailing prompt with blinking cursor
        pr = txt(prompt_s, size, look["prompt_color"], T.MONO).move_to([x0, y, 0], aligned_edge=LEFT)
        if pr.width > max_w:
            pr.scale_to_fit_width(max_w).move_to([x0, y, 0], aligned_edge=LEFT)
        cur = Rectangle(width=0.16, height=lh * 0.7, fill_color=T.TEAL, fill_opacity=1, stroke_width=0).next_to(pr, RIGHT, buff=0.15)
        if y > bottom:
            self.add(pr, cur)


class IDEScene(Base):
    """IntelliJ IDEA-style mock: project tree + editor + Run tool window with the real program output."""

    def body(self):
        d = self.data
        src = self.p["code"]["text"]
        name = self.p["code"].get("name", "Main.java")
        out = (self.p.get("exec", {}).get("commands") or [{}])[-1].get("output", "")
        win = window(FW - 0.8, self.top + FH / 2 - 0.35, f"{self.p.get('lesson_id', 'project')} – {name}")
        win.move_to([0, (self.top - FH / 2) / 2 + 0.1, 0])
        tree_w = 2.7
        tree = Rectangle(width=tree_w, height=win.height - 0.46, fill_color=T.INK, fill_opacity=0.6, stroke_width=0)
        tree.align_to(win, LEFT).align_to(win.bar, UP).shift(DOWN * 0.46)
        items = [("▾ " + self.p.get("lesson_id", "project"), T.SOFT), ("  ▾ src", T.SOFT), (f"     {name}", T.TEAL),
                 ("  ▸ out", T.MUTED), ("  External Libraries", T.MUTED)]
        tv = VGroup(*[txt(s, 16, c, T.MONO) for s, c in items]).arrange(DOWN, aligned_edge=LEFT, buff=0.16)
        tv.next_to(tree.get_corner(UL), DR, buff=0.22)
        run_btn = VGroup(RoundedRectangle(width=0.5, height=0.32, corner_radius=0.08, fill_color=T.ELEVATED, fill_opacity=1, stroke_width=0),
                         Polygon([-0.07, 0.09, 0], [-0.07, -0.09, 0], [0.1, 0, 0], fill_color=T.TEAL, fill_opacity=1, stroke_width=0))
        run_btn[1].move_to(run_btn[0])
        cfg_lbl = txt(name.replace(".java", "").replace(".py", ""), 15, T.SOFT, T.BODY)
        tb = VGroup(cfg_lbl, run_btn).arrange(RIGHT, buff=0.2).move_to(win.bar).align_to(win.bar, RIGHT).shift(LEFT * 0.3)
        size = 19
        lines, cw, lh = code_lines(src, self.p["code"].get("lang", "java"), size)
        ed_left = tree.get_right()[0] + 0.7
        ed_top = win.bar.get_bottom()[1] - 0.3
        maxl = int((win.height - 0.9) * 0.62 / lh)
        start = max(0, (d.get("show_from", 1) - 1))
        code_g = VGroup()
        for i, m in enumerate(lines[start:start + maxl]):
            num = txt(start + i + 1, size * 0.8, T.DIM, T.MONO).move_to([ed_left - 0.25, ed_top - (i + 0.5) * lh, 0], aligned_edge=RIGHT)
            code_g.add(num)
            if m is not None:
                code_g.add(m.move_to([ed_left + m.indent * cw, ed_top - (i + 0.5) * lh, 0], aligned_edge=LEFT))
        self.play(FadeIn(win, shift=UP * 0.3), FadeIn(tree), FadeIn(tv), FadeIn(tb), run_time=0.6)
        self.sfx("whoosh")
        self.play(FadeIn(code_g, lag_ratio=0.02), run_time=self.fit(1.2, self.beat_t(1)))
        # click Run
        t_run = self.schedule(1, "end")[0] if len(self.beats) > 1 else self.D * 0.35
        self.goto(max(t_run, self.now))
        cursor = Polygon([0, 0, 0], [0, -0.42, 0], [0.12, -0.31, 0], [0.3, -0.3, 0], fill_color=T.TEXT, fill_opacity=1,
                         stroke_color=T.INK, stroke_width=2).move_to([0.5, -0.5, 0])
        self.add(cursor)
        self.play(cursor.animate.move_to(run_btn.get_center() + np.array([0.08, -0.17, 0])), run_time=0.7, rate_func=smooth)
        ring = Circle(0.32, stroke_color=T.TEAL, stroke_width=4).move_to(run_btn)
        self.play(GrowFromCenter(ring), run_btn[0].animate.set_fill(T.TEAL_DEEP), run_time=0.25)
        self.sfx("click")
        self.play(ring.animate.scale(1.8).set_stroke(opacity=0), run_time=0.35)
        # run tool window
        rh = (win.height - 0.46) * 0.36
        runw = Rectangle(width=win.width - tree_w - 0.05, height=rh, fill_color=T.INK_DEEP, fill_opacity=1, stroke_color=T.LINE, stroke_width=1)
        runw.align_to(win, DOWN).align_to(win, RIGHT).shift(UP * 0.05 + LEFT * 0.03)
        tab = txt(f"Run:  {cfg_lbl.text}", 15, T.TEAL, T.BODY).next_to(runw.get_corner(UL), DR, buff=0.12)
        winlook = (self.p.get("terminal") or {}).get("style") in ("powershell", "wt", "cmd")
        jvm = ("\"C:\\Program Files\\Eclipse Adoptium\\jdk-21\\bin\\java.exe\" ..." if winlook
               else "/Library/Java/JavaVirtualMachines/jdk-21/Contents/Home/bin/java ...")
        cmdline = txt(d.get("jvm_line", jvm), 14, T.MUTED, T.MONO)
        olines = [cmdline] + [txt(l if l.strip() else " ", 17, T.TEXT, T.MONO) for l in out.rstrip("\n").split("\n")[:8]]
        olines.append(txt("Process finished with exit code 0", 15, T.MUTED, T.MONO))
        og = VGroup(*olines).arrange(DOWN, aligned_edge=LEFT, buff=0.1).next_to(tab, DOWN, buff=0.15, aligned_edge=LEFT)
        if og.height > rh - 0.5:
            og.scale_to_fit_height(rh - 0.5).next_to(tab, DOWN, buff=0.15, aligned_edge=LEFT)
        self.play(FadeIn(runw, shift=UP * 0.4), FadeIn(tab), FadeOut(cursor), run_time=0.4)
        self.play(LaggedStart(*[FadeIn(m) for m in og], lag_ratio=0.25), run_time=self.fit(1.4, self.D - 0.3))
        self.sfx("ding")


class NotebookScene(Base):
    """Google Colab / Anaconda-Jupyter mock: cells run one by one with their real outputs."""

    def body(self):
        style = self.p["type"]
        cells = self.p.get("exec", {}).get("cells") or []
        url = "colab.research.google.com/drive/" + self.p.get("lesson_id", "notebook") if style == "colab" else \
            f"localhost:8888/lab · {self.p.get('lesson_id', 'notebook')}.ipynb  (Anaconda)"
        win = window(FW - 0.8, self.top + FH / 2 - 0.35, url, url=True)
        win.move_to([0, (self.top - FH / 2) / 2 + 0.1, 0])
        self.play(FadeIn(win, shift=UP * 0.3), run_time=0.5)
        self.sfx("whoosh")
        x0 = win.get_left()[0] + 1.3
        y = win.bar.get_bottom()[1] - 0.3
        times = self.schedule(len(cells), "end")
        allg = VGroup()
        for k, (c, t) in enumerate(zip(cells, times)):
            self.goto(max(t, self.now))
            nxt = times[k + 1] if k + 1 < len(times) else self.D - 0.3
            lines, cw, lh = code_lines(c["code"], "python", 19)
            cg = VGroup()
            for i, m in enumerate(lines[:8]):
                if m is not None:
                    cg.add(m.move_to([x0 + 0.25 + m.indent * cw, -i * lh, 0], aligned_edge=LEFT))
            box = panel(win.width - 1.8, max(lh * len(lines[:8]) + 0.3, 0.6), T.INK, T.LINE, 0.08)
            box.move_to([x0 + box.width / 2, y - box.height / 2, 0])
            if len(cg):
                cg.move_to(box).align_to(box, LEFT).shift(RIGHT * 0.25)
            if style == "colab":
                btn = VGroup(Circle(0.2, fill_color=T.ELEVATED, fill_opacity=1, stroke_color=T.SOFT, stroke_width=1.5),
                             Polygon([-0.05, 0.08, 0], [-0.05, -0.08, 0], [0.09, 0, 0], fill_color=T.TEXT, fill_opacity=1, stroke_width=0))
                btn[1].move_to(btn[0])
            else:
                btn = txt(f"[{k + 1}]:", 16, T.MUTED, T.MONO)
            btn.next_to(box, LEFT, buff=0.25).align_to(box, UP).shift(DOWN * 0.1)
            self.play(FadeIn(box), FadeIn(cg, lag_ratio=0.05), FadeIn(btn), run_time=self.fit(0.7, nxt))
            spin = Arc(radius=0.24, angle=4.5, stroke_color=T.TEAL, stroke_width=4).move_to(btn) if style == "colab" else \
                txt("[*]:", 16, T.TEAL, T.MONO).move_to(btn)
            self.sfx("click")
            self.play(FadeIn(spin), run_time=0.15)
            if style == "colab":
                self.play(spin.animate.rotate(-6.28), run_time=0.6)
            else:
                self.wait(0.5)
            outs = (c.get("output") or "").rstrip("\n").split("\n")[:6]
            og = VGroup(*[txt(l if l.strip() else " ", 18, T.TEXT, T.MONO) for l in outs]).arrange(DOWN, aligned_edge=LEFT, buff=0.08)
            og.next_to(box, DOWN, buff=0.18, aligned_edge=LEFT).shift(RIGHT * 0.25)
            done = txt("✓" if style == "colab" else f"[{k + 1}]:", 18, T.TEAL, T.MONO).move_to(btn)
            self.play(FadeOut(spin), Transform(btn, done), FadeIn(og, shift=DOWN * 0.1), run_time=0.35)
            self.sfx("pop")
            y = og.get_bottom()[1] - 0.35
            allg.add(box, cg, btn, og)
            if y < win.get_bottom()[1] + 1.2 and k + 1 < len(cells):
                dy = (win.bar.get_bottom()[1] - 0.3) - (box.get_top()[1])
                self.play(FadeOut(VGroup(*[m for m in allg if m is not box and m is not cg and m is not btn and m is not og])),
                          VGroup(box, cg, btn, og).animate.shift(UP * dy), run_time=0.4)
                allg = VGroup(box, cg, btn, og)
                y = og.get_bottom()[1] - 0.35


class RecapScene(Base):
    def body(self):
        pts = self.data.get("points") or []
        rows = VGroup()
        for p in pts:
            ck = VGroup(RoundedRectangle(width=0.5, height=0.5, corner_radius=0.1, fill_color=T.INK, fill_opacity=1,
                                         stroke_color=T.TEAL, stroke_width=3))
            mark = VMobject(stroke_color=T.TEAL, stroke_width=6).set_points_as_corners([[-0.13, 0, 0], [-0.03, -0.11, 0], [0.15, 0.12, 0]])
            mark.move_to(ck[0])
            rows.add(VGroup(ck, txt(p, 32, T.TEXT), mark))
            rows[-1][1].next_to(ck, RIGHT, buff=0.4)
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.45).next_to([-FW / 2 + 1.2, self.top, 0], DOWN, aligned_edge=LEFT, buff=0.4)
        times = self.schedule(len(pts), "start")
        for k, (r, t) in enumerate(zip(rows, times)):
            self.goto(t)
            nxt = times[k + 1] if k + 1 < len(times) else None
            self.play(FadeIn(r[0]), FadeIn(r[1], shift=RIGHT * 0.3), run_time=self.fit(0.4, nxt))
            self.play(Create(r[2]), run_time=self.fit(0.3, nxt))
            self.sfx("tick", t + 0.4)


class QuizScene(Base):
    def body(self):
        d = self.data
        q = txt(wrap(d.get("question", ""), 60), 34, T.TEXT, line_spacing=0.9).next_to([-FW / 2 + 1, self.top, 0], DR, buff=0.3)
        self.play(FadeIn(q, shift=UP * 0.2), run_time=0.5)
        opts = VGroup()
        for i, o in enumerate(d.get("options") or []):
            lab = VGroup(Circle(0.26, stroke_color=T.TEAL, stroke_width=2.5), txt("ABCDEF"[i], 22, T.TEAL, T.MONO, weight=BOLD))
            lab[1].move_to(lab[0])
            row = VGroup(lab, txt(o, 28, T.TEXT, T.MONO if d.get("mono") else T.BODY)).arrange(RIGHT, buff=0.35)
            box = panel(6.2, 0.9, T.SURFACE, T.LINE, 0.12)
            row.move_to(box).align_to(box, LEFT).shift(RIGHT * 0.25)
            opts.add(VGroup(box, row))
        opts.arrange_in_grid(cols=2, buff=(0.4, 0.35)).next_to(q, DOWN, buff=0.6).set_x(0)
        self.play(LaggedStart(*[FadeIn(o, shift=UP * 0.2) for o in opts], lag_ratio=0.15), run_time=1.0)
        self.sfx("pop")
        reveal = self.beat_t(len(self.beats) - 1) if len(self.beats) > 1 else self.D * 0.7
        # countdown ring ("pause the video")
        pause = float(d.get("pause_seconds", 0))
        span = max(1.5, reveal - self.now - 0.3)
        ring_c = Circle(0.55, stroke_color=T.LINE, stroke_width=8).to_corner(DR, buff=0.8)
        lbl = txt("think", 18, T.MUTED, T.BODY).move_to(ring_c)
        tr = ValueTracker(0)
        arc = always_redraw(lambda: Arc(radius=0.55, start_angle=math.pi / 2, angle=-2 * math.pi * tr.get_value(),
                                        stroke_color=T.TEAL, stroke_width=8).move_to(ring_c))
        self.add(ring_c, lbl, arc)
        self.play(tr.animate.set_value(1), run_time=span, rate_func=rate_functions.linear)
        self.remove(arc)
        self.play(FadeOut(ring_c), FadeOut(lbl), run_time=0.2)
        ans = int(d.get("answer", 0))
        anims = [opts[ans][0].animate.set_fill(T.TEAL, 0.18).set_stroke(T.TEAL, 4)]
        anims += [o.animate.set_opacity(0.35) for i, o in enumerate(opts) if i != ans]
        self.play(*anims, run_time=0.5)
        self.sfx("ding")
        if d.get("explanation"):
            e = self.callout(d["explanation"], 11)
            if e.width > FW - 1.5:
                e.scale_to_fit_width(FW - 1.5)
            e.to_edge(DOWN, buff=0.6)
            self.play(FadeIn(e, shift=UP * 0.2), run_time=0.5)


class OutroScene(Base):
    header = False

    def body(self):
        d = self.data
        ch = self.p.get("channel", {})
        logo = ImageMobject(str(T.WATERMARK)).scale_to_fit_height(1.5).move_to([-4.6, 1.9, 0])
        name = txt(ch.get("name", "The_Practical_Guide"), 46, T.TEXT, T.DISPLAY, weight=BOLD).next_to(logo, RIGHT, buff=0.4)
        handle = VGroup(txt(f"YouTube  {ch.get('youtube_handle', '')}", 20, T.TEAL, T.MONO),
                        txt(f"X        {ch.get('x_handle', '')}", 20, T.TEAL, T.MONO)).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        handle.next_to(name, DOWN, buff=0.15, aligned_edge=LEFT)
        self.play(FadeIn(logo, scale=0.7), FadeIn(name, shift=RIGHT * 0.3), run_time=0.6)
        self.play(FadeIn(handle), run_time=0.3)
        self.sfx("pop", 0.1)
        sub_box = RoundedRectangle(width=3.4, height=0.85, corner_radius=0.42, fill_color=T.TEAL, fill_opacity=1, stroke_width=0)
        sub_t = txt("SUBSCRIBE", 28, T.INK, T.DISPLAY, weight=BOLD).move_to(sub_box)
        sub = VGroup(sub_box, sub_t).move_to([-4.6, -0.1, 0])
        bell = txt("🔔", 30).next_to(sub, RIGHT, buff=0.3) if False else VMobject()
        self.play(FadeIn(sub, scale=0.8), run_time=0.4)
        cursor = Polygon([0, 0, 0], [0, -0.42, 0], [0.12, -0.31, 0], [0.3, -0.3, 0], fill_color=T.TEXT, fill_opacity=1,
                         stroke_color=T.INK, stroke_width=2).move_to([-2.0, -1.4, 0])
        self.add(cursor)
        self.play(cursor.animate.move_to(sub.get_center() + np.array([0.6, -0.2, 0])), run_time=0.6)
        self.play(sub_box.animate.set_fill(T.SURFACE), sub_t.animate.set_color(T.SOFT), run_time=0.2)
        self.sfx("click")
        done = txt("SUBSCRIBED ✓", 26, T.SOFT, T.DISPLAY, weight=BOLD).move_to(sub_box)
        self.play(Transform(sub_t, done), FadeOut(cursor), run_time=0.3)
        # end-screen placeholders (YouTube end-screen elements go on top of these in Studio)
        cards = VGroup()
        nxt = d.get("next") or ""
        c1 = VGroup(panel(4.8, 2.7, T.SURFACE, T.TEAL, 0.16), txt("NEXT VIDEO", 18, T.TEAL, T.DISPLAY, weight=BOLD),
                    txt(wrap(nxt, 26), 28, T.TEXT, T.DISPLAY, weight=BOLD))
        c1[1].next_to(c1[0].get_top(), DOWN, buff=0.3)
        c1[2].move_to(c1[0])
        cards.add(c1)
        udemy = d.get("udemy_url") or self.p.get("udemy_url")
        if udemy:
            c2 = VGroup(panel(4.8, 1.6, T.ELEVATED, T.LINE, 0.16), txt("FULL COURSE ON UDEMY", 18, T.TEAL, T.DISPLAY, weight=BOLD),
                        txt(udemy.replace("https://", "")[:44], 16, T.SOFT, T.MONO))
            c2[1].next_to(c2[0].get_top(), DOWN, buff=0.3)
            c2[2].next_to(c2[1], DOWN, buff=0.2)
            cards.add(c2)
        cards.arrange(DOWN, buff=0.35).move_to([3.9, 0.1, 0])
        self.play(LaggedStart(*[FadeIn(c, shift=LEFT * 0.4) for c in cards], lag_ratio=0.3), run_time=0.8)
        self.sfx("whoosh")
        tag = txt("Learn it. Run it. Ship it.", 24, T.SOFT, T.BODY).to_edge(DOWN, buff=0.8).set_x(-4.6 + 1.2)
        tag.move_to([-4.3, -1.6, 0])
        self.play(FadeIn(tag), run_time=0.4)


class CardScene(Base):
    """News / B-roll headline card, and the placeholder for media slots (capture, blender, facecam) not yet filled."""

    def body(self):
        d = self.data
        kind = self.p["type"]
        if kind == "broll":
            k = txt((d.get("label") or "TECH NEWS").upper(), 20, T.INK, T.DISPLAY, weight=BOLD)
            kb = RoundedRectangle(width=k.width + 0.5, height=0.5, corner_radius=0.1, fill_color=T.TEAL, fill_opacity=1, stroke_width=0)
            kick = VGroup(kb, k.move_to(kb)).move_to([-FW / 2 + 1 + (k.width + 0.5) / 2, 1.6, 0])
            head = txt(wrap(d.get("headline", self.p["title"]), 36), 52, T.TEXT, T.DISPLAY, weight=BOLD, line_spacing=0.9)
            head.next_to(kick, DOWN, buff=0.35, aligned_edge=LEFT)
            src = txt(" · ".join(x for x in [d.get("source", ""), d.get("date", "")] if x), 22, T.MUTED, T.MONO).next_to(head, DOWN, buff=0.35, aligned_edge=LEFT)
            self.play(FadeIn(kick, shift=RIGHT * 0.4), run_time=0.4)
            self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in head.submobjects], lag_ratio=0.01), run_time=1.0)
            self.play(FadeIn(src), run_time=0.3)
            self.sfx("whoosh", 0)
            pts = d.get("points") or []
            times = self.schedule(len(pts), "end")
            y = src.get_bottom()[1] - 0.5
            for p_, t in zip(pts, times):
                self.goto(max(t, self.now))
                r = VGroup(Dot(color=T.TEAL), txt(p_, 26, T.SOFT)).arrange(RIGHT, buff=0.25).move_to([-FW / 2 + 1.2, y, 0], aligned_edge=LEFT)
                y -= 0.6
                self.play(FadeIn(r, shift=RIGHT * 0.2), run_time=0.4)
                self.sfx("pop")
            return
        msg = {"capture": f"OBS capture slot — drop captures/{self.p['scene_id']}.mov",
               "ide": "IntelliJ capture slot", "colab": "Colab capture slot", "jupyter": "Jupyter capture slot",
               "blender": f"Blender slot — add a .blend or clips/{self.p['scene_id']}.mp4",
               "facecam": f"Face-cam slot — record recordings/{self.p['scene_id']}.mov in OBS",
               "webgl": f"WebGL scene — uv sync --extra webgl (Playwright) or show recording/webgl/{self.p['scene_id']}.html in OBS",
               "shader": "GPU shader scene — needs an OpenGL 3.3 context (ModernGL)"}.get(kind, kind)
        frame = DashedRect(FW - 2.4, self.top + FH / 2 - 1.2).move_to([0, (self.top - FH / 2) / 2, 0])
        lab = txt(msg, 28, T.SOFT, T.BODY).move_to(frame)
        self.play(Create(frame), FadeIn(lab), run_time=0.8)


def DashedRect(w, h):
    from manim import DashedVMobject
    return DashedVMobject(RoundedRectangle(width=w, height=h, corner_radius=0.2, stroke_color=T.TEAL, stroke_width=3), num_dashes=60)


TEMPLATES = {"title": TitleScene, "agenda": AgendaScene, "concept": ConceptScene, "dsa": DSAScene, "code": CodeScene,
             "terminal": TerminalScene, "ide": IDEScene, "colab": NotebookScene, "jupyter": NotebookScene,
             "recap": RecapScene, "quiz": QuizScene, "outro": OutroScene, "broll": CardScene, "capture": CardScene,
             "blender": CardScene, "facecam": CardScene, "webgl": CardScene, "shader": CardScene,
             "slides": CardScene, "drawing": CardScene, "manim": CardScene, "library": CardScene}


def render(p: dict) -> Path:
    out = Path(p["out"])
    config.pixel_width, config.pixel_height = int(p["width"]), int(p["height"])
    config.frame_width, config.frame_height = FW, FH
    config.frame_rate = int(p["fps"])
    config.background_color = T.INK
    config.media_dir = str(out.parent / f"_manim_{p['scene_id']}")
    config.output_file = out.stem
    config.disable_caching = True
    config.verbosity = "ERROR"
    config.progress_bar = "none"
    config.write_to_movie = True
    if p.get("renderer") == "opengl":           # Manim CE OpenGL renderer (GPU); render.py retries on Cairo if it fails
        config.renderer = "opengl"
        config.preview = False
    scene = TEMPLATES[p["type"]](p)
    scene.render()
    produced = Path(scene.renderer.file_writer.movie_file_path)
    produced.replace(out)
    return out


if __name__ == "__main__":
    render(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
