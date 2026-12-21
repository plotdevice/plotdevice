# encoding: utf-8
import unittest
from . import PlotDeviceTestCase, reference
from plotdevice import *

class PrimitivesTests(PlotDeviceTestCase):
    def _guides(self):
        # the manual's dotted crosshairs through the shapes' (75,25) origin
        with stroke('cyan'), pen(1, dash=3):
            line(0,25, WIDTH,25)
            line(75,0, 75,HEIGHT)

    @reference('primitives/primitives-arc.png')
    def test_primitives_arc(self):
        # tut/Primitives (1)
        size(150, 75)
        self._guides()
        arc(75,25, 25)

    @reference('primitives/primitives-square.png')
    def test_primitives_square(self):
        # tut/Primitives (2)
        size(150, 75)
        self._guides()
        poly(75,25, 25)

    @reference('primitives/primitives-poly.png')
    def test_primitives_poly(self):
        # tut/Primitives (3)
        size(150, 75)
        self._guides()
        poly(75,25, 25, sides=6)

    @reference('primitives/primitives-star.png')
    def test_primitives_star(self):
        # tut/Primitives (4)
        size(150, 75)
        self._guides()
        poly(75,25, 25, points=5)

    @reference('primitives/primitives-arrow.png')
    def test_primitives_arrow(self):
        # tut/Primitives (5)
        size(150, 75)
        self._guides()
        arrow(75,25, 50)

    @reference('primitives/primitives-oval.png')
    def test_primitives_oval(self):
        # tut/Primitives (6)
        size(150, 75)
        self._guides()
        oval(75,25, 50,50)

    @reference('primitives/primitives-rect.png')
    def test_primitives_rect(self):
        # tut/Primitives (7)
        size(150, 75)
        self._guides()
        rect(75,25, 50,50)

    @reference('primitives/primitives-image.png')
    def test_primitives_image(self):
        # tut/Primitives (8)
        size(150, 77)
        self._guides()
        image("tests/_in/triforce.png", 75,25)

    @reference('primitives/primitives-text.png')
    def test_primitives_text(self):
        # tut/Primitives (9)
        size(150, 75)
        self._guides()
        text("xyzzy", 75,25)

    @reference('primitives/arc-simple.png')
    def test_arc_simple(self):
        # ref/Primitives/commands/arc()
        size(125, 125)
        fill(.9)
        arc(125,125, 125)
        
        fill(.2)
        arc(40,40, 20)

    @reference('primitives/arc.png')
    def test_arc(self):
        # ref/Primitives/commands/arc()
        size(125, 125)
        nofill()
        stroke(.2)
        arc(60,60, 40, range=180)
        arc(60,60, 30, range=90, ccw=True)
        stroke('red')
        arc(60,60, 20, range=270, close=True)

    @reference('primitives/superfolia.jpg')
    def test_superfolia(self):
        # ref/Primitives/commands/image()
        size(135, 135)
        image("tests/_in/superfolia.jpg", 0, 0)

    @reference('primitives/svg-fill-rule.png')
    def test_svg_fill_rule(self):
        # two nested, same-direction subpaths with no fill-rule attribute: the
        # SVG default is nonzero, so this is a solid square (an evenodd default
        # would punch a hole in the middle)
        size(120, 120)
        image("tests/_in/svg-fill-rule.svg", 0, 0)

    @reference('primitives/svg-radial-gradient.png')
    def test_svg_radial_gradient(self):
        # yellow center fading to orange at the rim (not a flat black disc)
        size(120, 120)
        image("tests/_in/svg-radial-gradient.svg", 0, 0)

    @reference('primitives/svg-stylesheet.png')
    def test_svg_stylesheet(self):
        # fills come from a <style> block via class & id selectors: blue
        # left, orange right (not black)
        size(120, 120)
        image("tests/_in/svg-stylesheet.svg", 0, 0)

    @reference('primitives/svg-currentcolor.png')
    def test_svg_currentcolor(self):
        # fill="currentColor" resolves to the root's color attribute: a green
        # disc with a black outline
        size(120, 120)
        image("tests/_in/svg-currentcolor.svg", 0, 0)

    @reference('primitives/svg-hex3.png')
    def test_svg_hex3(self):
        # 3-digit hex is expanded per-digit: #c3f == #cc33ff
        size(120, 120)
        image("tests/_in/svg-hex3.svg", 0, 0)

    @reference('primitives/svg-nested.png')
    def test_svg_nested(self):
        # an inner <svg> with its own viewBox, positioned and scaled within
        # the outer one: an orange disc centered on the grey square
        size(120, 120)
        image("tests/_in/svg-nested.svg", 0, 0)

    @reference('primitives/svg-no-xmlns.png')
    def test_svg_no_xmlns(self):
        # a root <svg> without the xmlns attribute should still load
        size(120, 120)
        image("tests/_in/svg-no-xmlns.svg", 0, 0)

    @reference('primitives/line.jpg')
    def test_line(self):
        # ref/Primitives/commands/line()
        size(125, 125)
        pen(2)
        stroke(0.2)
        line(10, 20, 80, 80)

    @reference('primitives/oval.jpg')
    def test_oval(self):
        # ref/Primitives/commands/oval()
        size(125, 125)
        fill(0.2)
        oval(10,20, 40,40)

    @reference('primitives/poly-sides.png')
    def test_poly_sides(self):
        # ref/Primitives/commands/poly()
        size(125, 125)
        fill(.2)
        poly(30,30, 20)
        poly(80,30, 20, sides=5)
        poly(30,80, 20, sides=6)
        poly(80,80, 20, sides=8)

    @reference('primitives/poly-points.png')
    def test_poly_points(self):
        # ref/Primitives/commands/poly()
        size(125, 125)
        fill(.2)
        poly(30,30, 20, points=5)
        poly(80,30, 20, points=6)
        poly(30,80, 20, points=8)
        poly(80,80, 20, points=12)

    @reference('primitives/rect.jpg')
    def test_rect(self):
        # ref/Primitives/commands/rect()
        size(125, 125)
        fill(0.2)
        rect(10, 20, 60, 40)

    @reference('primitives/text.png')
    def test_text(self):
        # ref/Primitives/commands/text()
        size(125, 125)
        fill(0.2)
        font("Helvetica", 20)
        text("hello", 10,50)
        text("goodbye", 10,70, italic=True)

    @reference('primitives/arrow.jpg')
    def test_arrow(self):
        # ref/Primitives/compat/arrow()
        size(125, 125)
        fill(0.2)
        arrow(50, 50, 50)
        
        rotate(180)
        fill('red')
        arrow(50, 50, 50)

    @reference('primitives/star.png')
    def test_star(self):
        # ref/Primitives/compat/star()
        size(125, 125)
        fill(.75)
        star(50,50, 16, 50,25)
        
        fill(0.2)
        star(50,50, 8, 50)

    def test_winding(self):
        # every closed primitive runs clockwise, so shapes sharing a path add up rather than cutting holes
        size(100, 100)
        shapes = [rect(10,10, 80,60, plot=False), rect(10,10, 80,60, radius=10, plot=False),
                  oval(10,10, 80,60, plot=False), arc(50,50, 40, plot=False), arc(50,50, 40, range=360, plot=False),
                  poly(50,50, 40, sides=3, plot=False), poly(50,50, 40, sides=6, plot=False),
                  poly(50,50, 40, points=5, plot=False), star(50,50, 5, 40, 20, plot=False),
                  arrow(90,50, 80, plot=False), arrow(90,10, 80, type=FORTYFIVE, plot=False)]
        for shape in shapes:
            pts = [(curve.x, curve.y) for curve in shape if curve.cmd != CLOSE]
            doubled_area = sum(x1*y2 - x2*y1 for (x1,y1), (x2,y2) in zip(pts, pts[1:] + pts[:1]))
            self.assertGreater(doubled_area, 0)

        with bezier(plot=False) as both:
            rect(10,10, 80,80)
            star(50,50, 5, 30, 12)
        self.assertTrue(both.contains(50, 50))


def suite():
  suite = unittest.TestSuite()
  suite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(PrimitivesTests))
  return suite
