"""Registration + dialog test for the plug-in entry points, using stubbed GUI.

This proves the entry point imports, registers one menu button per scenario
plus settings, that each schema-driven dialog builds, that pressing OK writes
``spec.json``, and that the kernel command names the kernel module and the spec
path. It does **not** prove Abaqus discovers the plug-in directory -- that needs
one real CAE launch (see docs/PROGRESS.md).
"""

import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN_DIR = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")

sys.path.insert(0, os.path.join(HERE, "stubs"))
sys.path.insert(0, PLUGIN_DIR)

import abaqusGui  # noqa: E402  (the stub)

import simspec_config  # noqa: E402
import simspec_i18n  # noqa: E402
import simspec_plugin  # noqa: E402
import simspec_schema  # noqa: E402

FAILURES = []


def check(name, condition, detail=""):
    if condition:
        print("PASS  %s" % name)
    else:
        FAILURES.append(name)
        print("FAIL  %s  %s" % (name, detail))


def main():
    calls = abaqusGui.CALLS
    schema_ids = simspec_schema.list_schema_ids()
    check("one menu button per scenario plus settings",
          len(calls) == len(schema_ids) + 1, len(calls))
    if len(calls) != len(schema_ids) + 1:
        return 1

    schema_calls, settings_kw = calls[:-1], calls[-1]
    forms = {}
    for kw in schema_calls:
        form = kw.get("object")
        forms[form.schema.id] = form
        check("button text names scenario %s" % form.schema.id,
              form.schema.title in kw.get("buttonText", ""),
              kw.get("buttonText"))
        check("version propagated for %s" % form.schema.id,
              bool(kw.get("version")), kw.get("version"))
        check("applicable modules for %s" % form.schema.id,
              isinstance(kw.get("applicableModules"), (list, tuple)))
        check("object is an AFXForm for %s" % form.schema.id,
              isinstance(form, abaqusGui.AFXForm))

    check("all schema files are registered", set(forms) == set(schema_ids),
          sorted(forms))
    check("settings button is last", "设置" in settings_kw.get("buttonText", ""),
          settings_kw.get("buttonText"))

    temp = tempfile.mkdtemp(prefix="simspec_reg_")
    old = simspec_config._APP_DIR_OVERRIDE
    try:
        simspec_config.set_app_dir(temp)

        form = forms["tensile_uniaxial"]
        dialog = form.getFirstDialog()
        check("dialog title names the scenario",
              isinstance(dialog.title, str) and "单轴拉伸" in dialog.title,
              dialog.title)
        check("dialog uses OK|CANCEL",
              dialog.flags == (abaqusGui.AFXDataDialog.OK
                               | abaqusGui.AFXDataDialog.CANCEL), dialog.flags)
        check("form loads the requested schema",
              form.schema.id == "tensile_uniaxial", form.schema.id)
        check("renderer produced controls",
              dialog.renderer.count() > 20, dialog.renderer.count())

        dialog.processUpdates()
        check("OK writes spec.json", bool(form.spec_path)
              and os.path.isfile(form.spec_path), form.spec_path)
        with open(form.spec_path, encoding="utf-8") as handle:
            written = json.load(handle)
        check("spec keeps the analysis type",
              written.get("analysisType") == "tensile_uniaxial",
              written.get("analysisType"))
        check("spec keeps the schema sections",
              set(written) >= {"specimen", "material", "mesh", "step",
                               "boundary", "output", "job"}, sorted(written))
        check("spec has a material name", written["material"].get("name") == "PLA",
              written["material"].get("name"))

        command = form.getCommandString()
        check("command imports the kernel module", "simspec_kernel_cmd" in command)
        check("command carries the spec path",
              repr(form.spec_path) in command, command)
        check("documentation-only by default", "build=False" in command, command)

        dialog.build_check.setCheck(True)
        dialog.submit_check.setCheck(True)
        dialog.processUpdates()
        check("build flag reaches the kernel command",
              "build=True" in form.getCommandString(), form.getCommandString())
        check("submit flag reaches the kernel command",
              "submit=True" in form.getCommandString(), form.getCommandString())

        for schema_id in ("compression_uniaxial", "three_point_bending"):
            other = forms[schema_id]
            other_dialog = other.getFirstDialog()
            check("%s dialog builds" % schema_id,
                  other_dialog.renderer.count() > 15,
                  other_dialog.renderer.count())

        sform = settings_kw.get("object")
        sdlg = sform.getFirstDialog()
        check("settings dialog title",
              sdlg.title == simspec_i18n.tr("SimSpec 设置"), sdlg.title)
        sdlg.processUpdates()
        check("settings are saved",
              simspec_config.get("language") in ("zh", "en"),
              simspec_config.get("language"))
        check("settings dialog returns no command",
              sform.getCommandString() == "pass")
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
