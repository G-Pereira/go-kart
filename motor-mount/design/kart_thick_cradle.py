"""One-piece cradle with uniform stock thickness and cylindrical base bends."""
import math
import FreeCAD as App
import Part
from kart_revised_mount import (
    BASE_NORMAL as N, FRONT_NORMAL as U, X, clearance_tool,
)


def yz(x, u, v):
    return X*x + U*u + N*v


def plate_solid(points, extrusion):
    return Part.Face(Part.makePolygon(points + [points[0]])).extrude(extrusion)


def bend(x, outward, bottom, start, end, thickness, inside):
    outer = inside + thickness

    def points(radius):
        return [yz(x+outward*radius*math.sin(a), start, bottom+outer-radius*math.cos(a))
                for a in (0, math.pi/4, math.pi/2)]

    a, m, b = points(outer)
    c, n, d = points(inside)
    wire = Part.Wire([Part.Arc(a,m,b).toShape(), Part.makeLine(b,d),
                      Part.Arc(d,n,c).toShape(), Part.makeLine(c,a)])
    return Part.Face(wire).extrude(U*(end-start))


def mounting_bores(source):
    return [face.Surface.Center for face in source.Faces
            if isinstance(face.Surface, Part.Cylinder)
            and abs(face.Surface.Radius-4.5)<1e-6 and abs(face.Surface.Axis.dot(N))>.999]


def thick_hole_definitions(definitions, thickness):
    import json
    holes = json.loads(definitions)
    for hole in holes:
        if hole['xmin'] > 0:
            hole['xmax'] = hole['xmin'] + thickness
        else:
            hole['xmin'] = hole['xmax'] - thickness
    return json.dumps(holes)


def simple_upper_web(profile, face_x, extrusion, center):
    """Replace the intersecting bolt pads with a continuous laser-cut tab."""
    split = 200
    thickness = abs(extrusion)

    def point(y, z):
        return App.Vector(face_x, y, z)

    def circle(radius, angle):
        return point(center.y+radius*math.cos(angle), center.z+radius*math.sin(angle))

    outer_angle = math.asin((split-center.z)/100)
    inner_angle = math.asin((split-center.z)/48)
    stop_angle = math.radians(110)
    outer_start = circle(100, outer_angle)
    outer_end = circle(100, stop_angle)
    inner_start = circle(48, inner_angle)
    inner_top = circle(48, math.pi/2)
    tip_y = center.y-65
    tip_top = point(tip_y, outer_end.z+(tip_y-outer_end.y)*math.tan(math.pi/2+stop_angle))
    tip_bottom = point(tip_y, inner_top.z)
    wire = Part.Wire([
        Part.Arc(outer_start, circle(100, (outer_angle+stop_angle)/2), outer_end).toShape(),
        Part.makeLine(outer_end,tip_top), Part.makeLine(tip_top,tip_bottom),
        Part.makeLine(tip_bottom,inner_top),
        Part.Arc(inner_top, circle(48, (math.pi/2+inner_angle)/2), inner_start).toShape(),
        Part.makeLine(inner_start,outer_start),
    ])
    tab = Part.Face(wire).extrude(X*extrusion)
    edges = [edge for edge in tab.Edges
             if edge.BoundBox.XLength>thickness-1e-5 and abs(edge.CenterOfMass.y-tip_y)<1e-5]
    tab = tab.makeFillet(6,edges)
    lower = profile.common(Part.makeBox(400,2000,split+500,App.Vector(-200,-1500,-500)))
    return lower.fuse(tab,1e-6).removeSplitter()


def simple_opposite_lower_web(profile, face_x, extrusion, center, start, bend_top):
    """Blend the low edge into the motor opening using one tangent line."""
    split = 145
    handoff_y = center.y + 55
    radius = 48
    foot = yz(face_x, start, bend_top)
    heel = foot + N*12
    offset = heel-App.Vector(face_x,center.y,center.z)
    tangent_angle = math.atan2(offset.z,offset.y)+math.acos(radius/offset.Length)
    split_angle = math.asin((split-center.z)/radius)

    def arc_point(angle):
        return App.Vector(face_x,center.y+radius*math.cos(angle),center.z+radius*math.sin(angle))

    tangent = arc_point(tangent_angle)
    join = arc_point(split_angle)
    handoff = App.Vector(face_x,handoff_y,split)
    base = App.Vector(face_x,handoff_y,(bend_top-N.y*handoff_y)/N.z)
    wire = Part.Wire([
        Part.makeLine(foot,heel),
        Part.makeLine(heel,tangent),
        Part.Arc(tangent,arc_point((tangent_angle+split_angle)/2),join).toShape(),
        Part.makeLine(join,handoff),
        Part.makeLine(handoff,base),
        Part.makeLine(base,foot),
    ])
    replacement = Part.Face(wire).extrude(X*extrusion)
    corner = next(edge for edge in replacement.Edges
                  if edge.BoundBox.XLength>abs(extrusion)-1e-5
                  and abs(edge.CenterOfMass.z-heel.z)<1e-5 and abs(edge.CenterOfMass.y-heel.y)<1e-5)
    replacement = replacement.makeFillet(6,[corner])
    old_edge = Part.makeBox(400,handoff_y+1500,split+500,App.Vector(-200,-1500,-500))
    return profile.cut(old_edge).fuse(replacement,1e-6).removeSplitter()


def round_drive_relief_tip(web, bend_top, thickness):
    """Round the exposed tip where the chain opening meets the lower taper."""
    edges = [edge for edge in web.Edges
             if edge.BoundBox.XLength>thickness-1e-5
             and 2 < N.dot(edge.CenterOfMass)-bend_top < 20]
    if not edges:
        return web
    tip = min(edges,key=lambda edge:U.dot(edge.CenterOfMass))
    return web.makeFillet(4,[tip])


class ThickCradle:
    def __init__(self, feature):
        feature.Proxy = self

    def execute(self, obj):
        original = obj.ReferenceBlank.Shape
        web_source = obj.ProfileBlank
        stock = obj.Thickness.Value
        inside = obj.InsideBendRadius.Value
        bottom_face = next(f for f in original.Faces if isinstance(f.Surface, Part.Plane)
                           and f.Area>20000 and f.normalAt(0,0).dot(N)<-.999)
        bottom = N.dot(bottom_face.Vertexes[0].Point)
        start = min(U.dot(v.Point) for v in bottom_face.Vertexes)
        end = max(U.dot(v.Point) for v in bottom_face.Vertexes)
        # Trim the rear tongue to the existing saddle at the underside.
        saddle_y = obj.Saddle.Shape.BoundBox.YMin
        start = (saddle_y-N.y*bottom)/U.y
        x_left, x_right = -51+inside, 80-inside
        base = plate_solid([yz(x,u,bottom) for x,u in
                            [(x_left,start),(x_right,start),(x_right,end),(x_left,end)]], N*stock)
        holes = [Part.makeCylinder(4.5, stock+2, yz(p.x,U.dot(p),bottom-1), N)
                 for p in mounting_bores(original)]
        base = base.cut(Part.makeCompound(holes))
        bend_top = bottom+inside+stock
        clip = plate_solid([yz(-150,u,v) for u,v in
                            [(start,bend_top),(end,bend_top),(end+150,bend_top+600),
                             (start,bend_top+600)]], X*400)
        bends = [bend(x_right,1,bottom,start,end,stock,inside),
                 bend(x_left,-1,bottom,start,end,stock,inside)]
        tool = clearance_tool(obj.Settings, obj.ChainClearance.Value)

        def web(profile, face_x, extrusion):
            faces = [f for f in profile.Faces if abs(f.BoundBox.XMin-face_x)<1e-6
                     and abs(f.BoundBox.XMax-face_x)<1e-6]
            face = max(faces, key=lambda f:f.Area)
            return face.extrude(X*extrusion).common(clip)

        drive = web(web_source.DrivePlateBlank,80,stock)
        opposite = web(web_source.OppositePlateBlank,-51,-stock)
        if getattr(obj, 'SimplifyUpperProfile', False):
            drive = simple_upper_web(drive,80,stock,obj.Settings.MotorCenter)
            opposite = simple_upper_web(opposite,-51,-stock,obj.Settings.MotorCenter)
        smooth_lower = getattr(obj, 'SimplifyLowerProfile', False)
        if smooth_lower:
            opposite = simple_opposite_lower_web(opposite,-51,-stock,obj.Settings.MotorCenter,start,bend_top)
        # Swept relief cuts through the whole bend. Terminate it beyond the
        # chain sweep so a through cut, rather than a partial-depth pocket, suffices.
        interference = bends[0].common(tool)
        if interference.Volume > 1e-6:
            bounds = interference.BoundBox
            sweep_end = U.y*bounds.YMax+U.z*bounds.ZMin
            radius = obj.ReliefRadius.Value
            cut_x = min(x_right+1.5,tool.BoundBox.XMin-1)
            station = sweep_end + radius + 1
            def p(x,u):
                return yz(x,u,bottom-10)
            a,b,c = p(cut_x,start-100),p(200,start-100),p(200,station)
            d,e = p(cut_x+radius,station),p(cut_x,station-radius)
            mid = p(cut_x+radius-radius/math.sqrt(2),
                    station-radius+radius/math.sqrt(2))
            wire = Part.Wire([Part.makeLine(a,b),Part.makeLine(b,c),Part.makeLine(c,d),
                              Part.Arc(d,mid,e).toShape(),Part.makeLine(e,a)])
            relief_face = Part.Face(wire)
            relief = relief_face.extrude(N*(inside+stock+11))
            bends[0] = bends[0].cut(relief)
            if not smooth_lower:
                drive = drive.cut(relief)
            if smooth_lower or getattr(obj, 'TrimReliefTip', False):
                relief_face.translate(N*(inside+stock))
                drive = drive.cut(relief_face.extrude(N*24-U*12))
            if smooth_lower:
                drive = round_drive_relief_tip(drive,bend_top,stock)
            if bends[0].common(tool).Volume>1e-4:
                raise ValueError('Bend relief intersects chain clearance')
        result = base.multiFuse(bends+[drive,opposite],1e-6).removeSplitter()
        if not result.isValid() or len(result.Solids)!=1 or result.common(tool).Volume>1e-4:
            raise ValueError('Thick cradle must be one solid and clear both chains')
        obj.Shape = result

    def dumps(self):
        return None

    def loads(self, state):
        pass
