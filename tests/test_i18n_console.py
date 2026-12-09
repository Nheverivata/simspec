# -*- coding: utf-8 -*-
"""Regression for the cp1252 console crash of Abaqus/CAE start-up (v0.6.2).

Abaqus echoes plug-in registration text through ``sys.stdout`` pinned to the
Windows ANSI code page; a Chinese menu label then raised
``Failed to encode Unicode object to locale`` and killed the GUI process.
``console_safe`` must fall back to ASCII text for such a stream.

Run with::

    abaqus python tests\\test_i18n_console.py
"""

import ast
import io
import os
import re
import sys

CHECKS = []
PLUGIN_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "src", "abaqus_plugins", "simspec")
if PLUGIN_DIR not in sys.path:
    sys.path.insert(0, PLUGIN_DIR)


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), detail))


class Stream(object):
    """Minimal text stream stand-in with a chosen encoding."""

    def __init__(self, encoding):
        self.encoding = encoding
        self.buffer = io.StringIO()

    def write(self, text):
        self.buffer.write(text)


_GUI_MSGID = re.compile(
    r'i18n\.(?:tr|trf)\(\s*((?:u?"(?:[^"\\]|\\.)*"\s*)+)', re.UNICODE)
_STR_LIT = re.compile(r'"(?:[^"\\]|\\.)*"')


def _msgids_in(source):
    """First argument of each ``i18n.tr/trf`` call, implicit joins included."""
    out = []
    for block in _GUI_MSGID.findall(source):
        out.append("".join(ast.literal_eval(lit) for lit in _STR_LIT.findall(block)))
    return out


def _untranslated_gui_msgids():
    """Msgids used by GUI modules that are not plain ASCII and miss ``_EN``."""
    import simspec_i18n

    found = []
    for name in sorted(os.listdir(PLUGIN_DIR)):
        if not (name.startswith("simspec_gui_") and name.endswith(".py")):
            continue
        with io.open(os.path.join(PLUGIN_DIR, name), "r", encoding="utf-8") as fh:
            source = fh.read()
        for msgid in _msgids_in(source):
            try:
                msgid.encode("ascii")
                continue  # ASCII msgids need no translation table
            except UnicodeEncodeError:
                pass
            if msgid not in simspec_i18n._EN:
                found.append(msgid)
    return found


def run():
    import simspec_i18n as i18n

    real_stdout, real_stderr = sys.stdout, sys.stderr
    try:
        sys.stdout = Stream("cp1252")
        sys.stderr = Stream("cp1252")
        check("cp1252: Chinese label falls back",
              i18n.console_safe(u"SimSpec — 单轴拉伸", "SimSpec - Tensile") == "SimSpec - Tensile")
        check("cp1252: ASCII label passes through",
              i18n.console_safe("SimSpec Settings", "x") == "SimSpec Settings")

        sys.stdout = Stream("utf-8")
        sys.stderr = Stream("utf-8")
        check("utf-8: Chinese label passes through",
              i18n.console_safe(u"SimSpec — 单轴拉伸", "x") == u"SimSpec — 单轴拉伸")
    finally:
        sys.stdout, sys.stderr = real_stdout, real_stderr

    check("console_safe on the current streams keeps Chinese",
          i18n.console_safe(u"中文", "x") in (u"中文", "x"))
    check("make_console_unicode_safe never raises",
          isinstance(i18n.make_console_unicode_safe(), bool))
    check("locale_supports_chinese returns a bool",
          isinstance(i18n.locale_supports_chinese(), bool))

    missing = _untranslated_gui_msgids()
    check("every GUI msgid has an English translation (%d missing)" % len(missing),
          not missing, ", ".join(missing[:3]))

    failed = [item for item in CHECKS if not item[1]]
    for name, ok, detail in CHECKS:
        print(("PASS " if ok else "FAIL ") + name +
              (" " + detail if detail and not ok else ""))
    print("RESULT: %d/%d checks passed" % (len(CHECKS) - len(failed), len(CHECKS)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run())
