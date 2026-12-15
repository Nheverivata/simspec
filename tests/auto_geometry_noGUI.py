"""CAE noGUI check of geometry.source=existing with selectionMode=auto.

Creates a source part per analysis in its own source model, then builds the
three plans through simspec_model/simspec_executor and writes an input deck.
Run:
    abaqus.bat cae "noGUI=E:\\DSHdesign\\Plugins\\Abaqus\\tests\\auto_geometry_noGUI.py"
Result JSON is written next to the tests directory as auto_geometry_result.json.
"""

import json
import os
import sys
import traceback

ROOT = r"E:\DSHdesign\Plugins\Abaqus"
sys.path.insert(0, os.path.join(ROOT, "src", "abaqus_plugins", "simspec"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

import fixtures  # noqa: E402
import cae_source_geometry  # noqa: E402


def main():
    import simspec_executor
    import simspec_model
    import simspec_schema

    result = {}
    for schema_id, factory in (("tensile_uniaxial", fixtures.valid_spec),
                               ("compression_uniaxial", fixtures.compression_spec),
                               ("three_point_bending", fixtures.bending_spec)):
        try:
            spec = factory()
            spec["geometry"]["sourceModel"] = "Source-" + schema_id
            spec["geometry"]["partName"] = "Specimen"
            spec["geometry"]["selectionMode"] = "auto"
            if schema_id == "three_point_bending":
                spec["geometry"]["span"] = 60.0
                spec["geometry"]["punchRadius"] = 5.0
            spec["job"]["name"] = "Auto-" + schema_id
            cae_source_geometry.ensure_source_geometry(spec)
            schema = simspec_schema.load_schema(schema_id)
            plan = simspec_model.build_plan(spec, schema)
            simspec_executor.execute_plan(plan)
            os.chdir(os.path.join(ROOT, "tests", "build"))
            simspec_executor.write_inp(plan.name, plan.name)
            result[schema_id] = {
                "ok": True,
                "ops": len(plan.ops),
                "warnings": [w["code"] for w in plan.warnings],
                "inp": plan.name + ".inp",
            }
        except Exception as exc:  # noqa: BLE001
            result[schema_id] = {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc),
                                 "traceback": traceback.format_exc()}
    out = os.path.join(ROOT, "tests", "auto_geometry_result.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)


main()
