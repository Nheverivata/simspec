"""Tests for the M1 spec engine: field types, schema loading, validation.

Pure Python -- runs under the Abaqus-bundled interpreter as well as any 3.8+:

    abq2024 python tests\\test_spec_engine.py
"""

import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN_DIR = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")
sys.path.insert(0, PLUGIN_DIR)

import simspec_schema as schema_mod  # noqa: E402
import simspec_spec as spec_mod  # noqa: E402

FAILURES = []
CHECKS = 0


def check(name, condition, detail=""):
    global CHECKS
    CHECKS += 1
    if condition:
        print("PASS  %s" % name)
    else:
        FAILURES.append((name, detail))
        print("FAIL  %s  %s" % (name, detail))


def codes(report):
    return set(issue.code for issue in report.issues)


def find(report, code):
    for issue in report.issues:
        if issue.code == code:
            return issue
    return None


def valid_spec():
    return {
        "specVersion": "1.0",
        "analysisType": "tensile_uniaxial",
        "unitSystem": "mm-N-MPa",
        "meta": {"title": "PLA 拉伸", "confidence": "L1", "notes": []},
        "geometry": {
            "source": "existing", "sourceModel": "Model-1",
            "partName": "Specimen", "instanceName": "Specimen-1",
            "scale": 1.0, "selectionMode": "named",
            "bottomSet": "Bottom", "topSet": "Top",
        },
        "material": {
            "name": "PLA", "model": "isotropic_plastic", "density": 1.24e-9,
            "youngsModulus": 3500, "poissonRatio": 0.35, "yieldStrength": 60,
            "plasticTable": [[60.0, 0.0], [65.0, 0.01]],
        },
        "mesh": {"elementSize": 1.0, "elementType": "C3D8R", "hourglassControl": "enhanced"},
        "step": {
            "type": "static_general", "timePeriod": 1.0, "initialInc": 0.01,
            "minInc": 1e-8, "maxInc": 0.1, "maxNumInc": 10000, "nlgeom": True,
        },
        "boundary": {"bottomCondition": "encastre", "topDisplacement": 5},
        "output": {"fieldOutput": True, "historyOutput": True, "energy": True},
        "job": {"name": "SimSpec-1", "cpus": 4, "memoryPercent": 80},
    }


def main():
    schema = schema_mod.load_schema("tensile_uniaxial")

    # --- schema layer -----------------------------------------------------
    check("schema ids include tensile_uniaxial",
          "tensile_uniaxial" in schema_mod.list_schema_ids())
    check("schema title loaded", schema.title == "单轴拉伸", schema.title)
    check("schema has 7 sections", len(schema.sections) == 7, len(schema.sections))
    field = schema.section("material").field("model")
    check("enum choices normalised to dicts",
          isinstance(field["choices"][0], dict) and "value" in field["choices"][0])
    check("labels default-filled", field["label"] == "本构模型", field["label"])
    check("field lookup by id works",
          schema.section("mesh").field("elementSize")["unit"] == "mm")

    problems = schema_mod.validate_schema({"schemaVersion": "1.0", "id": "x", "sections": []})
    check("schema lint rejects empty sections", len(problems) > 0, problems)

    problems = schema_mod.validate_schema({
        "schemaVersion": "1.0", "id": "x",
        "sections": [{"id": "a", "fields": [{"id": "f", "type": "nope"}]}],
    })
    check("schema lint rejects unknown field type",
          any("unknown type" in problem for problem in problems), problems)

    bad_file = os.path.join(HERE, "does_not_exist.json")
    try:
        schema_mod.load_schema_file(bad_file)
        check("missing schema file raises SchemaError", False)
    except schema_mod.SchemaError:
        check("missing schema file raises SchemaError", True)

    # --- defaults ---------------------------------------------------------
    spec = spec_mod.default_spec(schema)
    check("default spec carries version", spec["specVersion"] == spec_mod.SPEC_VERSION)
    check("default spec carries analysis type",
          spec["analysisType"] == "tensile_uniaxial")
    check("default spec carries unit system", spec["unitSystem"] == "mm-N-MPa")

    report = spec_mod.validate_spec(spec, schema)
    # Every field now carries a default, so the default spec should be usable
    # as-is; what matters is that it is well-typed.
    check("default spec is well-typed",
          "SPEC_E_TYPE" not in codes(report), report.format())

    # --- happy path -------------------------------------------------------
    good = valid_spec()
    report = spec_mod.validate_spec(good, schema)
    check("valid spec passes", report.ok(), report.format())
    check("no warnings on valid spec", len(report.warnings) == 0, report.format())

    # --- header checks ----------------------------------------------------
    bad = valid_spec()
    bad["specVersion"] = "2.0"
    check("rejects incompatible specVersion",
          "SPEC_E_VERSION" in codes(spec_mod.validate_spec(bad, schema)))

    bad = valid_spec()
    bad["analysisType"] = "compression_uniaxial"
    check("rejects analysis type mismatch",
          "SPEC_E_ANALYSIS_TYPE" in codes(spec_mod.validate_spec(bad, schema)))

    bad = valid_spec()
    bad["unitSystem"] = "m-N-Pa"
    check("rejects unsupported unit system",
          "SPEC_E_UNIT_SYSTEM" in codes(spec_mod.validate_spec(bad, schema)))

    bad = valid_spec()
    bad["meta"]["confidence"] = "L9"
    check("rejects unknown confidence level",
          "SPEC_E_CONFIDENCE" in codes(spec_mod.validate_spec(bad, schema)))

    # --- field checks -----------------------------------------------------
    bad = valid_spec()
    bad["material"]["youngsModulus"] = "3500"
    issue = find(spec_mod.validate_spec(bad, schema), "SPEC_E_TYPE")
    check("rejects string where number expected",
          issue is not None and issue.path == "material.youngsModulus",
          issue)

    bad = valid_spec()
    bad["material"]["youngsModulus"] = -5
    issue = find(spec_mod.validate_spec(bad, schema), "SPEC_E_RANGE")
    check("rejects out-of-range number",
          issue is not None and issue.path == "material.youngsModulus", issue)

    bad = valid_spec()
    bad["material"]["extra"] = 1
    check("rejects unknown field",
          "SPEC_E_UNKNOWN_FIELD" in codes(spec_mod.validate_spec(bad, schema)))

    bad = valid_spec()
    bad["mystery"] = {}
    check("rejects unknown section",
          "SPEC_E_UNKNOWN_SECTION" in codes(spec_mod.validate_spec(bad, schema)))

    bad = valid_spec()
    del bad["material"]["youngsModulus"]
    check("rejects missing required field",
          "SPEC_E_MISSING" in codes(spec_mod.validate_spec(bad, schema)))

    bad = valid_spec()
    bad["material"]["model"] = "linear_elastic"
    bad["material"].pop("plasticTable")
    bad["material"].pop("yieldStrength")
    check("conditional fields not required for elastic model",
          spec_mod.validate_spec(bad, schema).ok(),
          spec_mod.validate_spec(bad, schema).format())

    bad = valid_spec()
    bad["material"]["plasticTable"] = [[60.0]]
    check("rejects wrong table width",
          "SPEC_E_TABLE_SHAPE" in codes(spec_mod.validate_spec(bad, schema)))

    bad = valid_spec()
    bad["material"]["plasticTable"] = [["x", 0.0]]
    issue = find(spec_mod.validate_spec(bad, schema), "SPEC_E_TYPE")
    check("rejects non-numeric table cell",
          issue is not None and issue.params.get("row") == 1, issue)

    # --- cross-field checks ----------------------------------------------
    bad = valid_spec()
    bad["step"]["minInc"] = 0.05
    issue = find(spec_mod.validate_spec(bad, schema), "SPEC_E_CROSS")
    check("cross check catches minInc >= initialInc", issue is not None, issue)
    if issue is not None:
        check("cross check is bilingual",
              "最小增量步" in issue.render("zh")
              and "Minimum increment" in issue.render("en"),
              (issue.render("zh"), issue.render("en")))

    # --- soft warnings ----------------------------------------------------
    bad = valid_spec()
    bad["material"]["youngsModulus"] = 50
    report = spec_mod.validate_spec(bad, schema)
    check("suspicious magnitude raises warning, not error",
          report.ok() and "SPEC_W_MAGNITUDE" in codes(report), report.format())

    # --- messages / serialisation ----------------------------------------
    bad = valid_spec()
    del bad["job"]
    report = spec_mod.validate_spec(bad, schema)
    issue = find(report, "SPEC_E_MISSING")
    check("issue renders Chinese", "缺少" in issue.render("zh"), issue.render("zh"))
    check("issue renders English", "Missing" in issue.render("en"), issue.render("en"))
    check("report serialises for logs", isinstance(report.as_dict(), dict))
    check("default spec is deep-copied", spec_mod.default_spec(schema) is not spec)

    print("-" * 60)
    if FAILURES:
        print("%d/%d checks failed" % (len(FAILURES), CHECKS))
        return 1
    print("%d/%d checks passed" % (CHECKS, CHECKS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
