"""Standalone examples for the biology templates of the edu-video-forge Manim library.

Render one (from the repo root):
    uv run manim -qh examples/manim/biology/biology_examples.py PlantCell
Low-resolution preview of the last frame:
    uv run manim -ql -s examples/manim/biology/biology_examples.py <ClassName>
OpenGL renderer:
    uv run manim --renderer opengl -qh examples/manim/biology/biology_examples.py PlantCell

Change "params" on a class to use your own numbers, words or language, or pick a theme:
    params = {"title": "...", "theme": "chalkboard"}   # slate, chalkboard, notebook, sunshine, ocean, berry
"""
from edu_video_forge.manim_lib import LessonScene
from edu_video_forge.manim_lib.core import load_all

load_all()

class PlantCell(LessonScene):
    template = "biology.plant_cell"
    params = {}  # your own values here


class AnimalCell(LessonScene):
    template = "biology.animal_cell"
    params = {}  # your own values here


class Organ(LessonScene):
    template = "biology.organ"
    params = {}  # your own values here


class ProcessFlow(LessonScene):
    template = "biology.process_flow"
    params = {}  # your own values here


class Photosynthesis(LessonScene):
    template = "biology.photosynthesis"
    params = {}  # your own values here


class Digestion(LessonScene):
    template = "biology.digestion"
    params = {}  # your own values here
