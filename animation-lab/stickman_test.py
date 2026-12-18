"""Uji coba Manim: stickman melambai. Render: manim -ql stickman_test.py Wave"""
from manim import *


class Wave(Scene):
    def construct(self):
        self.camera.background_color = "#FEFEFC"
        c = BLACK
        head = Circle(0.35, color=c, stroke_width=6).shift(UP * 1.6)
        body = Line(UP * 1.25, DOWN * 0.3, color=c, stroke_width=6)
        leg_l = Line(DOWN * 0.3, DOWN * 1.5 + LEFT * 0.5, color=c, stroke_width=6)
        leg_r = Line(DOWN * 0.3, DOWN * 1.5 + RIGHT * 0.5, color=c, stroke_width=6)
        arm_l = Line(UP * 0.8, UP * 0.1 + LEFT * 0.7, color=c, stroke_width=6)
        arm_r = Line(UP * 0.8, UP * 1.5 + RIGHT * 0.7, color=c, stroke_width=6)
        man = VGroup(head, body, leg_l, leg_r, arm_l, arm_r)
        text = Text("Halo!", color=c, font_size=48).next_to(head, UP + RIGHT)

        self.play(Create(man), run_time=1.2)
        self.play(Write(text), run_time=0.5)
        for _ in range(3):
            self.play(Rotate(arm_r, -0.5, about_point=UP * 0.8), run_time=0.25)
            self.play(Rotate(arm_r, 0.5, about_point=UP * 0.8), run_time=0.25)
        self.wait(0.3)
