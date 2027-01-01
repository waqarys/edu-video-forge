"""Standalone examples for the maths templates of the edu-video-forge Manim library.

Render one (from the repo root):
    uv run manim -qh examples/manim/maths/maths_examples.py NumberLine
Low-resolution preview of the last frame:
    uv run manim -ql -s examples/manim/maths/maths_examples.py <ClassName>
OpenGL renderer:
    uv run manim --renderer opengl -qh examples/manim/maths/maths_examples.py NumberLine

Change "params" on a class to use your own numbers, words or language, or pick a theme:
    params = {"title": "...", "theme": "chalkboard"}   # slate, chalkboard, notebook, sunshine, ocean, berry
"""
from edu_video_forge.manim_lib import LessonScene
from edu_video_forge.manim_lib.core import load_all

load_all()

class NumberLine(LessonScene):
    template = "maths.number_line"
    params = {}  # your own values here


class PlaceValue(LessonScene):
    template = "maths.place_value"
    params = {}  # your own values here


class FractionsPie(LessonScene):
    template = "maths.fractions_pie"
    params = {}  # your own values here


class FractionsBar(LessonScene):
    template = "maths.fractions_bar"
    params = {}  # your own values here


class AdditionCarrying(LessonScene):
    template = "maths.addition_carrying"
    params = {}  # your own values here


class SubtractionBorrowing(LessonScene):
    template = "maths.subtraction_borrowing"
    params = {}  # your own values here


class MultiplicationTable(LessonScene):
    template = "maths.multiplication_table"
    params = {}  # your own values here


class LongDivision(LessonScene):
    template = "maths.long_division"
    params = {}  # your own values here


class AlgebraSteps(LessonScene):
    template = "maths.algebra_steps"
    params = {}  # your own values here


class CoordinateGraph(LessonScene):
    template = "maths.coordinate_graph"
    params = {}  # your own values here


class Angles(LessonScene):
    template = "maths.angles"
    params = {}  # your own values here


class Triangles(LessonScene):
    template = "maths.triangles"
    params = {}  # your own values here


class Circles(LessonScene):
    template = "maths.circles"
    params = {}  # your own values here


class Pythagoras(LessonScene):
    template = "maths.pythagoras"
    params = {}  # your own values here


class Area(LessonScene):
    template = "maths.area"
    params = {}  # your own values here


class BarChart(LessonScene):
    template = "maths.bar_chart"
    params = {}  # your own values here


class PieChart(LessonScene):
    template = "maths.pie_chart"
    params = {}  # your own values here
