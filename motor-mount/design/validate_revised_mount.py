"""Validate the saved V2 geometry and its source-spreadsheet update path."""
import sys, json, math, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=['/usr/lib/freecad/lib','/usr/lib/freecad/Mod/Assembly',
             '/usr/lib/freecad/Mod/PartDesign',str(ROOT/'design')]
import FreeCAD as App
import Part

protected=[ROOT/'kart-motor-mount.FCStd', ROOT/'kart-motor-mount-before-redesign.FCStd',
           ROOT/'QS165-50H_aberto.FCStd']
digests={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
d=App.openDocument(str(ROOT/'kart-motor-mount-v2.FCStd'))
d.recompute()
cradle=d.MotorCradleRotatingHoles.Shape
assert cradle.isValid() and len(cradle.Solids)==1
assert d.MotorHolePattern.UnsupportedCount==0
assert abs(d.MotorClocking.Angle.Value-30)<1e-8
assert d.RevisedCradleBlank.Material.startswith('AISI 304')
assert abs(d.RevisedCradleBlank.PlateThickness.Value-5)<1e-8
assert abs(d.RevisedCradleBlank.TransitionRadius.Value-6)<1e-8
assert d.RevisedCradleBlank.FrontReturns.isNull()
assert 'No welding' in d.RevisedCradleBlank.Fabrication
assert cradle.BoundBox.YMin>=d.FinishedChassisSaddle.Shape.BoundBox.YMin-1e-5
errors=[(o.Name,o.getStatusString()) for o in d.Objects if 'Invalid' in o.State]
assert not errors,errors

report={'valid':True,'connected_solids':1,'motor_angle_deg':30,
        'fore_aft_spacing_mm':d.DriveSourceSettings.AxleSpacing.Value,
        'peak_motor_torque_Nm':73,'plate_thickness_mm':5,
        'volume_mm3':cradle.Volume,'unsupported_motor_holes':0,
        'chain_checks':{},'other_overlaps_mm3':{},'bolt_lands':[]}
report['fabrication']='Laser cutting and bending only; original two base bends, no added supports.'
report['axle_end_foot_trimmed_to_saddle']=True
# The cable cover occupies this axial span. Check that its forward exit
# stays open between the side plates; real cable bend radii are not modeled.
exit_corridor=Part.makeBox(25,60,74,App.Vector(54.5,-495.29,108))
assert cradle.common(exit_corridor).Volume<1e-5
report['modeled_cable_exit_corridor_overlap_mm3']=cradle.common(exit_corridor).Volume
pitch_radius=d.DriveSourceSettings.ChainPitch.Value/(2*math.sin(math.pi/d.DriveSourceSettings.MotorTeeth))
report['peak_chain_tension_difference_N']=73/(pitch_radius/1000)
for teeth in (54,44):
    chain=d.getObject('ChainEnvelope'+str(teeth)).Shape
    overlap=chain.common(cradle).Volume
    gap=chain.distToShape(cradle)[0]
    socket_overlap=chain.common(d.MotorSocketAccess.Shape).Volume
    socket_gap=chain.distToShape(d.MotorSocketAccess.Shape)[0]
    assert overlap<1e-5 and gap>=5-1e-5
    assert socket_overlap<1e-5 and socket_gap>=5-1e-5
    report['chain_checks'][str(teeth)]={'overlap_mm3':overlap,'gap_mm':gap,
                       'socket_overlap_mm3':socket_overlap,'socket_gap_mm':socket_gap}
for name in ['MotorReference','ChassisTubes','FinishedChassisSaddle','WheelAxleSolid',
             'BearingDriveCassette','BearingInnerCassette','BearingDriveBearing','BearingInnerBearing']:
    overlap=cradle.common(d.getObject(name).Shape).Volume
    assert overlap<1e-4,(name,overlap)
    report['other_overlaps_mm3'][name]=overlap

definitions=json.loads(d.MotorHolePattern.Definitions)
for h,p in zip(definitions,d.MotorHolePattern.HoleCenters):
    drive=h['xmin']>0
    profile=d.RevisedCradleBlank.DrivePlateBlank if drive else d.RevisedCradleBlank.OppositePlateBlank
    x=85 if drive else -56
    face=max((f for f in profile.Faces if abs(f.BoundBox.XMin-x)<1e-5
              and abs(f.BoundBox.XMax-x)<1e-5),key=lambda f:f.Area)
    distance=Part.Vertex(App.Vector(x,p.y,p.z)).distToShape(face.OuterWire)[0]
    washer_radius=9 if h['radius']>4 else 6
    assert distance>=washer_radius+1-1e-5,(p,distance)
    report['bolt_lands'].append({'side':'drive' if drive else 'opposite',
              'hole_diameter_mm':2*h['radius'],'y_mm':p.y,'z_mm':p.z,
              'center_to_profile_edge_mm':distance,'hole_edge_to_profile_edge_mm':distance-h['radius']})

def chassis_holes(shape):
    result=set()
    for f in shape.Faces:
        c=f.Surface
        if isinstance(c,Part.Cylinder) and abs(c.Radius-4.5)<1e-6 and abs(c.Axis.x)<.01:
            p=c.Center-c.Axis*(c.Center.z/c.Axis.z)
            result.add(tuple(round(v,5) for v in p))
    return result
assert chassis_holes(cradle)==chassis_holes(d.MotorCradleSolid.Shape)
assert len(chassis_holes(cradle))==4
report['original_round_base_holes_preserved']=True

# Exercise the cross-document spreadsheet observer without saving either file.
sheet=d.DriveSourceSettings.SourceSpreadsheet
if isinstance(sheet,(tuple,list)):sheet=sheet[0]
source=sheet.Document
cell=sheet.getCellFromAlias('D')
content=sheet.getContents(cell)
initial=d.DriveSourceSettings.AxleSpacing.Value
original_axle_y=d.WheelAxleSolid.Placement.Base.y
try:
    sheet.set(cell,str(initial+1)+' mm')
    source.recompute()
    assert abs(d.DriveSourceSettings.AxleSpacing.Value-initial-1)<1e-8
    assert abs(d.WheelAxleSolid.Placement.Base.y-original_axle_y+1)<1e-8
    assert d.MotorCradleRotatingHoles.Shape.isValid()
    assert not [(o.Name,o.getStatusString()) for o in d.Objects if 'Invalid' in o.State]
    for teeth in (54,44):
        assert d.getObject('ChainEnvelope'+str(teeth)).Shape.distToShape(d.MotorCradleRotatingHoles.Shape)[0]>=5-1e-5
    report['spreadsheet_update_verified']=True
finally:
    sheet.set(cell,content)
    source.recompute()
assert abs(d.DriveSourceSettings.AxleSpacing.Value-initial)<1e-8
# The motor, its holes and upper carrier arm must still respond to clocking.
original_center=d.DriveSourceSettings.MotorCenter
try:
    d.MotorClocking.Angle=31
    d.recompute()
    assert d.MotorCradleRotatingHoles.Shape.isValid()
    assert d.MotorHolePattern.UnsupportedCount==0
    assert not [(o.Name,o.getStatusString()) for o in d.Objects if 'Invalid' in o.State]
    assert (d.DriveSourceSettings.MotorCenter-original_center).Length<1e-8
    for teeth in (54,44):
        assert d.getObject('ChainEnvelope'+str(teeth)).Shape.distToShape(d.MotorCradleRotatingHoles.Shape)[0]>=5-1e-5
    report['motor_clocking_update_verified']=True
finally:
    d.MotorClocking.Angle=30
    d.recompute()
for path,digest in digests.items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest,path
report['protected_files_unchanged_during_validation']=True
report['structural_status']='Clearance concept only; no FEA, bolt strength or bend-fatigue validation performed. Real cable routing/bend radii remain unconfirmed.'
with open(ROOT/'design/revised-mount-check.json','w') as f:json.dump(report,f,indent=2)
print(json.dumps(report,indent=2),flush=True)
