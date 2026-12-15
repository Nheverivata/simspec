"""Author tool: create the example geometry files under ``examples/geometry``.

Run inside CAE noGUI::

    abaqus.bat cae "noGUI=tools\\make_sample_geometry_noGUI.py"

These are plain STEP solids so the examples can use geometry source "file"
(region selection is auto / bounding-box based).
"""

import os

from abaqus import mdb
from abaqusConstants import DEFORMABLE_BODY, THREE_D
import part

ROOT = r"E:\DSHdesign\Plugins\Abaqus"
OUT = os.path.join(ROOT, "examples", "geometry")
if not os.path.isdir(OUT):
    os.makedirs(OUT)


def _box(name, length, width, thickness):
    model = mdb.Model(name="Geom_" + name)
    sketch = model.ConstrainedSketch(name="__profile__", sheetSize=400.0)
    sketch.rectangle(point1=(-length / 2.0, -width / 2.0),
                     point2=(length / 2.0, width / 2.0))
    p = model.Part(name=name, dimensionality=THREE_D, type=DEFORMABLE_BODY)
    p.BaseSolidExtrude(sketch=sketch, depth=thickness)
    del model.sketches["__profile__"]
    return p


def _cylinder(name, diameter, height):
    model = mdb.Model(name="Geom_" + name)
    sketch = model.ConstrainedSketch(name="__profile__", sheetSize=200.0)
    sketch.CircleByCenterPerimeter(center=(0.0, 0.0), point1=(diameter / 2.0, 0.0))
    p = model.Part(name=name, dimensionality=THREE_D, type=DEFORMABLE_BODY)
    p.BaseSolidExtrude(sketch=sketch, depth=height)
    del model.sketches["__profile__"]
    return p


def main():
    parts = {
        "tensile_plate.step": _box("TensilePlate", 40.0, 10.0, 4.0),
        "compression_cylinder.step": _cylinder("CompressionCylinder", 20.0, 30.0),
        "bending_beam.step": _box("BendingBeam", 100.0, 10.0, 4.0),
    }
    for filename, p in parts.items():
        path = os.path.join(OUT, filename)
        p.writeStepFile(fileName=path)
        print("wrote", path)


main()
