"""Main dialog: a schema-driven parameter form.

Nothing in this module knows about specific sections or fields: the layout is
derived from the schema catalog and ``FormRenderer``, so adding a field to the
JSON is enough for it to appear here.

GUI text is deliberately kept ASCII: Abaqus converts widget strings through the
Windows ANSI code page and a non-ASCII label aborts CAE.  Content language is
chosen in Settings and only affects spec / prompt / report.
"""

from abaqusGui import *

import os

import simspec_form_renderer as renderer_mod
import simspec_i18n as i18n


def _trace(message):
    path = os.environ.get("SIMSPEC_TRACE")
    if not path:
        return
    try:
        with open(path, "a") as handle:
            handle.write(message + "\n")
    except Exception:
        pass


class SimSpecDialog(AFXDataDialog):
    def __init__(self, form):
        lang = i18n.get_gui_language()
        schema = form.schema
        # AFXDataDialog does not expose the form as ``self.form``; keep our own
        # reference for processUpdates / getCommandString wiring.
        self.simspec_form = form
        _trace("dialog init %s" % schema.id)
        title = "SimSpec - " + i18n.gui_safe(schema.title_for(lang), schema.id)
        AFXDataDialog.__init__(self, form, title, self.OK | self.CANCEL)
        _trace("dialog base ok")
        self.renderer = renderer_mod.FormRenderer(form, lang)
        field_count = sum(len(section.fields) for section in schema.sections)
        AFXNote(self, i18n.gui_trf(
            "参数由 schema 驱动（%s）：共 %d 个参数组、%d 个参数；改 JSON 即可增删字段。",
            schema.id, len(schema.sections), field_count))
        _trace("note 1 ok")
        description = (schema.description_en if lang == "en"
                       else schema.description)
        AFXNote(self, i18n.gui_safe(description, schema.id))
        _trace("note 2 ok")

        self.build_check = FXCheckButton(self, i18n.gui_tr(
            "生成 CAE 模型并写出 inp（校验通过后才执行，耗时数秒）"))
        self.submit_check = FXCheckButton(self, i18n.gui_tr(
            "建模后立即提交作业（后台运行，不阻塞界面）"))
        _trace("checks ok")

        content = FXHorizontalFrame(self, LAYOUT_FILL_X | LAYOUT_FILL_Y,
                                    0, 0, 0, 0, 0, 0, 0, 0)
        left = FXVerticalFrame(content, LAYOUT_FILL_X | LAYOUT_FILL_Y)
        right = FXVerticalFrame(content, LAYOUT_FILL_X | LAYOUT_FILL_Y)
        _trace("frames ok")
        for index, section in enumerate(schema.sections):
            column = left if index % 2 == 0 else right
            _trace("group %s" % section.id)
            column_title = i18n.gui_safe(section.title_for(lang), section.id)
            group = FXGroupBox(column, column_title,
                               LAYOUT_FILL_X | LAYOUT_FILL_Y | FRAME_GROOVE)
            aligner = AFXVerticalAligner(group)
            self.renderer.build_section(section, aligner, form.spec)
            _trace("group done %s" % section.id)

        _trace("trailer notes")
        AFXNote(self, i18n.gui_tr(
            "点 OK：写出 spec.json，并在内核生成 prompt.md、建模步骤与校验报告。"))
        AFXNote(self, i18n.gui_tr(
            "输出目录：%USERPROFILE%\\.simspec\\out（可在 SimSpec 设置中修改）。"))
        _trace("dialog done")

    def processUpdates(self):
        """Called by AFX before the form is accepted: copy widgets into the spec."""
        form = self.simspec_form
        self.renderer.apply_to(form.spec)
        form.build_on_ok = bool(self.build_check.getCheck())
        form.submit_on_ok = bool(self.submit_check.getCheck())
        form.write_spec()
        return True
