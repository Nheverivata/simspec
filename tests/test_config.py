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

        # Relocatable data root: home.txt pointer + SIMSPEC_HOME override.
        target = tempfile.mkdtemp(prefix="simspec_data_")
        pointer = os.path.join(temp, "home.txt")
        with open(pointer, "w", encoding="utf-8") as handle:
            handle.write(target + "\n")
        check("home.txt pointer is parsed",
              config.read_pointer(pointer) == os.path.abspath(target),
              config.read_pointer(pointer))
        check("missing pointer yields None",
              config.read_pointer(os.path.join(temp, "nope.txt")) is None)

        config.set_app_dir(None)
        os.environ["SIMSPEC_HOME"] = target
        try:
            check("SIMSPEC_HOME wins over the default root",
                  config.app_dir() == os.path.abspath(target), config.app_dir())
        finally:
            del os.environ["SIMSPEC_HOME"]
        shutil.rmtree(target, ignore_errors=True)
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
