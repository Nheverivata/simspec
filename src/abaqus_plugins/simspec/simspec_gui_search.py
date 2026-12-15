# -*- coding: utf-8 -*-
"""Catalog search dialog (Plug-ins > SimSpec > Search...).

Reads the keyword from an AFXStringKeyword, calls the pure-Python
``simspec_search.search`` and shows the rows in an AFXTable.  Every widget text
comes from ``i18n.gui_tr``/``gui_safe`` so the Windows ANSI widget encoder can
never see a non-ASCII character (see ``simspec_gui_dialog`` for the history).
"""

from abaqusGui import *

import simspec_i18n as i18n
import simspec_search

_COLUMNS = (
    ("类别", 80),
    ("编号", 150),
    ("名称", 230),
    ("层级", 50),
    ("入口", 220),
    ("摘要", 380),
)

_SCOPE_ITEMS = (
    ("all", "全部"),
    ("scenarios", "场景"),
    ("materials", "材料"),
    ("models", "模型"),
)


class SimSpecSearchForm(AFXForm):
    def __init__(self, owner):
        AFXForm.__init__(self, owner)
        # AFX content keywords must hang off an AFXGuiCommand; a keyword whose
        # parent is the form returns NULL and raises SystemError in real CAE
        # (same pitfall documented in simspec_gui_form).  The command is never
        # sent: getCommandString() stays a no-op.
        self.cmd = AFXGuiCommand(self, "run", "simspec_kernel_cmd")
        self.query_kw = AFXStringKeyword(self.cmd, "simspec_search_query", TRUE)
        self.query_kw.setValue("")

    def getFirstDialog(self):
        return SimSpecSearchDialog(self)

    def getCommandString(self):
        return "pass"


class SimSpecSearchDialog(AFXDataDialog):
    [
        ID_SEARCH,
    ] = list(range(AFXDataDialog.ID_LAST, AFXDataDialog.ID_LAST + 1))

    def __init__(self, form):
        AFXDataDialog.__init__(self, form, i18n.gui_tr("SimSpec 检索"), 0)
        self.simspec_form = form
        self.results = []
        FXMAPFUNC(self, SEL_COMMAND, self.ID_SEARCH,
                  SimSpecSearchDialog.onSearch)

        vf = FXVerticalFrame(self, LAYOUT_FILL_X | LAYOUT_FILL_Y,
                             0, 0, 0, 0, 0, 0, 0, 0)
        AFXNote(vf, i18n.gui_tr(
            "检索场景、材料与模型：关键词匹配名称、别名、摘要与参数。"))

        row = FXHorizontalFrame(vf, LAYOUT_FILL_X, 0, 0, 0, 0, 0, 0, 0, 0)
        self.query_field = AFXTextField(row, 30, i18n.gui_tr("关键词"),
                                        form.query_kw, 0)
        self.scope_combo = AFXComboBox(row, 14, 4, i18n.gui_tr("范围"),
                                       None, 0)
        for _, label_msgid in _SCOPE_ITEMS:
            self.scope_combo.appendItem(i18n.gui_tr(label_msgid))
        self.scope_combo.setCurrentItem(0)

        self.status_note = AFXNote(vf, "")

        table = AFXTable(vf, 1, len(_COLUMNS), 0, 0)
        table.setTableSize(1, len(_COLUMNS))
        for index, (msgid, width) in enumerate(_COLUMNS):
            table.setColumnText(index, i18n.gui_tr(msgid))
            table.setColumnWidth(index, width)
        self.table = table

        self.appendActionButton(i18n.gui_tr("搜索"), self, self.ID_SEARCH)
        self.appendActionButton(self.DISMISS)

        self.refresh()

    def onSearch(self, sender, sel, ptr):
        self.refresh()
        return 1

    def _scope(self):
        index = self.scope_combo.getCurrentItem()
        if isinstance(index, int) and 0 <= index < len(_SCOPE_ITEMS):
            return _SCOPE_ITEMS[index][0]
        return "all"

    def refresh(self):
        query = self.simspec_form.query_kw.getValue() or ""
        self.results = simspec_search.search(query, self._scope())
        rows = max(1, len(self.results))
        self.table.setTableSize(rows, len(_COLUMNS))
        for row_index in range(rows):
            if row_index < len(self.results):
                result = self.results[row_index]
                values = (
                    result["kind_label"],
                    result["id"],
                    i18n.gui_safe(result["name_en"] or result["name_zh"],
                                  result["id"]),
                    result["tier"],
                    i18n.gui_safe(result["where"], "SimSpec"),
                    i18n.gui_safe(result["summary_en"] or result["summary_zh"],
                                  ""),
                )
            else:
                values = ("",) * len(_COLUMNS)
            for column_index, value in enumerate(values):
                self.table.setItemText(row_index, column_index, value)
        if self.results:
            self.status_note.setText(i18n.gui_trf("%d 个匹配", len(self.results)))
        else:
            self.status_note.setText(i18n.gui_tr("无匹配结果"))
        return self.results
