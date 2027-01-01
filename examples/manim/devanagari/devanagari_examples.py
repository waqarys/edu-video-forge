"""Standalone examples for the devanagari templates of the edu-video-forge Manim library.

Render one (from the repo root):
    uv run manim -qh examples/manim/devanagari/devanagari_examples.py Varnamala
Low-resolution preview of the last frame:
    uv run manim -ql -s examples/manim/devanagari/devanagari_examples.py <ClassName>
OpenGL renderer:
    uv run manim --renderer opengl -qh examples/manim/devanagari/devanagari_examples.py Varnamala

Change "params" on a class to use your own numbers, words or language, or pick a theme:
    params = {"title": "...", "theme": "chalkboard"}   # slate, chalkboard, notebook, sunshine, ocean, berry
"""
from edu_video_forge.manim_lib import LessonScene
from edu_video_forge.manim_lib.core import load_all

load_all()

class Varnamala(LessonScene):
    template = "devanagari.varnamala"
    params = {}  # your own values here


class Matra(LessonScene):
    template = "devanagari.matra"
    params = {}  # your own values here


class Barakhadi(LessonScene):
    template = "devanagari.barakhadi"
    params = {}  # your own values here


class WordFormation(LessonScene):
    template = "devanagari.word_formation"
    params = {}  # your own values here


class StrokeReveal(LessonScene):
    template = "devanagari.stroke_reveal"
    params = {}  # your own values here


class Karaoke(LessonScene):
    template = "devanagari.karaoke"
    params = {}  # your own values here
