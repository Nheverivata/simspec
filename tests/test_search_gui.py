# -*- coding: utf-8 -*-
"""Stub-GUI checks for the search dialog (no CAE needed)."""

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN_DIR = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")

os.environ.setdefault("SIMSPEC_HOME", tempfile.mkdtemp(prefix="simspec_search_"))
sys.path.insert(0, os.path.join(HERE, "stubs"))
sys.path.insert(0, PLUGIN_DIR)

import abaqusGui  # noqa: E402  (the stub)
import simspec_catalog  # noqa: E402
import simspec_gui_search  # noqa: E402
import simspec_i18n  # noqa: E402
import simspec_search  # noqa: E402

FAILURES = []


def check(name, condition, detail=""):
    if condition:
        print("PASS  %s" % name)
    else:
        FAILURES.append(name)
        print("FAIL  %s  %s" % (name, detail))


def is_ascii(text):
    try:
        (text or "").encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def cell_texts(dialog):
    return [dialog.table.getItemText(row, col)
            for row in range(dialog.table.nrows)
            for col in range(dialog.table.ncols)]


def main():
    form = simspec_gui_search.SimSpecSearchForm(None)
    dialog = form.getFirstDialog()

    check("dialog title is translated ASCII",
          dialog.title == simspec_i18n.gui_tr("SimSpec 检索")
          and is_ascii(dialog.title), dialog.title)
    check("table has six columns", dialog.table.ncols == 6,
          dialog.table.ncols)
    total = len(simspec_search.search("", "all"))
    check("dialog lists the whole catalog on open",
          len(dialog.results) == total
          and dialog.table.nrows == total,
          (len(dialog.results), dialog.table.nrows, total))
    check("search button wired to the dialog action id",
          any(btn.text == simspec_i18n.gui_tr("搜索")
              and btn.target is dialog
              and btn.selector == dialog.ID_SEARCH
              for btn in dialog.action_buttons),
          [(btn.text, btn.selector) for btn in dialog.action_buttons])
    check("FXMAPFUNC handler is registered",
          any(ident == dialog.ID_SEARCH
              for _, ident, _ in getattr(dialog, "_fxmapfuncs", [])),
          getattr(dialog, "_fxmapfuncs", []))

    form.query_kw.setValue("ogden")
    dialog.refresh()
    check("query narrows the results to Ogden",
          [item["id"] for item in dialog.results] == ["ogden"],
          [item["id"] for item in dialog.results])
    check("table shows the matched row",
          dialog.table.nrows == 1
          and dialog.table.getItemText(0, 1) == "ogden",
          cell_texts(dialog))
    check("status reports the match count",
          dialog.status_note.text == simspec_i18n.gui_trf("%d 个匹配", 1),
          dialog.status_note.text)

    form.query_kw.setValue("")
    dialog.scope_combo.setCurrentItem(2)
    dialog.refresh()
    check("scope combo filters to materials",
          len(dialog.results) == len(simspec_catalog.entries("materials"))
          and all(item["kind"] == "materials" for item in dialog.results),
          [item["id"] for item in dialog.results])
    dialog.scope_combo.setCurrentItem(0)

    form.query_kw.setValue("definitely-not-there")
    handled = dialog.onSearch(None, abaqusGui.SEL_COMMAND, None)
    check("search handler returns 1 and shows an empty table",
          handled == 1 and dialog.results == []
          and dialog.table.nrows == 1
          and dialog.status_note.text == simspec_i18n.gui_tr("无匹配结果"),
          (handled, dialog.status_note.text))

    form.query_kw.setValue("")
    dialog.refresh()
    bad = [text for text in cell_texts(dialog) if not is_ascii(text)]
    check("every table cell is ASCII", not bad, bad[:5])

    labels = [dialog.table.column_texts.get(index) for index in range(6)]
    check("column headers are ASCII", all(is_ascii(label) for label in labels),
          labels)

    check("form returns no kernel command", form.getCommandString() == "pass",
          form.getCommandString())

    print("-" * 60)
    if FAILURES:
        print("%d checks failed" % len(FAILURES))
        return 1
    print("search GUI test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
