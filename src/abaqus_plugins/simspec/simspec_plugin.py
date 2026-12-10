"""SimSpec plug-in entry point.

Abaqus loads every ``*_plugin.py`` found under its plug-in search path and
executes it at module level, so registration happens on import (same pattern as
the official examples listed in ``docs/ARCH.md`` §1).
"""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from abaqusGui import getAFXApp  # noqa: E402

import simspec_i18n  # noqa: E402
import simspec_meta  # noqa: E402
from simspec_gui_form import SimSpecForm  # noqa: E402
from simspec_gui_settings import SimSpecSettingsForm  # noqa: E402
from simspec_gui_status import SimSpecStatusForm  # noqa: E402

# CAE modules in which the menu entries stay visible.
_APPLICABLE_MODULES = [
    "Part", "Property", "Assembly", "Step", "Interaction",
    "Load", "Mesh", "Job", "Visualization", "Sketch",
]

_DESCRIPTION = (
    "SimSpec 仿真规格助手：在同一个对话框里切换场景（单轴拉伸 / 条带拉伸 / "
    "单轴压缩 / 方块压缩 / 三点弯曲），参数由 JSON schema 生成，校验通过后"
    "确定性构建 Abaqus 模型并写出可复核的 prompt、建模步骤与 inp。"
)
_DESCRIPTION_EN = (
    "SimSpec turns a plain-language simulation request into a validated spec, "
    "then a deterministic Abaqus model.\n\n"
    "Current release: five executable scenarios (uniaxial tension, strip "
    "tension, uniaxial compression, block compression, three-point bending) "
    "in one dialog, plus a material/model catalog, deterministic validation, "
    "prompt + build plan, and job status. 'Settings' holds language and data "
    "location."
)


def _register_button(toolset, form, text, description):
    toolset.registerGuiMenuButton(
        object=form,
        buttonText=text,
        version=simspec_meta.VERSION,
        author=simspec_meta.AUTHOR,
        applicableModules=_APPLICABLE_MODULES,
        description=description,
        helpUrl="",
    )


def register():
    """Register the single scenario entry, plus settings and job status."""
    # Abaqus echoes registration text through a console stream that defaults to
    # the ANSI code page; UTF-8 keeps Chinese labels from aborting start-up.
    simspec_i18n.make_console_unicode_safe()
    # Menu and tooltip text is widget text: keep it ASCII for the reason
    # documented in simspec_gui_dialog (ANSI conversion aborts CAE).
    toolset = getAFXApp().getAFXMainWindow().getPluginToolset()
    _register_button(
        toolset, SimSpecForm(toolset),
        "SimSpec - New simulation spec...",
        _DESCRIPTION_EN)
    _register_button(
        toolset, SimSpecSettingsForm(toolset),
        simspec_i18n.gui_tr("SimSpec 设置"),
        "Change the content language, output folder and schema folder.")
    _register_button(
        toolset, SimSpecStatusForm(toolset),
        simspec_i18n.gui_tr("查看作业状态…"),
        "Read status and progress of the latest build job.")
    return toolset


register()
