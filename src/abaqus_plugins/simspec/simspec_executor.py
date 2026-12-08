"""Execute a :class:`simspec_model.ModelPlan` inside Abaqus/CAE.

This module imports ``abaqus``/``abaqusConstants`` at import time, so it can
only be used inside the CAE kernel (GUI plug-in command or ``abaqus cae``
script).  All geometry decisions live in ``simspec_model``; this file is a
thin, deliberately boring translator from ops to the CAE API.
"""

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


class ExecutionError(Exception):
    """Raised when a plan op cannot be executed in CAE."""


def execute_plan(plan):
    """Create the model described by ``plan``; returns a small result dict.

    Re-running a build in the same CAE session is supported: jobs that point
    at this model are deleted first (Abaqus refuses to delete a model that a
    job still references), then the model itself is recreated.
    """
    model_name = plan.name
    _discard_jobs(plan)
    if model_name in mdb.models:
        del mdb.models[model_name]
    model = mdb.Model(name=model_name)

    state = {"model": model, "part": None, "instance": None, "step": None}
    for op in plan.ops:
        action = op.get("op")
        if action == "model":
            continue  # the model is created above
        elif action == "part":
            state["part"] = _create_part(model, op)
        elif action == "partition":
            _partition(model, state["part"], op)
        elif action == "part_set":
            _create_part_set(state["part"], op)
        elif action == "material":
            _create_material(model, op)
        elif action == "section":
            _assign_section(model, state["part"], op)
        elif action == "assembly":
            state["instance"] = _create_instance(model, op)
        elif action == "step":
            state["step"] = _create_step(model, op)
        elif action == "bc":
            _create_bc(model, state["instance"], op)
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
    """Write the input deck for ``job_name`` and return its path."""
    job = mdb.jobs[job_name]
    job.writeInput(consistencyChecking=OFF)
    if wait:
        job.waitForCompletion()
    return job.name


# --------------------------------------------------------------------------
# ops
# --------------------------------------------------------------------------

def _create_part(model, op):
    geometry = op["geometry"]
    kind = geometry["kind"]
    sketch = model.ConstrainedSketch(name="__simspec_profile__", sheetSize=500.0)
    try:
        if kind == "box":
            length = float(geometry["length"])
            width = float(geometry["width"])
            sketch.rectangle(point1=(-length / 2.0, -width / 2.0),
                             point2=(length / 2.0, width / 2.0))
            depth = float(geometry["thickness"])
        elif kind == "cylinder":
            radius = float(geometry["diameter"]) / 2.0
            sketch.CircleByCenterPerimeter(center=(0.0, 0.0),
                                           point1=(radius, 0.0))
            depth = float(geometry["height"])
        elif kind == "dogbone":
            length = float(geometry["length"])
            width = float(geometry["width"])
            gauge_length = float(geometry["gaugeLength"])
            gauge_width = float(geometry["gaugeWidth"])
            points = [
                (-length / 2.0, -width / 2.0),
                (length / 2.0, -width / 2.0),
                (length / 2.0, width / 2.0),
                (gauge_length / 2.0, width / 2.0),
                (gauge_length / 2.0, gauge_width / 2.0),
                (-gauge_length / 2.0, gauge_width / 2.0),
                (-gauge_length / 2.0, width / 2.0),
                (-length / 2.0, width / 2.0),
            ]
            for index, point in enumerate(points):
                sketch.Line(point1=point, point2=points[(index + 1) % len(points)])
            depth = float(geometry["thickness"])
        else:
            raise ExecutionError("unknown geometry kind %r" % kind)

        part = model.Part(name=op["name"], dimensionality=THREE_D,
                          type=DEFORMABLE_BODY)
        part.BaseSolidExtrude(sketch=sketch, depth=depth)
    finally:
        if "__simspec_profile__" in model.sketches:
            del model.sketches["__simspec_profile__"]
    return part


def _partition(model, part, op):
    axis = op.get("axis", "x")
    if axis != "x":
        raise ExecutionError("only x-axis partitions are supported")
    for offset in op.get("planes", []):
        feature = part.DatumPlaneByPrincipalPlane(principalPlane=YZPLANE,
                                                  offset=float(offset))
        part.PartitionCellByDatumPlane(datumPlane=part.datums[feature.id],
                                       cells=part.cells)


def _create_part_set(part, op):
    kwargs = {key: float(value) for key, value in op["bbox"].items()
              if value is not None}
    if op["kind"] == "faces":
        region = part.faces.getByBoundingBox(**kwargs)
        if not region:
            raise ExecutionError("set %r selected no faces (%s)"
                                 % (op["name"], kwargs))
        part.Set(name=op["name"], faces=region)
    elif op["kind"] == "edges":
        region = part.edges.getByBoundingBox(**kwargs)
        if not region:
            raise ExecutionError("set %r selected no edges (%s)"
                                 % (op["name"], kwargs))
        part.Set(name=op["name"], edges=region)
    else:
        raise ExecutionError("unknown set kind %r" % op["kind"])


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


def _create_bc(model, instance, op):
    region = instance.sets[op["region"]]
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
