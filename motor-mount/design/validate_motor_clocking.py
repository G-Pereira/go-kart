"""Verify shaft-centered motor clocking and its linked hole pattern."""
import sys,math,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=['/usr/lib/freecad/lib','/usr/lib/freecad/Mod/Assembly','/usr/lib/freecad/Mod/PartDesign',str(ROOT/'design')]
import FreeCAD as A,Part
D=A.openDocument(str(ROOT/'kart-motor-mount.FCStd'))
D.recompute()
clock=D.MotorClocking
original_pose=D.MotorReference.Placement
old=A.Rotation(A.Vector(1,0,0),-clock.Angle.Value)*original_pose.Rotation
holes=json.loads(D.MotorHolePattern.Definitions)
original=D.MotorCradleSolid.Shape
shaft=D.DriveSourceSettings.MotorCenter
axle=D.WheelAxleSolid.Placement
chain_volumes={t:D.getObject('ChainEnvelope'+str(t)).Shape.Volume for t in [54,44]}
def chassis_holes(shape):
 result=set()
 for f in shape.Faces:
  c=f.Surface
  if isinstance(c,Part.Cylinder) and abs(c.Radius-4.5)<1e-6 and abs(c.Axis.x)<.01 and abs(f.ParameterRange[1]-f.ParameterRange[0]-2*math.pi)<1e-6:
   p=c.Center-c.Axis*(c.Center.z/c.Axis.z)
   result.add(tuple(round(v,5) for v in p))
 return result
fixed_holes=chassis_holes(original)
assert len(fixed_holes)==4
records=[]
for angle in [0,30,90,-30,0]:
 clock.Angle=angle
 D.recompute();D.Assembly.solve();D.recompute()
 rotation=A.Rotation(A.Vector(1,0,0),angle)
 assert (rotation*old).isSame(D.MotorReference.Placement.Rotation,1e-6)
 assert (D.MotorReference.Placement.Base-original_pose.Base).Length<1e-8
 assert D.Motor.Placement.Base.Length<1e-6
 assert (D.WheelAxleSolid.Placement.Base-axle.Base).Length<1e-8
 assert D.MotorCradleRotatingHoles.Shape.isValid()
 assert chassis_holes(D.MotorCradleRotatingHoles.Shape)==fixed_holes
 for h,p in zip(holes,D.MotorHolePattern.HoleCenters):
  expected=rotation.multVec(A.Vector(0,h['y']-shaft.y,h['z']-shaft.z))+A.Vector(0,shaft.y,shaft.z)
  assert abs(p.y-expected.y)<1e-6 and abs(p.z-expected.z)<1e-6
 for t in [54,44]:assert abs(D.getObject('ChainEnvelope'+str(t)).Shape.Volume-chain_volumes[t])<1e-6
 assert D.MotorHolePattern.UnsupportedCount==sum(f<.999 for f in D.MotorHolePattern.CoverageFractions)
 if angle==0:
  assert D.MotorHolePattern.UnsupportedCount==0
  assert abs(D.MotorCradleRotatingHoles.Shape.Volume-original.Volume)<1e-4
  assert abs(D.MotorCradleRotatingHoles.Shape.Area-original.Area)<1e-4
 errors=[(o.Name,o.getStatusString()) for o in D.Objects if 'Invalid' in o.State]
 assert not errors,errors
 record={'angle_degrees':angle,'unsupported_holes':D.MotorHolePattern.UnsupportedCount,'status':D.MotorHolePattern.Status,'motor_cradle_overlap_mm3':D.MotorVsCradle.OverlapVolume.Value}
 records.append(record)
 print(record,flush=True)
with open(ROOT/'design/motor-clocking-check.json','w') as f:json.dump(records,f,indent=2)
