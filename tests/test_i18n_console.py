# -*- coding: utf-8 -*-
"""Regression for the cp1252 console crash of Abaqus/CAE start-up (v0.6.2).

Abaqus echoes plug-in registration text through ``sys.stdout`` pinned to the
Windows ANSI code page; a Chinese menu label then raised
``Failed to encode Unicode object to locale`` and killed the GUI process.
``console_safe`` must fall back to ASCII text for such a stream.

Run with::

    abaqus python tests\\test_i18n_console.py
"""

import io
import os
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

    failed = [item for item in CHECKS if not item[1]]
    for name, ok, detail in CHECKS:
        print(("PASS " if ok else "FAIL ") + name +
              (" " + detail if detail and not ok else ""))
    print("RESULT: %d/%d checks passed" % (len(CHECKS) - len(failed), len(CHECKS)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run())
