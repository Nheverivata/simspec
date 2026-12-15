"""GUI-mode check of geometry.source=file (STEP import + auto regions).

Run inside an Abaqus/CAE GUI session (mdb.openStep is only exposed there)::

    abaqus.bat cae "script=E:\\DSHdesign\\Plugins\\Abaqus\\tests\\gui_file_import.py"

Writes tests/gui_file_import_result.json and exits the CAE process.
"""

import json
import os
import sys
import traceback

ROOT = r"E:\DSHdesign\Plugins\Abaqus"
PLUGIN = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")
OUTDIR = os.path.join(ROOT, "tests", "build", "gui_file_import")
result = {"ok": False}


def _write(payload):
    with open(os.path.join(ROOT, "tests", "gui_file_import_result.json"),
              "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


try:
    sys.path.insert(0, PLUGIN)
    if not os.path.isdir(OUTDIR):
        os.makedirs(OUTDIR)
    with open(os.path.join(ROOT, "examples", "pla_tensile.json"),
              "r", encoding="utf-8") as handle:
        spec = json.load(handle)
    spec["geometry"]["geometryFile"] = os.path.join(
        ROOT, "examples", "geometry", "tensile_plate.step")
    spec["job"]["name"] = "GuiFileImport"
    spec_path = os.path.join(OUTDIR, "gui_file_spec.json")
    with open(spec_path, "w", encoding="utf-8") as handle:
        json.dump(spec, handle, ensure_ascii=False, indent=2)
    import simspec_kernel_cmd

    paths = simspec_kernel_cmd.run(spec_path, build=True)
    result = {
        "ok": bool(paths.get("ok") and paths.get("build")),
        "errors": paths.get("errors"),
        "warnings": paths.get("warnings"),
        "build": paths.get("build"),
        "inp": paths.get("inp"),
    }
except Exception as exc:  # noqa: BLE001
    result = {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc),
              "traceback": traceback.format_exc()}
_write(result)
try:
    os._exit(0)
except Exception:
    pass
