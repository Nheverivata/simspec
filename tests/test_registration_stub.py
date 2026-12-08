"""Registration test for ``simspec_plugin`` using a stubbed ``abaqusGui``.

This proves the entry point imports, registers exactly one menu button with the
expected arguments, and that the dialog can be constructed. It does **not**
prove that Abaqus discovers the plug-in directory -- that needs one real CAE
launch (see docs/PROGRESS.md).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN_DIR = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")

sys.path.insert(0, os.path.join(HERE, "stubs"))
sys.path.insert(0, PLUGIN_DIR)

import abaqusGui  # noqa: E402  (the stub)

import simspec_plugin  # noqa: E402

FAILURES = []


def check(name, condition, detail=""):
    if condition:
        print("PASS  %s" % name)
    else:
        FAILURES.append(name)
        print("FAIL  %s  %s" % (name, detail))


def main():
    calls = abaqusGui.CALLS
    check("exactly one menu button registered", len(calls) == 1, len(calls))
    if calls:
        kw = calls[0]
        check("button text is SimSpec", kw.get("buttonText") == "SimSpec", kw.get("buttonText"))
        check("version propagated", bool(kw.get("version")), kw.get("version"))
        check("applicable modules is a list",
              isinstance(kw.get("applicableModules"), (list, tuple)))
        check("object is an AFXForm",
              isinstance(kw.get("object"), abaqusGui.AFXForm),
              type(kw.get("object")))
        form = kw.get("object")
        dialog = form.getFirstDialog()
        check("dialog title is localized",
              isinstance(dialog.title, str) and len(dialog.title) > 0, dialog.title)
        check("dialog uses OK|CANCEL",
              dialog.flags == (abaqusGui.AFXDataDialog.OK | abaqusGui.AFXDataDialog.CANCEL),
              dialog.flags)

    print("-" * 60)
    if FAILURES:
        print("%d checks failed" % len(FAILURES))
        return 1
    print("registration test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
