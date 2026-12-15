"""Build one spec inside an Abaqus/CAE GUI session (needed for geometry files).

Usage (from the repository root)::

    $env:SIMSPEC_SPEC = 'E:\\DSHdesign\\Plugins\\Abaqus\\examples\\pla_tensile.json'
    & 'D:\\SIMULIA\\Commands\\abq2024.bat' cae "script=tools\\build_spec_gui.py"

The result is written next to ``SIMSPEC_RESULT`` (default: same folder as the
spec, ``<name>.build_result.json``).  The process ends with ``os._exit(0)``
because the CAE window cannot be closed cleanly from script mode.
"""

import json
import os
import sys
import traceback

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:  # pragma: no cover - defensive
    HERE = os.getcwd()
_CANDIDATES = [
    os.path.join(HERE, "src", "abaqus_plugins", "simspec"),
    os.path.join(HERE, "abaqus_plugins", "simspec"),
    os.path.join(os.path.dirname(HERE), "src", "abaqus_plugins", "simspec"),
    os.path.join(os.path.dirname(HERE), "abaqus_plugins", "simspec"),
    os.path.join(os.environ.get("USERPROFILE", "."), "abaqus_plugins", "simspec"),
]
for _candidate in _CANDIDATES:
    if os.path.isfile(os.path.join(_candidate, "simspec_kernel_cmd.py")):
        sys.path.insert(0, _candidate)
        break

spec_path = os.environ.get("SIMSPEC_SPEC", "")
result_path = os.environ.get("SIMSPEC_RESULT", "")
if not result_path and spec_path:
    stem, _ext = os.path.splitext(os.path.abspath(spec_path))
    result_path = stem + ".build_result.json"

result = {"ok": False}
try:
    if not spec_path:
        raise RuntimeError("set SIMSPEC_SPEC to the spec.json path")
    import simspec_kernel_cmd

    paths = simspec_kernel_cmd.run(os.path.abspath(spec_path), build=True)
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

if result_path:
    with open(result_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
try:
    print("SimSpec GUI build: ok=%r result=%s" % (result.get("ok"), result_path))
    sys.stdout.flush()
except Exception:
    pass
try:
    os._exit(0)
except Exception:
    pass
