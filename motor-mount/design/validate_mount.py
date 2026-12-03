import sys,json,math
from pathlib import Path
sys.path[:0]=['/usr/lib/freecad/lib','/usr/lib/freecad/Mod/Assembly','/usr/lib/freecad/Mod/PartDesign','/home/gpereira/Documents/go-kart/motor-mount/design']
import FreeCAD as A,Part
import kart_drive_variants
root=str(Path(__file__).resolve().parents[1])+'/'
s=A.openDocument(root+'QS165-50H_aberto.FCStd')
d=A.openDocument(root+'kart-motor-mount.FCStd')
d.recompute()
print('linked',d.DriveSourceSettings.SourceSpreadsheet,d.DriveSourceSettings.ExpressionEngine)
def snapshot():
 settings=d.DriveSourceSettings
 return {'spacing':settings.AxleSpacing.Value,'axle_y':d.WheelAxleSolid.Placement.Base.y,'54_bbox':str(d.WheelSprocket54.Shape.BoundBox),'44_bbox':str(d.WheelSprocket44.Shape.BoundBox),'overlaps':{str(t):getattr(d,'Overlap'+str(t)+'Cradle').OverlapVolume.Value for t in [54,44]}}
print('initial',snapshot())
assert abs(d.DriveSourceSettings.AxleSpacing.Value-s.Spreadsheet.D.Value)<1e-8
for parent,child in [('Chassis','ChassisTubes'),('MotorCradle','MotorCradleSolid'),('Motor','MotorReference'),('WheelAxle','WheelAxleSolid')]:
 assert d.getObject(child) in d.getObject(parent).Group,(parent,child)
for teeth in [54,44]:
 branch=d.getObject('Drive'+str(teeth)+'T')
 assert set(o.Name for o in branch.Group)=={name+str(teeth) for name in ['DriveFrame','WheelSprocket','ChainEnvelope','MotorSprocket','Clearance']}
assert abs(d.WheelAxleSolid.Placement.Base.y-(d.DriveSourceSettings.MotorCenter.y-s.Spreadsheet.D.Value))<1e-8
for teeth in [54,44]:
 for name in ['WheelSprocket','ChainEnvelope']:
  obj=d.getObject(name+str(teeth))
  assert obj.Shape.isValid() and len(obj.Shape.Solids)==1,(obj.Name,obj.State)
  assert obj.Placement.Base.Length<1e-8
 assert d.getObject('Drive'+str(teeth)+'T').Placement.Base.Length<1e-6
errors=[(o.Name,o.getStatusString()) for o in d.Objects if 'Invalid' in o.State]
assert not errors,errors
# Change only the in-memory source; neither test value nor resulting model
# is saved. The original source and assembly files remain at the measured value.
initial=snapshot()
cell=s.Spreadsheet.getCellFromAlias('D')
content=s.Spreadsheet.getContents(cell)
trial=initial['spacing']+1
s.Spreadsheet.set(cell,str(trial)+' mm')
s.recompute()
changed=snapshot()
print('automatic update',changed)
assert abs(changed['spacing']-trial)<1e-8
assert abs(changed['axle_y']-(initial['axle_y']-1))<1e-8
s.Spreadsheet.set(cell,content)
s.recompute()
restored=snapshot()
print('restored',restored)
assert restored['spacing']==initial['spacing']
assert abs(restored['axle_y']-initial['axle_y'])<1e-8
with open(root+'design/variants-fit-check.json','w') as f:json.dump({'initial':initial,'automatic_update':changed,'restored':restored,'errors':errors},f,indent=2)
