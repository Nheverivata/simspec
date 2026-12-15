"""Registration + dialog test for the plug-in entry points, using stubbed GUI.

This proves the entry point imports, registers the single scenario entry plus
settings and job status, that every executable catalog scenario renders a page
in the dialog, that switching pages writes that page's ``spec.json`` on OK, and
that the kernel command names the kernel module, the spec path and the flags.
It does **not** prove Abaqus discovers the plug-in directory -- that needs one
real CAE launch (see docs/PROGRESS.md).
"""

import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN_DIR = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")

# Keep the crash trace of the real installation clean: loading the plug-in
# enables tracing, so point the data root at a throw-away directory first.
os.environ["SIMSPEC_HOME"] = tempfile.mkdtemp(prefix="simspec_reg_trace_")

sys.path.insert(0, os.path.join(HERE, "stubs"))
sys.path.insert(0, PLUGIN_DIR)

import abaqusGui  # noqa: E402  (the stub)

import simspec_catalog  # noqa: E402
import simspec_config  # noqa: E402
import simspec_i18n  # noqa: E402
import simspec_plugin  # noqa: E402
from simspec_gui_status import SimSpecStatusForm  # noqa: E402

FAILURES = []

_EXPECTED_SCHEMAS = ("tensile_uniaxial", "tensile_strip", "compression_uniaxial",
                     "compression_block", "three_point_bending")


def _active_schema(form):
    return form.scenario_ids[form.active_index]


def check(name, condition, detail=""):
    if condition:
        print("PASS  %s" % name)
    else:
        FAILURES.append(name)
        print("FAIL  %s  %s" % (name, detail))


def main():
    calls = abaqusGui.CALLS
    check("five scenarios, search, settings, status, two diagnostics and five scaffolds",
          len(calls) == 15, len(calls))
    if len(calls) != 15:
        return 1

    scenario_kws = calls[:5]
    search_kw, settings_kw, status_kw, min_kw, diag_kw = calls[5:10]
    scaffold_kws = calls[10:]

    form = scenario_kws[1].get("object")
    check("one entry per executable scenario sits in the SimSpec submenu",
          all(kw.get("buttonText", "").startswith("SimSpec|New simulation spec: ")
              for kw in scenario_kws),
          [kw.get("buttonText") for kw in scenario_kws])
    check("each scenario entry opens its own scenario",
          sorted(_active_schema(kw["object"]) for kw in scenario_kws)
          == sorted(_EXPECTED_SCHEMAS),
          sorted(_active_schema(kw["object"]) for kw in scenario_kws))
    check("search entry is present",
          getattr(search_kw.get("object"), "__class__").__name__
          == "SimSpecSearchForm", search_kw.get("object"))
    check("search menu text stays in the SimSpec submenu",
          search_kw.get("buttonText", "").startswith("SimSpec|"),
          search_kw.get("buttonText"))
    check("every menu entry uses the one SimSpec submenu",
          all(kw.get("buttonText", "").startswith("SimSpec|") for kw in calls),
          [kw.get("buttonText") for kw in calls])
    check("version propagated", bool(scenario_kws[0].get("version")),
          scenario_kws[0].get("version"))
    check("applicable modules propagated",
          isinstance(scenario_kws[0].get("applicableModules"), (list, tuple)))
    check("object is an AFXForm", isinstance(form, abaqusGui.AFXForm))
    check("minimal diagnostic entry is present",
          getattr(min_kw.get("object"), "__class__").__name__ == "SimSpecMinForm")
    check("full diagnostic entry is present",
          getattr(diag_kw.get("object"), "__class__").__name__ == "SimSpecDiagForm")

    executable = [entry["schema"] for entry in simspec_catalog.entries("scenarios")
                  if entry.get("executable")]
    check("form lists every executable scenario",
          set(form.scenario_ids) == set(_EXPECTED_SCHEMAS),
          sorted(form.scenario_ids))
    check("catalog executable scenarios match", set(executable) == set(_EXPECTED_SCHEMAS),
          sorted(executable))
    check("one page per scenario",
          set(form.schemas) == set(_EXPECTED_SCHEMAS), sorted(form.schemas))

    temp = tempfile.mkdtemp(prefix="simspec_reg_")
    old = simspec_config._APP_DIR_OVERRIDE
    try:
        simspec_config.set_app_dir(temp)

        dialog = form.getFirstDialog()
        check("dialog title stays ASCII",
              isinstance(dialog.title, str) and "SimSpec" in dialog.title,
              dialog.title)
        check("dialog uses OK|CANCEL",
              dialog.flags == (abaqusGui.AFXDataDialog.OK
                               | abaqusGui.AFXDataDialog.CANCEL), dialog.flags)
        check("all scenario pages rendered",
              set(dialog.renderers) == set(_EXPECTED_SCHEMAS), sorted(dialog.renderers))
        for schema_id in _EXPECTED_SCHEMAS:
            renderer = dialog.renderers[schema_id]
            check("%s page has controls" % schema_id, renderer.count() > 10,
                  renderer.count())

        check("first page is active",
              dialog.switcher.getCurrent() == form.active_index == 1,
              dialog.switcher.getCurrent())
        check("one page per scenario",
              len(dialog.pages) == len(_EXPECTED_SCHEMAS),
              sorted(dialog.pages))

        switched = form.set_scenario(3)
        check("scenario switch drives the page", switched == "compression_uniaxial",
              switched)
        check("show_scenario switches the switcher",
              dialog.switcher.getCurrent() == 3, dialog.switcher.getCurrent())
        check("scenario note names the page",
              "compression" in dialog.scenario_note.text.lower(),
              dialog.scenario_note.text)

        dialog.processUpdates()
        check("OK writes spec.json", bool(form.spec_path)
              and os.path.isfile(form.spec_path), form.spec_path)
        check("spec lands in a per-job folder",
              os.path.basename(os.path.dirname(form.spec_path)) == "SimSpec-1",
              form.spec_path)
        with open(form.spec_path, encoding="utf-8") as handle:
            written = json.load(handle)
        check("spec keeps the active analysis type",
              written.get("analysisType") == "compression_uniaxial",
              written.get("analysisType"))
        check("spec has a material name", written["material"].get("name") == "PLA",
              written["material"].get("name"))

        command = form.getCommandString()
        check("command imports the kernel module", "simspec_kernel_cmd" in command)
        check("command carries the spec path", repr(form.spec_path) in command,
              command)
        check("documentation-only by default", "build=False" in command, command)

        dialog.build_check.setCheck(True)
        dialog.submit_check.setCheck(True)
        dialog.processUpdates()
        check("build flag reaches the kernel command",
              "build=True" in form.getCommandString(), form.getCommandString())
        check("submit flag reaches the kernel command",
              "submit=True" in form.getCommandString(), form.getCommandString())

        sform = settings_kw.get("object")
        sdlg = sform.getFirstDialog()
        check("settings dialog title",
              sdlg.title == simspec_i18n.gui_tr("SimSpec 设置"), sdlg.title)
        sdlg.processUpdates()
        check("settings are saved",
              simspec_config.get("language") in ("zh", "en"),
              simspec_config.get("language"))
        check("settings dialog returns no command",
              sform.getCommandString() == "pass")

        status_form = status_kw.get("object")
        check("status button names the job status",
              "status" in status_kw.get("buttonText", "").lower(),
              status_kw.get("buttonText"))
        empty_dialog = status_form.getFirstDialog()
        check("status dialog title",
              empty_dialog.title == simspec_i18n.gui_tr("SimSpec 作业状态"),
              empty_dialog.title)
        check("status dialog explains the empty case",
              "No job has been built yet" in empty_dialog.status_text,
              empty_dialog.status_text)

        simspec_config.set_value("lastJobDir", temp)
        simspec_config.set_value("lastJobName", "JobDemo")
        with open(os.path.join(temp, "JobDemo.inp"), "w", encoding="utf-8") as handle:
            handle.write("*Heading\n")
        with open(os.path.join(temp, "JobDemo.sta"), "w", encoding="utf-8") as handle:
            handle.write("     1     1    1     5    5  0.000  1.000  1.00000\n"
                         "THE ANALYSIS HAS COMPLETED SUCCESSFULLY\n")
        filled_form = SimSpecStatusForm(status_kw.get("object").owner)
        filled_dialog = filled_form.getFirstDialog()
        check("status dialog summarises the last job",
              "JobDemo" in filled_dialog.status_text
              and "completed" in filled_dialog.status_text,
              filled_dialog.status_text)
        check("status dialog names the job folder",
              filled_dialog.status_text.count("Job folder") == 1,
              filled_dialog.status_text)

        scaffold_ids = [kw["object"].model_id for kw in scaffold_kws]
        check("scaffold entries cover every L2/L3 model",
              set(scaffold_ids) == {"ogden", "yeoh", "hashin", "cdp", "umat"},
              scaffold_ids)
        for kw in scaffold_kws:
            scaffold_form = kw["object"]
            text = kw.get("buttonText") or ""
            check("scaffold menu text is ASCII",
                  bool(text) and all(ord(char) < 128 for char in text), text)
            scaffold_dialog = scaffold_form.getFirstDialog()
            check("scaffold dialog title stays ASCII",
                  scaffold_dialog.title == "SimSpec - Material scaffold",
                  scaffold_dialog.title)
            command = scaffold_form.getCommandString()
            check("scaffold command imports the kernel command",
                  "simspec_kernel_cmd" in command, command)
            check("scaffold command carries the model id",
                  repr(scaffold_form.model_id) in command, command)

        import simspec_kernel_cmd  # noqa: E402  (pure Python, no CAE needed)

        written = simspec_kernel_cmd.scaffold(
            "ogden", outdir=os.path.join(temp, "scaffold"))
        check("kernel scaffold writes the markdown",
              os.path.isfile(written["markdown"]), written)
        umat_written = simspec_kernel_cmd.scaffold(
            "umat", outdir=os.path.join(temp, "scaffold"))
        check("kernel scaffold writes the Fortran stub",
              os.path.isfile(umat_written["for"]), umat_written)

        import abaqusGui as stub_gui  # noqa: E402

        bad_texts = []
        for call in stub_gui.CALLS:
            for key in ("buttonText", "description"):
                value = call.get(key) or ""
                if any(ord(char) >= 128 for char in value):
                    bad_texts.append("%s: %r" % (key, value))
        check("every registered menu string is ASCII",
              not bad_texts, bad_texts)
    finally:
        simspec_config.set_app_dir(old)
        shutil.rmtree(temp, ignore_errors=True)

    print("-" * 60)
    if FAILURES:
        print("%d checks failed" % len(FAILURES))
        return 1
    print("registration test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
