"""Spreadsheet-driven FreeCAD drivetrain variants and clearance markers."""
import math
import FreeCAD as App
import Part
from drive_geometry import chain_envelope

_observer = None
_pending = set()

def source_sheet(settings):
    value = settings.SourceSpreadsheet
    return value[0] if isinstance(value, (tuple, list)) else value

class DriveFeature:
    def __init__(self, obj):
        obj.Proxy = self

    def execute(self, obj):
        settings = obj.Settings
        if obj.Kind == 'Interference':
            chain, target = obj.Chain.Shape, obj.CheckedPart.Shape
            common = chain.common(target)
            obj.Shape = common if common.Volume > 1e-5 else Part.Shape()
            obj.OverlapVolume = common.Volume
            obj.MinimumClearance = chain.distToShape(target)[0]
            return
        pitch = settings.ChainPitch.Value
        thickness = settings.SprocketThickness.Value
        motor = settings.MotorCenter
        wheel_y = motor.y - settings.AxleSpacing.Value
        if obj.Kind == 'WheelSprocket':
            from fcsprocket import fcsprocket, sprocket
            builder = fcsprocket.FCWireBuilder()
            sprocket.CreateSprocket(builder, pitch, obj.Teeth, settings.RollerDiameter.Value)
            outer = Part.Face(Part.Wire([edge.toShape() for edge in builder.wire]))
            bore = Part.Face(Part.Wire(Part.makeCircle(settings.AxleDiameter.Value / 2)))
            shape = outer.cut(bore).extrude(App.Vector(0, 0, thickness))
            placement = App.Placement(App.Vector(92.5 - thickness, wheel_y, settings.AxleHeight.Value),
                App.Rotation(App.Vector(0, 0, 1), App.Vector(1, 0, 0)))
            # Bake the transform so assembly joint datums stay independent of
            # the feature's changing internal axle coordinates.
            obj.Shape = shape.transformGeometry(placement.toMatrix())
        elif obj.Kind == 'Chain':
            axial_width = settings.AxialEnvelopeWidth.Value
            plane_x = 92.5 - thickness / 2 - axial_width / 2
            obj.Shape = chain_envelope(
                App.Vector(plane_x, motor.y, motor.z),
                App.Vector(plane_x, wheel_y, settings.AxleHeight.Value),
                pitch / (2 * math.sin(math.pi / settings.MotorTeeth)),
                pitch / (2 * math.sin(math.pi / obj.Teeth)),
                settings.RadialEnvelopeWidth.Value, axial_width)

    def onDocumentRestored(self, obj):
        install_observer()

    def dumps(self):
        return None

    def loads(self, state):
        pass

class SpreadsheetObserver:
    def slotRecomputedDocument(self, source):
        for doc in list(App.listDocuments().values()):
            settings = doc.getObject('DriveSourceSettings')
            if not settings or doc.Name == source.Name or doc.Name in _pending:
                continue
            try:
                sheet = source_sheet(settings)
                if sheet and sheet.Document.Name == source.Name:
                    if App.GuiUp:
                        from PySide import QtCore
                        _pending.add(doc.Name)
                        QtCore.QTimer.singleShot(0, lambda name=doc.Name: refresh_document(name))
                    else:
                        refresh_document(doc.Name)
            except (ReferenceError, RuntimeError):
                pass

def refresh_document(name):
    try:
        doc = App.getDocument(name)
        if doc:
            doc.recompute()
    finally:
        _pending.discard(name)

def install_observer():
    global _observer
    if _observer is None:
        _observer = SpreadsheetObserver()
        App.addDocumentObserver(_observer)

install_observer()
