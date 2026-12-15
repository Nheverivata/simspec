"""End-to-end check of the job status round trip (run inside CAE noGUI).

Builds a small compression job through the kernel command, submits it, polls
the file-based status reader until the solver finishes, and leaves
``status_result.json`` in the output folder.
"""

import json
import os
import sys
import time

ROOT = r"E:\DSHdesign\Plugins\Abaqus"
PLUGIN = os.environ.get("SIMSPEC_PLUGIN_DIR") or os.path.join(
    ROOT, "src", "abaqus_plugins", "simspec")
sys.path.insert(0, PLUGIN)

import simspec_config  # noqa: E402
import simspec_job  # noqa: E402
import simspec_kernel_cmd  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tests"))
import cae_source_geometry  # noqa: E402

OUTDIR = os.path.join(ROOT, "tests", "build", "status_roundtrip")
JOB = "SimSpecQuick"


def main():
    if not os.path.isdir(OUTDIR):
        os.makedirs(OUTDIR)
    for name in os.listdir(OUTDIR):
        if name.startswith(JOB) or name == "status_result.json":
            os.remove(os.path.join(OUTDIR, name))
    with open(os.path.join(ROOT, "tests", "build", "compression_spec.json"),
              encoding="utf-8") as handle:
        spec = json.load(handle)
    cae_source_geometry.ensure_source_geometry(spec)
    spec["mesh"]["elementSize"] = 1.5
    spec["step"].update({"timePeriod": 0.5, "initialInc": 0.02, "maxInc": 0.2})
    spec["boundary"]["topDisplacement"] = 1.0
    spec["job"].update({"name": JOB, "cpus": 2})
    spec_path = os.path.join(OUTDIR, "quick_spec.json")
    with open(spec_path, "w", encoding="utf-8") as handle:
        json.dump(spec, handle, ensure_ascii=False, indent=2)

    paths = simspec_kernel_cmd.run(spec_path, build=True, submit=True)
    print("BUILD=%s SUBMITTED=%s STATUS=%s"
          % (paths["build"], paths["submitted"], paths["status"]["state"]))
    if not (paths["build"] and paths["submitted"]):
        return 1

    settings = simspec_config.load()
    if settings.get("lastJobName") != JOB:
        print("FAIL: settings did not remember the job (%r)"
              % settings.get("lastJobName"))
        return 1
    print("SETTINGS lastJobName=%s" % settings.get("lastJobName"))

    deadline = time.time() + 900
    status = None
    while time.time() < deadline:
        status = simspec_job.read_status(OUTDIR, JOB)
        if status["state"] in ("completed", "failed"):
            break
        time.sleep(5)

    result = {
        "state": status["state"] if status else "timeout",
        "odb": status["odb"] if status else False,
        "message": status["message"] if status else "",
        "status_text": simspec_job.render_status(status, "zh") if status else "",
    }
    with open(os.path.join(OUTDIR, "status_result.json"), "w",
              encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    print("FINAL STATE=%s ODB=%s" % (result["state"], result["odb"]))
    return 0 if result["state"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
