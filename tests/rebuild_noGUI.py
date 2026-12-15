"""Build the same spec twice in one CAE session.

Run:
    set SIMSPEC_REPO=E:\\DSHdesign\\Plugins\\Abaqus
    set SIMSPEC_REBUILD_OUT=E:\\DSHdesign\\Plugins\\Abaqus\\build_m4\\rebuild.json
    D:\\SIMULIA\\Commands\\abaqus.bat cae "noGUI=...\\tests\\rebuild_noGUI.py"

Registers nothing; exercises execute_plan idempotency (job/model reuse).
"""

import json
import os
import shutil
import sys
import tempfile

repo = os.environ["SIMSPEC_REPO"]
sys.path.insert(0, os.path.join(repo, "src", "abaqus_plugins", "simspec"))
sys.path.insert(0, os.path.join(repo, "tests"))

import fixtures  # noqa: E402
import cae_source_geometry  # noqa: E402

work = tempfile.mkdtemp(prefix="simspec_rebuild_")
spec_path = os.path.join(work, "pla_tensile.json")
spec = fixtures.valid_spec()
cae_source_geometry.ensure_source_geometry(spec)
with open(spec_path, "w", encoding="utf-8") as handle:
    json.dump(spec, handle, ensure_ascii=False, indent=2)

result = {"ok": False, "runs": 0}
try:
    import simspec_kernel_cmd

    simspec_kernel_cmd.run(spec_path, build=True)
    result["runs"] = 1
    simspec_kernel_cmd.run(spec_path, build=True)
    result["runs"] = 2
    from abaqus import mdb

    result["model_names"] = list(mdb.models.keys())
    result["job_names"] = list(mdb.jobs.keys())
    result["ok"] = True
except Exception as exc:  # noqa: BLE001 - report, don't crash
    import traceback

    result["error"] = traceback.format_exc()
finally:
    out = os.environ.get("SIMSPEC_REBUILD_OUT", os.path.join(work, "rebuild.json"))
    try:
        with open(out, "w", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
        print("wrote", out)
    except Exception as exc:  # noqa: BLE001
        print("write-failed:", exc)
    try:
        shutil.rmtree(work)
    except Exception:  # noqa: BLE001
        pass
