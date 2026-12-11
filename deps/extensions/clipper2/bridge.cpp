#include "bridge.h"
#include "clipper2/clipper.core.h"
#include "clipper2/clipper.engine.h"
#include "clipper2/clipper.h"
#include <algorithm>
#include <cmath>
#include <iterator>

using namespace Clipper2Lib;

static const int PRECISION = 6; // decimal places of the path's units kept by booleans and offsets

struct PDContours {
    PathsD paths;
    std::vector<bool> closed; // whether each contour ended with a close
    bool open = false;        // the last contour can still take points
    PointD start;             // where the last contour began
};

static void
begin_contour(PDContours *contours)
{
    // room for most flattened contours, so they rarely grow point by point
    contours->paths.emplace_back();
    contours->paths.back().reserve(32);
    contours->paths.back().push_back(contours->start);
    contours->closed.push_back(false);
    contours->open = true;
}

static void
end_contour(PDContours *contours)
{
    if (!contours->open) return;
    // a lone moveto, or one closed straight away, draws nothing
    size_t least = contours->closed.back() ? 3 : 2;
    if (contours->paths.back().size() < least) {
        contours->paths.pop_back();
        contours->closed.pop_back();
    }
    contours->open = false;
}

PDContours *
pd_contours_new(void)
{
    return new PDContours();
}

void
pd_contours_moveto(PDContours *contours, double x, double y)
{
    end_contour(contours);
    contours->start = PointD(x, y);
    begin_contour(contours);
}

void
pd_contours_lineto(PDContours *contours, double x, double y)
{
    if (!contours->open) begin_contour(contours);
    contours->paths.back().push_back(PointD(x, y));
}

void
pd_contours_close(PDContours *contours)
{
    // a closed contour repeats its start
    if (contours->open) {
        contours->paths.back().push_back(contours->start);
        contours->closed.back() = true;
    }
    end_contour(contours);
}

void
pd_contours_end(PDContours *contours)
{
    end_contour(contours);
}

void
pd_contours_free(PDContours *contours)
{
    delete contours;
}

static CGMutablePathRef
to_cgpath(const PathsD &paths, const std::vector<bool> *closed = nullptr)
{
    // contours are closed unless flagged otherwise
    CGMutablePathRef path = CGPathCreateMutable();
    for (size_t c = 0; c < paths.size(); c++) {
        const PathD &contour = paths[c];
        CGPathMoveToPoint(path, NULL, contour[0].x, contour[0].y);
        for (size_t v = 1; v < contour.size(); v++)
            CGPathAddLineToPoint(path, NULL, contour[v].x, contour[v].y);
        if (!closed || (*closed)[c]) CGPathCloseSubpath(path);
    }
    return path;
}

static bool
boolean_op(PDBooleanOp op, const PDContours *a, const PDContours *b, PathsD &result)
{
    ClipType clipType;
    switch (op) {
        case PD_UNION:      clipType = ClipType::Union; break;
        case PD_INTERSECT:  clipType = ClipType::Intersection; break;
        case PD_DIFFERENCE: clipType = ClipType::Difference; break;
        case PD_XOR:        clipType = ClipType::Xor; break;
        default:            return false;
    }

    ClipperD clipper(PRECISION);
    clipper.AddSubject(a->paths);
    clipper.AddClip(b->paths);
    return clipper.Execute(clipType, FillRule::NonZero, result);
}

CGMutablePathRef
pd_contours_boolean(PDBooleanOp op, const PDContours *a, const PDContours *b)
{
    PathsD result;
    if (!boolean_op(op, a, b, result)) return NULL;
    return to_cgpath(result);
}

bool
pd_contours_intersect(const PDContours *a, const PDContours *b)
{
    PathsD result;
    return boolean_op(PD_INTERSECT, a, b, result) && !result.empty();
}

CGMutablePathRef
pd_contours_offset(const PDContours *contours, double delta, CGLineJoin join, double miterLimit)
{
    JoinType jt;
    switch (join) {
        case kCGLineJoinMiter: jt = JoinType::Miter; break;
        case kCGLineJoinRound: jt = JoinType::Round; break;
        case kCGLineJoinBevel: jt = JoinType::Bevel; break;
        default:               return NULL;
    }

    // a contour of under 3 points has no area to grow or shrink
    PathsD polygons;
    std::copy_if(contours->paths.begin(), contours->paths.end(), std::back_inserter(polygons),
                 [](const PathD &contour) { return contour.size() >= 3; });
    return to_cgpath(InflatePaths(polygons, delta, jt, EndType::Polygon, miterLimit, PRECISION));
}

CGMutablePathRef
pd_contours_simplify(const PDContours *contours, double epsilon)
{
    // open contours keep their ends, and closed ones drop their repeated start (clipper wraps around on its own)
    PathsD simple;
    for (size_t c = 0; c < contours->paths.size(); c++) {
        PathD contour = contours->paths[c];
        if (contours->closed[c]) contour.pop_back();
        simple.push_back(SimplifyPath(contour, epsilon, contours->closed[c]));
    }
    return to_cgpath(simple, &contours->closed);
}

double
pd_contours_area(const PDContours *contours)
{
    // union the contours (at top precision) so the winding rule is applied before calculating area
    PathsD filled = Union(contours->paths, FillRule::NonZero, 8);
    return std::fabs(Area(filled));
}
