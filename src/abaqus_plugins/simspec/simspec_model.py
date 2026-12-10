"""Translate a validated SimSpec into a deterministic model plan.

The plan is plain data (a list of ``op`` dicts).  Two consumers share it:
``simspec_executor`` performs the ops in a live Abaqus/CAE kernel, and the
tests assert on the ops without needing CAE.  Keeping the geometry decisions
here means the GUI, the kernel command and the tests cannot drift apart.

Only the analysis types with a deterministic builder are understood; anything
else raises :class:`ModelError` instead of guessing.
"""

import copy

import simspec_schema
import simspec_spec

__all__ = ["MODEL_PLAN_VERSION", "ModelError", "ModelPlan", "build_plan"]

#: Bumped whenever the op vocabulary changes (executor must follow).
MODEL_PLAN_VERSION = 1

#: Spec sections every scenario must provide.
REQUIRED_SECTIONS = ("specimen", "material", "mesh", "step", "boundary",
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
    "dogbone_stepped": (
        "哑铃试样采用台阶式过渡（无圆弧过渡段），形状与 GB/T 1040 略有差别。",
        "The dogbone uses stepped shoulders (no fillet), so the outline "
        "differs slightly from GB/T 1040.",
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
    if analysis == "tensile_uniaxial":
        ops, warnings = _tensile_ops(spec)
    elif analysis == "tensile_strip":
        ops, warnings = _strip_ops(spec)
    elif analysis == "compression_uniaxial":
        ops, warnings = _compression_ops(spec)
    elif analysis == "compression_block":
        ops, warnings = _block_compression_ops(spec)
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


def _assembly_op(instance="Specimen-1", part="Specimen"):
    return {"op": "assembly", "instance": instance, "part": part}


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


def _face_set(name, z_min=None, z_max=None, x_min=None, x_max=None,
              y_min=None, y_max=None):
    """Select faces whose bounding box matches; ``None`` bounds are open."""
    return {
        "op": "part_set",
        "name": name,
        "kind": "faces",
        "bbox": {"zMin": z_min, "zMax": z_max, "xMin": x_min, "xMax": x_max,
                 "yMin": y_min, "yMax": y_max},
    }


def _edge_set(name, x, z_min=None, z_max=None, width=None):
    """Select the bottom (or top) edges running along Y at a given X."""
    return {
        "op": "part_set",
        "name": name,
        "kind": "edges",
        "bbox": {"xMin": x - _GEOM_EPS, "xMax": x + _GEOM_EPS,
                 "zMin": z_min, "zMax": z_max,
                 "yMin": None if width is None else -width,
                 "yMax": None if width is None else width},
    }


def _tensile_ops(spec):
    specimen = spec["specimen"]
    warnings = []
    form = specimen.get("form", "dogbone")
    length = float(specimen["length"])
    width = float(specimen["width"])
    thickness = float(specimen["thickness"])

    if form == "dogbone":
        gauge_length = float(specimen["gaugeLength"])
        gauge_width = float(specimen["gaugeWidth"])
        geometry = {"kind": "dogbone", "length": length, "width": width,
                    "thickness": thickness, "gaugeLength": gauge_length,
                    "gaugeWidth": gauge_width}
        warnings.append(_approx("dogbone_stepped"))
    else:
        gauge_width = width
        geometry = {"kind": "box", "length": length, "width": width,
                    "thickness": thickness, "gaugeWidth": width}

    ops = _header_ops(spec["job"].get("name") or "SimSpec-Model")
    ops.append({"op": "part", "name": "Specimen", "geometry": geometry})
    ops.append(_face_set("Bottom", z_min=0.0, z_max=_GEOM_EPS,
                         y_min=-width, y_max=width))
    ops.append(_face_set("Top", z_min=thickness - _GEOM_EPS, z_max=thickness,
                         y_min=-width, y_max=width))
    ops.append(_material_op(spec, warnings))
    ops.append(_section_op(spec["material"].get("name") or "Material-1"))
    ops.append(_assembly_op())
    ops.append(_step_op(spec))

    bottom = spec["boundary"].get("bottomCondition", "encastre")
    if bottom == "encastre":
        ops.append({"op": "bc", "name": "BC-Bottom", "step": "Initial",
                    "region": "Bottom", "type": "encastre"})
    else:
        ops.append({"op": "bc", "name": "BC-Bottom", "step": "Initial",
                    "region": "Bottom", "type": "u3_zero"})

    ops.append({"op": "bc", "name": "BC-Top", "step": "Step-1",
                "region": "Top", "type": "displacement",
                "u3": float(spec["boundary"]["topDisplacement"])})
    ops.append(_mesh_op(spec))
    ops.append(_output_op(spec))
    ops.append(_job_op(spec))
    return ops, warnings


def _strip_ops(spec):
    """Flat strip: the tensile flow without the dogbone branch."""
    specimen = spec["specimen"]
    length = float(specimen["length"])
    width = float(specimen["width"])
    thickness = float(specimen["thickness"])
    warnings = []

    geometry = {"kind": "box", "length": length, "width": width,
                "thickness": thickness, "gaugeWidth": width}
    ops = _header_ops(spec["job"].get("name") or "SimSpec-Model")
    ops.append({"op": "part", "name": "Specimen", "geometry": geometry})
    ops.append(_face_set("Bottom", z_min=0.0, z_max=_GEOM_EPS,
                         y_min=-width, y_max=width))
    ops.append(_face_set("Top", z_min=thickness - _GEOM_EPS, z_max=thickness,
                         y_min=-width, y_max=width))
    ops.append(_material_op(spec, warnings))
    ops.append(_section_op(spec["material"].get("name") or "Material-1"))
    ops.append(_assembly_op())
    ops.append(_step_op(spec))

    bottom = spec["boundary"].get("bottomCondition", "encastre")
    if bottom == "encastre":
        ops.append({"op": "bc", "name": "BC-Bottom", "step": "Initial",
                    "region": "Bottom", "type": "encastre"})
    else:
        ops.append({"op": "bc", "name": "BC-Bottom", "step": "Initial",
                    "region": "Bottom", "type": "u3_zero"})

    ops.append({"op": "bc", "name": "BC-Top", "step": "Step-1",
                "region": "Top", "type": "displacement",
                "u3": float(spec["boundary"]["topDisplacement"])})
    ops.append(_mesh_op(spec))
    ops.append(_output_op(spec))
    ops.append(_job_op(spec))
    return ops, warnings


def _block_compression_ops(spec):
    """Rectangular block compressed between platens (no platen bodies)."""
    specimen = spec["specimen"]
    length = float(specimen["length"])
    width = float(specimen["width"])
    height = float(specimen["height"])
    warnings = []
    if float(specimen.get("platenFriction") or 0.0) > 0.0:
        warnings.append(_approx("platen_friction"))

    geometry = {"kind": "box", "length": length, "width": width,
                "thickness": height}
    ops = _header_ops(spec["job"].get("name") or "SimSpec-Model")
    ops.append({"op": "part", "name": "Specimen", "geometry": geometry})
    ops.append(_face_set("Bottom", z_min=0.0, z_max=_GEOM_EPS,
                         y_min=-width, y_max=width))
    ops.append(_face_set("Top", z_min=height - _GEOM_EPS, z_max=height,
                         y_min=-width, y_max=width))
    ops.append(_material_op(spec, warnings))
    ops.append(_section_op(spec["material"].get("name") or "Material-1"))
    ops.append(_assembly_op())
    ops.append(_step_op(spec))

    bottom = spec["boundary"].get("bottomCondition", "encastre")
    if bottom == "encastre":
        ops.append({"op": "bc", "name": "BC-Bottom", "step": "Initial",
                    "region": "Bottom", "type": "encastre"})
    else:
        ops.append({"op": "bc", "name": "BC-Bottom", "step": "Initial",
                    "region": "Bottom", "type": "u3_zero"})
    ops.append({"op": "bc", "name": "BC-Top", "step": "Step-1",
                "region": "Top", "type": "displacement",
                "u3": -float(spec["boundary"]["topDisplacement"])})
    ops.append(_mesh_op(spec))
    ops.append(_output_op(spec))
    ops.append(_job_op(spec))
    return ops, warnings


def _compression_ops(spec):
    specimen = spec["specimen"]
    diameter = float(specimen["diameter"])
    height = float(specimen["height"])
    warnings = []
    if float(specimen.get("platenFriction") or 0.0) > 0.0:
        warnings.append(_approx("platen_friction"))

    geometry = {"kind": "cylinder", "diameter": diameter, "height": height}
    ops = _header_ops(spec["job"].get("name") or "SimSpec-Model")
    ops.append({"op": "part", "name": "Specimen", "geometry": geometry})
    ops.append(_face_set("Bottom", z_min=0.0, z_max=_GEOM_EPS))
    ops.append(_face_set("Top", z_min=height - _GEOM_EPS, z_max=height))
    ops.append(_material_op(spec, warnings))
    ops.append(_section_op(spec["material"].get("name") or "Material-1"))
    ops.append(_assembly_op())
    ops.append(_step_op(spec))

    bottom = spec["boundary"].get("bottomCondition", "encastre")
    if bottom == "encastre":
        ops.append({"op": "bc", "name": "BC-Bottom", "step": "Initial",
                    "region": "Bottom", "type": "encastre"})
    else:
        ops.append({"op": "bc", "name": "BC-Bottom", "step": "Initial",
                    "region": "Bottom", "type": "u3_zero"})
    ops.append({"op": "bc", "name": "BC-Top", "step": "Step-1",
                "region": "Top", "type": "displacement",
                "u3": -float(spec["boundary"]["topDisplacement"])})
    ops.append(_mesh_op(spec))
    ops.append(_output_op(spec))
    ops.append(_job_op(spec))
    return ops, warnings


def _bending_ops(spec):
    specimen = spec["specimen"]
    length = float(specimen["length"])
    width = float(specimen["width"])
    thickness = float(specimen["thickness"])
    span = float(specimen["span"])
    support_radius = float(specimen.get("supportRadius") or 5.0)
    punch_radius = float(specimen.get("punchRadius") or 5.0)

    warnings = [_approx("punch_strip"), _approx("support_edge")]

    geometry = {"kind": "box", "length": length, "width": width,
                "thickness": thickness}
    planes = sorted({-span / 2.0, span / 2.0, -punch_radius, punch_radius})
    planes = [round(value, 6) for value in planes
              if abs(value) < length / 2.0 - _GEOM_EPS]

    ops = _header_ops(spec["job"].get("name") or "SimSpec-Model")
    ops.append({"op": "part", "name": "Specimen", "geometry": geometry})
    if planes:
        ops.append({"op": "partition", "axis": "x", "planes": planes})
    ops.append(_edge_set("Support-L", -span / 2.0, z_min=0.0, z_max=_GEOM_EPS,
                         width=width))
    ops.append(_edge_set("Support-R", span / 2.0, z_min=0.0, z_max=_GEOM_EPS,
                         width=width))
    ops.append(_face_set("Punch", z_min=thickness - _GEOM_EPS, z_max=thickness,
                         x_min=-punch_radius - _GEOM_EPS,
                         x_max=punch_radius + _GEOM_EPS,
                         y_min=-width, y_max=width))
    ops.append(_material_op(spec, warnings))
    ops.append(_section_op(spec["material"].get("name") or "Material-1"))
    ops.append(_assembly_op())
    ops.append(_step_op(spec))

    fixed = spec["boundary"].get("supportType", "rollers") == "fixed"
    for side in ("L", "R"):
        if fixed:
            ops.append({"op": "bc", "name": "BC-Support-%s" % side,
                        "step": "Initial", "region": "Support-%s" % side,
                        "type": "encastre"})
        else:
            ops.append({"op": "bc", "name": "BC-Support-%s" % side,
                        "step": "Initial", "region": "Support-%s" % side,
                        "type": "u3_zero"})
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
