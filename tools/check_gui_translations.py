# -*- coding: utf-8 -*-
"""Report gui_tr/gui_trf/gui_safe literals that have no English translation.

Run from the repository root with any Python 3:
    python tools/check_gui_translations.py
"""
import ast
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")


def main():
    sys.path.insert(0, SRC)
    import simspec_i18n as i18n

    missing = []
    for name in sorted(os.listdir(SRC)):
        if not name.endswith(".py"):
            continue
        path = os.path.join(SRC, name)
        with io.open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=path)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            target = getattr(func, "attr", None) or getattr(func, "id", None)
            if target not in ("gui_tr", "gui_trf"):
                continue
            if not node.args:
                continue
            first = node.args[0]
            if not isinstance(first, ast.Constant) or not isinstance(first.value, str):
                continue
            text = first.value
            if all(ord(ch) < 128 for ch in text):
                continue
            if text not in i18n._EN:
                missing.append((name, node.lineno, text))

    for name, lineno, text in missing:
        print("%s:%d  %r" % (name, lineno, text))
    print("missing: %d" % len(missing))


if __name__ == "__main__":
    main()
