"""Geometry for the existing drivetrain's chain clearance envelope."""
import math
import FreeCAD as App
import Part

def belt_boundary(first, second, first_radius, second_radius):
    direction=second-first
    distance=direction.Length
    direction.normalize()
    perpendicular=App.Vector(1,0,0).cross(direction)
    ratio=(first_radius-second_radius)/distance
    if abs(ratio)>=1:
        raise ValueError('Sprocket spacing does not permit external tangents')
    transverse=math.sqrt(1-ratio*ratio)
    upper=direction*ratio+perpendicular*transverse
    lower=direction*ratio-perpendicular*transverse
    a=first+upper*first_radius
    b=second+upper*second_radius
    c=second+lower*second_radius
    d=first+lower*first_radius
    return Part.Wire([
        Part.makeLine(a,b),
        Part.Arc(b,second+direction*second_radius,c).toShape(),
        Part.makeLine(c,d),
        Part.Arc(d,first-direction*first_radius,a).toShape(),
    ])

def chain_envelope(first,second,first_pitch_radius,second_pitch_radius,radial_width,axial_width):
    outer=belt_boundary(first,second,first_pitch_radius+radial_width/2,second_pitch_radius+radial_width/2)
    inner=belt_boundary(first,second,first_pitch_radius-radial_width/2,second_pitch_radius-radial_width/2)
    section=Part.Face(outer).cut(Part.Face(inner))
    return section.extrude(App.Vector(axial_width,0,0)).removeSplitter()
