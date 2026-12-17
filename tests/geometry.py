# encoding: utf-8
import unittest
from . import PlotDeviceTestCase, reference
from plotdevice import *
from plotdevice import DeviceError

class GeometryTests(PlotDeviceTestCase):
    @reference('geometry/graphics_state7.png')
    def test_graphics_state7(self):
        # tut/Geometry (1)
        size(280, 80)
        rect(20, 20, 40, 40)
        with transform():
            rotate(-45)
            rect(120, 20, 40, 40)
        rect(220, 20, 40, 40)

    @reference('geometry/math-angle.png')
    def test_math_angle(self):
        # tut/Geometry (2)
        size(194, 194)
        r = 2.0
        origin = Point(WIDTH/2, HEIGHT/2)
        
        for i in range(5):
            pt = Point(random(WIDTH), random(HEIGHT))
            arc(pt, r)
        
            a = origin.angle(pt)
            with transform(CORNER):
                translate(origin.x, origin.y)
                rotate(a)
                arrow(30, 0, 10)

    @reference('geometry/math-coordinates.png')
    def test_math_coordinates(self):
        # tut/Geometry (3)
        size(194, 194)
        r = 2.0
        origin = Point(WIDTH/2, HEIGHT/2)
        arc(origin, r) # a.k.a. arc(origin.x, origin.y, r)
        
        for i in range(10):
            a = 36*i
            pt = origin.coordinates(85, a)
            arc(pt, r)
            line(origin, pt)

    @reference('geometry/math-perpendicular.png')
    def test_math_perpendicular(self):
        # tut/Geometry (4)
        size(194, 194)
        stroke(0.5) and nofill()
        path = oval(45, 45, 105, 105)
        for t in range(50):
            curve = path.point(t/50.0)
            a = curve.angle(curve.ctrl2)
            with transform(CORNER):
                translate(curve.x, curve.y)
                rotate(a-90) # rotate by 90°
                line(0, 0, 35, 0)

    @reference('geometry/math-angles.png')
    def test_math_angles(self):
        # tut/Geometry (5)
        size(109, 177)
        with stroke(0), nofill():
            arc(50,25, 25, range=180)
        
            geometry(RADIANS)
            arc(50,75, 25, range=pi)
        
            geometry(PERCENT)
            arc(50,125, 25, range=.5)

    @reference('geometry/point-angle.png')
    def test_point_angle(self):
        # ref/Misc/types/Point
        size(125, 125)
        src = Point(25,75)
        dst = Point(75,25)
        theta = src.angle(dst)
        arc(src, 4, fill='red')
        arc(dst, 4, fill='orange')
        with pen(dash=5), stroke(.5), nofill():
            arc(src, 32, range=theta)
        self.assertAlmostEqual(theta, -45.0)

    @reference('geometry/point-distance.png')
    def test_point_distance(self):
        # ref/Misc/types/Point
        size(125, 125)
        src = Point(25,25)
        dst = Point(100,100)
        length = src.distance(dst)
        with pen(dash=5), stroke(.8):
            line(src, dst)
        arc(src, 4, fill='red')
        arc(dst, 4, fill='orange')
        self.assertAlmostEqual(length, 106.066017178)

    def test_curves_stand_in_for_points(self):
        # a Curve acts as its endpoint, and a CLOSE has none
        start, end, close = list(bezier([(0, 0), (30, 40)], close=True, plot=False))[:3]
        self.assertEqual(Point(end), Point(30, 40))
        self.assertEqual(start.distance(end), 50)
        self.assertEqual(Point(0, 0).distance(end), 50)
        self.assertAlmostEqual(start.angle(end), Point(0, 0).angle(30, 40))
        self.assertEqual(Point(1, 1) + end, Point(31, 41))
        self.assertEqual(line(start, end, plot=False).bounds, Region(0, 0, 30, 40))
        self.assertEqual(arc(end, 5, plot=False).bounds, Region(25, 35, 10, 10))
        self.assertEqual(Point(0, 0).reflect(end), Point(0, 0).reflect(Point(30, 40)))
        self.assertTrue(end == Point(30, 40) and Point(30, 40) == end)
        self.assertFalse(end == (30, 40) or end == 'rgb' or end == None or close == Point(0, 0))
        with self.assertRaisesRegex(DeviceError, 'CLOSE'):
            x, y = close
        with self.assertRaisesRegex(DeviceError, 'CLOSE'):
            Point(close)
        with self.assertRaisesRegex(DeviceError, 'CLOSE'):
            Point(0, 0).distance(close)
        with self.assertRaisesRegex(DeviceError, 'CLOSE'):
            Point(1, 1) + close

    @reference('geometry/point-reflect.png')
    def test_point_reflect(self):
        # ref/Misc/types/Point
        size(125, 125)
        origin = Point(50,50)
        src = Point(25,40)
        dst = origin.reflect(src, d=2.0)
        arc(src, 4, fill='red')
        arc(dst, 4, fill='orange')
        arc(origin, 4, fill=.7)

    def test_point_reflect_uses_the_geometry_unit(self):
        # the angle is read in the canvas's unit, and is a half turn unless given
        origin, src = Point(20, 30), Point(70, 10)
        near = lambda pt: tuple(round(v, 6) for v in pt)
        geometry(DEGREES)
        flipped, quarter = near(origin.reflect(src)), near(origin.reflect(src, 1.0, 90))
        self.assertEqual(flipped, (-30, 50))
        self.assertEqual(flipped, near(origin.reflect(src, a=180)))
        for unit, half, turn in ((RADIANS, pi, pi / 2), (PERCENT, .5, .25)):
            geometry(unit)
            self.assertEqual(near(origin.reflect(src)), flipped)
            self.assertEqual(near(origin.reflect(src, a=half)), flipped)
            self.assertEqual(near(origin.reflect(src, 1.0, turn)), quarter)
            self.assertEqual(near(list(bezier([origin, src], plot=False))[0].reflect(src, a=turn)), quarter) # a Curve's is the same

    @reference('geometry/point-coordinates.png')
    def test_point_coordinates(self):
        # ref/Misc/types/Point
        size(125, 125)
        origin = Point(50,50)
        dst = origin.coordinates(50, 45)
        arc(origin, 4, fill=.7)
        arc(dst, 4, fill='orange')
        with pen(dash=3), stroke(.5), nofill():
            arc(origin, 25, range=45)

    def test_pair_arithmetic(self):
        p = Point(4, 8)
        self.assertEqual(2 / p, Point(0.5, 0.25))
        self.assertEqual(p / 2, Point(2, 4))
        self.assertEqual(20 // p, Point(5, 2))
        self.assertEqual(10 - p, Point(6, 2))
        self.assertEqual((1, 2) + p, Point(5, 10))
        self.assertEqual(Size(4, 6) * Size(2, 3), Size(8, 18))

    def test_region_comparisons(self):
        # a Region equals another with the same origin & size, and nothing that isn't one
        box = Region(10, 20, 30, 40)
        self.assertEqual(box, Region((10, 20), (30, 40)))
        self.assertNotEqual(box, Region(10, 20, 30, 41))
        for other in ('rgb', 7, None, object()):
            self.assertNotEqual(box, other)

    @reference('geometry/region-intersect.png')
    def test_region_intersect(self):
        # ref/Misc/types/Region
        size(125, 125)
        r1 = Region(20,20, 40,30)
        r2 = Region(40,40, 30,40)
        overlap = r1.intersect(r2)
        with nofill(), stroke(.7):
            rect(r1)
            rect(r2)
            rect(overlap, stroke='red', dash=3)

    @reference('geometry/region-union.png')
    def test_region_union(self):
        # ref/Misc/types/Region
        size(125, 125)
        r1 = Region(20,20, 40,30)
        r2 = Region(40,40, 30,40)
        union = r1.union(r2)
        with nofill(), stroke(.7):
            rect(r1)
            rect(r2)
            rect(union, stroke='red', dash=3)

    @reference('geometry/region-shift.png')
    def test_region_shift(self):
        # ref/Misc/types/Region
        size(125, 125)
        r = Region(20,20, 40,30)
        shifted = r.shift(20,15)
        nofill()
        rect(r, stroke=.7)
        rect(shifted, stroke='red', dash=3)

    @reference('geometry/region-inset.png')
    def test_region_inset(self):
        # ref/Misc/types/Region
        size(125, 125)
        r = Region(30,40, 60,40)
        shrunk = r.inset(20,5)
        grown = r.inset(-20)
        nofill()
        rect(r, stroke=.7)
        rect(shrunk, stroke='orange', dash=3)
        rect(grown, stroke='red', dash=3)

    def test_region_transform(self):
        # a transformed region bounds the transformed rect
        size(125, 125)
        r = Region(10, 20, 100, 50)
        xf = Transform()
        xf.rotate(-30)
        xf.skew(10, 0)
        got, want = xf.apply(r), xf.apply(rect(r, plot=False)).bounds
        for a, b in zip((got.x, got.y, got.w, got.h), (want.x, want.y, want.w, want.h)):
            self.assertAlmostEqual(a, b)

    @reference('geometry/reset.jpg')
    def test_reset(self):
        # ref/Transform/commands/reset()
        size(125, 125)
        font(14), fill(0.2)
        
        rotate(-90)
        text("one", 30, 80)
        text("two", 45, 80)
        
        reset()
        text("three", 70, 80)

    @reference('geometry/rotate.jpg')
    def test_rotate(self):
        # ref/Transform/commands/rotate()
        size(125, 125)
        fill(0.2)
        rotate(45)
        rect(30, 30, 40, 40)

    @reference('geometry/scale.png')
    def test_scale(self):
        # ref/Transform/commands/scale()
        size(125, 125)
        fill(0.2)
        poly(30,30, 20)
        scale(0.5)
        poly(70,30, 20)

    @reference('geometry/skew.jpg')
    def test_skew(self):
        # ref/Transform/commands/skew()
        size(125, 125)
        fill(0.2)
        skew(10.0)
        rect(20, 10, 40, 40)

    def test_rotate_turns_clockwise(self):
        # positive angles turn clockwise, as they're measured, unless transform(ccw=True) asks for 1.0's direction
        size(100, 100)
        turned = lambda xf: tuple(round(v, 6) for v in xf.apply(Point(10, 0)))
        self.assertEqual(turned(Transform().rotate(90)), (0, 10))
        self.assertEqual(Point(0, 0).angle(Point(0, 10)), 90)
        for unit in ({'degrees': 90}, {'radians': pi / 2}, {'percent': .25}):
            self.assertEqual(turned(Transform().rotate(**unit)), (0, 10))
        leaning = tuple(Transform().skew(20).matrix)

        with transform(ccw=True):
            self.assertEqual(turned(Transform().rotate(90)), (0, -10))
            self.assertEqual(turned(Transform().rotate(radians=pi / 2)), (0, -10))
            self.assertEqual(tuple(Transform().skew(20).matrix), leaning) # only rotation is reversed
            box = rect(0, 0, 10, 10, plot=False).rotate(30)
            rotate(30)
            drawn = rect(0, 0, 10, 10, plot=False)
        self.assertEqual(turned(Transform().rotate(90)), (0, 10)) # and only within the block
        for made in (box, drawn):
            self.assertEqual(tuple(made.transform.matrix), tuple(rect(0, 0, 10, 10, plot=False).rotate(-30).transform.matrix))

        transform(ccw=True)
        self.assertEqual(turned(Transform().rotate(90)), (0, -10))
        transform(ccw=False)
        self.assertEqual(turned(Transform().rotate(90)), (0, 10))

    def test_image_center_can_be_set(self):
        # an image turns around the middle of its bounds until its center is set, which then moves with x & y
        size(400, 300)
        im = image('tests/_in/plaid.png', 40, 60, width=100, plot=False)
        (x, y), (w, h) = im.bounds
        self.assertEqual(tuple(im.center), (x + w / 2, y + h / 2))
        im.center = (40, 60)
        im.x += 10
        for held in (im, im.copy(), Image(im)):
            self.assertEqual(tuple(held.center), (50, 60))

        # a turn leaves that point where it is
        im.rotate(90)
        self.assertEqual(tuple(round(v, 6) for v in im._screen_matrix[4:]), (50, 60))

        im.center = None
        self.assertEqual(tuple(im.center), (x + 10 + w / 2, y + h / 2))
        with self.assertRaises(DeviceError):
            im.center = (0, float('inf'))

        # it can be given as the image is made
        for made in (image('tests/_in/plaid.png', 40, 60, width=100, center=(40, 60), plot=False), plot(im, center=(40, 60))):
            self.assertEqual(tuple(made.center), (40, 60))

    @reference('geometry/pop.png')
    def test_pop(self):
        # ref/Transform/commands/transform()
        size(125, 125)
        fill(0.2)
        fontsize(14)
        rotate(-90)
        text("one", 40, 80)
        
        with transform():
            rotate(90)
            text("two", 40, 40)
        
        text("three", 50, 80)

    @reference('geometry/translate.jpg')
    def test_translate(self):
        # ref/Transform/commands/translate()
        size(125, 125)
        fill(0.2)
        arc(10,10, 20)
        translate(50, 50)
        arc(10,10, 20)

    @reference('geometry/push.png')
    def test_push(self):
        # ref/Transform/compat/push()
        size(125, 125)
        fill(0.2)
        fontsize(14)
        rotate(-90)
        text("one", 40, 80)
        
        push()
        rotate(90)
        text("two", 40, 40)
        pop()
        
        text("three", 50, 80)


def suite():
  suite = unittest.TestSuite()
  suite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(GeometryTests))
  return suite
