"""Kernel command test (pure Python): documentation-only path + fallbacks.

The ``build=True`` branch is exercised separately by ``build_via_kernel_noGUI``
inside a real CAE kernel, because it imports the CAE-only executor.
"""

import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN_DIR = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")
sys.path.insert(0, PLUGIN_DIR)
sys.path.insert(0, HERE)

import fixtures  # noqa: E402
import simspec_kernel_cmd  # noqa: E402
import simspec_output  # noqa: E402

FAILURES = []


def check(name, condition, detail=""):
    if condition:
        print("PASS  %s" % name)
    else:
        FAILURES.append(name)
        print("FAIL  %s  %s" % (name, detail))


def main():
    temp = tempfile.mkdtemp(prefix="simspec_kernel_")
    try:
        spec = fixtures.valid_spec()
        spec_path = os.path.join(temp, "spec.json")
        with open(spec_path, "w", encoding="utf-8") as handle:
            json.dump(spec, handle, ensure_ascii=False, indent=2)

        result = simspec_kernel_cmd.run(spec_path)
        check("run returns the package paths",
              all(os.path.isfile(result[key])
                  for key in ("spec", "prompt", "plan", "report")), sorted(result))
        check("documentation path does not build",
              result.get("build") is False and result.get("inp") is None, result)
        check("report records success", result["ok"] is True, result["errors"])
        check("prompt mentions the analysis type",
              "单轴拉伸" in open(result["prompt"], encoding="utf-8").read())

        # unknown analysis type falls back to tensile instead of crashing
        broken = os.path.join(temp, "broken.json")
        with open(broken, "w", encoding="utf-8") as handle:
            json.dump({"analysisType": "does_not_exist", **spec}, handle)
        fallback = simspec_kernel_cmd.run(broken)
        check("unknown schema falls back", fallback["ok"] is True, fallback["errors"])

        # a spec that fails validation still writes the report but skips build
        bad = fixtures.valid_spec()
        bad["mesh"]["seedSize"] = 0.0
        bad_path = os.path.join(temp, "bad.json")
        with open(bad_path, "w", encoding="utf-8") as handle:
            json.dump(bad, handle, ensure_ascii=False)
        bad_result = simspec_kernel_cmd.run(bad_path, build=True)
        check("invalid spec skips the build",
              bad_result["build"] is False and bad_result["ok"] is False,
              bad_result.get("errors"))
        check("invalid spec still writes report.json",
              os.path.isfile(os.path.join(temp, simspec_output.REPORT_FILE)))
    finally:
        shutil.rmtree(temp, ignore_errors=True)

    print("-" * 60)
    if FAILURES:
        print("%d checks failed" % len(FAILURES))
        return 1
    print("kernel command test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
