"""Tests for the package writer (simspec_output)."""

import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fixtures  # noqa: E402

import simspec_output as output_mod  # noqa: E402
import simspec_schema as schema_mod  # noqa: E402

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


def read(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def main():
    schema = schema_mod.load_schema("tensile_uniaxial")
    temp = tempfile.mkdtemp(prefix="simspec_out_")
    try:
        spec = fixtures.valid_spec()
        paths = output_mod.write_package(spec, schema, temp, "zh")

        check("writes four artefacts",
              all(os.path.isfile(paths[key])
                  for key in ("spec", "prompt", "plan", "report")))
        check("spec.json round-trips",
              json.loads(read(paths["spec"])) == spec)
        check("prompt.md has the title", "仿真规格说明" in read(paths["prompt"]))
        check("plan.md has the build steps", "建模步骤" in read(paths["plan"]))
        check("report.json is ok", json.loads(read(paths["report"]))["ok"] is True)
        check("valid spec reports ok", paths["ok"] is True)

        broken = fixtures.valid_spec()
        broken["material"]["youngsModulus"] = -1
        paths = output_mod.write_package(broken, schema, temp, "en")
        check("invalid spec reports not ok", paths["ok"] is False)
        check("invalid spec counts the error", paths["errors"] >= 1)
        check("invalid report is stored",
              json.loads(read(paths["report"]))["ok"] is False)

        # The kernel command reads a spec file and writes the package beside it.
        import simspec_kernel_cmd

        kernel_dir = os.path.join(temp, "kernel")
        os.makedirs(kernel_dir)
        kernel_spec = output_mod.write_spec(fixtures.valid_spec(),
                                            os.path.join(kernel_dir, "spec.json"))
        kernel_paths = simspec_kernel_cmd.run(kernel_spec)
        check("kernel command writes the package",
              all(os.path.isfile(kernel_paths[key])
                  for key in ("prompt", "plan", "report")))
        check("kernel command reports ok", kernel_paths["ok"] is True)

        check("job folder sanitises the name",
              os.path.basename(output_mod.job_folder(temp, "My Job 1")) == "My_Job_1",
              output_mod.job_folder(temp, "My Job 1"))
        check("job folder falls back to run",
              os.path.basename(output_mod.job_folder(temp, "")) == "run",
              output_mod.job_folder(temp, ""))
        check("job folder keeps safe names as-is",
              os.path.basename(output_mod.job_folder(temp, "SimSpec-1")) == "SimSpec-1",
              output_mod.job_folder(temp, "SimSpec-1"))
    finally:
        shutil.rmtree(temp, ignore_errors=True)

    print("-" * 60)
    if FAILURES:
        print("%d/%d checks failed" % (len(FAILURES), CHECKS))
        return 1
    print("%d/%d checks passed" % (CHECKS, CHECKS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
