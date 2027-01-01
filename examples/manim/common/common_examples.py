"""Standalone examples for the common templates of the edu-video-forge Manim library.

Render one (from the repo root):
    uv run manim -qh examples/manim/common/common_examples.py TitleCard
Low-resolution preview of the last frame:
    uv run manim -ql -s examples/manim/common/common_examples.py <ClassName>
OpenGL renderer:
    uv run manim --renderer opengl -qh examples/manim/common/common_examples.py TitleCard

Change "params" on a class to use your own numbers, words or language, or pick a theme:
    params = {"title": "...", "theme": "chalkboard"}   # slate, chalkboard, notebook, sunshine, ocean, berry
"""
from edu_video_forge.manim_lib import LessonScene
from edu_video_forge.manim_lib.core import load_all

load_all()

class TitleCard(LessonScene):
    template = "common.title_card"
    params = {}  # your own values here


class RecapCard(LessonScene):
    template = "common.recap_card"
    params = {}  # your own values here


class QuizCard(LessonScene):
    template = "common.quiz_card"
    params = {}  # your own values here


class Handwriting(LessonScene):
    template = "common.handwriting"
    params = {}  # your own values here


class PointerDemo(LessonScene):
    template = "common.pointer_demo"
    params = {}  # your own values here
