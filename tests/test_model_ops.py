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
          plan.as_dict()["modelPlanVersion"] == 1)
    check("tensile first op is model",
          plan.ops[0]["op"] == "model" and plan.ops[0]["name"] == "SimSpec-1")
    check("tensile part op",
          op_index(plan, "part", name="Specimen") >= 0)
    check("tensile material PLA",
          op_index(plan, "material", name="PLA") >= 0)
    check("tensile step op",
          op_index(plan, "step", name="Step-1") >= 0)
    check("tensile job last", plan.ops[-1]["op"] == "job")
    check("tensile op order",
          [op["op"] for op in plan.ops]
          == ["model", "part", "part_set", "part_set", "material", "section",
              "assembly", "step", "bc", "bc", "mesh", "output", "job"])
    codes = [w["code"] for w in plan.warnings]
    check("tensile dogbone approximation warning",
          "APPROX_DOGBONE_STEPPED" in codes, str(codes))

    compression = simspec_model.build_plan(
        fixtures.compression_spec(),
        simspec_schema.load_schema("compression_uniaxial"))
    top_bc = [op for op in compression.ops
              if op["op"] == "bc" and op["name"] == "BC-Top"]
    check("compression top displacement is negative",
          bool(top_bc) and top_bc[0]["u3"] < 0, str(top_bc))
    check("compression cylinder geometry",
          compression.ops[1]["geometry"]["kind"] == "cylinder")
    check("compression friction warning",
          "APPROX_PLATEN_FRICTION"
          in [w["code"] for w in compression.warnings])

    bending = simspec_model.build_plan(
        fixtures.bending_spec(),
        simspec_schema.load_schema("three_point_bending"))
    support_names = {op["name"] for op in bending.ops
                     if op["op"] == "part_set"}
    check("bending support sets",
          {"Support-L", "Support-R", "Punch"} <= support_names,
          str(support_names))
    check("bending partitions first",
          bending.ops[2]["op"] == "partition")
    check("bending supports are edges",
          all(op["kind"] == "edges" for op in bending.ops
              if op["op"] == "part_set"
              and op["name"].startswith("Support")))
    check("bending punch is a face strip",
          any(op["op"] == "part_set" and op["name"] == "Punch"
              and op["kind"] == "faces" for op in bending.ops))
    codes = [w["code"] for w in bending.warnings]
    check("bending punch approximation", "APPROX_PUNCH_STRIP" in codes)
    check("bending support approximation", "APPROX_SUPPORT_EDGE" in codes)

    # determinism: same spec gives byte-identical plan
    again = simspec_model.build_plan(fixtures.valid_spec(), tensile_schema)
    check("plan is deterministic",
          json.dumps(plan.as_dict(), sort_keys=True)
          == json.dumps(again.as_dict(), sort_keys=True))

    # invalid spec raises, does not silently degrade
    broken = fixtures.valid_spec()
    broken["specimen"]["width"] = -1
    try:
        simspec_model.build_plan(broken, tensile_schema)
        check("invalid spec rejected", False)
    except simspec_model.ModelError as error:
        check("invalid spec rejected", "specimen.width" in str(error))

    print()
    if FAILURES:
        print("%d failure(s): %s" % (len(FAILURES), ", ".join(FAILURES)))
        return 1
    print("all model plan tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
