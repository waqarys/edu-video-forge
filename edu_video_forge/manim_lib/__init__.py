"""Subject Manim library: reusable, parameterised scene templates for school videos.

    from edu_video_forge.manim_lib import LessonScene          # base class for your own scenes
    evf manim list                                              # every template
    evf manim gallery                                           # preview PNG of every template
    manim -ql examples/manim/maths/number_line.py NumberLine     # standalone

See docs/MANIM_LIBRARY.md.
"""
from .core import LessonScene, REGISTRY, load_all, resolve, devanagari_font
from .themes import THEMES, pick

__all__ = ["LessonScene", "REGISTRY", "load_all", "resolve", "devanagari_font", "THEMES", "pick"]
