"""Headless self-check for the SimSpec plug-in skeleton.

Run with the Abaqus-bundled interpreter (no CAE GUI required):

    abq2024 python tests\\smoke_test.py

It never imports ``abaqusGui``: GUI modules are only byte-compiled, so this
check stays usable in CI / plain terminals.
"""

import compileall
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN_DIR = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")
sys.path.insert(0, PLUGIN_DIR)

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


def main():
    print("SimSpec smoke test")
    print("  python : %s" % sys.version.split()[0])
    print("  plugin : %s" % PLUGIN_DIR)

    import simspec_meta
    import simspec_i18n

    check("meta version looks like SemVer",
          bool(re.match(r"^\d+\.\d+\.\d+$", simspec_meta.VERSION)),
          simspec_meta.VERSION)
    check("meta name is SimSpec", simspec_meta.NAME == "SimSpec", simspec_meta.NAME)

    check("zh default keeps msgid", simspec_i18n.set_language("zh") == "zh")
    check("zh translation identity",
          simspec_i18n.tr("SimSpec") == "SimSpec")
    title_zh = simspec_i18n.tr("当前状态")
    check("en translation differs",
          simspec_i18n.set_language("en") == "en"
          and simspec_i18n.tr("当前状态") != title_zh,
          simspec_i18n.tr("当前状态"))
    check("unknown language falls back to zh",
          simspec_i18n.set_language("fr") == "zh")
    simspec_i18n.set_language("zh")

    required = [
        "simspec_plugin.py",
        "simspec_gui_form.py",
        "simspec_gui_dialog.py",
        "simspec_gui_settings.py",
        "simspec_i18n.py",
        "simspec_meta.py",
        "simspec_fieldtypes.py",
        "simspec_schema.py",
        "simspec_spec.py",
        "simspec_prompt.py",
        "simspec_form_renderer.py",
        "simspec_config.py",
        "simspec_output.py",
        "simspec_kernel_cmd.py",
        os.path.join("generated", "schemas", "tensile_uniaxial.json"),
    ]
    for name in required:
        check("file exists: %s" % name,
              os.path.isfile(os.path.join(PLUGIN_DIR, name)))

    import simspec_config

    check("settings default to Chinese",
          simspec_config.DEFAULTS.get("language") == "zh")

    import simspec_schema

    try:
        schema = simspec_schema.load_schema("tensile_uniaxial")
        check("default schema loads and validates", schema.id == "tensile_uniaxial")
    except simspec_schema.SchemaError as exc:
        check("default schema loads and validates", False, str(exc))

    ok = compileall.compile_dir(PLUGIN_DIR, quiet=1)
    check("all plug-in modules byte-compile", bool(ok))

    print("-" * 60)
    if FAILURES:
        print("%d/%d checks failed" % (len(FAILURES), CHECKS))
        for name, detail in FAILURES:
            print("  - %s %s" % (name, detail))
        return 1
    print("%d/%d checks passed" % (CHECKS, CHECKS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
