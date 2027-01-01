"""Shared building blocks for the subject Manim library (Manim Community 0.22, Cairo and OpenGL renderers).

* `LessonScene`  - base class: theme, heading in the theme's title style, background grid, beat timing, SFX events,
                   step-by-step reveals, teacher pointer / highlighter, handwriting reveal, mascot overlay.
* text helpers   - `T()` picks a Devanagari font automatically when the string contains Devanagari.
* `template()`   - decorator that registers a template (name, subject, defaults, description) for lessons,
                   `evf manim list`, the gallery and the standalone examples.

Standalone use (plain manim):  see examples/manim/<subject>/*.py
From a lesson:                 scene `type: library`, `template: maths.number_line`, `params: {...}`
"""
from __future__ import annotations

import json
import math
import os
import re
import textwrap
from pathlib import Path

import numpy as np
from manim import (BOLD, DOWN, LEFT, ORIGIN, RIGHT, UP, UL, UR, DL, DR, AnimationGroup, Circle, Create, Dot, FadeIn,
                   FadeOut, Indicate, LaggedStart, Line, Rectangle, RoundedRectangle, Scene, Square, SurroundingRectangle,
                   Text, VGroup, VMobject, Write, config, there_and_back)

from .themes import Theme, pick

FW, FH = 14.222, 8.0
DEVANAGARI = re.compile(r"[\u0900-\u097F\uA8E0-\uA8FF]")
_FONT_CACHE: dict[str, str] = {}

REGISTRY: dict[str, dict] = {}


# ---------------------------------------------------------------------------------------------------- fonts
def _fonts() -> set[str]:
    try:
        import manimpango
        return set(manimpango.list_fonts())
    except Exception:
        return set()


def devanagari_font() -> str:
    """First installed Devanagari font (Noto Sans Devanagari preferred). Override with EVF_DEVANAGARI_FONT."""
    if "deva" in _FONT_CACHE:
        return _FONT_CACHE["deva"]
    want = os.environ.get("EVF_DEVANAGARI_FONT")
    have = _fonts()
    cands = ([want] if want else []) + ["Noto Sans Devanagari", "Noto Serif Devanagari", "Mangal", "Nirmala UI",
                                        "Kohinoor Devanagari", "Devanagari Sangam MN", "Mukta", "Hind", "Kokila"]
    got = next((c for c in cands if c in have), "Noto Sans Devanagari")
    _FONT_CACHE["deva"] = got
    return got


def has_devanagari(s) -> bool:
    return bool(DEVANAGARI.search(str(s)))


def font_for(s, default: str) -> str:
    return devanagari_font() if has_devanagari(s) else default


# ---------------------------------------------------------------------------------------------------- registry
def template(name: str, subject: str, desc: str, defaults: dict | None = None, tags: tuple = ()):
    """Register a template function `fn(scene, p)`. `name` is `<subject>.<template>`."""
    def deco(fn):
        REGISTRY[name] = {"name": name, "subject": subject, "desc": desc, "defaults": dict(defaults or {}),
                          "fn": fn, "tags": tuple(tags)}
        fn.template_name = name
        return fn
    return deco


def load_all() -> dict:
    """Import every subject module so REGISTRY is complete."""
    import importlib
    for m in ("common", "maths", "science", "physics", "chemistry", "biology", "english", "devanagari", "social"):
        importlib.import_module(f"{__package__}.{m}")
    return REGISTRY


def resolve(name: str) -> dict:
    load_all()
    if name in REGISTRY:
        return REGISTRY[name]
    hits = [k for k in REGISTRY if k.split(".", 1)[1] == name]
    if len(hits) == 1:
        return REGISTRY[hits[0]]
    if name.startswith("marathi.") or name.startswith("hindi."):
        alt = "devanagari." + name.split(".", 1)[1]
        if alt in REGISTRY:
            return REGISTRY[alt]
    raise KeyError(f"unknown Manim library template '{name}'. Try `evf manim list`.")


# ---------------------------------------------------------------------------------------------------- text
def T(s, size=32, color="#FFFFFF", font="Inter", weight="NORMAL", **kw):
    """Text that switches to a Devanagari font when needed (Pango shaping: conjuncts, matras, reph)."""
    s = str(s)
    return Text(s, font=font_for(s, font), font_size=size, color=color, weight=weight, **kw)


def wrap(s, width=40) -> str:
    return "\n".join(textwrap.wrap(str(s), width)) or str(s)


def fit_width(m, w):
    if m.width > w:
        m.scale_to_fit_width(w)
    return m


# ---------------------------------------------------------------------------------------------------- scene
class LessonScene(Scene):
    """Base class. Params come from (lowest to highest): template defaults, class attribute `params`,
    the JSON file in EVF_LIB_PARAMS (written by the lesson renderer / gallery)."""

    template: str = ""
    params: dict = {}

    def setup(self):
        env = {}
        pf = os.environ.get("EVF_LIB_PARAMS")
        if pf and Path(pf).exists():
            env = json.loads(Path(pf).read_text(encoding="utf-8"))
        tname = env.get("template") or self.template
        self.spec = resolve(tname) if tname else {"defaults": {}, "fn": None, "name": "", "subject": ""}
        self.p = {**self.spec["defaults"], **(self.params or {}), **(env.get("params") or {})}
        self.beats = env.get("beats") or []
        self.D = float(env.get("duration") or self.p.get("seconds") or 8.0)
        self.pad = float(env.get("pad") or 0.0)
        seed = env.get("lesson_id") or self.p.get("seed") or self.spec.get("name", "")
        self.theme: Theme = pick(env.get("theme") or self.p.get("theme"), seed)
        self.events: list[dict] = []
        self.events_out = env.get("events_out")
        self.lang = env.get("language") or self.p.get("language") or ""
        self.camera.background_color = self.theme.bg
        config.background_color = self.theme.bg

    # ---- timing
    @property
    def now(self) -> float:
        return self.renderer.time

    def goto(self, t: float):
        if t - self.now > 1e-3:
            self.wait(t - self.now)

    def step_times(self, n: int, start: float | None = None, end: float | None = None) -> list[float]:
        """When each of n steps appears: explicit `step_beats` (beat indexes) > narration beats > even spread."""
        if n <= 0:
            return []
        sb = self.p.get("step_beats")
        if sb and self.beats:
            return [self.beats[max(0, min(int(i), len(self.beats) - 1))]["t"] for i in sb[:n]] + \
                   [self.D * (k + 1) / (n + 1) for k in range(len(sb), n)]
        if self.beats and len(self.beats) >= n:
            off = len(self.beats) - n
            return [b["t"] for b in self.beats[off:]]
        t0 = self.beats[0]["t"] if (self.beats and start is None) else (start if start is not None else 0.8)
        t1 = end if end is not None else max(t0 + 1.0, self.D - 1.2)
        return [t0 + (t1 - t0) * k / max(1, n) for k in range(n)]

    def sfx(self, kind: str = "pop", at: float | None = None):
        self.events.append({"t": round(self.now if at is None else at, 3), "type": kind, "d": 0.0})

    # ---- chrome
    def background(self):
        th = self.theme
        g = VGroup()
        if th.grid == "dots":
            for x in np.arange(-7, 7.2, 0.5):
                for y in np.arange(-4, 4.1, 0.5):
                    g.add(Dot([x, y, 0], radius=0.012, color=th.line))
        elif th.grid == "lines":
            for y in np.arange(-3.8, 4.0, 0.42):
                g.add(Line([-FW / 2, y, 0], [FW / 2, y, 0], stroke_color=th.line, stroke_width=1.2, stroke_opacity=0.8))
            g.add(Line([-FW / 2 + 1.1, -FH / 2, 0], [-FW / 2 + 1.1, FH / 2, 0], stroke_color=th.bad, stroke_width=2,
                       stroke_opacity=0.6))
        elif th.grid == "squares":
            for x in np.arange(-7, 7.5, 0.5):
                g.add(Line([x, -4, 0], [x, 4, 0], stroke_color=th.line, stroke_width=0.8, stroke_opacity=0.6))
            for y in np.arange(-4, 4.5, 0.5):
                g.add(Line([-7.2, y, 0], [7.2, y, 0], stroke_color=th.line, stroke_width=0.8, stroke_opacity=0.6))
        if len(g):
            for m in g:
                m.z_index = -10   # OpenGL VGroup has no set_z_index
            self.add(g)

    def heading(self, title: str, kicker: str = "") -> float:
        """Draw the title in the theme's style. Returns the y below which content should stay."""
        th = self.theme
        if not title:
            self.top = FH / 2 - 0.4
            return self.top
        t = fit_width(T(title, 44, th.ink, th.display, BOLD), FW - 2.0)
        style = self.p.get("title_style") or th.title_style
        grp = VGroup()
        if style == "band":
            band = Rectangle(width=FW, height=1.25, fill_color=th.accent, fill_opacity=1, stroke_width=0).to_edge(UP, buff=0)
            t.set_color(th.bg if th.dark else "#FFFFFF").move_to(band)
            grp.add(band, t)
        elif style == "boxed":
            t.to_edge(UP, buff=0.38)
            box = SurroundingRectangle(t, color=th.accent, buff=0.2, corner_radius=0.12)
            grp.add(box, t)
        elif style == "side":
            t.to_corner(UL, buff=0.45)
            bar = Line(t.get_corner(UL) + LEFT * 0.18, t.get_corner(DL) + LEFT * 0.18, stroke_color=th.bad, stroke_width=6)
            rule = Line(t.get_corner(DL) + DOWN * 0.12, [FW / 2 - 0.5, t.get_bottom()[1] - 0.12, 0], stroke_color=th.line,
                        stroke_width=2)
            grp.add(bar, t, rule)
        else:
            t.to_edge(UP, buff=0.38)
            rule = Line(t.get_left() + DOWN * 0.42, t.get_right() + DOWN * 0.42, stroke_color=th.accent, stroke_width=5)
            grp.add(t, rule)
        if kicker:
            k = T(kicker.upper() if not has_devanagari(kicker) else kicker, 18, th.muted, th.font)
            if style in ("side",):
                k.next_to(t, RIGHT, buff=0.4)
            else:
                k.next_to(t, DOWN, buff=0.12).set_opacity(0)   # keep layout simple: kicker hidden under band styles
            if style == "side":
                grp.add(k)
        self.play(FadeIn(grp, shift=DOWN * 0.2), run_time=0.5)
        self.head = grp
        self.top = grp.get_bottom()[1] - 0.3
        return self.top

    @property
    def content_center(self):
        top = getattr(self, "top", FH / 2 - 0.4)
        return np.array([0, (top - FH / 2 + 0.35) / 2, 0])

    @property
    def content_height(self) -> float:
        top = getattr(self, "top", FH / 2 - 0.4)
        return top - (-FH / 2 + 0.35)

    def fit_area(self, m, w: float | None = None, h: float | None = None, center=None):
        w = w or FW - 1.4
        h = h or self.content_height - 0.2
        if m.width > w:
            m.scale_to_fit_width(w)
        if m.height > h:
            m.scale_to_fit_height(h)
        m.move_to(self.content_center if center is None else center)
        return m

    # ---- reveals
    def reveal_steps(self, mobs, anim=FadeIn, run_time: float = 0.6, shift=UP * 0.15, sfx: str | None = "pop",
                     start: float | None = None):
        """Show items one by one on the narration beats (step-by-step reveal)."""
        mobs = list(mobs)
        times = self.step_times(len(mobs), start=start)
        for m, t in zip(mobs, times):
            self.goto(t)
            kw = {"shift": shift} if anim is FadeIn and shift is not None else {}
            self.play(anim(m, **kw), run_time=run_time)
            if sfx:
                self.sfx(sfx)

    def play_steps(self, anims, run_time: float = 0.8, sfx: str | None = "pop"):
        """Play a list of animations (or lists of animations) one per step, on the beats."""
        anims = list(anims)
        times = self.step_times(len(anims))
        for a, t in zip(anims, times):
            self.goto(t)
            self.play(*(a if isinstance(a, (list, tuple)) else [a]), run_time=run_time)
            if sfx:
                self.sfx(sfx)

    # ---- teacher pointer / highlighter
    def pointer(self, color: str | None = None):
        c = color or self.theme.accent2
        tip = VMobject(stroke_color=c, fill_color=c, fill_opacity=1, stroke_width=2)
        tip.set_points_as_corners([[0, 0, 0], [0.22, -0.55, 0], [0.34, -0.42, 0], [0.62, -0.78, 0], [0.74, -0.66, 0],
                                   [0.46, -0.32, 0], [0.6, -0.22, 0], [0, 0, 0]])
        tip.set_z_index(50)
        return tip

    def point_at(self, mob, run_time: float = 0.5, direction=DL):
        """Move a teacher pointer to `mob` and pulse it."""
        ptr = getattr(self, "_ptr", None)
        target = mob.get_corner(UR) + np.array([0.05, 0.05, 0]) if direction is DL else mob.get_center()
        if ptr is None:
            ptr = self.pointer()
            ptr.move_to(target + RIGHT * 1.5 + DOWN * 1.0, aligned_edge=UL)
            self.add(ptr)
            self._ptr = ptr
        self.play(ptr.animate.move_to(target, aligned_edge=UL), run_time=run_time)
        self.play(Indicate(mob, color=self.theme.accent2, scale_factor=1.08), run_time=0.5)
        return ptr

    def hide_pointer(self):
        if getattr(self, "_ptr", None) is not None:
            self.play(FadeOut(self._ptr), run_time=0.3)
            self._ptr = None

    def highlighter(self, mob, color: str | None = None, opacity: float = 0.45):
        """A marker-pen stripe behind `mob` (draw it with `Create`)."""
        c = color or self.theme.accent2
        r = Rectangle(width=mob.width + 0.2, height=mob.height * 0.75, fill_color=c, fill_opacity=opacity, stroke_width=0)
        r.move_to(mob).shift(DOWN * mob.height * 0.12)
        r.set_z_index(mob.z_index - 1)
        return r

    def highlight(self, mob, run_time: float = 0.5, color: str | None = None):
        h = self.highlighter(mob, color)
        self.play(FadeIn(h, shift=RIGHT * 0.2), run_time=run_time)
        self.sfx("pop")
        return h

    # ---- handwriting reveal (tablet look)
    def handwriting_reveal(self, mob, run_time: float = 2.0, pen: bool = True):
        """Reveal `mob` left to right as if a pen were writing it (works for text, SVG drawings, formulas)."""
        left, right = mob.get_left()[0] - 0.05, mob.get_right()[0] + 0.05
        top, bot = mob.get_top()[1] + 0.1, mob.get_bottom()[1] - 0.1
        cover = Rectangle(width=right - left + 0.1, height=top - bot, fill_color=self.theme.bg, fill_opacity=1,
                          stroke_width=0)
        cover.move_to([(left + right) / 2, (top + bot) / 2, 0])
        cover.set_z_index(mob.z_index + 5)
        span = right - left
        from manim import ValueTracker
        tr = ValueTracker(0.0)

        def upd(m):
            x = left + span * tr.get_value()
            w = max(0.001, right - x + 0.1)
            m.stretch_to_fit_width(w)
            m.move_to([x + w / 2 - 0.0, (top + bot) / 2, 0])
        cover.add_updater(upd)
        upd(cover)
        self.add(mob, cover)
        nib = None
        if pen:
            nib = self.pointer(self.theme.accent)
            nib.set_z_index(mob.z_index + 6)
            nib.add_updater(lambda m: m.move_to([left + span * tr.get_value(), bot + 0.05, 0], aligned_edge=UL))
            self.add(nib)
        self.play(tr.animate.set_value(1.0), run_time=run_time)
        cover.clear_updaters()
        self.remove(cover)
        if nib is not None:
            nib.clear_updaters()
            self.play(FadeOut(nib), run_time=0.3)
        self.sfx("write")

    # ---- mascots
    def mascot(self, kind: str | None = None, corner=DR, scale: float = 1.0):
        """Simple original vector mascot: 'bella' (bunny, English) or 'mithu' (parrot, Hindi/Marathi only)."""
        kind = (kind or self.p.get("mascot") or "").lower()
        if not kind or kind == "none":
            return None
        if kind.startswith("mithu") and self.lang and self.lang[:2] not in ("hi", "mr"):
            kind = "bella"          # mascot rule: Mithu only for Hindi/Marathi
        m = mithu() if kind.startswith("mithu") else bella()
        m.scale(0.55 * scale).to_corner(corner, buff=0.3).set_z_index(40)
        return m

    # ---- main
    def construct(self):
        self.background()
        title = self.p.get("title", "")
        if self.spec.get("name") == "common.title_card":
            title = ""
        if title and not self.p.get("hide_title"):
            self.heading(title, self.p.get("kicker", ""))
        else:
            self.top = FH / 2 - 0.4
        fn = self.spec.get("fn")
        if fn:
            fn(self, self.p)
        mas = self.mascot()
        if mas is not None:
            self.play(FadeIn(mas, shift=UP * 0.2), run_time=0.4)
        self.goto(self.D + self.pad)
        if self.events_out:
            Path(self.events_out).write_text(json.dumps(self.events), encoding="utf-8")


def bella():
    """Bella the Bunny: simple shapes (English series)."""
    from manim import Ellipse
    head = Circle(0.5, fill_color="#F4F1EA", fill_opacity=1, stroke_color="#C9C2B4", stroke_width=2)
    ears = VGroup(*[Ellipse(width=0.26, height=0.8, fill_color="#F4F1EA", fill_opacity=1, stroke_color="#C9C2B4",
                            stroke_width=2).move_to([x, 0.75, 0]).rotate(a) for x, a in ((-0.2, 0.2), (0.2, -0.2))])
    inner = VGroup(*[Ellipse(width=0.12, height=0.5, fill_color="#F7B6C8", fill_opacity=1, stroke_width=0)
                     .move_to([x, 0.75, 0]).rotate(a) for x, a in ((-0.2, 0.2), (0.2, -0.2))])
    eyes = VGroup(Dot([-0.18, 0.08, 0], radius=0.06, color="#2B2B2B"), Dot([0.18, 0.08, 0], radius=0.06, color="#2B2B2B"))
    nose = Dot([0, -0.1, 0], radius=0.05, color="#E58AA0")
    return VGroup(ears, inner, head, eyes, nose)


def mithu():
    """Mithu the Parrot: simple shapes (Hindi/Marathi series only)."""
    from manim import Ellipse, Triangle
    body = Ellipse(width=0.8, height=1.1, fill_color="#3CB371", fill_opacity=1, stroke_width=0)
    head = Circle(0.38, fill_color="#3CB371", fill_opacity=1, stroke_width=0).move_to([0.05, 0.6, 0])
    wing = Ellipse(width=0.4, height=0.75, fill_color="#2E8B57", fill_opacity=1, stroke_width=0).move_to([-0.12, -0.05, 0])
    beak = Triangle(fill_color="#E63946", fill_opacity=1, stroke_width=0).scale(0.16).rotate(-PI_ / 2).move_to([0.45, 0.55, 0])
    eye = Dot([0.15, 0.68, 0], radius=0.06, color="#FFFFFF")
    pupil = Dot([0.17, 0.68, 0], radius=0.03, color="#111111")
    tail = Triangle(fill_color="#1F7A4D", fill_opacity=1, stroke_width=0).scale(0.3).rotate(PI_).move_to([0, -0.75, 0])
    return VGroup(tail, body, wing, head, beak, eye, pupil)


PI_ = math.pi
