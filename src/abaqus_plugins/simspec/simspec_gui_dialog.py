"""Stub main dialog (M0).

The layout follows the official 2024 examples
(``.../abaqus_plugins/examples/plateDB.py``): widgets are attached directly to
the ``AFXDataDialog`` instance, a horizontal frame carries group boxes.
"""

from abaqusGui import *  # noqa: F401,F403  (FXLabel, FXGroupBox, AFXDataDialog, ...)

import simspec_meta
import simspec_i18n as i18n


class SimSpecDialog(AFXDataDialog):
    """Placeholder dialog; replaced by the schema renderer in M1."""

    def __init__(self, form):
        title = i18n.tr("SimSpec — 仿真规格助手")
        AFXDataDialog.__init__(self, form, title, self.OK | self.CANCEL)

        AFXNote(self, i18n.trf("版本 %s（骨架版 M0）", simspec_meta.VERSION))

        hf = FXHorizontalFrame(self, LAYOUT_FILL_X, 0, 0, 0, 0, 0, 0, 0, 0)

        gb = FXGroupBox(hf, i18n.tr("当前状态"), LAYOUT_FILL_Y | FRAME_GROOVE)
        FXLabel(gb, i18n.tr("骨架阶段：M0（仅验证加载与中英切换）"))
        FXLabel(gb, i18n.tr("下一步：M1 schema 驱动的表单与校验"))
        FXLabel(gb, i18n.trf("本插件路径：%s", simspec_meta.plugin_dir()))

        gb2 = FXGroupBox(hf, i18n.tr("参数与结果将在此对话框中呈现。"),
                         LAYOUT_FILL_Y | FRAME_GROOVE)
        FXLabel(gb2, " ")
