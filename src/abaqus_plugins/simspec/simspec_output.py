"""Write a spec package to disk: spec.json, prompt.md, plan.md, report.json.

This is the deterministic half of the product: given a spec dictionary and its
schema it produces the reviewable artefacts.  It runs identically inside CAE
and in the headless tests, and never imports any Abaqus module on its own.
"""

import json
import os

import simspec_prompt
import simspec_schema
import simspec_spec

SPEC_FILE = "spec.json"
PROMPT_FILE = "prompt.md"
PLAN_FILE = "plan.md"
REPORT_FILE = "report.json"


def write_spec(spec, path):
    """Write only ``spec.json`` (the GUI does this before sending the command)."""
    _write_text(path, json.dumps(spec, ensure_ascii=False, indent=2))
    return os.path.abspath(path)


def write_package(spec, schema, outdir, lang="zh"):
    """Write the four artefacts and return their paths plus the report."""
    directory = os.path.abspath(outdir)
    if not os.path.isdir(directory):
        os.makedirs(directory)

    report = simspec_spec.validate_spec(spec, schema)
    package = simspec_prompt.render_package(spec, schema, lang)

    paths = {
        "dir": directory,
        "spec": os.path.join(directory, SPEC_FILE),
        "prompt": os.path.join(directory, PROMPT_FILE),
        "plan": os.path.join(directory, PLAN_FILE),
        "report": os.path.join(directory, REPORT_FILE),
    }
    _write_text(paths["spec"], json.dumps(spec, ensure_ascii=False, indent=2))
    _write_text(paths["prompt"], package["prompt"])
    _write_text(paths["plan"], package["plan"])
    _write_text(paths["report"],
                json.dumps(package["report"], ensure_ascii=False, indent=2))
    paths["ok"] = report.ok()
    paths["errors"] = len(report.errors)
    paths["warnings"] = len(report.warnings)
    return paths


def _write_text(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
        if not text.endswith("\n"):
            handle.write("\n")
