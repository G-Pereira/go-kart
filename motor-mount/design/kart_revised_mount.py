"""Clearance-driven folded motor cradle concept, retaining the original base.

This is a geometry and packaging model, not a strength or fatigue certification.
All dimensions are millimetres. Axles run along X; the front is increasing Y.
"""
import json
import math
import FreeCAD as App
import Part
from drive_geometry import chain_envelope

X = App.Vector(1, 0, 0)
FOOT = App.Vector(0, -505.04265858574524, 38.93260999174913)
FRONT_TOP = App.Vector(0, -486.8095999307179, 142.3374240580306)
BASE_NORMAL = App.Vector(0, math.sin(math.radians(10)), math.cos(math.radians(10)))
FRONT_NORMAL = App.Vector(0, math.cos(math.radians(10)), -math.sin(math.radians(10)))


def hole_positions(definitions, clock):
    rotation = App.Rotation(X, clock.Angle.Value)
    for h in json.loads(definitions):
        p = rotation.multVec(App.Vector(0, h['y']-clock.Center.y, h['z']-clock.Center.z))
        p += App.Vector(0, clock.Center.y, clock.Center.z)
        yield h, p


def clearance_tool(settings, gap):
    width = settings.AxialEnvelopeWidth.Value + 2*gap
    x = 92.5-settings.SprocketThickness.Value/2-width/2
    motor = App.Vector(x, settings.MotorCenter.y, settings.MotorCenter.z)
    wheel = App.Vector(x, motor.y-settings.AxleSpacing.Value, settings.AxleHeight.Value)
    pitch = settings.ChainPitch.Value
    tools = [chain_envelope(motor, wheel,
             pitch/(2*math.sin(math.pi/settings.MotorTeeth)),
             pitch/(2*math.sin(math.pi/teeth)),
             settings.RadialEnvelopeWidth.Value+2*gap, width)
             for teeth in (54, 44)]
    return tools[0].fuse(tools[1], 1e-6).removeSplitter()


def round_upper_transitions(shape, center_height, radius):
    """Round the intersections of the upper arm and full-size bolt lands."""
    edges = []
    for edge in shape.Edges:
        bounds = edge.BoundBox
        if (bounds.XLength>4.99 and bounds.YLength<1e-5 and bounds.ZLength<1e-5
                and bounds.ZMin>center_height+47.29775817527533):
            faces = shape.ancestorsOfType(edge, Part.Face)
            if len(faces) != 2:
                continue
            normals = [f.normalAt(*f.Surface.parameter(edge.CenterOfMass)) for f in faces]
            if math.degrees(normals[0].getAngle(normals[1]))>2:
                edges.append(edge)
    return shape.makeFillet(radius, edges) if edges else shape


class RevisedCradle:
    def __init__(self, obj):
        obj.Proxy = self

    def execute(self, obj):
        source = obj.OriginalBlank.Shape
        face = next(f.copy() for f in source.Faces
                    if abs(f.BoundBox.XMin-85)<1e-5
                    and abs(f.BoundBox.XMax-85)<1e-5 and f.Area>1000)
        face.translate(App.Vector(-5, 0, 0))
        old_drive = face.extrude(X*5)
        # The base and lower/front outline stay fixed. Only the upper arm
        # needs extending to support the new hole positions.
        extension = old_drive.copy()
        extension.rotate(obj.Clocking.Center, X, obj.Clocking.Angle.Value)
        extension = extension.common(Part.makeBox(20, 700, 400,
                         App.Vector(75, -900, obj.Clocking.Center.z+40.29775817527533)))
        plate = old_drive.fuse(extension, 1e-6).removeSplitter()
        for h, p in hole_positions(obj.Definitions, obj.Clocking):
            if h['xmin'] > 0:
                # Full-size bolt lands before trimming to the chain keep-out.
                radius = obj.LargeBoltLandRadius.Value if h['radius']>4 else obj.SmallBoltLandRadius.Value
                land = Part.makeCylinder(radius, 5, App.Vector(80, p.y, p.z), X)
                plate = plate.fuse(land, 1e-6).removeSplitter()

        points = [FOOT+FRONT_NORMAL*1000, FOOT-FRONT_NORMAL*1000,
                  FOOT-FRONT_NORMAL*1000+BASE_NORMAL*600,
                  FOOT+FRONT_NORMAL*1000+BASE_NORMAL*600]
        clip = Part.Face(Part.makePolygon(points+[points[0]])).extrude(X*200)
        clip.translate(X*-100)
        plate = plate.common(clip)
        tool = clearance_tool(obj.Settings, obj.ChainClearance.Value)
        drive = plate.cut(tool).removeSplitter()
        # Trimming cuts off the obsolete rear foot. Keep the connected
        # carrier; do not retain its small, unsupported offcut.
        drive = max(drive.Solids, key=lambda solid: solid.Volume)
        radius = obj.TransitionRadius.Value
        drive = round_upper_transitions(drive, obj.Clocking.Center.z, radius)
        drive = drive.cut(tool).removeSplitter()
        opposite = round_upper_transitions(plate, obj.Clocking.Center.z, radius)
        opposite.translate(X*-136)
        old_opposite = old_drive.copy()
        old_opposite.translate(X*-136)
        original_core = source.cut(old_drive.fuse(old_opposite)).removeSplitter()
        core = original_core.fuse(drive, 1e-6).fuse(opposite, 1e-6)
        # A laser-cut corner relief removes the unused drive-side end of
        # the base bend. Otherwise the chain tool would shave only part of
        # the sheet/bend thickness, requiring machining after folding.
        interference = original_core.common(tool)
        if interference.Volume>1e-5:
            bounds = interference.BoundBox
            station = FRONT_NORMAL.y*bounds.YMax+FRONT_NORMAL.z*bounds.ZMin+10
            cut_x = min(73., tool.BoundBox.XMin)
            radius = getattr(obj, 'BaseReliefRadius', App.Units.Quantity('1.5 mm')).Value
            if radius > 1.5:
                # Advance the end of the cut enough for the round shoulder
                # to clear the original keep-out throughout the bend.
                station += radius*.8
                cut_x = min(71., cut_x)
            def at(x,u):
                return X*x+FRONT_NORMAL*u-BASE_NORMAL*500
            a,b,c = at(cut_x,-2000),at(500,-2000),at(500,station)
            t1,t2 = at(cut_x+radius,station),at(cut_x,station-radius)
            middle = at(cut_x+radius-radius/math.sqrt(2),station-radius+radius/math.sqrt(2))
            outline = Part.Wire([Part.makeLine(a,b),Part.makeLine(b,c),Part.makeLine(c,t1),
                                Part.Arc(t1,middle,t2).toShape(),Part.makeLine(t2,a)])
            relief = Part.Face(outline).extrude(BASE_NORMAL*1000)
            relief = relief.common(Part.makeBox(1000,2000,620,App.Vector(-500,-1500,-500)))
            if original_core.cut(relief).common(tool).Volume>1e-4:
                raise ValueError('Chain relief must clear the base bend without partial-thickness cutting')
            core=core.cut(relief)
            drive=drive.cut(relief)
            opposite=opposite.cut(relief)
        core=core.cut(tool).removeSplitter()
        # Remove the obsolete low foot past the axle-facing end of the saddle.
        # The tall C-shaped web carries the upper bolts and is retained.
        end = obj.Saddle.Shape.BoundBox.YMin
        bottom = next(f for f in source.Faces if isinstance(f.Surface, Part.Plane)
                      and f.Area>20000 and f.normalAt(0,0).dot(BASE_NORMAL)<-.999)
        z = (BASE_NORMAL.dot(bottom.Vertexes[0].Point)-BASE_NORMAL.y*end)/BASE_NORMAL.z
        edge = App.Vector(0, end, z)
        points = [edge-BASE_NORMAL*1000, edge+BASE_NORMAL*1000,
                  edge+BASE_NORMAL*1000-FRONT_NORMAL*2000,
                  edge-BASE_NORMAL*1000-FRONT_NORMAL*2000]
        offcut = Part.Face(Part.makePolygon(points+[points[0]])).extrude(X*1000)
        offcut.translate(X*-500)
        offcut = offcut.common(Part.makeBox(1000,2000,620,App.Vector(-500,-1500,-500)))
        core = core.cut(offcut).removeSplitter()
        drive = drive.cut(offcut).removeSplitter()
        opposite = opposite.cut(offcut).removeSplitter()

        # Preserve the original two base bends. Added welded returns are
        # excluded: fabrication is laser cutting and bending only, and the
        # space in front of the cable cover must remain open.
        shape = core.removeSplitter()
        if not shape.isValid() or len(shape.Solids) != 1:
            raise ValueError('Revised cradle must be one connected valid folded solid')
        obj.Shape = shape
        obj.DrivePlateBlank = drive
        obj.OppositePlateBlank = opposite
        obj.FrontReturns = Part.Shape()
        obj.ChainKeepOut = tool

    def dumps(self):
        return None

    def loads(self, state):
        pass


class FastenerEnvelopes:
    """Optional socket-access volumes; no claim to a chosen fastener assembly."""
    def __init__(self, obj):
        obj.Proxy = self

    def execute(self, obj):
        shapes = []
        for h, p in hole_positions(obj.Definitions, obj.Clocking):
            direction = X if h['xmin']>0 else -X
            p.x = h['xmax'] if h['xmin']>0 else h['xmin']
            radius = 10 if h['radius']>4 else 8
            shapes.append(Part.makeCylinder(radius, 20, p, direction))
        obj.Shape = Part.makeCompound(shapes)

    def dumps(self):
        return None

    def loads(self, state):
        pass
