import sys
sys.path[:0]=['/usr/lib/freecad/lib','/usr/lib/freecad/Mod/Assembly','/usr/lib/freecad/Mod/PartDesign','/home/gpereira/Documents/go-kart/motor-mount/design']
import FreeCAD as A,Part
from pathlib import Path
import kart_bearing_support, kart_drive_variants, kart_motor_layout
import kart_revised_mount, kart_thick_cradle
root=Path(__file__).resolve().parents[1]
assembly_path=Path(sys.argv[1]) if len(sys.argv)>1 else root/'kart-motor-mount.FCStd'
d=A.openDocument(str(assembly_path))
d.recompute()
sheet=kart_drive_variants.source_sheet(d.DriveSourceSettings)
assert sheet.Document==d
assert set(A.listDocuments())=={d.Name}
print('local spreadsheet',sheet.Name,d.DriveSourceSettings.ExpressionEngine)
def snapshot():
 settings=d.DriveSourceSettings
 return {'spacing':settings.AxleSpacing.Value,'axle_y':d.WheelAxleSolid.Placement.Base.y,
         'sprocket_y_min':{t:d.getObject(f'WheelSprocket{t}').Shape.BoundBox.YMin for t in (54,44)},
         'chain_volume':{t:d.getObject(f'ChainEnvelope{t}').Shape.Volume for t in (54,44)},
         'overlaps':{t:d.getObject(f'Overlap{t}Cradle').OverlapVolume.Value for t in (54,44)}}
print('initial',snapshot())
assert abs(d.DriveSourceSettings.AxleSpacing.Value-sheet.D.Value)<1e-8
for parent,child in [('Chassis','ChassisTubes'),('MotorCradle','MotorCradleSolid'),('Motor','MotorReference'),('WheelAxle','WheelAxleSolid')]:
 assert d.getObject(child) in d.getObject(parent).Group,(parent,child)
for teeth in [54,44]:
 branch=d.getObject('Drive'+str(teeth)+'T')
 assert {name+str(teeth) for name in ['DriveFrame','WheelSprocket','ChainEnvelope','MotorSprocket','Clearance']} <= {o.Name for o in branch.Group}
assert abs(d.WheelAxleSolid.Placement.Base.y-(d.DriveSourceSettings.MotorCenter.y-sheet.D.Value))<1e-8
for teeth in [54,44]:
 for name in ['WheelSprocket','ChainEnvelope']:
  obj=d.getObject(name+str(teeth))
  assert obj.Shape.isValid() and len(obj.Shape.Solids)==1,(obj.Name,obj.State)
  assert obj.Placement.Base.Length<1e-8
 assert d.getObject('Drive'+str(teeth)+'T').Placement.Base.Length<1e-6
errors=[(o.Name,o.getStatusString()) for o in d.Objects if 'Invalid' in o.State]
assert not errors,errors
# Change only the in-memory assembly and restore the measured value.
initial=snapshot()
cell=sheet.getCellFromAlias('D')
content=sheet.getContents(cell)
trial=initial['spacing']+1
try:
 sheet.set(cell,str(trial)+' mm')
 d.recompute()
 changed=snapshot()
 print('automatic update',changed)
 assert abs(changed['spacing']-trial)<1e-8
 assert abs(changed['axle_y']-(initial['axle_y']-1))<1e-8
 for t in (54,44):
  assert abs(changed['sprocket_y_min'][t]-(initial['sprocket_y_min'][t]-1))<1e-8
  assert changed['chain_volume'][t]>initial['chain_volume'][t]
 assert d.MotorCradleRotatingHoles.Shape.isValid()
 assert d.MotorHolePattern.UnsupportedCount==0
 assert not [(o.Name,o.getStatusString()) for o in d.Objects if 'Invalid' in o.State]
finally:
 sheet.set(cell,content)
 d.recompute()
restored=snapshot()
print('restored',restored)
assert restored['spacing']==initial['spacing']
assert abs(restored['axle_y']-initial['axle_y'])<1e-8
