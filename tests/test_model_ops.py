"""Tests for the CAE-independent model plan builder (simspec_model)."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fixtures  # noqa: E402

import simspec_model  # noqa: E402
import simspec_schema  # noqa: E402

FAILURES = []


def check(name, condition, detail=""):
    if condition:
        print("ok   %s" % name)
    else:
        print("FAIL %s %s" % (name, detail))
        FAILURES.append(name)


def op_index(plan, op_name, **fields):
    for index, op in enumerate(plan.ops):
        if op.get("op") != op_name:
            continue
        if all(op.get(key) == value for key, value in fields.items()):
            return index
    return -1


def main():
    tensile_schema = simspec_schema.load_schema("tensile_uniaxial")
    plan = simspec_model.build_plan(fixtures.valid_spec(), tensile_schema)

    check("tensile plan version",
          plan.as_dict()["modelPlanVersion"] == 2)
    check("tensile first op is model",
          plan.ops[0]["op"] == "model" and plan.ops[0]["name"] == "SimSpec-1")
    check("tensile geometry copies existing part",
          op_index(plan, "geometry", source="existing",
                   model="Model-1", part="Specimen") >= 0)
    check("tensile has no part-generation op",
          op_index(plan, "part") < 0)
    check("tensile material PLA",
          op_index(plan, "material", name="PLA") >= 0)
    check("tensile step op",
          op_index(plan, "step", name="Step-1") >= 0)
    check("tensile job last", plan.ops[-1]["op"] == "job")
    check("tensile op order",
          [op["op"] for op in plan.ops]
          == ["model", "geometry", "material", "section", "assembly",
              "region", "region", "step", "bc", "bc", "mesh", "output", "job"])
    codes = [w["code"] for w in plan.warnings]
    check("tensile named sets need no approximation warning",
          codes == [], str(codes))

    compression = simspec_model.build_plan(
        fixtures.compression_spec(),
        simspec_schema.load_schema("compression_uniaxial"))
    top_bc = [op for op in compression.ops
              if op["op"] == "bc" and op["name"] == "BC-Top"]
    check("compression top displacement is negative",
          bool(top_bc) and top_bc[0]["u3"] < 0, str(top_bc))
    check("compression geometry op copies existing part",
          compression.ops[1]["op"] == "geometry"
          and compression.ops[1]["part"] == "Specimen")
    check("compression friction warning",
          "APPROX_PLATEN_FRICTION"
          in [w["code"] for w in compression.warnings])

    bending_schema = simspec_schema.load_schema("three_point_bending")
    bending = simspec_model.build_plan(
        fixtures.bending_spec(), bending_schema)
    support_names = {op["setName"] for op in bending.ops
                     if op["op"] == "region"}
    check("bending named region sets",
          {"Support-L", "Support-R", "Punch"} <= support_names,
          str(support_names))
    check("bending named mode adds no partition",
          op_index(bending, "partition") < 0)

    auto_bend = fixtures.bending_spec()
    auto_bend["geometry"].update({
        "selectionMode": "auto", "span": 60, "punchRadius": 5,
    })
    auto_plan = simspec_model.build_plan(auto_bend, bending_schema)
    partition = [op for op in auto_plan.ops if op["op"] == "partition"]
    check("bending auto mode partitions at span and punch radius",
          bool(partition)
          and partition[0]["planesFromCenter"] == [-30.0, -5.0, 5.0, 30.0],
          str(partition))
    selectors = [op["selector"] for op in auto_plan.ops
                 if op["op"] == "region"]
    check("bending auto supports select edges",
          [s["kind"] for s in selectors].count("edge_at_x") == 2)
    check("bending auto punch selects face band",
          any(s["kind"] == "face_band_x" for s in selectors))
    codes = [w["code"] for w in auto_plan.warnings]
    check("bending punch approximation", "APPROX_PUNCH_STRIP" in codes)
    check("bending support approximation", "APPROX_SUPPORT_EDGE" in codes)
    check("bending auto region warning", "APPROX_AUTO_REGIONS" in codes)

    file_spec = fixtures.valid_spec()
    file_spec["geometry"].update({
        "source": "file", "geometryFile": "geometry/sample.step",
        "selectionMode": "auto",
    })
    file_plan = simspec_model.build_plan(file_spec, tensile_schema)
    geometry_op = [op for op in file_plan.ops if op["op"] == "geometry"][0]
    check("file geometry op carries path",
          geometry_op.get("file") == "geometry/sample.step",
          str(geometry_op))
    check("auto tension regions use face extremes",
          [op["selector"]["kind"] for op in file_plan.ops
           if op["op"] == "region"] == ["face_extreme", "face_extreme"])
    check("auto region warning recorded",
          "APPROX_AUTO_REGIONS" in [w["code"] for w in file_plan.warnings])

    # determinism: same spec gives byte-identical plan
    again = simspec_model.build_plan(fixtures.valid_spec(), tensile_schema)
    check("plan is deterministic",
          json.dumps(plan.as_dict(), sort_keys=True)
          == json.dumps(again.as_dict(), sort_keys=True))

    # invalid spec raises, does not silently degrade
    broken = fixtures.valid_spec()
    broken["geometry"]["scale"] = -1
    try:
        simspec_model.build_plan(broken, tensile_schema)
        check("invalid spec rejected", False)
    except simspec_model.ModelError as error:
        check("invalid spec rejected", "geometry.scale" in str(error))

    # incompressible hyperelastic: hybrid elements + explicit approximation
    rubber = fixtures.valid_spec()
    rubber["material"].update({
        "name": "TPU", "model": "hyperelastic_mooney",
        "c10": 8.0, "c01": 2.0, "d1": 0.0,
    })
    rubber.pop("youngsModulus", None)
    rubber.pop("plasticTable", None)
    rubber_plan = simspec_model.build_plan(rubber, tensile_schema)
    mesh_op = [op for op in rubber_plan.ops if op["op"] == "mesh"][0]
    check("rubber mesh uses hybrid element",
          mesh_op["elementType"] == "C3D8RH", mesh_op["elementType"])
    codes = [w["code"] for w in rubber_plan.warnings]
    check("rubber hybrid approximation documented",
          "APPROX_HYBRID_ELEMENTS" in codes, str(codes))
    material_op = [op for op in rubber_plan.ops if op["op"] == "material"][0]
    check("rubber material keeps d1",
          material_op["hyperelastic"]["d1"] == 0.0)

    # compressing rubber with a finite D1 keeps the displacement elements
    firm = fixtures.valid_spec()
    firm["material"].update({
        "name": "TPU", "model": "hyperelastic_mooney",
        "c10": 8.0, "c01": 2.0, "d1": 0.001,
    })
    firm_plan = simspec_model.build_plan(firm, tensile_schema)
    firm_mesh = [op for op in firm_plan.ops if op["op"] == "mesh"][0]
    check("compressible rubber keeps C3D8R",
          firm_mesh["elementType"] == "C3D8R", firm_mesh["elementType"])
    check("compressible rubber adds no hybrid warning",
          "APPROX_HYBRID_ELEMENTS" not in
          [w["code"] for w in firm_plan.warnings])

    print()
    if FAILURES:
        print("%d failure(s): %s" % (len(FAILURES), ", ".join(FAILURES)))
        return 1
    print("all model plan tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
