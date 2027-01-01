"""Hand-written Manim scene for the manual demo (Class 3: 47 + 26 with carrying).

Written by hand so the lesson shows a custom scene. Run it standalone:
    manim -qh manim/carrying_scene.py CarryingByHand
Or through the lesson:  uv run evf preview <lesson> s03
"""
from manim import DOWN, LEFT, RIGHT, UP, FadeIn, Line, Scene, Text, VGroup, Write


class CarryingByHand(Scene):
    def construct(self):
        self.camera.background_color = "#FFFDF5"
        title = Text("47 + 26 in columns", font_size=52, color="#1F3A93").to_edge(UP)
        self.play(Write(title))

        def col(text, x, y, color="#263238", size=96):
            return Text(text, font_size=size, color=color).move_to([x, y, 0])

        tens_x, ones_x = -0.6, 0.6
        rows = VGroup(
            col("4", tens_x, 1.2), col("7", ones_x, 1.2),
            col("+", -1.8, 0.0), col("2", tens_x, 0.0), col("6", ones_x, 0.0),
        )
        rule = Line([-2.2, -0.7, 0], [1.3, -0.7, 0], color="#263238", stroke_width=6)
        self.play(FadeIn(rows), Write(rule))
        self.wait(0.5)

        ones = col("3", ones_x, -1.4, "#2E7D32")
        carry = col("1", tens_x, 2.2, "#E53935", 56)
        self.play(Write(ones))
        self.play(FadeIn(carry, shift=UP * 0.3))
        self.wait(0.5)

        tens = col("7", tens_x, -1.4, "#2E7D32")
        self.play(Write(tens))
        answer = Text("47 + 26 = 73", font_size=64, color="#E65100").next_to(rule, DOWN, buff=1.6)
        self.play(Write(answer))
        self.wait(1.5)
