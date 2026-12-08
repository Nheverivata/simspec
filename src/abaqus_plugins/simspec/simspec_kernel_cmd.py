"""Kernel-side command: turn a spec file into the reviewable package.

Runs inside the CAE kernel (imported by the command string the GUI form sends),
so it must stay free of GUI imports.  All work is delegated to the pure-Python
modules, which is what makes the headless tests meaningful.
"""

import json
import os

import simspec_i18n as i18n
import simspec_output
import simspec_schema

_DEFAULT_SCHEMA = "tensile_uniaxial"


def run(spec_path):
    """Generate prompt/plan/report next to ``spec_path``; print a summary."""
    with open(spec_path, "r", encoding="utf-8") as handle:
        spec = json.load(handle)
    schema_id = spec.get("analysisType") or _DEFAULT_SCHEMA
    try:
        schema = simspec_schema.load_schema(schema_id)
    except Exception as exc:  # unknown analysis type in a hand-written file
        print("SimSpec: cannot load schema %r (%s); using %r"
              % (schema_id, exc, _DEFAULT_SCHEMA))
        schema = simspec_schema.load_schema(_DEFAULT_SCHEMA)

    outdir = os.path.dirname(os.path.abspath(spec_path))
    paths = simspec_output.write_package(spec, schema, outdir, i18n.get_language())

    print("SimSpec: spec    -> %s" % paths["spec"])
    print("SimSpec: prompt  -> %s" % paths["prompt"])
    print("SimSpec: plan    -> %s" % paths["plan"])
    print("SimSpec: report  -> %s" % paths["report"])
    if paths["ok"]:
        print(i18n.tr("SimSpec：校验通过，可以按建模步骤执行。"))
    else:
        print(i18n.trf("SimSpec：校验未通过（%d 个错误，%d 个警告），"
                       "请先修正 report.json 中的问题。",
                       paths["errors"], paths["warnings"]))
    return paths
