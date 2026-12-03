"""V3 folded brace on the drive side, referenced to the existing saddle holes."""
import math
import FreeCAD as App
import Part
from kart_revised_mount import X, BASE_NORMAL as N, FRONT_NORMAL as U


def point(x, along, height):
    return X*x + U*along + N*height


def geometry(blank):
    underside = next(face for face in blank.Faces if isinstance(face.Surface, Part.Plane)
                     and face.Area > 15000 and face.normalAt(0, 0).dot(N) < -.999)
    floor = N.dot(underside.Vertexes[0].Point) + 5
    saddle_holes = [face.Surface.Center for face in blank.Faces
                    if isinstance(face.Surface, Part.Cylinder)
                    and abs(face.Surface.Radius - 4.5) < 1e-6
                    and abs(face.Surface.Axis.dot(N)) > .999
                    and abs(face.Surface.Center.x - 61) < 1e-6]
    rear, front = sorted({round(U.dot(center), 6) for center in saddle_holes})
    bend_start, bend_end = rear + 27, front + 24

    def extrude(points, vector):
        return Part.Face(Part.makePolygon(points + [points[0]])).extrude(vector)

    sole = extrude([point(x, u, floor) for x, u in
                    [(30, rear-13), (70, rear-13), (70, bend_end), (30, bend_end)]], N*5)

    def arc(radius):
        return [point(70+radius*math.sin(angle), bend_start, floor+10-radius*math.cos(angle))
                for angle in (0, math.pi/4, math.pi/2)]

    outer_start, outer_mid, outer_end = arc(10)
    inner_start, inner_mid, inner_end = arc(5)
    bend_profile = Part.Wire([
        Part.Arc(outer_start, outer_mid, outer_end).toShape(),
        Part.makeLine(outer_end, inner_end),
        Part.Arc(inner_end, inner_mid, inner_start).toShape(),
        Part.makeLine(inner_start, outer_start),
    ])
    bend = Part.Face(bend_profile).extrude(U*(bend_end-bend_start))
    web = extrude([point(75, u, floor+v) for u, v in
                   [(bend_start, 10), (bend_end, 10), (bend_end-4, 46),
                    (front-7, 38), (front-38, 34)]], X*5)
    saddle_tools = [Part.makeCylinder(4.5, 15, point(61, u, floor-5), N)
                    for u in (rear, front)]
    drive_tools = [Part.makeCylinder(4.5, 15, point(74, front+u, floor+v), X)
                   for u, v in [(9, 28), (-20, 27)]]
    brace = sole.fuse(bend).fuse(web).cut(Part.makeCompound(saddle_tools+drive_tools)).removeSplitter()
    if not brace.isValid() or len(brace.Solids) != 1:
        raise ValueError('The folded brace must be a single valid solid')
    return brace, Part.makeCompound(drive_tools)


class BoltOnBrace:
    def __init__(self, feature):
        feature.Proxy = self

    def execute(self, feature):
        feature.Shape, feature.HoleTools = geometry(feature.ReferenceBlank.Shape)

    def dumps(self):
        return None

    def loads(self, state):
        pass
