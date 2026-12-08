"""Tests for the file-based job status reader (pure Python)."""

import os
import shutil
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(REPO, "src", "abaqus_plugins", "simspec")
if PLUGIN not in sys.path:
    sys.path.insert(0, PLUGIN)

import simspec_job  # noqa: E402

FAILURES = []


def check(name, condition, detail=""):
    if condition:
        print("ok   %s" % name)
    else:
        print("FAIL %s %s" % (name, detail))
        FAILURES.append(name)


def make_dir():
    return tempfile.mkdtemp(prefix="simspec-job-")


def write(directory, name, text):
    with open(os.path.join(directory, name), "w", encoding="utf-8") as handle:
        handle.write(text)


def main():
    root = make_dir()
    try:
        status = simspec_job.read_status(root, "J1")
        check("empty dir is none", status["state"] == "none", status["state"])

        write(root, "J1.inp", "*Heading\n** job\n")
        status = simspec_job.read_status(root, "J1")
        check("deck only is submitted", status["state"] == "submitted",
              status["state"])

        write(root, "J1.sta", "SUMMARY OF JOB INFORMATION\n\n"
                              "  STEP  INC  ATT  ITRS  TOT  TIME  STEP  TIME  "
                              "INC\n     1     1    1     5    5  0.000  0.0100  0.01000\n"
                              "     1     2    1     7    7  0.000  0.0200  0.02000\n")
        write(root, "J1.lck", "lock")
        status = simspec_job.read_status(root, "J1")
        check("lock + increments is running", status["state"] == "running",
              status["state"])
        check("running reads progress",
              status["step"] == 1 and status["increment"] == 2,
              "%s/%s" % (status["step"], status["increment"]))
        check("running counts increments", status["increments"] == 2,
              str(status["increments"]))

        write(root, "J1.sta",
              "  STEP  INC  ATT  ITRS  TOT  TIME  STEP  TIME  INC\n"
              "     1     1    1     5    5  0.000  1.000  1.00000\n\n"
              "THE ANALYSIS HAS COMPLETED SUCCESSFULLY\n")
        os.remove(os.path.join(root, "J1.lck"))
        write(root, "J1.odb", "fake")
        status = simspec_job.read_status(root, "J1")
        check("completion marker wins", status["state"] == "completed",
              status["state"])
        check("completed exposes odb", status["odb"] is True)

        write(root, "J1.dat", "***ERROR: ELEMENT TYPE C3D8R IS NOT VALID\n"
                              "***NOTE: SOME DATA WERE NOT INTERPRETED\n")
        write(root, "J1.sta", "  STEP  INC  ATT  ITRS\n     1     1    1     5\n")
        status = simspec_job.read_status(root, "J1")
        check("error marker means failed", status["state"] == "failed",
              status["state"])
        check("failure keeps first error line",
              "ELEMENT TYPE" in status["message"], status["message"])

        status = simspec_job.read_status(root, "J1")
        zh = simspec_job.render_status(status, "zh")
        en = simspec_job.render_status(status, "en")
        check("zh rendering uses Chinese", "作业" in zh and "失败" in zh, zh)
        check("en rendering uses English", "Job:" in en and "failed" in en, en)
    finally:
        shutil.rmtree(root, ignore_errors=True)

    print()
    if FAILURES:
        print("%d failure(s): %s" % (len(FAILURES), ", ".join(FAILURES)))
        return 1
    print("job status test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
