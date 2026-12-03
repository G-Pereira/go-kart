"""Motor clocking studies with a stationary cradle and moving bolt pattern."""
import json
import math
import FreeCAD as App
import Part

class MotorHolePattern:
    def __init__(self,obj):
        obj.Proxy=self

    def execute(self,obj):
        clock=obj.Clocking
        center=clock.Center
        rotation=App.Rotation(App.Vector(1,0,0),clock.Angle.Value)
        definitions=json.loads(obj.Definitions)
        tools=[]
        circles=[]
        unsupported=[]
        fractions=[]
        positions=[]
        names=[]
        for i,h in enumerate(definitions,1):
            point=rotation.multVec(App.Vector(0,h['y']-center.y,h['z']-center.z))+App.Vector(0,center.y,center.z)
            point.x=h['xmin']-1
            tool=Part.makeCylinder(h['radius'],h['xmax']-h['xmin']+2,point,App.Vector(1,0,0))
            tools.append(tool)
            expected=math.pi*h['radius']**2*(h['xmax']-h['xmin'])
            covered=obj.Blank.Shape.common(tool).Volume
            fraction=min(1.,covered/expected)
            fractions.append(fraction)
            outer_x=h['xmax']+.35 if h['xmin']>0 else h['xmin']-.35
            positions.append(App.Vector(outer_x,point.y,point.z))
            circles.append(Part.makeCircle(h['radius'],positions[-1],App.Vector(1,0,0)))
            if fraction<.999:
                unsupported.append(tool)
                names.append(('drive' if h['xmin']>0 else 'opposite')+' side: Ø'+str(round(h['radius']*2,2))+' mm hole '+str(i))
        obj.Shape=Part.makeCompound(tools)
        obj.GuideShape=Part.makeCompound(circles)
        obj.UnsupportedShape=Part.makeCompound(unsupported) if unsupported else Part.Shape()
        obj.CoverageFractions=fractions
        obj.HoleCenters=positions
        obj.UnsupportedCount=len(unsupported)
        obj.Status=('All '+str(len(tools))+' motor holes fit within the existing plates.' if not unsupported else str(len(unsupported))+' of '+str(len(tools))+' holes lack full plate support: '+', '.join(names))

    def dumps(self):return None
    def loads(self,state):pass

class HoleGuides:
    def __init__(self,obj):obj.Proxy=self
    def execute(self,obj):
        obj.Shape=obj.Pattern.UnsupportedShape if obj.OnlyUnsupported else obj.Pattern.GuideShape
    def dumps(self):return None
    def loads(self,state):pass
