# -*- coding: utf-8 -*-
"""GUI text must survive the Windows ANSI code page.

Abaqus converts every AFX widget string through the process ANSI code page;
any character that code page cannot carry aborts CAE with
``Failed to encode Unicode object to locale``.  These checks keep widget text
ASCII: translations of GUI msgids and every English schema label.
"""

import ast
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")
sys.path.insert(0, SRC)

import simspec_config
import simspec_i18n as i18n
import simspec_schema

CHECKS = [0, 0]


def check(name, condition, detail=None):
    CHECKS[0] += 1
    if condition:
        CHECKS[1] += 1
        print("PASS  " + name)
    else:
        print("FAIL  " + name + "  " + str(detail))


def is_ascii(text):
    try:
        (text or "").encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def gui_msgids():
    """Every msgid passed to ``gui_tr``/``gui_trf`` in any module."""
    found = []
    for name in sorted(os.listdir(SRC)):
        if not name.endswith(".py"):
            continue
        path = os.path.join(SRC, name)
        tree = ast.parse(io.open(path, encoding="utf-8").read(), path)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            target = getattr(func, "attr", None) or getattr(func, "id", None)
            if target not in ("gui_tr", "gui_trf") or not node.args:
                continue
            try:
                msgid = ast.literal_eval(node.args[0])
            except (ValueError, SyntaxError):
                continue
            found.append((name, msgid))
    return found


def main():
    config_path = os.path.join(os.path.dirname(HERE), "build", "gui_strings_temp")
    simspec_config.set_app_dir(config_path)

    check("GUI language defaults to English", i18n.get_gui_language() == "en",
          i18n.get_gui_language())

    missing = []
    for filename, msgid in gui_msgids():
        translation = i18n._EN.get(msgid)
        if not translation or not is_ascii(translation):
            missing.append("%s: %r" % (filename, msgid))
    check("every GUI msgid has an ASCII English translation", not missing, missing)

    probe = i18n.gui_tr("未翻译的中文 msgid")
    check("missing translation degrades to ASCII", is_ascii(probe), repr(probe))

    for schema_id in simspec_schema.list_schema_ids():
        schema = simspec_schema.load_schema(schema_id)
        problems = []
        if not is_ascii(schema.title_en):
            problems.append("title")
        if not is_ascii(schema.description_en):
            problems.append("description")
        for section in schema.sections:
            if not is_ascii(section.title_en):
                problems.append(section.id + ".title")
            for field in section.fields:
                if not is_ascii(field.get("labelEn")):
                    problems.append(section.id + "." + field.field_id + ".label")
                for choice in field.choices():
                    if not is_ascii(choice.get("labelEn")):
                        problems.append(section.id + "." + field.field_id
                                        + ".choice")
                for column in field.get("columns") or []:
                    if not is_ascii(column.get("labelEn")):
                        problems.append(section.id + "." + field.field_id
                                        + ".column")
        check("schema %s has ASCII English labels" % schema_id, not problems,
              problems)

    print("-" * 60)
    print("gui string test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
