"""Verify the installed copy under %USERPROFILE%\\abaqus_plugins\\simspec.

Runs with ``abaqus python tests/test_installed_copy.py``.  Skips when the
plug-in has not been installed yet.
"""

import os
import sys
import tempfile

try:
    PLUGIN_DIR = os.path.join(os.environ["USERPROFILE"], "abaqus_plugins", "simspec")
except KeyError:
    PLUGIN_DIR = ""

checks = []


def check(name, ok, detail=""):
    checks.append((name, ok))
    sys.stdout.write("%s  %s%s\n" % ("PASS" if ok else "FAIL", name,
                                    ("" if ok else "  <- %s" % detail)))


def main():
    if not os.path.isdir(PLUGIN_DIR):
        sys.stdout.write("SKIP: installed plug-in not found at %s\n" % PLUGIN_DIR)
        return 0

    sys.path.insert(0, PLUGIN_DIR)
    import simspec_fieldtypes  # noqa: F401
    import simspec_catalog
    import simspec_schema
    import simspec_spec
    import simspec_prompt
    import simspec_output

    check("pure-Python modules import from the installed copy", True)
    check("installed copy ships the five L1 scenarios",
          set(simspec_schema.list_schema_ids()) == {
              "compression_uniaxial", "tensile_uniaxial", "three_point_bending",
              "tensile_strip", "compression_block"},
          simspec_schema.list_schema_ids())
    check("installed copy ships the material catalog",
          simspec_catalog.get_entry("materials", "pla") is not None)

    # GUI modules need Abaqus/CAE; verify at least that they parse.
    gui_files = [
        "simspec_form_renderer.py",
        "simspec_gui_form.py",
        "simspec_gui_dialog.py",
        "simspec_gui_settings.py",
        "simspec_plugin.py",
    ]
    syntax_ok = True
    for name in gui_files:
        path = os.path.join(PLUGIN_DIR, name)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                compile(handle.read(), path, "exec")
        except Exception as exc:  # noqa: BLE001 - report and keep checking
            syntax_ok = False
            sys.stdout.write("  %s: %s\n" % (name, exc))
    check("GUI modules parse in the installed copy", syntax_ok)

    schema = simspec_schema.load_schema("tensile_uniaxial")
    spec = simspec_spec.default_spec(schema)
    report = simspec_spec.validate_spec(spec, schema)
    check("installed copy validates the default spec", report.ok(), report.format())

    prompt = simspec_prompt.render_prompt(spec, schema)
    check("installed copy renders a prompt",
          ("仿真规格说明" in prompt) or ("Simulation specification" in prompt))

    tmp = tempfile.mkdtemp(prefix="simspec_installed_")
    try:
        paths = simspec_output.write_package(spec, schema, tmp)
        check("installed copy writes four artefacts",
              all(os.path.isfile(paths[key])
                  for key in ("spec", "prompt", "plan", "report")))
    finally:
        import shutil

        shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(1 for _, ok in checks if ok)
    sys.stdout.write("-" * 60 + "\n%d/%d checks passed\n" % (passed, len(checks)))
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
