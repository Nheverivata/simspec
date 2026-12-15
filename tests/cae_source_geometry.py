"""Test helper (CAE only): make sure the spec's "existing" geometry exists.

Runs inside the CAE kernel.  For geometry.source == "existing" it creates the
source model/part (a simple solid sized for the analysis type) when missing and
creates the named sets the spec asks for.  This lets the noGUI integration
scripts exercise the "existing Abaqus geometry" path without any external CAD
file.
"""

from abaqus import mdb
from abaqusConstants import DEFORMABLE_BODY, THREE_D, YZPLANE


def _bounds(part):
    box = part.cells.getBoundingBox()
    return [float(v) for v in box["low"]], [float(v) for v in box["high"]]


def _make_part(model, name, analysis_type):
    sketch = model.ConstrainedSketch(name="__simspec_test_profile__", sheetSize=400.0)
    part = model.Part(name=name, dimensionality=THREE_D, type=DEFORMABLE_BODY)
    if analysis_type in ("compression_uniaxial", "compression_block"):
        sketch.CircleByCenterPerimeter(center=(0.0, 0.0), point1=(10.0, 0.0))
        part.BaseSolidExtrude(sketch=sketch, depth=30.0)
    elif analysis_type == "three_point_bending":
        sketch.rectangle(point1=(-50.0, -5.0), point2=(50.0, 5.0))
        part.BaseSolidExtrude(sketch=sketch, depth=4.0)
    else:
        sketch.rectangle(point1=(-20.0, -5.0), point2=(20.0, 5.0))
        part.BaseSolidExtrude(sketch=sketch, depth=4.0)
    try:
        del model.sketches["__simspec_test_profile__"]
    except Exception:
        pass
    return part


def _face_set_near_z(part, name, side, x_lo=None, x_hi=None):
    low, high = _bounds(part)
    eps = max(1e-3, 1e-3 * max(high[i] - low[i] for i in range(3)))
    z = low[2] if side == "min" else high[2]
    x0 = low[0] if x_lo is None else x_lo
    x1 = high[0] if x_hi is None else x_hi
    faces = part.faces.getByBoundingBox(
        xMin=x0 - eps, xMax=x1 + eps,
        yMin=low[1] - eps, yMax=high[1] + eps,
        zMin=z - eps, zMax=z + eps)
    if not faces:
        raise RuntimeError("no face found near z=%g" % z)
    part.Set(name=name, faces=faces)


def _partition_x(part, offsets):
    for offset in offsets:
        feature = part.DatumPlaneByPrincipalPlane(
            principalPlane=YZPLANE, offset=offset)
        part.PartitionCellByDatumPlane(datumPlane=part.datums[feature.id],
                                       cells=part.cells)


def _edge_set_at(part, name, x, z):
    low, high = _bounds(part)
    eps = max(1e-3, 1e-3 * max(high[i] - low[i] for i in range(3)))
    edges = part.edges.getByBoundingBox(
        xMin=x - eps, xMax=x + eps,
        yMin=low[1] - eps, yMax=high[1] + eps,
        zMin=z - eps, zMax=z + eps)
    if not edges:
        raise RuntimeError("no edge found near x=%g z=%g" % (x, z))
    part.Set(name=name, edges=edges)


def ensure_source_geometry(spec):
    geo = spec.get("geometry") or {}
    if geo.get("source", "existing") != "existing":
        return
    model_name = geo.get("sourceModel") or "Model-1"
    if model_name not in mdb.models:
        mdb.Model(name=model_name)
    model = mdb.models[model_name]
    part_name = geo.get("partName") or "Specimen"
    analysis_type = spec.get("analysisType", "tensile_uniaxial")
    if part_name not in model.parts:
        _make_part(model, part_name, analysis_type)
    part = model.parts[part_name]

    if geo.get("selectionMode", "auto") == "named":
        if analysis_type == "three_point_bending":
            span = float(geo.get("span", 60.0))
            punch_radius = float(geo.get("punchRadius", 5.0))
            low, high = _bounds(part)
            center = (low[0] + high[0]) / 2.0
            _partition_x(part, sorted({center - span / 2.0, center + span / 2.0,
                                       center - punch_radius, center + punch_radius}))
            _edge_set_at(part, geo.get("supportLeftSet", "Support-L"),
                         center - span / 2.0, low[2])
            _edge_set_at(part, geo.get("supportRightSet", "Support-R"),
                         center + span / 2.0, low[2])
            _face_set_near_z(part, geo.get("punchSet", "Punch"), "max",
                             center - punch_radius, center + punch_radius)
        else:
            _face_set_near_z(part, geo.get("bottomSet", "Bottom"), "min")
            _face_set_near_z(part, geo.get("topSet", "Top"), "max")
