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

payload = {"ok": False}
try:
    import simspec_kernel_cmd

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
