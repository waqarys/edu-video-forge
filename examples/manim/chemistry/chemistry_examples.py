"""Standalone examples for the chemistry templates of the edu-video-forge Manim library.

Render one (from the repo root):
    uv run manim -qh examples/manim/chemistry/chemistry_examples.py BohrModel
Low-resolution preview of the last frame:
    uv run manim -ql -s examples/manim/chemistry/chemistry_examples.py <ClassName>
OpenGL renderer:
    uv run manim --renderer opengl -qh examples/manim/chemistry/chemistry_examples.py BohrModel

Change "params" on a class to use your own numbers, words or language, or pick a theme:
    params = {"title": "...", "theme": "chalkboard"}   # slate, chalkboard, notebook, sunshine, ocean, berry
"""
from edu_video_forge.manim_lib import LessonScene
from edu_video_forge.manim_lib.core import load_all

load_all()

class BohrModel(LessonScene):
    template = "chemistry.bohr_model"
    params = {}  # your own values here


class ElectronConfiguration(LessonScene):
    template = "chemistry.electron_configuration"
    params = {}  # your own values here


class PeriodicTable(LessonScene):
    template = "chemistry.periodic_table"
    params = {}  # your own values here


class EquationBalancing(LessonScene):
    template = "chemistry.equation_balancing"
    params = {}  # your own values here


class Molecule(LessonScene):
    template = "chemistry.molecule"
    params = {}  # your own values here


class PhScale(LessonScene):
    template = "chemistry.ph_scale"
    params = {}  # your own values here


class ParticleMotion(LessonScene):
    template = "chemistry.particle_motion"
    params = {}  # your own values here
