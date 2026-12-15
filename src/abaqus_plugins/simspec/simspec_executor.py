"""Execute a :class:`simspec_model.ModelPlan` inside Abaqus/CAE.

This module imports ``abaqus``/``abaqusConstants`` at import time, so it can
only be used inside the CAE kernel (GUI plug-in command or ``abaqus cae``
script).  All geometry decisions live in ``simspec_model``; this file is a
thin, deliberately boring translator from ops to the CAE API.

Geometry is never created here: the plan's ``geometry`` op copies an existing
part (from another model) or imports an external CAD file.  Regions for BCs
are resolved from named sets or selected from the part bounding box.
"""

import os

from abaqus import mdb
from abaqusConstants import (
    C3D8, C3D8H, C3D8R, C3D8RH, C3D10, C3D10H, DEFORMABLE_BODY, ENHANCED,
    ISOTROPIC, MOONEY_RIVLIN, OFF, ON, PERCENTAGE, STANDARD, STIFFNESS,
    THREE_D, VISCOUS, YZPLANE,
)

import mesh
import step  # registers Model.fieldOutputRequests / historyOutputRequests

__all__ = ["ExecutionError", "execute_plan", "write_inp"]

_ELEMENT_CODES = {
    "C3D8R": C3D8R, "C3D8": C3D8, "C3D10": C3D10,
    "C3D8RH": C3D8RH, "C3D8H": C3D8H, "C3D10H": C3D10H,
}
_HOURGLASS = {"enhanced": ENHANCED, "stiffness": STIFFNESS, "viscous": VISCOUS}

#: Extension -> mdb geometry-import command.
_IMPORTERS = {
    ".stp": "openStep", ".step": "openStep",
    ".igs": "openIges", ".iges": "openIges",
    ".sat": "openAcis", ".acis": "openAcis",
    ".x_t": "openParasolid", ".x_b": "openParasolid",
    ".catpart": "openCatia", ".catproduct": "openCatia",
    ".sldprt": "openSolidworks", ".sldasm": "openSolidworks",
    ".prt": "openProE",
    ".vda": "openVda",
    ".enf": "openEnf",
}


class ExecutionError(Exception):
    """Raised when a plan op cannot be executed in CAE."""


def execute_plan(plan, base_dir=None):
    """Create the model described by ``plan``; returns a small result dict.

    Re-running a build in the same CAE session is supported: jobs that point
    at this model are deleted first (Abaqus refuses to delete a model that a
    job still references), then the model itself is recreated.  A geometry
    source pointing at this same model name is refused, so the existing model
    is never destroyed before it was copied.
    """
    model_name = plan.name
    source_model = _existing_source_model(plan)
    if source_model == model_name:
        raise ExecutionError(
            "sourceModel must differ from the job/model name %r; "
            "copy from another model so the source is not overwritten"
            % model_name)
    _discard_jobs(plan)
    if model_name in mdb.models:
        del mdb.models[model_name]
    model = mdb.Model(name=model_name)

    state = {"model": model, "part": None, "instance": None, "step": None,
             "regions": {}}
    for op in plan.ops:
        action = op.get("op")
        if action == "model":
            continue  # the model is created above
        elif action == "geometry":
            state["part"] = _create_geometry(model, op, base_dir)
        elif action == "partition":
            _partition(state["part"], op)
        elif action == "region":
            state["regions"][op["name"]] = _create_region(
                model, state["instance"], state["part"], op)
        elif action == "material":
            _create_material(model, op)
        elif action == "section":
            _assign_section(model, state["part"], op)
        elif action == "assembly":
            state["instance"] = _create_instance(model, op)
        elif action == "step":
            state["step"] = _create_step(model, op)
        elif action == "bc":
            _create_bc(model, state["regions"], op)
        elif action == "mesh":
            _mesh_part(state["part"], op)
        elif action == "output":
            _create_output(model, state["step"], op)
        elif action == "job":
            _create_job(model, op)
        else:
            raise ExecutionError("unknown op %r" % action)

    return {"model": model_name, "part": state["part"].name,
            "instance": state["instance"].name, "job": plan.name}


def write_inp(model_name, job_name, wait=False):
    """Write the input deck for ``job_name`` and return the job name."""
    job = mdb.jobs[job_name]
    job.writeInput(consistencyChecking=OFF)
    if wait:
        job.waitForCompletion()
    return job.name


# --------------------------------------------------------------------------
# geometry
# --------------------------------------------------------------------------

def _existing_source_model(plan):
    for op in plan.ops:
        if op.get("op") == "geometry" and op.get("source", "existing") == "existing":
            return op.get("model")
    return None


def _create_geometry(model, op, base_dir):
    source = op.get("source", "existing")
    name = op.get("part") or "Specimen"
    scale = float(op.get("scale", 1.0))
    if source == "existing":
        part = _copy_existing_part(model, op, name, scale)
    elif source == "file":
        part = _import_geometry_file(model, op, name, scale, base_dir)
    else:
        raise ExecutionError("unsupported geometry source %r" % source)
    _clear_part_assignments(part)
    if len(part.cells) == 0:
        raise ExecutionError(
            "part %r has no solid cells; SimSpec needs a solid part" % name)
    return part


def _copy_existing_part(model, op, name, scale):
    source_model_name = op.get("model") or "Model-1"
    if source_model_name not in mdb.models:
        raise ExecutionError("source model %r not found in mdb.models"
                             % source_model_name)
    source_model = mdb.models[source_model_name]
    if name not in source_model.parts:
        raise ExecutionError("part %r not found in model %r (available: %s)"
                             % (name, source_model_name,
                                ", ".join(sorted(source_model.parts.keys()))))
    source_part = source_model.parts[name]
    try:
        part = model.Part(name=name, objectToCopy=source_part, scale=scale)
    except Exception as exc:
        raise ExecutionError("cannot copy part %r from model %r: %s"
                             % (name, source_model_name, exc))
    return part


def _import_geometry_file(model, op, name, scale, base_dir):
    file_path = op.get("file") or ""
    if not file_path:
        raise ExecutionError("geometryFile is empty for geometry source 'file'")
    if not os.path.isabs(file_path):
        base = base_dir if base_dir else os.getcwd()
        file_path = os.path.join(base, file_path)
    file_path = os.path.normpath(file_path)
    if not os.path.exists(file_path):
        raise ExecutionError("geometry file not found: %s" % file_path)

    extension = os.path.splitext(file_path)[1].lower()
    importer_name = _IMPORTERS.get(extension)
    if importer_name is None:
        raise ExecutionError(
            "unsupported geometry file type %r (supported: %s)"
            % (extension, ", ".join(sorted(_IMPORTERS))))
    importer = getattr(mdb, importer_name, None)
    if importer is None:
        raise ExecutionError(
            "geometry import command %s is unavailable in this Abaqus "
            "session; run the build from the Abaqus/CAE GUI" % importer_name)
    gf = importer(fileName=file_path)
    try:
        part = model.PartFromGeometryFile(
            name=name, geometryFile=gf, dimensionality=THREE_D,
            type=DEFORMABLE_BODY, scale=scale)
    except Exception as exc:
        raise ExecutionError("cannot import geometry file %r: %s"
                             % (file_path, exc))
    return part


def _clear_part_assignments(part):
    """Drop section assignments and mesh carried over by a copied part."""
    while len(part.sectionAssignments) > 0:
        del part.sectionAssignments[0]
    try:
        if len(part.nodes) > 0 or len(part.elements) > 0:
            part.deleteMesh()
    except Exception:
        pass


# --------------------------------------------------------------------------
# partition and regions
# --------------------------------------------------------------------------

def _part_bounds(part):
    # ``part.vertices`` only holds corner points; a cylinder would give a
    # degenerate box.  The cells collection knows the real solid extent.
    bbox = part.cells.getBoundingBox()
    low = [float(v) for v in bbox["low"]]
    high = [float(v) for v in bbox["high"]]
    return low, high


def _partition(part, op):
    axis = op.get("axis", "x")
    if axis != "x":
        raise ExecutionError("only x-axis partitions are supported")
    low, high = _part_bounds(part)
    center = (low[0] + high[0]) / 2.0
    half = (high[0] - low[0]) / 2.0
    tolerance = max(1e-6, half * 1e-6)
    for offset in op.get("planesFromCenter", []):
        coordinate = center + float(offset)
        if (coordinate <= low[0] + tolerance
                or coordinate >= high[0] - tolerance):
            raise ExecutionError(
                "partition plane at x=%g is outside the part bounds [%g, %g]"
                % (coordinate, low[0], high[0]))
        feature = part.DatumPlaneByPrincipalPlane(principalPlane=YZPLANE,
                                                  offset=coordinate)
        part.PartitionCellByDatumPlane(datumPlane=part.datums[feature.id],
                                       cells=part.cells)


def _named_region(model, instance, part, set_name):
    for label, container in (("instance", instance.sets),
                             ("assembly", model.rootAssembly.sets),
                             ("part", part.sets)):
        if set_name in container:
            return container[set_name]
    available = sorted(set(
        list(instance.sets.keys()) + list(model.rootAssembly.sets.keys())
        + list(part.sets.keys())))
    raise ExecutionError(
        "named set %r not found on instance/assembly/part (available: %s)"
        % (set_name, ", ".join(available) if available else "none"))


def _create_region(model, instance, part, op):
    if op.get("mode", "auto") == "named":
        return _named_region(model, instance, part, op["setName"])
    selector = op.get("selector") or {}
    kind = selector.get("kind")
    bounds = _bounds_for_selector(part, selector)
    if kind in ("face_extreme", "face_band_x"):
        regions = instance.faces.getByBoundingBox(**bounds)
        member = "faces"
    elif kind == "edge_at_x":
        regions = instance.edges.getByBoundingBox(**bounds)
        member = "edges"
    else:
        raise ExecutionError("unknown region selector %r" % kind)
    if not regions:
        raise ExecutionError(
            "auto region %r selected no %s (selector=%r, bounds=%r)"
            % (op["name"], member, selector, bounds))
    kwargs = {member: regions}
    return model.rootAssembly.Set(name="SimSpec_" + _safe_name(op["name"]),
                                  **kwargs)


def _safe_name(name):
    return "".join(ch if ch.isalnum() or ch == "_" else "_"
                   for ch in str(name))


def _bounds_for_selector(part, selector):
    low, high = _part_bounds(part)
    extent = max(high[i] - low[i] for i in range(3))
    eps = max(1e-4, extent * 1e-4)
    axis_name = selector.get("axis", "z")
    axis = {"x": 0, "y": 1, "z": 2}.get(axis_name)
    if axis is None:
        raise ExecutionError("unknown axis %r" % axis_name)
    bounds = {
        "xMin": low[0] - eps, "xMax": high[0] + eps,
        "yMin": low[1] - eps, "yMax": high[1] + eps,
        "zMin": low[2] - eps, "zMax": high[2] + eps,
    }
    keys = ("xMin", "xMax", "yMin", "yMax", "zMin", "zMax")
    kind = selector.get("kind")
    if kind == "face_extreme":
        side = selector.get("side", "min")
        if side == "min":
            bounds[keys[axis * 2]] = low[axis] - eps
            bounds[keys[axis * 2 + 1]] = low[axis] + eps
        else:
            bounds[keys[axis * 2]] = high[axis] - eps
            bounds[keys[axis * 2 + 1]] = high[axis] + eps
    elif kind == "face_band_x":
        center = (low[0] + high[0]) / 2.0 + float(
            selector.get("centerOffset", 0.0))
        half_width = float(selector.get("halfWidth", 0.0))
        bounds["xMin"] = center - half_width
        bounds["xMax"] = center + half_width
        side = selector.get("side", "max")
        if side == "min":
            bounds["zMin"] = low[2] - eps
            bounds["zMax"] = low[2] + eps
        else:
            bounds["zMin"] = high[2] - eps
            bounds["zMax"] = high[2] + eps
    elif kind == "edge_at_x":
        center = (low[0] + high[0]) / 2.0 + float(
            selector.get("offset", 0.0))
        bounds["xMin"] = center - eps
        bounds["xMax"] = center + eps
        side = selector.get("side", "min")
        if side == "min":
            bounds["zMin"] = low[2] - eps
            bounds["zMax"] = low[2] + eps
        else:
            bounds["zMin"] = high[2] - eps
            bounds["zMax"] = high[2] + eps
    return bounds


# --------------------------------------------------------------------------
# ops
# --------------------------------------------------------------------------

def _create_material(model, op):
    material = model.Material(name=op["name"])
    if op.get("density") is not None:
        material.Density(table=((op["density"],),))
    elastic = op.get("elastic")
    if elastic:
        material.Elastic(table=((elastic["youngsModulus"],
                                 elastic["poissonRatio"]),))
    plastic = op.get("plastic")
    if plastic:
        material.Plastic(table=tuple(tuple(row) for row in plastic))
    hyperelastic = op.get("hyperelastic")
    if hyperelastic:
        # ``type`` (the strain-energy potential) is required: without it the
        # material is created with potential "Unknown" and the deck fails with
        # "*Hyperelastic, unknown".  testData=OFF means the table holds
        # constants (C10, C01, D1), not test curves.
        material.Hyperelastic(materialType=ISOTROPIC, type=MOONEY_RIVLIN,
                              testData=OFF,
                              table=((hyperelastic["c10"],
                                      hyperelastic["c01"],
                                      hyperelastic.get("d1", 0.0)),))


def _assign_section(model, part, op):
    if op["name"] not in model.sections:
        model.HomogeneousSolidSection(name=op["name"], material=op["material"],
                                      thickness=None)
    part.SectionAssignment(region=(part.cells,), sectionName=op["name"])


def _create_instance(model, op):
    assembly = model.rootAssembly
    part = model.parts[op["part"]]
    if op["instance"] in assembly.instances:
        del assembly.instances[op["instance"]]
    return assembly.Instance(name=op["instance"], part=part, dependent=ON)


def _create_step(model, op):
    if op["type"] != "static_general":
        raise ExecutionError("unsupported step type %r" % op["type"])
    model.StaticStep(
        name=op["name"], previous="Initial",
        timePeriod=op["timePeriod"], initialInc=op["initialInc"],
        minInc=op["minInc"], maxInc=op["maxInc"],
        maxNumInc=op["maxNumInc"], nlgeom=ON if op["nlgeom"] else OFF)
    return op["name"]


def _create_bc(model, regions, op):
    if op["region"] not in regions:
        raise ExecutionError("BC %r references unknown region %r"
                             % (op["name"], op["region"]))
    region = regions[op["region"]]
    bc_type = op["type"]
    if bc_type == "encastre":
        model.EncastreBC(name=op["name"], createStepName=op["step"],
                         region=region)
    elif bc_type == "u3_zero":
        model.DisplacementBC(name=op["name"], createStepName=op["step"],
                             region=region, u3=0.0)
    elif bc_type == "displacement":
        model.DisplacementBC(name=op["name"], createStepName=op["step"],
                             region=region, u3=float(op["u3"]))
    else:
        raise ExecutionError("unknown bc type %r" % bc_type)


def _mesh_part(part, op):
    if len(part.cells) == 0:
        raise ExecutionError("cannot mesh part %r without solid cells"
                             % part.name)
    part.seedPart(size=op["elementSize"], deviationFactor=0.1,
                  minSizeFactor=0.1)
    code = _ELEMENT_CODES.get(op["elementType"])
    if code is None:
        raise ExecutionError("unsupported element type %r" % op["elementType"])
    kwargs = {"elemCode": code, "elemLibrary": STANDARD}
    if code is C3D8R:
        control = _HOURGLASS.get(op.get("hourglassControl", "enhanced"))
        if control is None:
            raise ExecutionError("unknown hourglass control %r"
                                 % op["hourglassControl"])
        kwargs["hourglassControl"] = control
    part.setElementType(regions=(part.cells,),
                        elemTypes=(mesh.ElemType(**kwargs),))
    part.generateMesh()
    if len(part.nodes) == 0:
        raise ExecutionError("meshing produced no nodes; check seeds/size")


def _create_output(model, step_name, op):
    step = step_name or "Step-1"
    variables = ["S", "E", "PE", "U", "RF"]
    if op.get("energy"):
        variables.append("ENER")

    if op.get("field"):
        if "F-Output-1" in model.fieldOutputRequests:
            model.fieldOutputRequests["F-Output-1"].setValues(
                variables=tuple(variables), numIntervals=20)
        else:
            model.FieldOutputRequest(name="F-Output-1", createStepName=step,
                                     variables=tuple(variables),
                                     numIntervals=20)
    elif "F-Output-1" in model.fieldOutputRequests:
        del model.fieldOutputRequests["F-Output-1"]

    if op.get("history"):
        if "H-Output-1" not in model.historyOutputRequests:
            model.HistoryOutputRequest(name="H-Output-1",
                                       createStepName=step,
                                       variables=("U", "RF"))
    elif "H-Output-1" in model.historyOutputRequests:
        del model.historyOutputRequests["H-Output-1"]


def _discard_jobs(plan):
    """Delete jobs left by an earlier build so names can be reused."""
    for op in plan.ops:
        if op.get("op") != "job":
            continue
        name = op.get("name")
        if name and name in mdb.jobs:
            del mdb.jobs[name]


def _create_job(model, op):
    if op["name"] in mdb.jobs:
        del mdb.jobs[op["name"]]
    mdb.Job(name=op["name"], model=model.name, numCpus=op["cpus"],
            numDomains=op["cpus"], memory=op["memoryPercent"],
            memoryUnits=PERCENTAGE)
