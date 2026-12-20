# encoding: utf-8
import sys
import math
import unittest
from os.path import join
from . import PlotDeviceTestCase, reference, tests_root
from plotdevice import *
from plotdevice import DeviceError
from AppKit import NSAffineTransform, NSBezierPath
from plotdevice.lib._native import PDPath

class DrawingTests(PlotDeviceTestCase):
    @reference('drawing/paths-transform-pre.png')
    def test_paths_transform_pre(self):
        # tut/Bezier_Paths (1)
        size(180, 180)
        font("Rockwell", "bold", 280)
        path = textpath("e", 10, 150)
        bezier(path, stroke='black', fill=None)

    @reference('drawing/paths-transform-post.png')
    def test_paths_transform_post(self):
        # tut/Bezier_Paths (2)
        size(180, 180)
        font("Rockwell", "bold", 280)
        path = textpath("e", 10, 150)
        curves = []
        for curve in path:
            curve.y += 20 # nudge the point downward
            curves.append(curve)
        
        # draw a new bezier (built from our list of Curve objects)
        bezier(curves, stroke='black', fill=None)

    @reference('drawing/paths-broken.jpg')
    def test_paths_broken(self):
        # tut/Bezier_Paths (3)
        size(334, 87)
        font("Rockwell", "bold", 90)
        path = textpath("broken", 0,80)
        
        curves = []
        for curve in path:
            if curve.cmd == CURVETO:
                curve.ctrl2.x += 5
                curve.ctrl2.y -= 10
                curve.y += 5
            curves.append(curve)
        
        with stroke(0), nofill():
            bezier(curves)

    @reference('drawing/pathmatics-contours.png')
    def test_pathmatics_contours(self):
        # tut/Bezier_Paths (4)
        size(181, 70)
        font("Rockwell", "bold", 50)
        with pen(2), nofill():
            path = textpath("@#$&!", 10, 50)
            for contour in path.contours:
                stroke(HSV, random(), 1, .8)
                bezier(contour)

    @reference('drawing/paths-compound1.png')
    def test_paths_compound1(self):
        # tut/Bezier_Paths (5)
        size(200, 270)
        stroke(0, .3) # use a translucent black
        pen(4, cap=ROUND)
        
        # draw twelve overlapping lines separately
        translate(5,5)
        for i in range(12):
            line(0, i*10, i*15, 120)
        
        # draw them as a single compound-path
        translate(0, 140)
        with bezier():
            for i in range(12):
                line(0, i*10, i*15, 120)

    @reference('drawing/paths-compound2.png')
    def test_paths_compound2(self):
        # tut/Bezier_Paths (6)
        size(200, 200)
        # capture the bezier into the `path` variable
        with bezier(plot=False) as path:
            for x,y in grid(10,10, 20,20):
                shape = choice([rect, oval])
                shape(x,y, 15,15)
        
        # apply a gradient fill color to the compound path
        fill('green', 'cyan')
        bezier(path)

    def test_paths_compound_units(self):
        # shapes transformed inside a compound path land where they would on their own, in any unit
        size(20, 20, unit=cm)
        with bezier(plot=False) as path:
            with transform():
                translate(1.5, -.5)
                rect(2, 3, 4, 2)
        (x, y), (w, h) = path.bounds
        self.assertEqual([round(v, 9) for v in (x, y, w, h)], [3.5, 2.5, 4, 2])

        transform(CENTER)
        with bezier(plot=False) as path:
            with transform():
                rotate(-30)
                rect(2, 3, 4, 2)
        self.assertAlmostEqual(path.center.x, 4)
        self.assertAlmostEqual(path.center.y, 4)

    def test_paths_xy(self):
        # a path's x & y are its fulcrum's, or else its bounds' origin
        size(100, 100)
        box = rect(10, 20, 30, 40, plot=False)
        self.assertEqual((box.x, box.y), (10, 20))
        spiky = star(50, 60, 5, 20, plot=False)
        self.assertEqual((spiky.x, spiky.y), (50, 60))
        wedge = oval(10, 20, 40, 60, range=90, plot=False)
        self.assertEqual((wedge.x, wedge.y), (10, 20)) # a partial oval's x & y are its corner, as for a full one
        self.assertEqual(tuple(wedge.center), (30, 50)) # but it turns around its ellipse's center
        shift = Transform()
        shift.translate(30, 0)
        moved = shift.apply(spiky)
        self.assertEqual((moved.x, moved.y), (80, 60)) # a transform moves the fulcrum with the shape
        self.assertEqual(tuple(moved.center), (80, 60))
        box.x, box.y = 15, 25
        self.assertEqual(tuple(box.bounds.origin), (15, 25))

    def test_paths_anchor(self):
        # x & y refer to where a path was made from, which its derived paths keep
        size(300, 200)
        xy = lambda p: (round(p.x, 6), round(p.y, 6))
        self.assertEqual(xy(line(80, 10, 20, 50, plot=False)), (80, 10)) # a line's start
        with bezier(80, 10, plot=False) as free:
            lineto(20, 50)
        self.assertEqual(xy(free), (80, 10)) # a path's first moveto
        with bezier(plot=False) as shapes:
            star(100, 100, 5, 40, 16)
            rect(30, 40, 20, 20)
        (bx, by), (bw, bh) = shapes.bounds
        self.assertEqual(xy(shapes), (100, 100)) # where the shape that starts a block was drawn
        self.assertEqual(tuple(shapes.center), (bx + bw / 2, by + bh / 2)) # though the block turns around its own middle
        with bezier(plot=False) as moved:
            translate(10, 20)
            line(80, 10, 20, 50)
        self.assertEqual(xy(moved), (90, 30)) # where that shape was drawn
        self.assertEqual(xy(Bezier([(50, 10), (10, 30), (50, 50)])), (50, 10)) # a list's first point
        self.assertEqual(xy(Bezier(line(80, 10, 20, 50, plot=False)._pdpath)), (20, 10)) # otherwise its bounds' corner

        # text's paths are placed by the baseline origin and turn around the text's fulcrum
        font('Helvetica', 40)
        live = text('Hello', 100, 120, plot=False)
        for path in (live.path, textpath('Hello', 100, 120), text('Hello', 100, 120, outline=True, plot=False)):
            self.assertEqual(xy(path), (100, 120))
            self.assertEqual(tuple(path.center), tuple(live._fulcrum))

        # derived paths keep their source's anchor
        s = star(100, 100, 5, 30, 12, plot=False)
        self.assertEqual(xy(s.union(rect(100, 100, 50, 50, plot=False))), (100, 100))
        self.assertEqual(xy(s.contours[0]), (100, 100))
        self.assertEqual(xy(line(80, 10, 20, 50, plot=False).trace(10)), (80, 10))

        # re-anchoring changes what x & y refer to without moving the path
        word = textpath('ox', 40, 150)
        o = word.contours[0]
        drawn = o._pdpath.elements()
        o.anchor = o.bounds.origin
        self.assertEqual(o._pdpath.elements(), drawn)
        self.assertEqual(xy(o), tuple(round(v, 6) for v in o.bounds.origin))
        o.x, o.y = 10, 20 # so a contour can be pulled out and placed by its own corner
        self.assertEqual(tuple(round(v, 6) for v in o.bounds.origin), (10, 20))
        for bad in (None, (float('nan'), 0), (0, float('inf')), 'corner'):
            with self.assertRaises(DeviceError):
                o.anchor = bad

        # only what starts a path sets its anchor & fulcrum, and extend() copies a path's
        added = Bezier()
        added.moveto(10, 10)
        added.lineto(50, 10)
        added.star(100, 100, 5, 20, 8)
        (bx, by), (bw, bh) = added.bounds
        self.assertEqual(tuple(added.anchor), (10, 10))
        self.assertEqual(tuple(added.center), (bx + bw / 2, by + bh / 2)) # not the star's center
        copied = Bezier()
        copied.extend(s)
        self.assertEqual((tuple(copied.anchor), tuple(copied.center)), ((100, 100), (100, 100)))

    def test_paths_center(self):
        # setting a path's center moves the point CENTER-mode transforms turn around, not the path
        size(300, 300)
        drawn = lambda p: tuple(round(v, 6) for v in Transform(p._screen_matrix).apply(PDPath(p._pdpath)).bounds())
        box = rect(80, 80, 40, 40, plot=False)
        shape = box._pdpath.elements()
        box.center = (0, 0)
        self.assertEqual(box._pdpath.elements(), shape)
        self.assertEqual((tuple(box.center), (box.x, box.y)), ((0, 0), (80, 80))) # apart from its anchor
        box.rotate(180)
        x, y, w, h = drawn(box)
        self.assertEqual((x + w / 2, y + h / 2), (-100, -100)) # turned around the canvas origin

        # a transformed path redraws around its new center, so the order of the two doesn't matter
        turned = rect(80, 80, 40, 40, plot=False)
        turned.rotate(30)
        turned.center = (0, 0)
        recentered = rect(80, 80, 40, 40, plot=False)
        recentered.center = (0, 0)
        recentered.rotate(30)
        self.assertEqual(drawn(turned), drawn(recentered))
        with transform(CORNER):
            cornered = rect(80, 80, 40, 40, plot=False)
        cornered.rotate(30)
        before = drawn(cornered)
        cornered.center = (0, 0)
        self.assertEqual(drawn(cornered), before) # corner-mode transforms ignore the center

        # a path with no anchor still reports its bounds' corner
        loose = Bezier([(10, 10), (50, 10), (50, 50)])
        loose.center = (0, 0)
        self.assertEqual((loose.x, loose.y), (10, 10))

        with self.assertRaises(DeviceError):
            box.center = (float('nan'), 0)

        # None goes back to the middle of the bounds
        box.center = None
        self.assertEqual(tuple(box.center), (100, 100))
        spiky = star(100, 100, 5, 40, 16, plot=False)
        (sx, sy), (sw, sh) = spiky.bounds
        self.assertNotEqual(tuple(spiky.center), (sx + sw / 2, sy + sh / 2))
        spiky.center = None
        self.assertEqual(tuple(spiky.center), (sx + sw / 2, sy + sh / 2))

        # a center given before the path is drawn stays where it was put, leaving the anchor to the shape
        for made in (rect(80, 80, 40, 40, center=(1, 2), plot=False), star(100, 100, 5, 40, 16, center=(1, 2), plot=False),
                     oval(10, 20, 40, 60, range=90, center=(1, 2), plot=False), bezier([(10, 10), (50, 10)], center=(1, 2), plot=False)):
            self.assertEqual(tuple(made.center), (1, 2))
        self.assertEqual((made.x, made.y), (10, 10))
        with bezier(center=(1, 2), plot=False) as block:
            moveto(10, 10)
            lineto(50, 10)
            arc(100, 100, 20)
        self.assertEqual((tuple(block.center), (block.x, block.y)), ((1, 2), (10, 10)))
        empty = Bezier()
        empty.center = (1, 2)
        empty.star(100, 100, 5, 40, 16)
        self.assertEqual((tuple(empty.center), (empty.x, empty.y)), ((1, 2), (100, 100)))
        self.assertEqual(tuple(plot(box, center=(1, 2)).center), (1, 2))
        with self.assertRaises(DeviceError):
            rect(80, 80, 40, 40, center=(float('nan'), 0), plot=False)

        # derived paths keep their source's center, so they turn as it does
        box = rect(80, 80, 40, 40, plot=False)
        box.center = (0, 0)
        self.assertEqual(tuple(box.trace(4).center), (0, 0))
        self.assertEqual(tuple(box.union(box).center), (0, 0))

    def test_paths_begun_without_a_moveto(self):
        # a path whose first verb is a lineto, curveto, or arcto starts from the origin
        straight = Bezier()
        straight.lineto(90, 20)
        self.assertEqual([(el.cmd, el.x, el.y) for el in straight], [(MOVETO, 0, 0), (LINETO, 90, 20)])
        curved = Bezier()
        curved.curveto(10, 40, 60, 40, 80, 10)
        curved.lineto(100, 100)
        self.assertEqual([(el.cmd, el.x, el.y) for el in curved], [(MOVETO, 0, 0), (CURVETO, 80, 10), (LINETO, 100, 100)])
        self.assertEqual(len(curved), 3)
        for arc_args in ((90, 20), (50, 0, 50, 50, 20)):
            cornered, explicit = Bezier(), Bezier()
            cornered.arcto(*arc_args)
            explicit.moveto(0, 0)
            explicit.arcto(*arc_args)
            self.assertEqual(cornered._pdpath.elements(), explicit._pdpath.elements())

        # and is anchored there, wherever its bounds reach
        for verb, coords in (('lineto', (-50, 20)), ('curveto', (-10, 40, -60, 40, -80, 10)), ('arcto', (-90, 20)), ('arcto', (-50, 0, -50, 50, 20))):
            implicit = Bezier()
            getattr(implicit, verb)(*coords)
            self.assertLess(implicit.bounds.x, 0)
            self.assertEqual((implicit.x, implicit.y), (0, 0))
            centered = Bezier(center=(1, 2))
            getattr(centered, verb)(*coords)
            self.assertEqual(tuple(centered.center), (1, 2)) # a center it was given stays put

    def test_arcto_ignores_the_angle_settings(self):
        # a semicircle is the same shape whatever unit and direction the script's angles use
        def semicircle():
            path = Bezier()
            path.moveto(20, 20)
            path.arcto(80, 60)
            return path._pdpath.elements()
        expected = semicircle()
        self.assertEqual(tuple(round(v, 6) for v in expected[-1][1][-1]), (80, 60))
        for unit in (RADIANS, PERCENT):
            geometry(unit)
            self.assertEqual(semicircle(), expected)
        geometry(DEGREES)
        with transform(ccw=True):
            self.assertEqual(semicircle(), expected)

    def test_equal_curves_hash_alike(self):
        a, b = [list(bezier([(10, 20), (30, 40)], plot=False)) for _ in range(2)]
        self.assertEqual(a, b)
        self.assertEqual(len(set(a + b)), 2)

    def test_paths_closepath(self):
        # closepath() closes the current subpath, once, and does nothing without one
        def triangle(x):
            moveto(x, 0)
            lineto(x + 10, 0)
            lineto(x + 5, 8)
        closes = lambda path: [el.cmd for el in path].count(CLOSE)

        with bezier(plot=False) as path:
            triangle(0)
            closepath()
            closepath()
            triangle(20)
            closepath()
        self.assertEqual(closes(path), 2)

        beginpath()
        triangle(0)
        closepath()
        triangle(20)
        self.assertEqual(closes(endpath(plot=False)), 2) # the open one is autoclosed

        with bezier(plot=False, close=True) as path:
            triangle(0)
            closepath()
        self.assertEqual(closes(path), 1)

        beginpath()
        self.assertEqual(len(endpath(plot=False)), 0)

    def test_pdpath_matches_nsbezierpath(self):
        # PDPath's shapes, closes, and transformed copies have NSBezierPath's elements and bounds
        # (its ovals and arcs are computed rather than built by ns, so their points can differ in the last bits)
        def elements(ns):
            return tuple((int(cmd), tuple((pt.x, pt.y) for pt in pts))
                         for cmd, pts in (ns.elementAtIndex_associatedPoints_(i) for i in range(ns.elementCount())))
        def assertElementsClose(got, expected):
            self.assertEqual([cmd for cmd, _ in got], [cmd for cmd, _ in expected])
            for (_, pts), (_, ns_pts) in zip(got, expected):
                for pt, ns_pt in zip(pts, ns_pts):
                    self.assertAlmostEqual(pt[0], ns_pt[0], places=9)
                    self.assertAlmostEqual(pt[1], ns_pt[1], places=9)
        p, ns = PDPath(), NSBezierPath.bezierPath()
        p.moveto(0, 0); ns.moveToPoint_((0, 0))
        p.lineto(10, 0); ns.lineToPoint_((10, 0))
        p.curveto(12, 2, 12, 6, 10, 8); ns.curveToPoint_controlPoint1_controlPoint2_((10, 8), (12, 2), (12, 6))
        p.closepath(); ns.closePath()
        p.rect(20, 0, 10, 6); ns.appendBezierPathWithRect_(((20, 0), (10, 6)))
        p.lineto(25, 12); ns.lineToPoint_((25, 12))
        p.rect(40, 0, 10, 6, 2, 2); ns.appendBezierPathWithRoundedRect_xRadius_yRadius_(((40, 0), (10, 6)), 2, 2) # short of half a side, where ns adds edges with no length
        p.oval(60, 0, 10, 6); ns.appendBezierPathWithOvalInRect_(((60, 0), (10, 6))); ns.closePath() # ovals close, unlike ns's
        p.arc(80, 3, 5, 30, 250, True); ns.appendBezierPathWithArcWithCenter_radius_startAngle_endAngle_clockwise_((80, 3), 5, 30, 250, True)
        p.arcto(90, 10, 100, 0, 3); ns.appendBezierPathWithArcFromPoint_toPoint_radius_((90, 10), (100, 0), 3)
        assertElementsClose(p.elements(), elements(ns))
        self.assertEqual(len(p), ns.elementCount())
        (x, y), (w, h) = ns.bounds()
        for got, expected in zip(p.bounds(), (x, y, w, h)):
            self.assertAlmostEqual(got, expected, places=9)

        xf = NSAffineTransform.transform()
        xf.rotateByDegrees_(30)
        xf.translateXBy_yBy_(4, -2)
        assertElementsClose(p.transformed(tuple(xf.transformStruct())).elements(), elements(xf.transformBezierPath_(ns)))
        both = NSBezierPath.bezierPath()
        both.appendBezierPath_(ns)
        both.appendBezierPath_(xf.transformBezierPath_(ns))
        added = PDPath()
        added.add(p)
        added.add(p, tuple(xf.transformStruct()))
        assertElementsClose(added.elements(), elements(both))
        assertElementsClose(PDPath(ns).elements(), elements(ns.copy())) # an oval's last point lands on its first
        assertElementsClose(PDPath(p).elements(), elements(ns.copy()))

    def test_pdpath_drops_segments_that_go_nowhere(self):
        # cg's path booleans cut a curve short when a segment beside it goes nowhere or it ends a hair off its subpath's start
        def cmds(path):
            return [cmd for cmd, _ in path.elements()]
        pill = PDPath()
        pill.rect(0, 0, 10, 6, 2, 3) # its vertical edges have no length
        self.assertEqual(cmds(pill), [0, 2, 2, 1, 2, 2, 3, 0])

        after = PDPath()
        after.moveto(0, 0); after.curveto(0, 5, 10, 5, 10, 0); after.lineto(10, 0); after.curveto(10, 0, 10, 0, 10, 0)
        self.assertEqual(cmds(after), [0, 2])

        before = PDPath()
        before.moveto(5, 0); before.arcto(10, 0, 10, 5, 5) # ns leads the arc with a line to where it already is
        self.assertEqual(cmds(before), [0, 2])

        ring = PDPath()
        ring.moveto(15, 10); ring.arc(10, 10, 5, 0, 360, False) # an arc needs no line to where it starts
        self.assertEqual(cmds(ring), [0, 2, 2, 2, 2])

        dot = PDPath()
        dot.moveto(5, 5); dot.lineto(5, 5) # on its own it's still a dot
        self.assertEqual(cmds(dot), [0, 1])

        loop = PDPath()
        loop.moveto(3, 4); loop.curveto(3, 9, 13, 9, 13, 4); loop.curveto(13, -1, 3, -1, 3 + 1e-13, 4 - 1e-13)
        self.assertEqual(loop.elements()[-1][1][-1], (3.0, 4.0))

    def test_pdpath_rejects_nonfinite_values(self):
        # NaN and infinity raise rather than leaving a path cg has silently shortened
        for bad in (float('nan'), float('inf')):
            p = PDPath()
            p.moveto(0, 0)
            for call in (lambda: p.moveto(bad, 0), lambda: p.lineto(0, bad), lambda: p.curveto(bad, 0, 1, 1, 2, 2),
                         lambda: p.rect(0, 0, bad, 10), lambda: p.oval(bad, 0, 10, 10), lambda: p.arc(0, 0, bad, 0, 90, 0),
                         lambda: p.arcto(bad, 0, 10, 10, 3), lambda: p.transformed((1, 0, 0, bad, 0, 0))):
                with self.assertRaisesRegex(ValueError, 'NaN or infinity'):
                    call()
            self.assertEqual(len(p), len(p.elements()))
        ns = NSBezierPath.bezierPathWithRect_(((0, 0), (float('inf'), 10))) # appkit keeps infinity in a rect
        with self.assertRaisesRegex(ValueError, 'NaN or infinity'):
            PDPath(ns)

    @reference('drawing/paths-flat-union.png')
    def test_paths_flat_union(self):
        # tut/Bezier_Paths (7)
        size(175, 109)
        path1 = arc( 50,50, 40, plot=False)
        path2 = arc(100,50, 40, plot=False)
        compound = path1.union(path2)
        with stroke(0), nofill():
            bezier(compound)

    @reference('drawing/paths-flat-intersect.png')
    def test_paths_flat_intersect(self):
        # tut/Bezier_Paths (8)
        size(175, 109)
        path1 = arc( 50,50, 40, plot=False)
        path2 = arc(100,50, 40, plot=False)
        compound = path1.intersect(path2)
        with stroke(0), nofill():
            bezier(compound)

    @reference('drawing/paths-flat-difference.png')
    def test_paths_flat_difference(self):
        # tut/Bezier_Paths (9)
        size(175, 109)
        path1 = arc( 50,50, 40, plot=False)
        path2 = arc(100,50, 40, plot=False)
        compound = path1.difference(path2)
        with stroke(0), nofill():
            bezier(compound)

    @reference('drawing/paths-flat-xor.png')
    def test_paths_flat_xor(self):
        # tut/Bezier_Paths (10)
        size(175, 109)
        path1 = arc( 50,50, 40, plot=False)
        path2 = arc(100,50, 40, plot=False)
        compound = path1.xor(path2)
        with stroke(0), fill(0.8):
            bezier(compound)

    @reference('drawing/paths-trace.png')
    def test_paths_trace(self):
        # trace() converts a path's stroke footprint into an equivalent,
        # independently-fillable outline -- here a ring twice as wide as the
        # source circle's own outline
        size(125, 125)
        path = arc(62.5, 62.5, 40, plot=False)
        outline = path.trace(nib=16, cap=BUTT, join=MITER)
        self.assertEqual((outline.x, outline.y), (path.x, path.y)) # placed by the arc's center
        with stroke(None), fill(0.2):
            bezier(outline)

    @reference('drawing/paths-trace-default-pen.png')
    def test_paths_trace_default_pen(self):
        # omitted nib/cap/join fall back to the path's own pen() settings
        size(125, 125)
        pen(12, cap=ROUND, join=ROUND)
        path = arc(62.5, 62.5, 40, plot=False)
        pen(3, cap=BUTT, join=MITER) # the canvas's pen when tracing doesn't matter
        outline = path.trace()
        self.assertEqual(outline._pdpath.elements(), path.trace(nib=12, cap=ROUND, join=ROUND)._pdpath.elements())
        with stroke(None), fill(0.2):
            bezier(outline)

    @reference('drawing/paths-trace-union.png')
    def test_paths_trace_union(self):
        # trace() + union() composes into a stroke-aware clip/mask stencil,
        # without clip()/mask() needing any special-case stroke handling.
        # (a smooth, convex shape is used here -- a sharply-pointed star's
        # narrow arms can trip up gpc's polygon union with tiny sliver
        # artifacts where the fill and stroke-outline edges nearly coincide;
        # that's an unrelated gpc robustness limitation, not something to
        # paper over by tuning the miter limit)
        size(125, 125)
        pen(14)
        path = arc(62.5, 62.5, 30, plot=False)
        combined = path.union(path.trace())
        with stroke(None), fill(0.7):
            bezier(combined)
        # outline the original (un-widened) shape on top for visual contrast
        with stroke(0), nofill(), pen(1):
            bezier(path)

    @reference('drawing/paths-trace-union-sharp.png')
    def test_paths_trace_union_sharp(self):
        # a sharply-pointed star's narrow arms make path.trace()'s stroke
        # outline self-overlap at the concave notches between points -- under
        # an even-odd fill rule that self-overlap reads as a hole, carving
        # spurious sliver notches out of path.union(path.trace()). This is
        # the exact case that exposed that bug; it should render as a clean,
        # fully-filled star with no notches.
        size(125, 125)
        pen(10)
        path = star(62.5, 57, points=5, outer=45, inner=20, plot=False)
        combined = path.union(path.trace())
        with stroke(None), fill(0):
            bezier(combined)

    @reference('drawing/paths-inset.png')
    def test_paths_inset(self):
        # inset() shrinks/grows a path's own boundary -- distinct from
        # trace(), which converts an existing stroke into fill geometry
        size(175, 109)
        path = oval(47, 34, 80, 40, plot=False)
        with stroke(None), fill(0.85):
            bezier(path.inset(-10))
        with stroke(None), fill(0.3):
            bezier(path)
        with stroke(None), fill(0):
            bezier(path.inset(10))

        # an omitted join comes from the path's own pen, not the canvas's
        with pen(join=ROUND):
            pointy = star(87, 54, points=5, outer=30, inner=12, plot=False)
        grown = pointy.inset(-4)._pdpath.elements()
        self.assertEqual(grown, pointy.inset(-4, join=ROUND)._pdpath.elements())
        self.assertNotEqual(grown, pointy.inset(-4, join=MITER)._pdpath.elements())

    @reference('drawing/paths-inset-join.png')
    def test_paths_inset_join(self):
        # a sharply-pointed star exercises inset()'s corner styles at acute
        # angles -- the same kind of sharp/concave-corner edge case that
        # exposed the even-odd/gpc bug for trace()+union(), just reaching
        # Clipper2's offsetting code path (ClipperOffset) instead of its
        # boolean-op engine this time. Should render as three cleanly
        # offset stars with visibly different (but artifact-free) corners.
        size(175, 109)
        for x, j in ((30, MITER), (87, ROUND), (144, BEVEL)):
            star_path = star(x, 58, points=5, outer=25, inner=11, plot=False)
            grown = star_path.inset(-6, join=j)
            self.assertEqual((grown.x, grown.y), (star_path.x, star_path.y)) # placed by the star's center
            with stroke(None), fill(0.2):
                bezier(grown)

    def test_paths_inset_collapse(self):
        # shrinking by more than the shape can support should collapse
        # cleanly to an empty path, not crash or produce garbage geometry
        size(50, 50)
        path = oval(5, 5, 40, 40, plot=False)
        collapsed = path.inset(100)
        self.assertEqual(len(collapsed), 0)
        self.assertEqual(collapsed.area, 0)

    def test_paths_inset_bad_join(self):
        path = oval(0, 0, 40, 40, plot=False)
        with self.assertRaises(DeviceError):
            path.inset(5, join="bogus")

    def test_derived_paths_keep_their_sources_state(self):
        # clipper results and contours take their source's state and draw where it does,
        # whatever the canvas's state when they're made
        from plotdevice import _ctx
        from Quartz import CGDataProviderCopyData, CGImageGetDataProvider
        def pixels(path):
            clear(all)
            plot(path, stroke=None) # just the fill, since a stroke's ends can start at a different corner
            frame = _ctx.canvas.commit()
            return memoryview(CGDataProviderCopyData(CGImageGetDataProvider(frame._render_to_cgimage(1.0, 1.0)))).tobytes()
        size(100, 100)
        with transform():
            translate(10, 5)
            box = rect(20, 20, 50, 30, fill='red', stroke='green', plot=False)
        box.rotate(-30)
        fill('blue')
        rotate(-45)
        traced = box.trace(4)
        self.assertEqual((traced.fill, traced.stroke), (box.stroke, None)) # painted as the stroke was
        for derived in (box.inset(0), box.simplify(), box.union(box), box.contours[0]):
            self.assertEqual((derived.fill, derived.stroke), (box.fill, box.stroke))
            self.assertEqual(pixels(derived), pixels(box))

        # and turn around its center rather than their own bounds' middle
        wedge = oval(10, 20, 40, 60, range=90, plot=False)
        for derived in (wedge.union(wedge), wedge.trace(4), wedge.contours[0]):
            self.assertEqual(tuple(derived.center), (30, 50))

        # booleans see the other path where it's drawn
        moved = box.copy()
        moved.translate(15, 10)
        overlap = box.intersect(moved).area
        self.assertLess(overlap, box.area - 100)
        self.assertAlmostEqual(box.union(moved).area, 2 * box.area - overlap, places=1)

    def test_clipper_results_are_as_fine_in_any_unit(self):
        # curves flatten to within 0.1px and results keep their precision, whatever the canvas's unit
        for unit in (px, cm, inch):
            k = 1 / unit.basis # px in the canvas's unit
            size(400 * k, 400 * k, unit)
            circle = oval(50 * k, 50 * k, 300 * k, 300 * k, plot=False)
            for result in (circle.union(circle), circle.inset(.01 * k), circle.simplify(1e-6)):
                pts = [(el.x, el.y) for el in result if el.cmd != CLOSE]
                gaps = [abs(150 * k - math.hypot((x0 + x1) / 2 - 200 * k, (y0 + y1) / 2 - 200 * k)) for (x0, y0), (x1, y1) in zip(pts, pts[1:])]
                self.assertLess(max(gaps) / k, 0.1)

        box = rect(1, 1, 1.333, 1.777, plot=False) # in inches, where 0.01 units is 0.72px
        moved = rect(1.4567, 1.1234, 1.333, 1.777, plot=False)
        (x, y), (w, h) = box.union(moved).bounds
        self.assertAlmostEqual(x + w, 1 + 1.333 + 0.4567, places=5)
        self.assertAlmostEqual(y + h, 1 + 1.777 + 0.1234, places=5)

    @reference('drawing/paths-simplify.png')
    def test_paths_simplify(self):
        # a dense, noisy polyline (the kind of thing simplify() is actually
        # for -- traced/scanned artwork, mouse input -- not a smooth curve
        # primitive, which is already maximally compact in its native
        # bezier-curve form) should lose most of its redundant points while
        # keeping its overall silhouette
        size(125, 125)
        dense = Bezier()
        n = 120
        for i in range(n):
            t = i / n * 2 * math.pi
            r = 40 + 2 * math.sin(t * 7)  # slight wobble, not a perfect circle
            x, y = 62.5 + r * math.cos(t), 62.5 + r * math.sin(t)
            if i == 0:
                dense.moveto(x, y)
            else:
                dense.lineto(x, y)
        dense.closepath()
        simplified = dense.simplify(5.0)
        self.assertLess(len(simplified), len(dense))
        pointy = star(62.5, 62.5, points=5, outer=25, inner=11, plot=False).simplify(1.0)
        self.assertEqual((pointy.x, pointy.y), (62.5, 62.5)) # placed by the star's center
        with stroke(0), nofill(), pen(1):
            bezier(dense)
        with stroke(None), fill(0.3):
            bezier(simplified)

    def test_paths_simplify_degenerate(self):
        # a path that's already minimal shouldn't gain points -- regression
        # check for a bug where bezierPathByFlatteningPath's trailing empty
        # moveto leaked through path_to_polygon as a spurious zero-area
        # contour, which simplify() (unlike the boolean ops) then faithfully
        # preserved and returned as extra output
        size(50, 50)
        tri = Bezier()
        tri.moveto(0, 0)
        tri.lineto(40, 0)
        tri.lineto(20, 40)
        tri.closepath()
        simplified = tri.simplify(1.0)
        self.assertEqual(len(simplified.contours), 1)
        self.assertLessEqual(len(simplified), len(tri) + 1)

    def test_paths_simplify_multicontour(self):
        # simplify() must simplify each contour independently, not merge or
        # drop any of them
        size(50, 50)
        multi = Bezier()
        multi.moveto(0, 0)
        multi.lineto(20, 0)
        multi.lineto(10, 20)
        multi.closepath()
        multi.moveto(30, 0)
        multi.lineto(50, 0)
        multi.lineto(50, 20)
        multi.lineto(30, 20)
        multi.closepath()
        simplified = multi.simplify(1.0)
        self.assertEqual(len(simplified.contours), 2)

        # open contours stay open with their ends in place, two-point lines included,
        # and closed ones keep their starting corner
        multi.moveto(0, 30)
        multi.lineto(20, 30.2)
        multi.lineto(40, 30)
        multi.lineto(40, 50)
        multi.moveto(0, 40)
        multi.lineto(30, 50)
        simplified = multi.simplify(1.0)
        points = lambda c: [(el.x, el.y) for el in c if el.cmd != CLOSE]
        closes = lambda c: [el.cmd for el in c].count(CLOSE)
        tri, square, poly, line = simplified.contours
        self.assertEqual([closes(c) for c in (tri, square, poly, line)], [1, 1, 0, 0])
        self.assertEqual(points(square)[0], (30, 0))
        self.assertEqual(points(poly), [(0, 30), (40, 30), (40, 50)])
        self.assertEqual(points(line), [(0, 40), (30, 50)])

    def test_points_terminal_closed(self):
        # points()'s (and point()'s) final sample -- t=1.0 -- on a closed
        # path should deterministically land back at the contour's start,
        # not depend on which way floating-point rounding happens to fall
        # while walking through the segment lengths
        size(50, 50)
        path = Bezier()
        path.moveto(10, 10)
        path.lineto(40, 10)
        path.lineto(40, 40)
        path.lineto(10, 40)
        path.closepath()

        for amount in (2, 3, 10, 50):
            last = list(path.points(amount))[-1]
            self.assertAlmostEqual(last.x, 10)
            self.assertAlmostEqual(last.y, 10)

        last = path.point(1.0)
        self.assertAlmostEqual(last.x, 10)
        self.assertAlmostEqual(last.y, 10)

        # a glyph's outline ends with an empty contour at its advance, which isn't where the path ends
        font('Helvetica', 24)
        glyph = textpath('o', 0, 30)
        start = glyph.contours[-1][0]
        for last in (glyph.point(1.0), list(glyph.points(5))[-1]):
            self.assertAlmostEqual(last.x, start.x)
            self.assertAlmostEqual(last.y, start.y)

    def test_points_terminal_closed_regression(self):
        # concrete case that used to fail: a closed single-contour path
        # whose curve segment lengths (computed via curvelength()'s
        # numerical integration) don't sum back to exactly 1.0 after
        # normalization, so walking to t=1.0 via sequential float
        # subtraction landed one segment short of the true end -- returning
        # that segment's *start* point (36.4, 81.6) instead of the path's
        # closing point (88.3, 121.3)
        size(300, 300)
        path = Bezier()
        path.moveto(88.27067439614919, 121.32033860337843)
        path.curveto(104.66667655583079, 108.22238366948213,
                      93.61796989717415, 105.69607801799869,
                      137.93382079208237, 126.3591858790463)
        path.curveto(158.21931501065927, 103.45082857666593,
                      113.07418841217653, 88.42477435427688,
                      107.19225013723411, 88.31466000455157)
        path.lineto(76.34634743828859, 112.17512535544664)
        path.curveto(98.80484754759375, 159.83582764375234,
                      78.81003434914938, 90.47499568294214,
                      36.398958247367666, 81.58688316455398)
        path.closepath()

        last = path.point(1.0)
        self.assertAlmostEqual(last.x, 88.27067439614919)
        self.assertAlmostEqual(last.y, 121.32033860337843)

        last2 = list(path.points(2))[-1]
        self.assertAlmostEqual(last2.x, 88.27067439614919)
        self.assertAlmostEqual(last2.y, 121.32033860337843)

    def test_points_contour_boundary(self):
        # a t landing exactly on the seam between two contours (rather than
        # within either one) used to resolve to the *end of the previous*
        # contour (100, 0); it should resolve to the *start of the next*
        # contour (500, 500) instead
        size(700, 700)
        path = Bezier()
        path.moveto(0, 0)
        path.lineto(100, 0)     # contour 1: length 100, open
        path.moveto(500, 500)
        path.lineto(600, 500)   # contour 2: length 100, open

        mid = path.point(0.5)
        self.assertAlmostEqual(mid.x, 500)
        self.assertAlmostEqual(mid.y, 500)

        pts = list(path.points(3)) # t = 0.0, 0.5, 1.0
        self.assertAlmostEqual(pts[1].x, 500)
        self.assertAlmostEqual(pts[1].y, 500)

    def test_points_subrange(self):
        # start/end restrict the sweep to a sub-range of the path instead of
        # always covering the whole 0.0-1.0 span
        size(100, 100)
        path = Bezier()
        path.moveto(0, 0)
        path.lineto(100, 0)

        pts = list(path.points(5, start=0.25, end=0.75))
        self.assertEqual(len(pts), 5)
        self.assertAlmostEqual(pts[0].x, 25)
        self.assertAlmostEqual(pts[-1].x, 75)
        for pt, x in zip(pts, (25, 37.5, 50, 62.5, 75)):
            self.assertAlmostEqual(pt.x, x)
            self.assertAlmostEqual(pt.y, 0)

        # out-of-range start/end are clamped rather than extrapolated
        clamped = list(path.points(3, start=-1, end=2))
        self.assertAlmostEqual(clamped[0].x, 0)
        self.assertAlmostEqual(clamped[-1].x, 100)

        # a single point in a sub-range lands on its start, not on t=0.0
        single = list(path.points(1, start=0.3, end=0.9))
        self.assertEqual(len(single), 1)
        self.assertAlmostEqual(single[0].x, 30)

        # a path with no segments has nothing to sample
        blank, lone = Bezier(), Bezier()
        lone.moveto(0, 0)
        for path in (blank, lone):
            self.assertRaises(DeviceError, path.point, 0.0)
            self.assertRaises(DeviceError, list, path.points())

    def test_area(self):
        size(50, 50)
        path = rect(0, 0, 40, 25, plot=False)
        self.assertAlmostEqual(path.area, 40 * 25)

    def test_area_hole(self):
        # area() must net out holes correctly for boolean-op-produced shapes
        # (whose contours are already consistently wound by Clipper2 itself)
        # -- an annulus's area should be pi*r_outer^2 - pi*r_inner^2, not the
        # sum of both circles' areas
        size(120, 120)
        outer = oval(0, 0, 100, 100, plot=False)
        inner = oval(25, 25, 50, 50, plot=False)
        annulus = outer.difference(inner)
        expected = math.pi * 50**2 - math.pi * 25**2
        self.assertAlmostEqual(annulus.area, expected, delta=expected * 0.02)

    def test_area_opposite_windings(self):
        # contours wound the other way add where they don't overlap (star winds clockwise, rect counterclockwise)
        size(150, 50)
        with bezier(plot=False) as path:
            rect(0, 0, 30, 30)
            star(100, 15, 5, 15, 6)
        self.assertAlmostEqual(path.area, 900 + star(100, 15, 5, 15, 6, plot=False).area, places=4)

        # and a hand-made hole still subtracts
        path = Bezier()
        path.extend([(0, 0), (30, 0), (30, 30), (0, 30)])
        path.closepath()
        path.moveto(10, 10)
        for pt in [(10, 20), (20, 20), (20, 10)]:
            path.lineto(*pt)
        path.closepath()
        self.assertAlmostEqual(path.area, 800, places=4)

    @reference('drawing/color-gradients1.png')
    def test_color_gradients1(self):
        # tut/Color (11)
        size(99, 275)
        stroke('#aaa')
        
        fill('black', 'white')
        rect(20,20,75,75)
        
        fill('black', 'white', steps=[.3,.6])
        rect(20,110,75,75)
        
        fill('black', 'red', 'white', steps=[0,.3,.6])
        oval(20,200,75,75)

    @reference('drawing/color-gradients2.png')
    def test_color_gradients2(self):
        # tut/Color (12)
        size(97, 277)
        stroke('#aaa')
        
        fill('black', 'white', angle=0)
        rect(20,20,75,75)
        
        fill('black', 'white', angle=45, steps=[.3,.6])
        rect(20,110,75,75)
        
        fill('black', 'red', 'white', angle=180, steps=[0,.3,.6])
        oval(20,200,75,75)

    @reference('drawing/color-gradients3.png')
    def test_color_gradients3(self):
        # tut/Color (13)
        size(200, 200)
        background(None)
        
        fill('black', ('black',0), center=[-1,-1])
        rect(20,20,75,75)
        
        fill('black', ('black',0), center=[1,-1])
        rect(100,20,75,75)
        
        fill('black', ('black',0), center=[-1,1])
        rect(20,100,75,75)
        
        fill('black', ('black',0), center=[1,1])
        rect(100,100,75,75)

    @reference('drawing/color-pattern.png')
    def test_color_pattern(self):
        # tut/Color (14)
        size(150, 90)
        background('tests/_in/macpaint-dark.png')
        with fill('http://plotdevice.io/data/macpaint-tile.png'):
            poly(45,45,25, sides=5)
        with fill(image('tests/_in/macpaint-thatch.png')):
            rect(80,20,50,50)

    def test_stroke_takes_images_and_paths(self):
        # stroke() makes a pattern from an image or a path, as fill() does, and so do the stroke= & fill= kwargs
        from plotdevice import _ctx
        from Quartz import CGDataProviderCopyData, CGImageGetDataProvider
        def drawn(*args, inline=False):
            clear(all)
            size(100, 100)
            nofill()
            strokewidth(20)
            if inline:
                rect(20, 20, 60, 60, stroke=args[0])
            else:
                stroke(*args)
                rect(20, 20, 60, 60)
            frame = _ctx.canvas.commit()
            pixels = memoryview(CGDataProviderCopyData(CGImageGetDataProvider(frame._render_to_cgimage(1.0, 1.0)))).tobytes()
            return len(frame.grobs), pixels
        path = 'tests/_in/macpaint-thatch.png'
        made = drawn(Pattern(path))
        self.assertEqual(drawn(path), made)
        self.assertEqual(drawn(image(path)), made) # the image isn't also drawn on its own
        for src in (path, Pattern(path)):
            self.assertEqual(drawn(src, inline=True), made)
        self.assertEqual(drawn(image(path), inline=True), made)
        with pattern(10, 10) as tile:
            oval(0, 0, 10, 10)
        self.assertIsInstance(rect(0, 0, 10, 10, fill=tile).fill, Pattern)
        self.assertIsInstance(text('Hm', 0, 30, fill=path).fill, Pattern)
        self.assertIsInstance(stylesheet('tiled', fill=tile)['fill'], Pattern)

    def test_patterns_tile_from_where_their_image_would_draw(self):
        # a pattern's tiles follow its image's position & size, at the render's scale
        from plotdevice import _ctx
        from Quartz import CGDataProviderCopyData, CGImageGetDataProvider
        def drawn(paint, box, dpr):
            clear(all)
            size(100, 100)
            background('white')
            if box is None:
                paint.draw()
            else:
                with clip(rect(*box, plot=False)):
                    rect(0, 0, 100, 100, fill=paint)
            frame = _ctx.canvas.commit()
            return memoryview(CGDataProviderCopyData(CGImageGetDataProvider(frame._render_to_cgimage(1.0, dpr)))).tobytes()
        for path in ('tests/_in/plaid.png', 'tests/_in/tiny-triangle.pdf', 'tests/_in/vector-fill.svg'):
            img = image(path, 13, 7, width=40, plot=False)
            box = tuple(img.bounds.origin) + tuple(img.bounds.size)
            for dpr in (1.0, 2.0):
                tiled, direct = drawn(Pattern(img), box, dpr), drawn(img, None, dpr)
                if path.endswith('.png'):
                    # core image and core graphics resample bitmaps slightly differently
                    mean = sum(abs(a - b) for a, b in zip(tiled, direct)) / len(direct)
                    self.assertLess(mean, 2, (path, dpr))
                else:
                    self.assertEqual(tiled, direct, (path, dpr))

    def test_patterns_take_images_placement(self):
        # Pattern(src, width=..., x=..., y=...) tiles as an image(src, x, y, width=...) fill does
        from plotdevice import _ctx
        from Quartz import CGDataProviderCopyData, CGImageGetDataProvider
        def drawn(paint):
            clear(all)
            size(100, 100)
            fill(paint)
            rect(0, 0, 100, 100)
            frame = _ctx.canvas.commit()
            return memoryview(CGDataProviderCopyData(CGImageGetDataProvider(frame._render_to_cgimage(1.0, 2.0)))).tobytes()
        path = 'tests/_in/plaid.png'
        self.assertEqual(drawn(Pattern(path, width=40, x=13, y=7)), drawn(image(path, 13, 7, width=40, plot=False)))
        img = image(path, 50, 50, width=30, plot=False)
        self.assertEqual(drawn(Pattern(img, x=13, y=7)), drawn(image(img, 13, 7, plot=False))) # overriding its own place
        self.assertEqual(drawn(Pattern(Pattern(path), x=5)), drawn(image(path, x=5, plot=False)))
        with self.assertRaises(TypeError):
            Pattern(path, angle=45)

    def test_pattern_copies_resize_the_tile(self):
        # a width or height given to a copy of a pattern() tile is the tile's new size, whatever the canvas's
        from plotdevice import _ctx
        def drawn(paint):
            clear(all)
            size(100, 100)
            rect(0, 0, 100, 100, fill=paint)
            return bytes(_ctx.canvas.commit()._getImageData('png'))
        for canvas_size in [(512, 512), (200, 300), (100, 80, mm)]:
            clear(all)
            size(*canvas_size)
            with pattern(40, 20) as tile:
                rect(0, 0, 20, 10, fill='teal')
                line(0, 0, 40, 20, stroke='black')
            quarter, half = drawn(pattern(tile).scale(.25)), drawn(pattern(tile).scale(.5))
            self.assertNotEqual(quarter, drawn(tile))
            self.assertEqual(drawn(pattern(tile, width=10)), quarter)
            self.assertEqual(drawn(pattern(tile, height=10)), half)
            self.assertEqual(drawn(pattern(tile, width=10, height=10)), quarter) # fit within both
            self.assertEqual(drawn(pattern(pattern(tile, width=10), width=20)), half) # not relative to the copy's size
            self.assertEqual(drawn(pattern(pattern(tile, width=10), x=5)), drawn(pattern(tile, x=5).scale(.25)))

        # a tile sized by what's drawn in it matches one given that size & place, in any units
        for unit in [px, mm]:
            clear(all)
            size(200, 200, unit)
            with pattern() as fitted:
                rect(30, 50, 24, 12, fill='teal')
                rect(30, 50, 6, 6, fill='orange')
            with pattern(24, 12, x=30, y=50) as sized:
                rect(0, 0, 24, 12, fill='teal')
                rect(0, 0, 6, 6, fill='orange')
            self.assertEqual(drawn(fitted), drawn(sized))
            self.assertNotEqual(drawn(pattern(fitted).scale(.5)), drawn(fitted))
            self.assertEqual(drawn(pattern(fitted, width=12)), drawn(pattern(fitted).scale(.5)))

    def test_pattern_sources(self):
        # pattern(src, ...) makes a Pattern from an image, a file path, or a Bezier (tiled at its bounds), and numbers are its size
        from plotdevice import _ctx
        from Quartz import CGDataProviderCopyData, CGImageGetDataProvider
        def drawn(paint):
            clear(all)
            size(100, 100)
            fill(paint)
            rect(0, 0, 100, 100)
            frame = _ctx.canvas.commit()
            return memoryview(CGDataProviderCopyData(CGImageGetDataProvider(frame._render_to_cgimage(1.0, 2.0)))).tobytes()
        path = 'tests/_in/plaid.png'
        self.assertEqual(drawn(pattern(path, x=13, y=7, width=40)), drawn(image(path, 13, 7, width=40, plot=False)))
        self.assertEqual(drawn(pattern(path, 20, 20)), drawn(image(path, width=20, height=20, plot=False)))
        img = image(path, 50, 50, width=30, plot=False)
        self.assertEqual(drawn(pattern(img)), drawn(img))
        shape = star(50, 40, 5, 12, 6, fill='teal', plot=False)
        (x, y), (w, h) = shape.bounds
        moved = shape.copy()
        moved.fit(x=0, y=0, width=w * 2) # plot() keeps a path's own transform, so move the path itself
        with pattern(w * 2, h * 2, x=x, y=y) as tile:
            plot(moved)
        self.assertEqual(drawn(pattern(shape, width=w * 2)), drawn(tile)) # tiled at its bounds, from where it is
        self.assertEqual(drawn(Pattern(shape, width=w * 2)), drawn(tile)) # the class takes the same arguments
        self.assertEqual(drawn(Pattern(path, 20)), drawn(pattern(path, 20, 20)))
        self.assertEqual(drawn(pattern(path, 20)), drawn(pattern(path, 20, 20))) # one number for both
        for args in [(object(),), (path, 20, 20, 20)]:
            with self.assertRaises(DeviceError):
                pattern(*args)

    def test_pattern_blocks_take_transforms(self):
        # a pattern() can be transformed before, during, or after the block that draws its tile
        from plotdevice import _ctx
        def drawn(paint):
            clear(all)
            size(100, 100)
            rect(0, 0, 100, 100, fill=paint)
            return bytes(_ctx.canvas.commit()._getImageData('png'))
        with pattern(20, 20).rotate(20).scale(1.5) as before:
            line(0, 0, 20, 20, stroke='black')
        with pattern(20, 20) as during:
            during.rotate(20).scale(1.5)
            line(0, 0, 20, 20, stroke='black')
        with pattern(20, 20) as after:
            line(0, 0, 20, 20, stroke='black')
        self.assertNotEqual(drawn(before), drawn(after))
        after.rotate(20).scale(1.5)
        self.assertEqual(drawn(before), drawn(after))
        self.assertEqual(drawn(during), drawn(after))

    def test_empty_patterns_are_transparent(self):
        # a pattern with no tile to show acts as a clear color until its block draws one
        from plotdevice import _ctx
        with pattern(20, 20) as unused:
            pass
        with pattern() as flat: # its bounds have no height
            line(0, 0, 10, 0, stroke='black')
        tile = pattern(20, 20).rotate(20)
        spare = tile.copy()
        for empty in [tile, spare, unused, flat]:
            self.assertEqual((fill(empty).a, stroke(empty).a, background(empty).a), (0, 0, 0))
        rotate(10)
        outer = _ctx.canvas, _ctx._transform
        with self.assertRaises(ZeroDivisionError):
            with tile:
                rect(0, 0, 10, 10)
                1 / 0
        self.assertEqual(fill(tile).a, 0) # left empty by the error
        for drawn in [tile, spare]:
            with drawn:
                rect(0, 0, 10, 10)
            self.assertIsInstance(fill(drawn), Pattern)
            self.assertEqual(list(drawn.transform.matrix), list(Transform().rotate(20).matrix))
        self.assertIs(_ctx.canvas, outer[0])
        self.assertIs(_ctx._transform, outer[1])
        self.assertEqual(len(_ctx.canvas), 0)
        with self.assertRaisesRegex(DeviceError, r'fill\(\) and stroke\(\)'):
            with tile:
                pass

    def test_vector_patterns_stay_vectors_in_pdfs(self):
        # svg, pdf & pattern() tiles draw their shapes rather than a bitmap
        import re
        from plotdevice import _ctx
        with pattern(60, 40) as drawn:
            oval(5, 5, 30, 30, fill='teal')
            text('Hi', 30, 30, size=20)
        tiles = [drawn, Pattern('tests/_in/vector-fill.svg'), Pattern('tests/_in/tiny-triangle.pdf')]
        for tile in tiles:
            clear(all)
            size(200, 200)
            background(tile)
            rect(20, 20, 160, 160, fill=tile)
            pdf = bytes(_ctx.canvas.commit()._getImageData('pdf'))
            self.assertEqual(len(re.findall(rb'/Subtype\s*/Image', pdf)), 0)
            self.assertEqual(len(re.findall(rb'/PatternType', pdf)), 1) # the background and rect share a tile

    def test_pattern_shadows_match_in_pdfs(self):
        # a pattern() tile's shadows point and scale the same way in a PDF as in a bitmap
        from plotdevice import _ctx
        from Quartz import (CGPDFDocumentCreateWithProvider, CGDataProviderCreateWithCFData, CGPDFDocumentGetPage,
                            CGContextDrawPDFPage, CGBitmapContextCreate, CGBitmapContextCreateImage, CGContextScaleCTM,
                            CGColorSpaceCreateWithName, kCGColorSpaceDisplayP3, kCGImageAlphaPremultipliedFirst,
                            kCGBitmapByteOrder32Host, CGDataProviderCopyData, CGImageGetDataProvider)
        size(200, 150)
        background('white')
        with transform():
            translate(10, 10)
            scale(1.5)
            with pattern(100, 80) as tile:
                with shadow('black', blur=4, offset=3):
                    oval(15, 15, 40, 40, fill='teal')
        with clip(rect(10, 10, 150, 120, plot=False)):
            rect(0, 0, 200, 150, fill=tile)
        frame = _ctx.canvas.commit()
        bitmap = memoryview(CGDataProviderCopyData(CGImageGetDataProvider(frame._render_to_cgimage(1.0, 2.0)))).tobytes()
        doc = CGPDFDocumentCreateWithProvider(CGDataProviderCreateWithCFData(frame._getImageData('pdf')))
        ctx = CGBitmapContextCreate(None, 400, 300, 8, 1600, CGColorSpaceCreateWithName(kCGColorSpaceDisplayP3),
                                    kCGImageAlphaPremultipliedFirst | kCGBitmapByteOrder32Host)
        CGContextScaleCTM(ctx, 2, 2)
        CGContextDrawPDFPage(ctx, CGPDFDocumentGetPage(doc, 1))
        pdf = memoryview(CGDataProviderCopyData(CGImageGetDataProvider(CGBitmapContextCreateImage(ctx)))).tobytes()
        self.assertLessEqual(max(abs(a - b) for a, b in zip(bitmap, pdf)), 8)

    def test_canvases_tile_as_bitmaps(self):
        # Image(canvas) tiles its 2x snapshot and pattern() tiles vectors, while the canvas itself isn't a fill
        import re
        from plotdevice import _ctx
        size(60, 40)
        background(None)
        oval(5, 5, 30, 30, fill='teal')
        canvas = _ctx.canvas
        with pattern(60, 40) as vectors:
            oval(5, 5, 30, 30, fill='teal')
        for paint, rasterized in ((vectors, False), (Pattern(Image(canvas)), True)):
            clear(all)
            size(200, 200)
            rect(20, 20, 160, 160, fill=paint)
            pdf = bytes(_ctx.canvas.commit()._getImageData('pdf'))
            self.assertEqual(bool(re.findall(rb'/Subtype\s*/Image', pdf)), rasterized)
        snapshot = plot(canvas, 0, 0)
        for paint in (canvas, snapshot, object(), Point(1, 2), Size(1, 2), Region(0, 0, 5, 5)):
            with self.assertRaisesRegex(DeviceError, r"fill\(\) takes a color, an image, or a pattern \(not %s\)" % type(paint).__name__):
                fill(paint)
        with self.assertRaisesRegex(DeviceError, r"stroke\(\) takes a color, an image, or a pattern"):
            rect(0, 0, 10, 10, stroke=canvas)
        with self.assertRaisesRegex(DeviceError, "isn't a color name, hex code, or image file"):
            fill('tests/_in/missing.png')
        for args in (('red', 'nonsense'), ('#f00', None), (1, 'nonsense'), (1, 0, 0, 'nonsense')):
            with self.assertRaisesRegex(DeviceError, r"Alpha values must be numbers \(not %r\)" % (args[-1],)):
                fill(*args)
        with self.assertRaisesRegex(DeviceError, "takes an image, not a canvas"):
            Pattern(canvas)

    def test_fills_from_one_image_share_a_tile(self):
        # each fill() makes a new Pattern, but they all draw the image's one tile
        import re
        from plotdevice import _ctx
        size(60, 40)
        oval(5, 5, 30, 30, fill='teal')
        snapshot = image(_ctx.canvas, 0, 0, width=30, plot=False)
        clear(all)
        size(200, 200)
        for x in (0, 50, 100):
            fill(snapshot)
            rect(x, 20, 40, 160)
        pdf = bytes(_ctx.canvas.commit()._getImageData('pdf'))
        self.assertEqual(len(re.findall(rb'/PatternType', pdf)), 1)

    def test_patterns(self):
        # pattern() tiles what's drawn in its block, cut at the tile's edges at any scale, and the transform methods move the tiling
        from plotdevice import _ctx
        from Quartz import CGDataProviderCopyData, CGImageGetDataProvider
        def rendered(dpr=1.0):
            frame = _ctx.canvas.commit()
            return memoryview(CGDataProviderCopyData(CGImageGetDataProvider(frame._render_to_cgimage(1.0, dpr)))).tobytes()
        def drawn(paint, dpr=1.0):
            clear(all)
            size(100, 100)
            rect(0, 0, 100, 100, fill=paint)
            return rendered(dpr)
        def motif():
            oval(4, 4, 24, 24, fill='teal')
            line(0, 32, 32, 0, stroke='black', nib=2)

        # a block keeps the current style but clears the transform, and leaves the canvas & its size alone
        with pattern(32, 32) as tile:
            motif()
        clear(all)
        size(100, 100)
        kept = rect(0, 0, 5, 5)
        translate(13, 7)
        fill('teal')
        outside = tuple(transform().matrix)
        with pattern(32, 32) as block:
            self.assertEqual((fill(), tuple(transform().matrix), WIDTH, HEIGHT), (Color('teal'), (1, 0, 0, 1, 0, 0), 100, 100))
            clear() # the tile, not the canvas
            motif()
        self.assertEqual((tuple(transform().matrix), list(_ctx.canvas)), (outside, [kept]))
        self.assertEqual(tuple(block._image.transform.matrix), outside) # tiled from where the block began
        with self.assertRaises(ZeroDivisionError):
            with pattern(20, 20):
                1 / 0
        self.assertEqual((tuple(transform().matrix), WIDTH), (outside, 100))
        reset()
        self.assertEqual(drawn(block.copy().translate(-13, -7), 2.0), drawn(tile, 2.0))

        # whatever spills past a tile's edge is cut off there, at every scale
        with transform():
            scale(.1)
            with pattern(320, 320) as spilled:
                scale(10)
                oval(4, 4, 24, 24, fill='teal') # scaled around its own center, so it reaches past the tile's corner
        for dpr in (1.0, 3.0):
            pixels, w = drawn(spilled, dpr), int(100 * dpr)
            red = lambda x, y: pixels[(int(y * dpr) * w + int(x * dpr)) * 4 + 2]
            self.assertEqual((red(5, 5), red(30, 30)), (0, 255), dpr) # teal inside the tile, white where the rest would have spilled

        # the methods chain, match making the tile under that transform, and leave earlier fills as they were
        with transform():
            translate(7, 3)
            rotate(-30)
            scale(.5)
            with pattern(32, 32) as turned:
                motif()
        moved = tile.copy().translate(7, 3).rotate(-30).scale(.5)
        self.assertEqual(drawn(moved), drawn(turned))
        self.assertIs(moved.skew(5), moved)
        before = drawn(tile)
        tile.rotate(-45)
        self.assertEqual(rendered(), before)
        tile.transform = Transform()
        self.assertEqual(drawn(tile), before)

        # without a size, a block's tile spans what's drawn and tiles from where it was drawn, and x & y place a tile
        with pattern() as fitted:
            rect(40, 30, 16, 16, fill='teal')
            oval(44, 34, 8, 8, fill='white')
        with pattern(16, 16, x=40, y=30) as sized:
            rect(0, 0, 16, 16, fill='teal')
            oval(4, 4, 8, 8, fill='white')
        self.assertEqual(drawn(fitted), drawn(sized))
        with pattern(16) as square:
            rect(0, 0, 16, 16, fill='teal')
            oval(4, 4, 8, 8, fill='white')
        self.assertEqual(drawn(square.copy().translate(40, 30)), drawn(sized)) # one number for both
        with pattern(height=16) as keyword:
            rect(0, 0, 16, 16, fill='teal')
            oval(4, 4, 8, 8, fill='white')
        self.assertEqual(drawn(keyword), drawn(square)) # as does a lone width or height
        for args, opts in [((1, 2, 3), {}), ((5,), dict(height=3)), ((2, 2), dict(width=3))]:
            with self.assertRaises(DeviceError):
                with pattern(*args, **opts):
                    pass

    @reference('drawing/background.png')
    def test_background(self):
        # ref/Canvas/commands/background()
        size(125, 125)
        background(.2)
        fill(1)
        rect(10,10, 50,50)

    @reference('drawing/clear.png')
    def test_clear(self):
        # ref/Canvas/commands/clear()
        size(125, 125)
        r = rect(0,0, 100,10) # add a rectangle
        t = poly(50,50, 25)   # add a square
        c = arc(125,125, 50)  # add a circle
        clear(r, c) # remove the rectangle & circle

    @reference('drawing/plot-delay.png')
    def test_plot_delay(self):
        # ref/Canvas/commands/plot()
        size(125, 125)
        # create a shape (but don't draw it immediately)
        r = rect(20,20,40,40, plot=False)
        # ...
        # draw the saved shape (but override the canvas's fill color)
        plot(r, fill='red')

    @reference('drawing/plot-disable.png')
    def test_plot_disable(self):
        # ref/Canvas/commands/plot()
        size(125, 125)
        # the plot keyword arg prevents this from being drawn
        o = oval(0,0,100,100, plot=False)
        
        # the plot() command disables drawing for the entire block
        with plot(False):
            o = oval(0,0,100,100)   # not drawn
            s = rect(100,100,10,10) # same here

    def test_plot_live(self):
        # live=True plots the object itself rather than a copy (and isn't a property to validate)
        size(125, 125)
        r = rect(20,20,40,40, plot=False)
        self.assertIs(plot(r, live=True, fill='red'), r)
        self.assertEqual(tuple(r.fill.rgba), tuple(Color('red').rgba))

    def test_plot_path_size(self):
        # a path is scaled around its anchor, and stretched only when given both dimensions
        size(200, 200)
        def box(path):
            (x, y), (w, h) = path.bounds
            return tuple(round(v, 6) for v in (x, y, w, h))
        r, p = rect(10, 10, 40, 20, plot=False), poly(50, 50, 20, plot=False)
        self.assertEqual(box(plot(r, 90, 80, 70)), (90, 80, 70, 35))
        self.assertEqual(box(plot(r, 90, 80, 70, 30)), (90, 80, 70, 30))
        self.assertEqual(box(plot(r, Point(90, 80), Size(70, 30))), (90, 80, 70, 30))
        self.assertEqual(box(plot(p, 90, 80, 70)), (55, 45, 70, 70))
        self.assertEqual(box(plot(p, 90, 80, 70, 30)), (55, 65, 70, 30))
        self.assertEqual(tuple(plot(p, 90, 80, 70).center), (90, 80)) # its center goes with it
        self.assertEqual(tuple(plot(p, 90, 80, 70, center=(5, 5)).center), (5, 5)) # unless one is given
        self.assertEqual(box(plot(p, height=70)), (15, 15, 70, 70)) # resized in place
        self.assertEqual(box(plot(r, x=90, width=70)), (90, 10, 70, 35))
        self.assertEqual(box(plot(r, 90, 80, width=70, height=30)), (90, 80, 70, 30))
        self.assertEqual(box(plot(r, Region(90, 80, 70, 30))), (90, 80, 70, 30))
        self.assertEqual(box(plot(r, x=90, w=70, h=30)), (90, 10, 70, 30)) # w & h work like width & height
        with self.assertRaises(DeviceError):
            plot(r, 1, 2, 3, 4, 5)
        with self.assertRaises(DeviceError):
            plot(r, width='condensed')
        self.assertEqual((box(r), box(p)), ((10, 10, 40, 20), (30, 30, 40, 40))) # the originals are untouched

        # a dimension the path has no extent in is ignored
        flat, tall = line(10, 10, 60, 10, plot=False), line(10, 10, 10, 60, plot=False)
        self.assertEqual(box(plot(flat, 90, 80, 70, 30)), (90, 80, 70, 0))
        self.assertEqual(box(plot(flat, height=30)), (10, 10, 50, 0))
        self.assertEqual(box(plot(tall, 90, 80, 70)), (90, 80, 0, 50))
        self.assertEqual(box(plot(tall, 90, 80, 70, 30)), (90, 80, 0, 30))
        tall.fit(width=70)
        self.assertEqual(box(tall), (10, 10, 0, 50))

    def test_bezier_path_size(self):
        # bezier() moves & resizes a path the way plot() does, but draws it with the current state
        size(200, 200)
        def box(path):
            (x, y), (w, h) = path.bounds
            return tuple(round(v, 6) for v in (x, y, w, h))
        with transform():
            rotate(30)
            r = rect(10, 10, 40, 20, fill='red', plot=False)
        fill('blue')
        plotted, made = plot(r, 90, 80, 70), bezier(r, 90, 80, 70)
        self.assertEqual((box(plotted), box(made)), ((90, 80, 70, 35), (90, 80, 70, 35)))
        self.assertEqual(tuple(plotted.transform.matrix), tuple(r.transform.matrix))
        self.assertEqual(tuple(made.transform.matrix), tuple(Transform().matrix))
        self.assertEqual(tuple(plotted.fill.rgba), tuple(Color('red').rgba))
        self.assertEqual(tuple(made.fill.rgba), tuple(Color('blue').rgba))
        self.assertEqual(len(canvas), 2)

        p = poly(50, 50, 20, plot=False)
        self.assertEqual(box(bezier(p, 90, 80, 70, 30)), (55, 65, 70, 30))
        self.assertEqual(box(bezier(p, Point(90, 80), Size(70, 30))), (55, 65, 70, 30))
        self.assertEqual(box(bezier(p, x=90, y=80, width=70)), (55, 45, 70, 70))
        self.assertEqual(box(bezier(p, height=70)), (15, 15, 70, 70))
        self.assertEqual(tuple(bezier(p, 90, 80, 70).center), (90, 80))
        self.assertEqual(tuple(bezier(p, 90, 80, 70, center=(5, 5)).center), (5, 5))
        self.assertEqual(box(bezier([(10, 10), (60, 20), (40, 70)], 90, 80, 70)), (90, 80, 70, 84))
        self.assertEqual(box(bezier(line(10, 10, 60, 10, plot=False), 90, 80, 70, 30)), (90, 80, 70, 0))
        self.assertEqual(box(p), (30, 30, 40, 40))
        count = len(canvas)
        bezier(p, 90, 80, 70, plot=False)
        self.assertEqual(len(canvas), count)

        # there's nothing to resize when starting a new path
        with self.assertRaises(DeviceError):
            bezier(20, 20, 70, 30)
        with bezier(20, 20, plot=False) as started:
            lineto(80, 30)
        self.assertEqual(box(started), (20, 20, 60, 10))

    def test_with_state_restores(self):
        fill('red'); stroke('blue'); font('Avenir', 12); font('Baskerville', 30)
        with fill('green'):
            with fill('yellow'):
                fill('purple')
            self.assertEqual(fill().hex, '#008000')
        self.assertEqual(fill().hex, '#f00')
        with nostroke():
            self.assertIsNone(stroke())
        self.assertEqual((fill().hex, stroke().hex), ('#f00', '#00f'))
        with font():
            font('Futura', 50)
        self.assertEqual((font().family, font().size), ('Baskerville', 30))

    def test_with_pen_restores(self):
        fill('blue'); stroke('red')
        with pen(2, stroke=None):
            self.assertIsNone(stroke())
        with pen(2, fill=fill('green')):
            self.assertEqual(fill().hex, '#008000')
        self.assertEqual((fill().hex, stroke().hex), ('#00f', '#f00'))
        with self.assertRaises(DeviceError):
            pen(2, foo=1)

    def test_with_state_set_earlier(self):
        # entered after the state has moved on, a fill()/stroke()/font()/layout() applies itself
        # for the block and then restores the state it found
        fill('black'); red = fill('red'); fill('blue')
        for _ in range(2):
            with red:
                self.assertEqual(fill().hex, '#f00')
            self.assertEqual(fill().hex, '#00f')
        stroke('blue'); off = nostroke(); stroke('green')
        with off:
            self.assertIsNone(stroke())
        self.assertEqual(stroke().hex, '#008000')
        font('Avenir', 12); baskerville = font('Baskerville', 20); font(size=30)
        with baskerville:
            self.assertEqual((font().family, font().size), ('Baskerville', 20))
        self.assertEqual((font().family, font().size), ('Baskerville', 30))
        centered = layout(align=CENTER); layout(align=LEFT)
        with centered:
            self.assertEqual(font().align, CENTER)
        self.assertEqual(font().align, LEFT)

    def test_ximport(self):
        # ximport() hands the library the current context
        from unittest import mock
        from plotdevice import _ctx
        with mock.patch.object(sys, 'path', [join(tests_root, '_in')] + sys.path), mock.patch.dict(sys.modules):
            swatches = ximport("swatches")
            self.assertIs(swatches._ctx, _ctx)
            self.assertIs(_ctx._ns['swatches'], swatches)
            self.assertEqual(swatches.chocolate(), color('chocolate'))

    @reference('drawing/arcto-simple.png')
    def test_arcto_simple(self):
        # ref/Drawing/commands/arcto()
        size(125, 125)
        for i in range(9):
            with bezier(50,120, stroke=0.2, fill=None):
                arcto(100, 100-i*10)

    @reference('drawing/arcto.png')
    def test_arcto(self):
        # ref/Drawing/commands/arcto()
        size(125, 125)
        with bezier(30, 50, stroke=0.2, fill=None):
            arcto(55,100, 80,50, 10)

    @reference('drawing/beginpath.png')
    def test_beginpath(self):
        # ref/Drawing/commands/bezier()
        size(125, 125)
        # define a path inside of a 'with' block
        with bezier(10, 10, stroke=0.2) as path:
            lineto(40, 10)

    @reference('drawing/bezier.png')
    def test_bezier(self):
        # ref/Drawing/commands/bezier()
        size(125, 125)
        # define a list of x,y points for the path
        points = [(10, 10), (50, 90), (120, 50), (60, 10), (60, 60)]
        
        # draw the path twice; once with straight lines in light grey
        # and again with smoothed lines in dark grey
        nofill()
        bezier(points, stroke=0.75)
        bezier(points, stroke=0.25, smooth=True)
        
        # draw red dots at the point coordinates
        for x, y in points:
            arc(x, y, radius=3, fill='red')

    @reference('drawing/curveto.png')
    def test_curveto(self):
        # ref/Drawing/commands/curveto()
        size(125, 125)
        nofill()
        stroke(0.2)
        with bezier(10,50) as path:
            curveto(10,0, 110,100, 110,50)

    @reference('drawing/lineto.jpg')
    def test_lineto(self):
        # ref/Drawing/commands/lineto()
        size(125, 125)
        nofill()
        with bezier(10, 10, stroke=0.2) as path:
            lineto(40, 40)
            lineto(80, 40, close=True)

    @reference('drawing/moveto.jpg')
    def test_moveto(self):
        # ref/Drawing/commands/moveto()
        size(125, 125)
        with bezier(10, 10, stroke=0.2) as path:
            lineto(50, 100)
            moveto(60, 100)
            lineto(100, 100)

    @reference('drawing/beginpath.png')
    def test_beginpath(self):
        # ref/Drawing/compat/beginpath()
        size(125, 125)
        stroke(0.2)
        beginpath(10, 10)
        lineto(40, 10)
        endpath()

    @reference('drawing/drawpath.jpg')
    def test_drawpath(self):
        # ref/Drawing/compat/drawpath()
        size(125, 125)
        stroke(0.2)
        beginpath(10, 10)
        lineto(40, 10)
        p = endpath(plot=False)
        drawpath(p)

    def test_drawpath_uses_the_current_state(self):
        # each drawpath() draws a copy in the state at the time, leaving the path as it was made
        from plotdevice import _ctx
        size(200, 100)
        fill('red')
        nostroke()
        p = rect(10, 10, 40, 40, plot=False)
        fill('blue')
        stroke('black')
        first = drawpath(p)
        translate(60, 0)
        second = drawpath(p, fill='green')
        drawn = _ctx.canvas.commit().grobs
        self.assertEqual([g.fill for g in drawn], [Color('blue'), Color('green')])
        self.assertEqual([tuple(g.transform.matrix)[4] for g in drawn], [0, 60])
        self.assertIsNot(first, p)
        self.assertEqual((p.fill, p.stroke), (Color('red'), None))

    @reference('drawing/endpath.png')
    def test_endpath(self):
        # ref/Drawing/compat/endpath()
        size(125, 125)
        stroke(0.2)
        beginpath(10, 10)
        lineto(40, 10)
        p = endpath(plot=False)
        drawpath(p)

    @reference('drawing/findpath.png')
    def test_findpath(self):
        # ref/Drawing/compat/findpath()
        size(125, 125)
        points = [(10, 10), (90, 90), (350, 200)]
        for x, y in points:
            oval(x-2, y-2, 4, 4)
        
        nofill()
        stroke(0.2)
        autoclosepath(False)
        path = findpath(points)
        drawpath(path)

        # straight paths have a segment between each pair of points, and none before the first
        elements = [(MOVETO, (10, 10)), (LINETO, (90, 90)), (LINETO, (350, 200))]
        for straight in (findpath(points, curvature=0), Bezier(points)):
            self.assertEqual([(el.cmd, (el.x, el.y)) for el in straight], elements)

    @reference('drawing/fill.png')
    def test_fill(self):
        # ref/Line+Color/commands/fill()
        size(125, 125)
        fill(1.0, 0.0, 0.5)
        rect(10, 10, 25, 25)
        fill(.3, 0.0, 0.4)
        oval(40, 40, 40, 40)

    @reference('drawing/strokewidth.jpg')
    def test_strokewidth(self):
        # ref/Line+Color/commands/pen()
        size(125, 125)
        nofill()
        stroke(0.2)
        pen(1.5)
        rect(10, 10, 20, 40)
        pen(3)
        rect(40, 10, 20, 40)

    @reference('drawing/capstyle.png')
    def test_capstyle(self):
        # ref/Line+Color/commands/pen()
        size(125, 125)
        nofill()
        stroke(0)
        pen(10, cap=BUTT)
        line(20,20, 50,20)
        with pen(cap=ROUND):
            line(20,40, 50,40)
        with pen(cap=SQUARE):
            line(20,60, 50,60)

    @reference('drawing/joinstyle.png')
    def test_joinstyle(self):
        # ref/Line+Color/commands/pen()
        size(125, 125)
        with nofill(), stroke(0), pen(10):
            pen(join=MITER)
            bezier([(20,20), (40,40), (60,20)])
            pen(join=ROUND)
            bezier([(20,50), (40,70), (60,50)])
            pen(join=BEVEL)
            bezier([(20,80), (40,100), (60,80)])

    @reference('drawing/stroke.jpg')
    def test_stroke(self):
        # ref/Line+Color/commands/stroke()
        size(125, 125)
        nofill()
        strokewidth(3)
        stroke(0.3, 0.0, 0.4)
        rect(10, 10, 20, 40)
        stroke(1.0, 0.0, 0.5)
        rect(40, 10, 20, 40)

    @reference('drawing/capstyle.png')
    def test_capstyle(self):
        # ref/Line+Color/compat/capstyle()
        size(125, 125)
        fill(None)
        stroke(0)
        strokewidth(10)
        capstyle(BUTT)
        line(20,20, 50,20)
        capstyle(ROUND)
        line(20,40, 50,40)
        capstyle(SQUARE)
        line(20,60, 50,60)

    @reference('drawing/colormode.jpg')
    def test_colormode(self):
        # ref/Line+Color/compat/colormode()
        size(125, 125)
        colormode(RGB)
        fill(0.25, 0.25, 0.25)
        rect(10, 10, 40, 40)
        
        colormode(HSV)
        fill(0, 0, 0.25)
        rect(60, 10, 40, 40)

    @reference('drawing/joinstyle.png')
    def test_joinstyle(self):
        # ref/Line+Color/compat/joinstyle()
        size(125, 125)
        fill(None)
        stroke(0)
        strokewidth(10)
        
        joinstyle(MITER)
        bezier([(20,20), (40,40), (60,20)])
        
        joinstyle(ROUND)
        bezier([(20,50), (40,70), (60,50)])
        
        joinstyle(BEVEL)
        bezier([(20,80), (40,100), (60,80)])

    @reference('drawing/nofill.jpg')
    def test_nofill(self):
        # ref/Line+Color/compat/nofill()
        size(125, 125)
        strokewidth(1.5)
        stroke(0.2)
        fill(0.2)
        rect(10, 10, 20, 40)
        nofill()
        rect(40, 10, 20, 40)

    @reference('drawing/nostroke.png')
    def test_nostroke(self):
        # ref/Line+Color/compat/nostroke()
        size(125, 125)
        fill(0.2)
        strokewidth(6)
        stroke(1.0, 0.0, 0.5)
        rect(10, 10, 20, 40)
        nostroke()
        rect(40, 10, 20, 40)

    @reference('drawing/strokewidth.jpg')
    def test_strokewidth(self):
        # ref/Line+Color/compat/strokewidth()
        size(125, 125)
        nofill()
        stroke(0.2)
        strokewidth(1.5)
        rect(10, 10, 20, 40)
        strokewidth(3)
        rect(40, 10, 20, 40)


def suite():
  suite = unittest.TestSuite()
  suite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(DrawingTests))
  return suite
