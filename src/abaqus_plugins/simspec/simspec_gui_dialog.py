"""Main dialog: a schema-driven parameter form.

Nothing in this module knows about specific sections or fields: the layout is
derived from the schema catalog and ``FormRenderer``, so adding a field to the
JSON is enough for it to appear here.
"""

from abaqusGui import *

import simspec_form_renderer as renderer_mod
import simspec_i18n as i18n


class SimSpecDialog(AFXDataDialog):
    def __init__(self, form):
        lang = i18n.get_language()
        schema = form.schema
        AFXDataDialog.__init__(self, form,
                               i18n.trf("SimSpec — %s", schema.title_for(lang)),
                               self.OK | self.CANCEL)
        self.renderer = renderer_mod.FormRenderer(form, lang)
        field_count = sum(len(section.fields) for section in schema.sections)
        AFXNote(self, i18n.trf(
            "参数由 schema 驱动（%s）：共 %d 个参数组、%d 个参数；改 JSON 即可增删字段。",
            schema.id, len(schema.sections), field_count))
        AFXNote(self, schema.descriptionEn if lang == "en" else schema.description)

        self.build_check = FXCheckButton(self, i18n.tr(
            "生成 CAE 模型并写出 inp（校验通过后才执行，耗时数秒）"))
        self.submit_check = FXCheckButton(self, i18n.tr(
            "建模后立即提交作业（后台运行，不阻塞界面）"))

        content = FXHorizontalFrame(self, LAYOUT_FILL_X | LAYOUT_FILL_Y,
                                    0, 0, 0, 0, 0, 0, 0, 0)
        left = FXVerticalFrame(content, LAYOUT_FILL_X | LAYOUT_FILL_Y)
        right = FXVerticalFrame(content, LAYOUT_FILL_X | LAYOUT_FILL_Y)
        for index, section in enumerate(schema.sections):
            column = left if index % 2 == 0 else right
            group = FXGroupBox(column, section.title_for(lang),
                               LAYOUT_FILL_X | LAYOUT_FILL_Y | FRAME_GROOVE)
            aligner = AFXVerticalAligner(group)
            self.renderer.build_section(section, aligner, form.spec)

        AFXNote(self, i18n.tr(
            "点 OK：写出 spec.json，并在内核生成 prompt.md、建模步骤与校验报告。"))
        AFXNote(self, i18n.tr(
            "输出目录：%USERPROFILE%\\.simspec\\out（可在 SimSpec 设置中修改）。"))

    def processUpdates(self):
        """Called by AFX before the form is accepted: copy widgets into the spec."""
        self.renderer.apply_to(self.form.spec)
        self.form.build_on_ok = bool(self.build_check.getCheck())
        self.form.submit_on_ok = bool(self.submit_check.getCheck())
        self.form.write_spec()
        return True
