"""Kernel-side command: turn a spec file into the reviewable package.

Runs inside the CAE kernel (imported by the command string the GUI form sends),
so it must stay free of GUI imports.  All work is delegated to the pure-Python
modules, which is what makes the headless tests meaningful.

``build=True`` goes one step further: it turns the spec into a real CAE model,
writes the input deck next to the package and (optionally) submits the job.
Only that branch imports the CAE-only executor, so the documentation path keeps
working in a plain Python process.

Console messages are deliberately ASCII: the CAE console raises
``Failed to encode Unicode object to locale`` on a Chinese ``print`` in some
Windows locales, which in turn marks the whole CAE session as failed.  Chinese
text belongs in the generated files (prompt.md, report.json), not on the console.
"""

import json
import os

import simspec_i18n as i18n
import simspec_job
import simspec_output
import simspec_schema

_DEFAULT_SCHEMA = "tensile_uniaxial"


def _say(text):
    """Print a diagnostic line; printing must never fail the build."""
    try:
        print(text.encode("ascii", "replace").decode("ascii"))
    except Exception:
        pass


def run(spec_path, build=False, submit=False):
    """Generate prompt/plan/report next to ``spec_path``; print a summary.

    ``build`` additionally creates the model and the input deck; ``submit``
    submits that job right away (it keeps running in the CAE session).
    """
    with open(spec_path, "r", encoding="utf-8") as handle:
        spec = json.load(handle)
    schema_id = spec.get("analysisType") or _DEFAULT_SCHEMA
    try:
        schema = simspec_schema.load_schema(schema_id)
    except Exception as exc:  # unknown analysis type in a hand-written file
        _say("SimSpec: cannot load schema %r (%s); using %r"
             % (schema_id, exc, _DEFAULT_SCHEMA))
        schema = simspec_schema.load_schema(_DEFAULT_SCHEMA)

    outdir = os.path.dirname(os.path.abspath(spec_path))
    paths = simspec_output.write_package(spec, schema, outdir, i18n.get_language())
    paths["build"] = False
    paths["inp"] = None
    paths["submitted"] = False

    _say("SimSpec: spec    -> %s" % paths["spec"])
    _say("SimSpec: prompt  -> %s" % paths["prompt"])
    _say("SimSpec: plan    -> %s" % paths["plan"])
    _say("SimSpec: report  -> %s" % paths["report"])
    if paths["ok"]:
        _say("SimSpec: validation passed; the build plan can be executed.")
    else:
        _say("SimSpec: validation failed (%d errors, %d warnings); "
             "fix the issues listed in report.json first."
             % (paths["errors"], paths["warnings"]))

    if build:
        if not paths["ok"]:
            _say("SimSpec: validation failed; model build skipped.")
        else:
            _build(spec, schema, outdir, paths, submit)
    return paths


def scaffold(model_id, outdir=None, lang=None):
    """Write the L2/L3 material scaffold (and UMAT skeleton) to disk.

    Separate from :func:`run` on purpose: a scaffold never builds or solves a
    model, it only prepares the reviewer-facing sheet.
    """
    import simspec_config
    import simspec_scaffold

    language = lang or i18n.get_language()
    if outdir is None:
        outdir = os.path.join(simspec_config.output_dir(),
                              simspec_scaffold.SCAFFOLD_SUBDIR)
    paths = simspec_scaffold.write_scaffold(model_id, outdir, lang=language)
    _say("SimSpec: scaffold -> %s" % paths["markdown"])
    if "for" in paths:
        _say("SimSpec: umat stub -> %s" % paths["for"])
    return paths


def _build(spec, schema, outdir, paths, submit):
    """Model + input deck (+ optional submission) inside the CAE kernel."""
    import simspec_executor
    import simspec_model

    plan = simspec_model.build_plan(spec, schema, i18n.get_language())
    for warning in plan.warnings:
        _say("SimSpec: approximation -> %s" % warning["code"])

    previous = os.getcwd()
    os.chdir(outdir)
    try:
        simspec_executor.execute_plan(plan, base_dir=outdir)
        job_name = simspec_executor.write_inp(plan.name, plan.name, wait=False)
        if submit:
            # Submit while the working directory is the output folder: the job's
            # input file name is relative to it.
            from abaqus import mdb
            mdb.jobs[job_name].submit()
    finally:
        os.chdir(previous)

    paths["build"] = True
    paths["inp"] = os.path.join(outdir, "%s.inp" % job_name)
    _say("SimSpec: model built (%s ops), inp -> %s"
         % (len(plan.ops), paths["inp"]))
    _show_model(plan.name)
    _remember_job(outdir, plan.name)
    paths["status"] = simspec_job.read_status(outdir, plan.name)

    if submit:
        paths["submitted"] = True
        _say("SimSpec: job submitted (%s)." % job_name)


def _remember_job(outdir, job_name):
    """Persist the last built job so the GUI status menu knows what to read."""
    try:
        import simspec_config
        simspec_config.set_value("lastJobDir", outdir)
        simspec_config.set_value("lastJobName", job_name)
    except Exception:  # status menu is a convenience; never fail the build
        pass


def _show_model(model_name):
    """Display the freshly built model so the user sees it without navigating.

    Kernel-only: the noGUI test runs have no viewport, in which case the whole
    block is skipped silently - display is a convenience, never a build step.
    """
    try:
        from abaqus import mdb, session
        name = getattr(session, "currentViewportName", None)
        if name:
            viewport = session.viewports[name]
        else:
            viewport = list(session.viewports.values())[0]
        viewport.setValues(displayedObject=mdb.models[model_name].rootAssembly)
        viewport.view.fitView()
    except Exception:
        pass
