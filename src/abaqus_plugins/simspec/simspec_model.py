"""Translate a validated SimSpec into a deterministic model plan.

The plan is plain data (a list of ``op`` dicts).  Two consumers share it:
``simspec_executor`` performs the ops in a live Abaqus/CAE kernel, and the
tests assert on the ops without needing CAE.  Keeping the geometry decisions
here means the GUI, the kernel command and the tests cannot drift apart.

Geometry is never generated: the model is built either from an external CAD
file (STEP/IGES/ACIS/Parasolid/...) or from a part that already exists in
another model loaded in the CAE session.  Regions for BCs are either selected
from the part bounding box (auto) or taken from pre-named sets (named).

Only the analysis types with a deterministic builder are understood; anything
else raises :class:`ModelError` instead of guessing.
"""

import copy

import simspec_schema
import simspec_spec

__all__ = ["MODEL_PLAN_VERSION", "ModelError", "ModelPlan", "build_plan"]

#: Bumped whenever the op vocabulary changes (executor must follow).
MODEL_PLAN_VERSION = 2

#: Spec sections every scenario must provide.
REQUIRED_SECTIONS = ("geometry", "material", "mesh", "step", "boundary",
                     "output", "job")

#: Geometry tolerance used when selecting faces/edges by bounding box.
_GEOM_EPS = 1e-4

_APPROXIMATIONS = {
    "punch_strip": (
        "三点弯曲的压头按宽度 2R 的条带施加位移（未建刚性压头与接触）。",
        "The three-point-bending punch is applied as a strip of width 2R "
        "(no rigid punch or contact is built).",
    ),
    "platen_friction": (
        "压缩场景的压板摩擦系数当前不参与建模（未建压板接触）。",
        "Platen friction is not used yet: no platen contact is built.",
    ),
    "support_edge": (
        "三点弯曲的支撑以底边线约束近似（未建支撑圆柱）。",
        "Supports are approximated as bottom edge constraints "
        "(no support cylinders are built).",
    ),
    "auto_regions": (
        "边界/载荷区域按部件包围盒自动选择，请核对所选面/边；"
        "也可把选择方式改为「使用已命名集合」。",
        "Boundary/load regions are picked automatically from the part "
        "bounding box; verify the selected faces/edges, or switch to named sets.",
    ),
}


class ModelError(Exception):
    """Raised when a spec cannot be turned into a model plan."""


class ModelPlan(object):
    """Model name, ordered ops and non-fatal approximations."""

    def __init__(self, name, ops, warnings, spec, schema_id):
        self.name = name
        self.ops = ops
        self.warnings = warnings
        self.spec = spec
        self.schema_id = schema_id

    def render_warnings(self, lang="zh"):
        lines = []
        for item in self.warnings:
            text = item["en"] if lang == "en" else item["zh"]
            lines.append("- %s" % text)
        return "\n".join(lines)

    def as_dict(self):
        return {
            "modelPlanVersion": MODEL_PLAN_VERSION,
            "model": self.name,
            "schemaId": self.schema_id,
            "ops": copy.deepcopy(self.ops),
            "warnings": copy.deepcopy(self.warnings),
        }


def build_plan(spec, schema, lang="zh"):
    """Return a :class:`ModelPlan`; raises :class:`ModelError` on bad input."""
    report = simspec_spec.validate_spec(spec, schema)
    if not report.ok():
        raise ModelError(report.format(lang))

    for section_id in REQUIRED_SECTIONS:
        if section_id not in spec:
            raise ModelError("spec is missing section %r" % section_id)

    analysis = schema.analysis_type
    if analysis in ("tensile_uniaxial", "tensile_strip"):
        ops, warnings = _tension_ops(spec)
    elif analysis in ("compression_uniaxial", "compression_block"):
        ops, warnings = _compression_ops(spec)
    elif analysis == "three_point_bending":
        ops, warnings = _bending_ops(spec)
    else:
        raise ModelError("no model builder for analysis type %r" % analysis)

    model_name = str(spec.get("job", {}).get("name") or "SimSpec-Model")
    ops, warnings = _switch_to_hybrid(ops, warnings)
    return ModelPlan(model_name, ops, warnings, spec, schema.id)


_HYBRID_ELEMENT = {"C3D8R": "C3D8RH", "C3D8": "C3D8H", "C3D10": "C3D10H"}


def _switch_to_hybrid(ops, warnings):
    """Incompressible hyperelastic (D1=0) needs hybrid elements in Standard.

    Abaqus refuses to run an incompressible hyperelastic material on
    displacement-based elements; instead of silently producing a deck that
    dies in the input processor, switch the declared element type to its
    hybrid counterpart and record the substitution as an approximation.
    """
    materials = [op for op in ops
                 if op.get("op") == "material" and "hyperelastic" in op]
    if not materials:
        return ops, warnings
    if all(op["hyperelastic"].get("d1", 0.0) > 0.0 for op in materials):
        return ops, warnings
    for op in ops:
        if op.get("op") != "mesh":
            continue
        requested = op.get("elementType", "C3D8R")
        hybrid = _HYBRID_ELEMENT.get(requested)
        if hybrid is None:
            break
        op["elementType"] = hybrid
        warnings.append({
            "code": "APPROX_HYBRID_ELEMENTS",
            "zh": ("超弹性材料按完全不可压缩处理（D1=0），单元自动改用 %s"
                   "（混合单元）。" % hybrid),
            "en": ("The hyperelastic material is treated as fully incompressible "
                   "(D1=0), so %s hybrid elements are used instead." % hybrid),
        })
        break
    return ops, warnings


# --------------------------------------------------------------------------
# shared blocks
# --------------------------------------------------------------------------

def _header_ops(model_name):
    return [{"op": "model", "name": model_name}]


def _geometry_op(spec):
    geometry = spec["geometry"]
    source = geometry.get("source", "existing")
    op = {
        "op": "geometry",
        "source": source,
        "part": geometry.get("partName") or "Specimen",
        "scale": float(geometry.get("scale", 1.0)),
    }
    if source == "existing":
        op["model"] = geometry.get("sourceModel") or "Model-1"
    elif source == "file":
        op["file"] = geometry.get("geometryFile") or ""
    else:
        raise ModelError("unsupported geometry source %r" % source)
    return op


def _assembly_op(spec):
    geometry = spec["geometry"]
    return {
        "op": "assembly",
        "instance": geometry.get("instanceName") or "Specimen-1",
        "part": geometry.get("partName") or "Specimen",
    }


def _region_ops(spec):
    """Region definitions for bottom/top (tension & compression)."""
    geometry = spec["geometry"]
    if geometry.get("selectionMode", "auto") == "named":
        return [
            {"op": "region", "name": "Bottom", "mode": "named",
             "setName": geometry.get("bottomSet") or "Bottom"},
            {"op": "region", "name": "Top", "mode": "named",
             "setName": geometry.get("topSet") or "Top"},
        ]
    return [
        {"op": "region", "name": "Bottom", "mode": "auto",
         "selector": {"kind": "face_extreme", "axis": "z", "side": "min"}},
        {"op": "region", "name": "Top", "mode": "auto",
         "selector": {"kind": "face_extreme", "axis": "z", "side": "max"}},
    ]


def _note_auto_regions(spec, warnings):
    if spec["geometry"].get("selectionMode", "auto") == "auto":
        warnings.append(_approx("auto_regions"))


def _material_op(spec, warnings):
    material = spec["material"]
    model = material.get("model", "linear_elastic")
    op = {
        "op": "material",
        "name": material.get("name") or "Material-1",
        "model": model,
    }
    if material.get("density") is not None:
        op["density"] = float(material["density"])
    if model in ("linear_elastic", "isotropic_plastic"):
        op["elastic"] = {
            "youngsModulus": float(material["youngsModulus"]),
            "poissonRatio": float(material["poissonRatio"]),
        }
    if model == "isotropic_plastic":
        table = material.get("plasticTable") or []
        op["plastic"] = [[float(row[0]), float(row[1])] for row in table]
    elif model == "hyperelastic_mooney":
        op["hyperelastic"] = {
            "c10": float(material.get("c10", 0.0)),
            "c01": float(material.get("c01", 0.0)),
            "d1": float(material.get("d1", 0.0)),
        }
    return op


def _section_op(material_name):
    return {"op": "section", "name": "Section-1", "material": material_name}


def _step_op(spec):
    step = spec["step"]
    return {
        "op": "step",
        "name": "Step-1",
        "type": step.get("type", "static_general"),
        "timePeriod": float(step.get("timePeriod", 1.0)),
        "initialInc": float(step.get("initialInc", 0.01)),
        "minInc": float(step.get("minInc", 1e-08)),
        "maxInc": float(step.get("maxInc", 0.1)),
        "maxNumInc": int(step.get("maxNumInc", 10000)),
        "nlgeom": bool(step.get("nlgeom", True)),
    }


def _mesh_op(spec):
    mesh = spec["mesh"]
    return {
        "op": "mesh",
        "elementSize": float(mesh.get("elementSize", 1.0)),
        "elementType": mesh.get("elementType", "C3D8R"),
        "hourglassControl": mesh.get("hourglassControl", "enhanced"),
    }


def _output_op(spec):
    output = spec["output"]
    return {
        "op": "output",
        "field": bool(output.get("fieldOutput", True)),
        "history": bool(output.get("historyOutput", True)),
        "energy": bool(output.get("energy", True)),
    }


def _job_op(spec):
    job = spec["job"]
    return {
        "op": "job",
        "name": job.get("name") or "SimSpec-1",
        "cpus": int(job.get("cpus", 4)),
        "memoryPercent": int(job.get("memoryPercent", 80)),
    }


def _bottom_bc(spec):
    bottom = spec["boundary"].get("bottomCondition", "encastre")
    kind = "encastre" if bottom == "encastre" else "u3_zero"
    return {"op": "bc", "name": "BC-Bottom", "step": "Initial",
            "region": "Bottom", "type": kind}


def _tension_ops(spec):
    warnings = []
    _note_auto_regions(spec, warnings)
    ops = _header_ops(spec["job"].get("name") or "SimSpec-Model")
    ops.append(_geometry_op(spec))
    ops.append(_material_op(spec, warnings))
    ops.append(_section_op(spec["material"].get("name") or "Material-1"))
    ops.append(_assembly_op(spec))
    ops.extend(_region_ops(spec))
    ops.append(_step_op(spec))
    ops.append(_bottom_bc(spec))
    ops.append({"op": "bc", "name": "BC-Top", "step": "Step-1",
                "region": "Top", "type": "displacement",
                "u3": float(spec["boundary"]["topDisplacement"])})
    ops.append(_mesh_op(spec))
    ops.append(_output_op(spec))
    ops.append(_job_op(spec))
    return ops, warnings


def _compression_ops(spec):
    warnings = []
    _note_auto_regions(spec, warnings)
    if float(spec["boundary"].get("platenFriction") or 0.0) > 0.0:
        warnings.append(_approx("platen_friction"))
    ops = _header_ops(spec["job"].get("name") or "SimSpec-Model")
    ops.append(_geometry_op(spec))
    ops.append(_material_op(spec, warnings))
    ops.append(_section_op(spec["material"].get("name") or "Material-1"))
    ops.append(_assembly_op(spec))
    ops.extend(_region_ops(spec))
    ops.append(_step_op(spec))
    ops.append(_bottom_bc(spec))
    ops.append({"op": "bc", "name": "BC-Top", "step": "Step-1",
                "region": "Top", "type": "displacement",
                "u3": -float(spec["boundary"]["topDisplacement"])})
    ops.append(_mesh_op(spec))
    ops.append(_output_op(spec))
    ops.append(_job_op(spec))
    return ops, warnings


def _bending_region_ops(spec):
    geometry = spec["geometry"]
    if geometry.get("selectionMode", "auto") == "named":
        return [
            {"op": "region", "name": "Support-L", "mode": "named",
             "setName": geometry.get("supportLeftSet") or "Support-L"},
            {"op": "region", "name": "Support-R", "mode": "named",
             "setName": geometry.get("supportRightSet") or "Support-R"},
            {"op": "region", "name": "Punch", "mode": "named",
             "setName": geometry.get("punchSet") or "Punch"},
        ]
    span = float(geometry["span"])
    punch_radius = float(geometry["punchRadius"])
    return [
        {"op": "region", "name": "Support-L", "mode": "auto",
         "selector": {"kind": "edge_at_x", "offset": -span / 2.0,
                      "axis": "z", "side": "min"}},
        {"op": "region", "name": "Support-R", "mode": "auto",
         "selector": {"kind": "edge_at_x", "offset": span / 2.0,
                      "axis": "z", "side": "min"}},
        {"op": "region", "name": "Punch", "mode": "auto",
         "selector": {"kind": "face_band_x", "centerOffset": 0.0,
                      "halfWidth": punch_radius, "axis": "z", "side": "max"}},
    ]


def _bending_ops(spec):
    geometry = spec["geometry"]
    warnings = [_approx("punch_strip"), _approx("support_edge")]
    _note_auto_regions(spec, warnings)
    auto = geometry.get("selectionMode", "auto") == "auto"

    ops = _header_ops(spec["job"].get("name") or "SimSpec-Model")
    ops.append(_geometry_op(spec))
    if auto:
        span = float(geometry["span"])
        punch_radius = float(geometry["punchRadius"])
        planes = sorted({-span / 2.0, span / 2.0,
                         -punch_radius, punch_radius})
        ops.append({"op": "partition", "axis": "x",
                    "planesFromCenter": [round(value, 6) for value in planes]})
    ops.append(_material_op(spec, warnings))
    ops.append(_section_op(spec["material"].get("name") or "Material-1"))
    ops.append(_assembly_op(spec))
    ops.extend(_bending_region_ops(spec))
    ops.append(_step_op(spec))

    fixed = spec["boundary"].get("supportType", "rollers") == "fixed"
    for side in ("L", "R"):
        kind = "encastre" if fixed else "u3_zero"
        ops.append({"op": "bc", "name": "BC-Support-%s" % side,
                    "step": "Initial", "region": "Support-%s" % side,
                    "type": kind})
    ops.append({"op": "bc", "name": "BC-Punch", "step": "Step-1",
                "region": "Punch", "type": "displacement",
                "u3": -float(spec["boundary"]["punchDisplacement"])})
    ops.append(_mesh_op(spec))
    ops.append(_output_op(spec))
    ops.append(_job_op(spec))
    return ops, warnings


def _approx(key):
    zh, en = _APPROXIMATIONS[key]
    return {"code": "APPROX_%s" % key.upper(), "zh": zh, "en": en}
