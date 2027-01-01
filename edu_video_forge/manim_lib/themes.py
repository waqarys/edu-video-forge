"""Lesson themes for the subject Manim library: several colour + layout looks so a series does not look templated.

Pick one per scene (`theme: notebook`), per lesson (`library_theme:` in lesson.yaml) or let the library rotate
through them per lesson (`theme: auto`, the default) so neighbouring lessons look different but each lesson stays
consistent. Brand colours are NOT used here on purpose: school videos get their own friendly palettes.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    ink: str                 # main text
    muted: str
    accent: str
    accent2: str
    good: str
    bad: str
    panel: str               # card fill
    line: str                # rules / axes
    series: tuple = field(default_factory=tuple)   # chart colours
    title_style: str = "underline"   # underline | band | boxed | side
    grid: str = "none"               # none | dots | lines | squares
    font: str = "Inter"
    display: str = "Geist"
    dark: bool = True

    @property
    def palette(self) -> tuple:
        return self.series or (self.accent, self.accent2, self.good, "#F5C451", "#C792EA", "#FF8A65")


THEMES: dict[str, Theme] = {
    "slate": Theme("slate", "#0F172A", "#F1F5F9", "#94A3B8", "#38BDF8", "#FBBF24", "#4ADE80", "#F87171", "#1E293B",
                   "#334155", ("#38BDF8", "#FBBF24", "#4ADE80", "#F472B6", "#A78BFA", "#FB923C"), "underline", "dots"),
    "chalkboard": Theme("chalkboard", "#1E3A34", "#F5F1E3", "#B9C7BC", "#FFE08A", "#F7A8B8", "#A7E8BD", "#FF9B85",
                        "#27493F", "#3D6357", ("#FFE08A", "#F7A8B8", "#A7E8BD", "#9BD1FF", "#FFC39B", "#D9C2FF"),
                        "underline", "none", "Inter", "Inter"),
    "notebook": Theme("notebook", "#FBF7EC", "#1F2A44", "#6B7280", "#2563EB", "#DC2626", "#15803D", "#DC2626",
                      "#FFFFFF", "#C9D6EA", ("#2563EB", "#DC2626", "#15803D", "#D97706", "#7C3AED", "#0891B2"),
                      "side", "lines", dark=False),
    "sunshine": Theme("sunshine", "#FFF6DE", "#3B2A1A", "#8A7355", "#F97316", "#0EA5A4", "#16A34A", "#E11D48",
                      "#FFFFFF", "#E8D7B0", ("#F97316", "#0EA5A4", "#8B5CF6", "#E11D48", "#65A30D", "#0284C7"),
                      "band", "none", dark=False),
    "ocean": Theme("ocean", "#E6F4F7", "#0B3A4A", "#4F7A88", "#0077B6", "#F4A261", "#2A9D8F", "#E76F51", "#FFFFFF",
                   "#B7D9E2", ("#0077B6", "#F4A261", "#2A9D8F", "#E76F51", "#6D597A", "#E9C46A"), "boxed", "squares",
                   dark=False),
    "berry": Theme("berry", "#2A1538", "#FBEAFF", "#BFA6CC", "#FF6FB5", "#7DE2D1", "#B8F26B", "#FF8A65", "#3A1F4D",
                   "#52306B", ("#FF6FB5", "#7DE2D1", "#B8F26B", "#FFD166", "#9BB1FF", "#FFA07A"), "band", "dots"),
}
ORDER = list(THEMES)


def pick(name: str | None, seed: str = "") -> Theme:
    """Theme by name; 'auto'/None rotates deterministically by seed (usually the lesson id)."""
    if name and name != "auto" and name in THEMES:
        return THEMES[name]
    h = int(hashlib.sha1(seed.encode("utf-8")).hexdigest()[:8], 16) if seed else 0
    return THEMES[ORDER[h % len(ORDER)]]
