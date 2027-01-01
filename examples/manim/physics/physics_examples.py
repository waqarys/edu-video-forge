"""Standalone examples for the physics templates of the edu-video-forge Manim library.

Render one (from the repo root):
    uv run manim -qh examples/manim/physics/physics_examples.py DistanceTime
Low-resolution preview of the last frame:
    uv run manim -ql -s examples/manim/physics/physics_examples.py <ClassName>
OpenGL renderer:
    uv run manim --renderer opengl -qh examples/manim/physics/physics_examples.py DistanceTime

Change "params" on a class to use your own numbers, words or language, or pick a theme:
    params = {"title": "...", "theme": "chalkboard"}   # slate, chalkboard, notebook, sunshine, ocean, berry
"""
from edu_video_forge.manim_lib import LessonScene
from edu_video_forge.manim_lib.core import load_all

load_all()

class DistanceTime(LessonScene):
    template = "physics.distance_time"
    params = {}  # your own values here


class VelocityTime(LessonScene):
    template = "physics.velocity_time"
    params = {}  # your own values here


class FreeBody(LessonScene):
    template = "physics.free_body"
    params = {}  # your own values here


class Circuit(LessonScene):
    template = "physics.circuit"
    params = {}  # your own values here


class Reflection(LessonScene):
    template = "physics.reflection"
    params = {}  # your own values here


class Refraction(LessonScene):
    template = "physics.refraction"
    params = {}  # your own values here


class Lens(LessonScene):
    template = "physics.lens"
    params = {}  # your own values here


class Waves(LessonScene):
    template = "physics.waves"
    params = {}  # your own values here


class Magnetism(LessonScene):
    template = "physics.magnetism"
    params = {}  # your own values here


class Lever(LessonScene):
    template = "physics.lever"
    params = {}  # your own values here
