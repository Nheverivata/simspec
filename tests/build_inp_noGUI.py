"""Build a CAE model + input deck from a spec, without any GUI.

Run inside Abaqus CAE::

    abq2024.bat cae "noGUI=<abs path>\\tests\\build_inp_noGUI.py"

Environment:
    SIMSPEC_PLUGIN_DIR  directory holding simspec_*.py (required)
    SIMSPEC_BUILD_SPEC  spec JSON path (required)
    SIMSPEC_BUILD_OUT   result JSON path (required)

The script never relies on ``__file__`` (it is undefined under ``execfile``
in CAE noGUI mode) and always writes a JSON result, because CAE does not
reliably forward ``print`` output to the console.
"""

import json
import os
import sys
import traceback


def _main():
    plugin_dir = os.environ.get("SIMSPEC_PLUGIN_DIR")
    spec_path = os.environ.get("SIMSPEC_BUILD_SPEC")
    out_path = os.environ.get("SIMSPEC_BUILD_OUT")
    if not (plugin_dir and spec_path and out_path):
        return 2
    sys.path.insert(0, plugin_dir)
    tests_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(plugin_dir))), "tests")
    if os.path.isdir(tests_dir) and tests_dir not in sys.path:
        sys.path.insert(0, tests_dir)

    result = {"ok": False}
    try:
        import simspec_executor
        import simspec_model
        import simspec_schema
        import simspec_spec
        import cae_source_geometry

        with open(spec_path, "r", encoding="utf-8") as handle:
            spec = json.load(handle)
        cae_source_geometry.ensure_source_geometry(spec)
        schema = simspec_schema.load_schema(
            spec.get("analysisType") or spec.get("schema")
            or "tensile_uniaxial")
        report = simspec_spec.validate_spec(spec, schema)
        plan = simspec_model.build_plan(spec, schema)
        simspec_executor.execute_plan(
            plan, base_dir=os.path.dirname(os.path.abspath(spec_path)))
        job_name = plan.name
        # writeInput writes <job>.inp into the current directory
        os.chdir(os.path.dirname(os.path.abspath(out_path)))
        simspec_executor.write_inp(plan.name, job_name)
        result = {
            "ok": True,
            "job": job_name,
            "inp": os.path.abspath(job_name + ".inp"),
            "ops": len(plan.ops),
            "warnings": [w["code"] for w in plan.warnings],
            "valid": report.ok(),
        }
    except Exception as exc:  # noqa: BLE001 - report everything to the caller
        result = {
            "ok": False,
            "error": "%s: %s" % (type(exc).__name__, exc),
            "traceback": traceback.format_exc(),
        }
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    return 0 if result.get("ok") else 1


sys.exit(_main())
