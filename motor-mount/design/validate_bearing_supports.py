import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=['/usr/lib/freecad/lib','/usr/lib/freecad/Mod/Assembly','/usr/lib/freecad/Mod/PartDesign',str(ROOT/'design')]
import FreeCAD as A
from kart_bearing_support import tube_data
D=A.openDocument(str(ROOT/'kart-motor-mount.FCStd'))
D.recompute();D.Assembly.solve();D.recompute()
p=D.BearingSupportDimensions
assert abs(p.CassetteOuterDiameter.Value-120)<1e-8
assert abs(p.SilverAssemblyDiameter.Value-105)<1e-8
assert abs(p.CassetteThickness.Value-D.DesignParameters.TubeDiameter.Value)<1e-8
assert D.BearingSupports.Placement.Base.Length<1e-6
result={}
for side,sign,tube in [('Drive',1,tube_data(D.ChassisTubes.Shape)[-1]),('Inner',-1,tube_data(D.ChassisTubes.Shape)[0])]:
 cassette=D.getObject('Bearing'+side+'Cassette')
 silver=D.getObject('Bearing'+side+'Bearing')
 for obj in [cassette,silver]:assert obj.Shape.isValid() and len(obj.Shape.Solids)==1
 expected=tube.Center.x+sign*tube.Radius
 outside=cassette.Shape.BoundBox.XMax if sign>0 else cassette.Shape.BoundBox.XMin
 assert abs(outside-expected)<1e-6,(side,outside,expected)
 assert abs(cassette.Shape.BoundBox.XLength-p.CassetteThickness.Value)<1e-6
 assert cassette.Shape.common(D.ChassisTubes.Shape).Volume<1e-5
 assert cassette.Shape.common(D.WheelAxleSolid.Shape).Volume<1e-5
 assert silver.Shape.common(D.WheelAxleSolid.Shape).Volume<1e-5
 assert cassette.Shape.common(silver.Shape).Volume<1e-5
 assert abs(cassette.AxleCenter.z-80)<1e-8
 assert abs(cassette.AxleCenter.y-D.WheelAxleSolid.Placement.Base.y)<1e-8
 info={'outside_face_x':outside,'expected_tube_tangent_x':expected,'cassette_width':cassette.Shape.BoundBox.XLength,'cassette_to_tube_distance':cassette.Shape.distToShape(D.ChassisTubes.Shape)[0],'chain_clearances':{},'cradle_overlap_mm3':{}}
 for teeth in [54,44]:
  chain=D.getObject('ChainEnvelope'+str(teeth)).Shape
  info['chain_clearances'][str(teeth)]={n:{'distance_mm':chain.distToShape(o.Shape)[0],'overlap_mm3':chain.common(o.Shape).Volume} for n,o in [('black',cassette),('silver',silver)]}
 for n,o in [('black',cassette),('silver',silver)]:info['cradle_overlap_mm3'][n]=o.Shape.common(D.MotorCradleRotatingHoles.Shape).Volume
 result[side]=info
errors=[(o.Name,o.getStatusString()) for o in D.Objects if 'Invalid' in o.State]
assert not errors,errors
print(json.dumps(result,indent=2),flush=True)
with open(ROOT/'design/bearing-support-check.json','w') as f:json.dump(result,f,indent=2)
