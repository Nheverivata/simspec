"""Tests for the scenario catalog and the two M6 model builders."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fixtures  # noqa: E402,F401  (adds the plug-in directory to sys.path)

import simspec_catalog as catalog  # noqa: E402
import simspec_model as model_mod  # noqa: E402
import simspec_prompt as prompt_mod  # noqa: E402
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


def main():
    scenarios = catalog.entries("scenarios")
    check("catalog carries 12 scenarios", len(scenarios) == 12, len(scenarios))
    check("scenarios are sorted by id",
          [entry["id"] for entry in scenarios] ==
          sorted(entry["id"] for entry in scenarios))

    executable = [entry for entry in scenarios if entry["executable"]]
    check("five executable scenarios", len(executable) == 5, len(executable))

    schema_ids = set(schema_mod.list_schema_ids())
    for entry in executable:
        check("scenario %s points at an existing schema" % entry["id"],
              entry["schema"] in schema_ids, entry["schema"])
        schema = schema_mod.load_schema(entry["schema"])
        check("scenario %s matches its analysis type" % entry["id"],
              schema.analysis_type == entry["id"],
              (entry["id"], schema.analysis_type))

    for entry in scenarios:
        check("scenario %s has zh and en name" % entry["id"],
              bool(entry["name"].get("zh")) and bool(entry["name"].get("en")))
        check("scenario %s has checks in both languages" % entry["id"],
              bool(entry["checks"]["zh"]) and bool(entry["checks"]["en"]))
        check("scenario %s names a tier" % entry["id"],
              entry["tier"] in ("L1", "L2", "L3"), entry["tier"])

    data_only = [entry for entry in scenarios if not entry["executable"]]
    check("data-only scenarios carry no schema",
          all(not entry["schema"] for entry in data_only))

    # --- model builders ---------------------------------------------------
    strip_schema = schema_mod.load_schema("tensile_strip")
    strip_spec = spec_mod.default_spec(strip_schema)
    report = spec_mod.validate_spec(strip_spec, strip_schema)
    check("strip default spec validates", report.ok(), report.format("zh"))
    strip_plan = model_mod.build_plan(strip_spec, strip_schema)
    part = strip_plan.ops[1]
    check("strip part is a box", part["geometry"]["kind"] == "box",
          part["geometry"])
    check("strip plan has no stepped-shoulder warning",
          not any(w.get("code") == "APPROX_DOGBONE_STEPPED"
                  for w in strip_plan.warnings))
    strip_text = prompt_mod.render_plan(strip_spec, strip_schema, "zh")
    check("strip plan never shows a gauge placeholder", "标距 —" not in strip_text)

    block_schema = schema_mod.load_schema("compression_block")
    block_spec = spec_mod.default_spec(block_schema)
    report = spec_mod.validate_spec(block_spec, block_schema)
    check("block default spec validates", report.ok(), report.format("zh"))
    block_plan = model_mod.build_plan(block_spec, block_schema)
    check("block part is a box", block_plan.ops[1]["geometry"]["kind"] == "box")
    top = [op for op in block_plan.ops
           if op.get("op") == "bc" and op.get("region") == "Top"][0]
    check("block top displacement compresses", top["u3"] < 0, top["u3"])
    check("block warns about the missing platen contact",
          any(w.get("code") == "APPROX_PLATEN_FRICTION"
              for w in block_plan.warnings))
    block_text = prompt_mod.render_plan(block_spec, block_schema, "zh")
    check("block plan describes the block", "长方体试样" in block_text, block_text[:500])

    # --- prompt blocks ----------------------------------------------------
    tensor_schema = schema_mod.load_schema("tensile_uniaxial")
    tensor_spec = spec_mod.default_spec(tensor_schema)
    text = prompt_mod.render_prompt(tensor_spec, tensor_schema, "zh")
    check("prompt has a scenario section", "## 场景说明" in text)
    check("prompt lists the scenario checklist", "检查清单" in text)
    check("prompt cites the standard", "GB/T 1040" in text)
    en_text = prompt_mod.render_prompt(tensor_spec, tensor_schema, "en")
    check("English prompt has a scenario section", "## Scenario" in en_text)
    check("English prompt lists the checklist", "Checklist" in en_text)

    shpb = catalog.get_entry("scenarios", "shpb_compression")
    check("SHPB is catalogued as data-only",
          shpb is not None and not shpb["executable"])

    # --- entry validation -------------------------------------------------
    bad_tier = {"id": "x", "tier": "L9",
                "name": {"zh": "x", "en": "x"},
                "summary": {"zh": "x", "en": "x"},
                "checks": {"zh": [], "en": []}}
    try:
        catalog._normalise_entry(bad_tier, "x.json", "scenarios")
        rejected = False
    except catalog.CatalogError:
        rejected = True
    check("unknown tier is rejected", rejected)

    missing_schema = dict(bad_tier)
    missing_schema["tier"] = "L1"
    missing_schema["executable"] = True
    missing_schema["schema"] = ""
    try:
        catalog._normalise_entry(missing_schema, "x.json", "scenarios")
        rejected = False
    except catalog.CatalogError:
        rejected = True
    check("executable scenario without schema is rejected", rejected)

    print("")
    if FAILURES:
        print("FAILED %d/%d" % (len(FAILURES), CHECKS))
        for name, detail in FAILURES:
            print(" - %s %s" % (name, detail))
        return 1
    print("OK  %d checks passed" % CHECKS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
