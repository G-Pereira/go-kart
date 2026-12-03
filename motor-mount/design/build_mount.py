"""Build the rigid kart assembly from the preserved FreeCAD design.
Run with system Python, which can load /usr/lib/freecad/lib.
"""
import sys, math, json
from pathlib import Path
sys.path[:0] = ['/usr/lib/freecad/lib', '/usr/lib/freecad/Mod/Assembly']
import FreeCAD as App
import Part
import JointObject
import UtilsAssembly
from drive_geometry import chain_envelope

ROOT = Path(__file__).resolve().parents[1]
if (ROOT / 'kart-motor-mount.FCStd').exists():
    existing = App.openDocument(str(ROOT / 'kart-motor-mount.FCStd'))
    if existing.getObject('DriveSourceSettings'):
        raise SystemExit('This assembly is spreadsheet-linked. Edit the original Spreadsheet and recompute; rebuilding would replace the linked variants.')
    App.closeDocument(existing.Name)
source = App.openDocument(str(ROOT / 'motor-mount-before-alignment.FCStd'))
def local_shape(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.Placement.inverse() * shape.Placement
    return shape

tubes = local_shape(source.Part)
saddle = local_shape(source.Part002)
saddle.Placement = App.Placement(App.Vector(-69, -670, 22), App.Rotation()) * saddle.Placement
cradle = source.Part003.Shape.copy()
motor = source.Part001.Shape.copy()
chain = source.Part004.Shape.copy()
# Both four-hole rectangles are 80 x 102 mm. Reverse their longitudinal
# ordering so the cradle and motor sit above, rather than below, the rails.
def hole_frame(shape, indices):
    p = [shape.Edges[i - 1].Curve.Center for i in indices]
    x, y = p[1] - p[0], p[3] - p[1]
    return App.Placement(p[1], App.Rotation(x, y, x.cross(y), 'ZXY'))
alignment = hole_frame(saddle, [44, 46, 43, 45]) * hole_frame(cradle, [33, 34, 35, 36]).inverse()
for shape in (cradle, motor, chain):
    shape.Placement = alignment * shape.Placement

def drive_addition(name):
    obj = source.getObject(name)
    shape = obj.AddSubShape.copy()
    shape.Placement = alignment * source.Part004.Placement * obj.Placement * shape.Placement
    return shape

# Extract the original additive features rather than approximating the teeth.
motor_sprocket_shape = drive_addition('Pad014').fuse(drive_addition('Pad015')).removeSplitter()
wheel_sprocket_shape = drive_addition('Pad020')
old_chain_shape = drive_addition('Pad016')
motor_hub_surface = next(f.Surface for f in motor_sprocket_shape.Faces
    if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 19) < 1e-6)
axle_surface = next(f.Surface for f in drive_addition('Pad019').Faces
    if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 25) < 1e-6)
motor_center = App.Vector(88.895, motor_hub_surface.Center.y, motor_hub_surface.Center.z)
wheel_center = App.Vector(88.895, axle_surface.Center.y, 80)
wheel_shift = App.Vector(0, 0, 80 - axle_surface.Center.z)
wheel_sprocket_shape.translate(wheel_shift)
pitch_radii = [source.getObject(n).Pitch.Value / (2 * math.sin(math.pi / source.getObject(n).NumberOfTeeth))
    for n in ['Sprocket', 'Sprocket001']]
envelope_start = App.Vector(old_chain_shape.BoundBox.XMin, motor_center.y, motor_center.z)
envelope_end = App.Vector(envelope_start.x, wheel_center.y, wheel_center.z)
chain_shape = chain_envelope(envelope_start, envelope_end, *pitch_radii, 23, 22.7)
anchors = [saddle.Edges[i - 1].Curve.Center for i in [43, 44, 45, 46]]
normal = App.Vector(0, math.sin(math.radians(10)), math.cos(math.radians(10)))
travel_axis = App.Vector(0, math.cos(math.radians(10)), -math.sin(math.radians(10)))
plane_rotation = App.Rotation(App.Vector(1, 0, 0), travel_axis, normal, 'ZXY')

doc = App.newDocument('KartMotorMount')
doc.Label = 'Kart motor mount — aligned assembly'
params = doc.addObject('App::FeaturePython', 'DesignParameters')
params.Label = 'Mount dimensions'
for name, value, desc in [
    ('TubeDiameter', 32, 'Diameter of the existing chassis tubes'),
    ('TubeSpacing', 92, 'Center distance between the existing rails'),
    ('SaddleClearance', 0.25, 'Radial clearance between tube and saddle'),
    ('WheelAxleDiameter', 50, 'Specified wheel axle diameter'),
    ('WheelAxleHeight', 80, 'Specified axle center height above chassis tube centers'),
    ('WheelAxleLength', 300, 'Display length only; actual overall axle length was not supplied'),
]:
    params.addProperty('App::PropertyLength', name, 'Dimensions', desc)
    setattr(params, name, value)
for name in ['TubeDiameter', 'TubeSpacing', 'WheelAxleHeight']:
    params.setEditorMode(name, 1)
params.addProperty('App::PropertyAngle', 'MountAngle', 'Dimensions')
params.MountAngle = 10
params.setEditorMode('MountAngle', 1)
params.addProperty('App::PropertyString', 'SourceDesign', 'Provenance')
params.SourceDesign = 'motor-mount-before-alignment.FCStd; existing motor, cradle, saddle and tube geometry'
params.addProperty('App::PropertyString', 'FabricationStatus', 'Provenance')
params.FabricationStatus = 'CAD fit verified; material, welds and fastener strength require load-based sizing'

assembly = doc.addObject('Assembly::AssemblyObject', 'Assembly')
assembly.Label = 'Motor mount on chassis rails'
joints = doc.addObject('Assembly::JointGroup', 'Joints')
assembly.addObject(joints)

def component(name, label):
    obj = doc.addObject('App::Part', name)
    obj.Label = label
    assembly.addObject(obj)
    return obj

def feature(parent, name, label, shape):
    obj = doc.addObject('Part::Feature', name)
    obj.Label = label
    obj.Shape = shape
    parent.addObject(obj)
    return obj

chassis_part = component('Chassis', 'Chassis — Ø32 mm tubes, 92 mm centers')
tube_obj = feature(chassis_part, 'ChassisTubes', 'Existing chassis tubes', tubes)
base_part = component('ChassisSaddle', 'Chassis saddle — fitted to chassis tubes')
stock = feature(base_part, 'SaddleStock', 'Original chassis saddle', saddle)
tools = doc.addObject('App::DocumentObjectGroup', 'SaddleTools')
tools.Label = 'Editable saddle cutting tools'
base_part.addObject(tools)

reliefs = []
for i, x in enumerate([-46, 46], 1):
    cyl = doc.addObject('Part::Cylinder', f'TubeRelief{i}')
    cyl.Label = f'Rail {i} saddle relief'
    cyl.setExpression('Radius', 'DesignParameters.TubeDiameter / 2 + DesignParameters.SaddleClearance')
    cyl.Height = 220
    cyl.Placement = App.Placement(App.Vector(x, -690, 0), App.Rotation(App.Vector(0, 0, 1), App.Vector(0, 1, 0)))
    tools.addObject(cyl)
    reliefs.append(cyl)
relief_union = doc.addObject('Part::MultiFuse', 'TubeReliefTool')
relief_union.Shapes = reliefs
relief_union.Refine = True
tools.addObject(relief_union)
base = doc.addObject('Part::Cut', 'FinishedChassisSaddle')
base.Label = 'Chassis saddle — original round mounting holes'
base.Base, base.Tool = stock, relief_union
base.Refine = True
base_part.addObject(base)

cradle_part = component('MotorCradle', 'Motor cradle — existing 5 mm plates')
cradle_obj = feature(cradle_part, 'MotorCradleSolid', 'Existing motor cradle', cradle)
cradle_obj.addProperty('App::PropertyLength', 'PlateThickness', 'Dimensions')
cradle_obj.PlateThickness = 5
cradle_obj.setEditorMode('PlateThickness', 1)
motor_part = component('Motor', 'QS165-50H — reference motor')
motor_obj = feature(motor_part, 'MotorReference', 'QS165-50H reference geometry', motor)
axle_part = component('WheelAxle', 'Wheel axle — Ø50 mm, center 80 mm above tubes')
axle_obj = doc.addObject('Part::Cylinder', 'WheelAxleSolid')
axle_obj.Label = 'Fixed wheel axle — 300 mm display length'
axle_obj.setExpression('Radius', 'DesignParameters.WheelAxleDiameter / 2')
axle_obj.setExpression('Height', 'DesignParameters.WheelAxleLength')
axle_obj.Placement = App.Placement(App.Vector(-150, wheel_center.y, 80), App.Rotation(App.Vector(0,0,1), App.Vector(1,0,0)))
axle_obj.setExpression('Placement.Base.x', '-DesignParameters.WheelAxleLength / 2')
axle_obj.setExpression('Placement.Base.z', 'DesignParameters.WheelAxleHeight')
axle_part.addObject(axle_obj)

motor_sprocket_part = component('MotorSprocket', 'Motor sprocket — original 14 teeth and hub')
motor_sprocket_obj = feature(motor_sprocket_part, 'MotorSprocketSolid', 'Original 14-tooth motor sprocket and hub', motor_sprocket_shape)
wheel_sprocket_part = component('WheelSprocket', 'Wheel sprocket — original 54 teeth, fixed to axle')
wheel_stock = feature(wheel_sprocket_part, 'WheelSprocketStock', 'Original 54-tooth sprocket profile', wheel_sprocket_shape)
bore = doc.addObject('Part::Cylinder', 'WheelSprocketBore')
bore.Label = '50 mm axle bore'
bore.setExpression('Radius', 'DesignParameters.WheelAxleDiameter / 2')
bore.Height = 30
bore.Placement = App.Placement(App.Vector(75, wheel_center.y, 80), App.Rotation(App.Vector(0,0,1), App.Vector(1,0,0)))
wheel_sprocket_part.addObject(bore)
wheel_sprocket_obj = doc.addObject('Part::Cut', 'WheelSprocketSolid')
wheel_sprocket_obj.Label = '54-tooth wheel sprocket — bored for 50 mm axle'
wheel_sprocket_obj.Base, wheel_sprocket_obj.Tool = wheel_stock, bore
wheel_sprocket_obj.Refine = True
wheel_sprocket_part.addObject(wheel_sprocket_obj)
chain_part = component('ChainReference', 'Chain clearance envelope — motor to fixed wheel axle')
chain_obj = feature(chain_part, 'ChainReferenceSolid', 'Original envelope dimensions, updated tangent path', chain_shape)
for name, value in [('RadialEnvelopeWidth',23),('AxialEnvelopeWidth',22.7)]:
    chain_obj.addProperty('App::PropertyLength',name,'Envelope')
    setattr(chain_obj,name,value)
    chain_obj.setEditorMode(name,1)

ground = joints.newObject('App::FeaturePython', 'GroundedChassis')
ground.Label = 'Ground chassis tubes'
JointObject.GroundedJoint(ground, chassis_part)
if App.GuiUp:
    JointObject.ViewProviderGroundedJoint(ground.ViewObject)

def fixed(name, label, first, obj1, second, obj2, anchor=App.Vector()):
    joint = joints.newObject('App::FeaturePython', name)
    JointObject.Joint(joint, 0)
    if App.GuiUp:
        JointObject.ViewProviderJoint(joint.ViewObject)
    joint.Label = label
    joint.Reference1 = (first, [obj1.Name + '.', obj1.Name + '.'])
    joint.Reference2 = (second, [obj2.Name + '.', obj2.Name + '.'])
    joint.Detach1 = joint.Detach2 = True
    # FreeCAD stores each connector in the referenced feature's coordinates.
    # A mating fixed pair has opposite Z axes, with matching X axes.
    frame = App.Placement(anchor, App.Rotation())
    joint.Placement1 = obj1.Placement.inverse() * frame
    joint.Placement2 = obj2.Placement.inverse() * frame * App.Placement(
        App.Vector(), App.Rotation(App.Vector(1, 0, 0), 180))
    return joint

fixed('SaddleToChassis', 'Fixed — saddle to chassis', chassis_part, tube_obj, base_part, base)
fixed('CradleToSaddle', 'Fixed — original bolted mounting interface', base_part, base, cradle_part, cradle_obj, anchors[3])
fixed('MotorToCradle', 'Fixed — motor to cradle', cradle_part, cradle_obj, motor_part, motor_obj)
fixed('WheelAxleToChassis', 'Fixed — wheel axle to chassis at 80 mm height', chassis_part, tube_obj, axle_part, axle_obj, App.Vector(0,wheel_center.y,80))
fixed('WheelSprocketToAxle', 'Fixed — wheel sprocket to wheel axle', axle_part, axle_obj, wheel_sprocket_part, wheel_sprocket_obj, wheel_center)
fixed('MotorSprocketToMotor', 'Fixed — original motor sprocket to motor', motor_part, motor_obj, motor_sprocket_part, motor_sprocket_obj, motor_center)
fixed('ChainToChassis', 'Fixed — chain clearance envelope', chassis_part, tube_obj, chain_part, chain_obj)

doc.recompute()
result = assembly.solve()
doc.recompute()
for component_obj in [chassis_part, base_part, cradle_part, motor_part, chain_part, axle_part, motor_sprocket_part, wheel_sprocket_part]:
    assert component_obj.Placement.Base.Length < 1e-6, (component_obj.Name, component_obj.Placement)
    assert abs(component_obj.Placement.Rotation.Angle) < 1e-6, (component_obj.Name, component_obj.Placement)
errors = [(obj.Name, obj.getStatusString()) for obj in doc.Objects if 'Invalid' in obj.State]
assert not errors, errors
assert len(base.Shape.Solids) == 1 and base.Shape.isValid(), 'Invalid saddle solid'
assert cradle_obj.Shape.isValid(), 'Invalid cradle solid'
assert base.Shape.common(tube_obj.Shape).Volume < 1e-5, 'Saddle interferes with tubes'
assert base.Shape.common(cradle_obj.Shape).Volume < 1e-5, 'Saddle interferes with cradle'

checks = doc.addObject('App::DocumentObjectGroup', 'InterferenceChecks')
checks.Label = 'Chain clearance checks — red shapes are overlaps'
for name, label, obj in [('Tubes', 'chassis tubes', tube_obj), ('Saddle', 'chassis mount', base),
        ('Cradle', 'motor cradle', cradle_obj), ('Motor', 'motor', motor_obj), ('Axle', 'wheel axle', axle_obj)]:
    overlap = chain_obj.Shape.common(obj.Shape)
    if overlap.Volume > 1e-5:
        marker = feature(checks, 'ChainVs' + name, 'INTERFERENCE — chain envelope / ' + label, overlap)
        marker.addProperty('App::PropertyVolume', 'OverlapVolume', 'Clearance')
        marker.OverlapVolume = overlap.Volume
        marker.addProperty('App::PropertyLink', 'CheckedPart', 'Clearance')
        marker.CheckedPart = obj

out = ROOT / 'kart-motor-mount.FCStd'
doc.recompute()
doc.saveAs(str(out))
Part.export([base], str(ROOT / 'chassis-saddle.step'))
Part.export([cradle_obj], str(ROOT / 'motor-cradle.step'))
print(json.dumps({'file': str(out), 'solve': result, 'errors': errors, 'saddle_volume_mm3': base.Shape.Volume, 'cradle_volume_mm3': cradle_obj.Shape.Volume}, indent=2), flush=True)
