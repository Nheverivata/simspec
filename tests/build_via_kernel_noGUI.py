"""Build through the kernel command inside a real CAE kernel (noGUI).

Environment:
  SIMSPEC_PLUGIN_DIR  plug-in directory to import
  SIMSPEC_SPEC        spec.json path
  SIMSPEC_RESULT      where the JSON result is written
"""

import json
import os
import sys
import traceback

plugin_dir = os.environ["SIMSPEC_PLUGIN_DIR"]
spec_path = os.environ["SIMSPEC_SPEC"]
result_path = os.environ["SIMSPEC_RESULT"]

sys.path.insert(0, plugin_dir)
tests_dir = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(plugin_dir))), "tests")
if os.path.isdir(tests_dir) and tests_dir not in sys.path:
    sys.path.insert(0, tests_dir)

payload = {"ok": False}
try:
    import simspec_kernel_cmd
    import cae_source_geometry

    with open(spec_path, "r", encoding="utf-8") as handle:
        spec = json.load(handle)
    cae_source_geometry.ensure_source_geometry(spec)
    result = simspec_kernel_cmd.run(spec_path, build=True)
    payload = {
        "ok": True,
        "build": result["build"],
        "inp": result["inp"],
        "valid": result["ok"],
        "errors": result["errors"],
        "warnings": result["warnings"],
    }
except Exception as exc:  # pragma: no cover - this is the CAE side
    payload = {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc),
               "traceback": traceback.format_exc()}

with open(result_path, "w", encoding="utf-8") as handle:
    json.dump(payload, handle, ensure_ascii=False, indent=2)
