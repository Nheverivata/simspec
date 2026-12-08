"""Tests for settings persistence (simspec_config)."""

import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fixtures  # noqa: F401  (adds the plug-in directory to sys.path)

import simspec_config as config  # noqa: E402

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
    temp = tempfile.mkdtemp(prefix="simspec_cfg_")
    old = config._APP_DIR_OVERRIDE
    try:
        config.set_app_dir(temp)

        defaults = config.load()
        check("defaults are returned without a file", defaults == config.DEFAULTS,
              defaults)
        check("default language is Chinese", config.get("language") == "zh")

        config.set_value("language", "en")
        check("setting is written", os.path.isfile(config.settings_path()))
        check("setting is read back", config.get("language") == "en")
        check("other defaults survive", config.get("logLevel") == "INFO")

        with open(config.settings_path(), "w", encoding="utf-8") as handle:
            handle.write("{ this is not json")
        check("corrupt settings fall back to defaults",
              config.get("language") == "zh")

        out = config.output_dir()
        check("output dir is created", os.path.isdir(out), out)
        check("output dir lives under the app dir", out.startswith(temp), out)
    finally:
        config.set_app_dir(old)
        shutil.rmtree(temp, ignore_errors=True)

    print("-" * 60)
    if FAILURES:
        print("%d/%d checks failed" % (len(FAILURES), CHECKS))
        return 1
    print("%d/%d checks passed" % (CHECKS, CHECKS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
