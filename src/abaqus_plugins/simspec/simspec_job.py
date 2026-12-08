"""Read the state of a SimSpec job from its Abaqus working files.

Pure Python on purpose: the GUI, the kernel command and the console all ask
the same question ("is my job done?"), and none of them needs CAE imports to
answer it.  The status is *derived from files* (``.sta`` / ``.dat`` / ``.msg``
/ ``.odb`` / ``.lck``), so it works for jobs submitted from the GUI, from
``simspec_kernel_cmd.run`` or from a plain ``abaqus job=...`` command line.

States:

``none``       no input deck and no Abaqus files (nothing was built yet)
``submitted``  deck exists, Abaqus has not started writing results
``running``    a lock file exists or a step/increment has started
``completed``  the solver printed its completion marker
``failed``     an error marker was found and no completion marker
"""

import os
import re

__all__ = ["read_status", "render_status", "STATES"]

STATES = ("none", "submitted", "running", "completed", "failed")

_COMPLETED = re.compile(r"THE ANALYSIS HAS (?:BEEN )?COMPLETED SUCCESSFULLY",
                        re.IGNORECASE)
_FAILURE = re.compile(r"FATAL ERROR|\*\*\*ERROR|ABORTED DUE TO ERRORS",
                      re.IGNORECASE)
_INCREMENT = re.compile(r"^\s*(\d+)\s+(\d+)\s+(\d+)")

_STATE_LABELS = {
    "none": ("尚未建模", "nothing built yet"),
    "submitted": ("已提交，等待求解", "submitted, waiting for the solver"),
    "running": ("求解中", "running"),
    "completed": ("已完成", "completed"),
    "failed": ("失败", "failed"),
}


def read_status(outdir, job_name):
    """Return a small dict describing the job found in ``outdir``."""
    def path(extension):
        return os.path.join(outdir, "%s%s" % (job_name, extension))

    status = {
        "job": job_name,
        "dir": outdir,
        "state": "none",
        "step": None,
        "increment": None,
        "increments": None,
        "message": "",
        "inp": os.path.isfile(path(".inp")),
        "sta": os.path.isfile(path(".sta")),
        "dat": os.path.isfile(path(".dat")),
        "msg": os.path.isfile(path(".msg")),
        "odb": os.path.isfile(path(".odb")),
        "lck": os.path.isfile(path(".lck")),
    }

    if not status["inp"] and not (status["sta"] or status["dat"]):
        return status

    if status["sta"]:
        with open(path(".sta"), "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                match = _INCREMENT.match(line)
                if match:
                    status["step"] = int(match.group(1))
                    status["increment"] = int(match.group(2))
                    status["increments"] = max(status["increments"] or 0,
                                               int(match.group(2)))

    completed = failed = False
    failure_line = ""
    for extension in (".sta", ".dat", ".msg"):
        target = path(extension)
        if not os.path.isfile(target):
            continue
        with open(target, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if not completed and _COMPLETED.search(line):
                    completed = True
                if not failed and _FAILURE.search(line):
                    failed = True
                    failure_line = line.strip()[:300]

    if completed:
        status["state"] = "completed"
    elif failed:
        status["state"] = "failed"
        status["message"] = failure_line
    elif status["lck"] or status["increments"]:
        status["state"] = "running"
    else:
        status["state"] = "submitted"
    return status


def render_status(status, lang="zh"):
    """Human-readable multi-line summary of :func:`read_status` output."""
    english = lang == "en"
    label = _STATE_LABELS[status["state"]][1 if english else 0]
    lines = []
    if english:
        lines.append("Job: %s" % status["job"])
        lines.append("State: %s" % label)
        if status["step"] is not None:
            lines.append("Progress: step %d, increment %d"
                         % (status["step"], status["increment"]))
        if status["odb"]:
            lines.append("Results: %s.odb" % status["job"])
    else:
        lines.append("作业：%s" % status["job"])
        lines.append("状态：%s" % label)
        if status["step"] is not None:
            lines.append("进度：第 %d 步，第 %d 增量"
                         % (status["step"], status["increment"]))
        if status["odb"]:
            lines.append("结果：%s.odb" % status["job"])
    if status["message"]:
        lines.append(("Error: " if english else "错误：") + status["message"])
    if status["state"] == "none":
        lines.append("" if english else
                     "（还没生成 inp；请先在上一个对话框点 OK 建模）")
    elif status["state"] == "submitted":
        lines.append("Deck written; waiting to be submitted."
                     if english else "（inp 已生成，等待提交/启动求解）")
    elif status["state"] == "failed":
        lines.append("See the .dat / .msg file for details."
                     if english else "（详见同目录下的 .dat / .msg 文件）")
    return "\n".join(line for line in lines if line)
