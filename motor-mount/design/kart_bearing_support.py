"""Editable bearing-cassette and hanger envelopes for the CRG layout study.
The visible silver assembly and black cassette use the user's approximate
105/120 mm measurements. They do not identify a production bearing insert.
"""
import FreeCAD as App
import Part

def tube_data(shape):
    cylinders=[f.Surface for f in shape.Faces if isinstance(f.Surface,Part.Cylinder) and abs(f.Surface.Axis.y)>.999]
    if len(cylinders)<2:raise ValueError('Two longitudinal chassis tubes are required')
    return sorted(cylinders,key=lambda c:c.Center.x)

def hanger_shape(p,tubes,tube,face_x,y,z,sign):
    r=p.HangerOuterDiameter.Value/2
    c=App.Vector(face_x,y,z)
    disk=Part.Face(Part.Wire(Part.makeCircle(r,c,App.Vector(1,0,0))))
    points=[App.Vector(face_x,y-r,tube.Center.z),App.Vector(face_x,y+r,tube.Center.z),
        App.Vector(face_x,y+r,z),App.Vector(face_x,y-r,z)]
    web=Part.Face(Part.makePolygon(points+[points[0]]))
    bore=Part.Face(Part.Wire(Part.makeCircle(p.HangerOpeningDiameter.Value/2,c,App.Vector(1,0,0))))
    section=disk.fuse(web).cut(bore).removeSplitter()
    # The OUTSIDE face is tangent: all plate material lies inboard of it.
    shape=section.extrude(App.Vector(-sign*p.HangerPlateThickness.Value,0,0)).removeSplitter()
    return shape.cut(tubes).removeSplitter()

class BearingSupportFeature:
    def __init__(self,obj):obj.Proxy=self
    def execute(self,obj):
        p=obj.Dimensions
        drive=obj.DriveSettings
        sign=1 if obj.Side=='Drive side' else -1
        tube=tube_data(obj.Tubes.Shape)[-1 if sign>0 else 0]
        face_x=tube.Center.x+sign*(tube.Radius+p.TangencyOffset.Value)
        y=drive.MotorCenter.y-drive.AxleSpacing.Value
        z=drive.AxleHeight.Value
        depth=p.CassetteThickness.Value
        axis=App.Vector(sign,0,0)
        center=App.Vector(face_x-sign*depth,y,z)
        if obj.Kind=='Cassette':
            outer=Part.makeCylinder(p.CassetteOuterDiameter.Value/2,depth,center,axis)
            aperture=Part.makeCylinder(p.HolderOpeningDiameter.Value/2,depth,center,axis)
            seat=Part.makeCylinder(p.SilverAssemblyDiameter.Value/2,depth-p.FaceLipThickness.Value,center,axis)
            ring=outer.cut(aperture).cut(seat).removeSplitter()
            web=hanger_shape(p,obj.Tubes.Shape,tube,face_x,y,z,sign)
            obj.Shape=ring.fuse(web).removeSplitter()
        elif obj.Kind=='Bearing':
            # The silver piece is a clearance envelope, not a claim that
            # 50 x 105 is the designation of the bearing inside it.
            width=depth-p.FaceLipThickness.Value
            outer=Part.makeCylinder(p.SilverAssemblyDiameter.Value/2,width,center,axis)
            bore=Part.makeCylinder(drive.AxleDiameter.Value/2,width,center,axis)
            obj.Shape=outer.cut(bore).removeSplitter()
        elif obj.Kind=='Hanger':
            # Conservative silhouette from the photograph, without invented
            # production bolt patterns or lightening slots.
            obj.Shape=hanger_shape(p,obj.Tubes.Shape,tube,face_x,y,z,sign)
        obj.TangentFaceX=face_x
        obj.AxleCenter=App.Vector(face_x,y,z)
    def dumps(self):return None
    def loads(self,state):pass
