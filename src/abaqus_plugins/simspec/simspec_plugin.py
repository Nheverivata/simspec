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
import simspec_schema  # noqa: E402
from simspec_gui_form import SimSpecForm  # noqa: E402
from simspec_gui_settings import SimSpecSettingsForm  # noqa: E402
from simspec_gui_status import SimSpecStatusForm  # noqa: E402

# CAE modules in which the menu entries stay visible.
_APPLICABLE_MODULES = [
    "Part", "Property", "Assembly", "Step", "Interaction",
    "Load", "Mesh", "Job", "Visualization", "Sketch",
]

_DESCRIPTION = (
    "SimSpec 仿真规格助手：把自然语言仿真需求转成可校验的仿真规格（spec），"
    "再确定性构建 Abaqus 模型。\n\n"
    "当前版本：三个场景（单轴拉伸/单轴压缩/三点弯曲）、材料与模型目录、"
    "schema 驱动参数界面、确定性校验、prompt 与建模步骤、模型生成与作业状态。"
)
_DESCRIPTION_EN = (
    "SimSpec turns a plain-language simulation request into a validated spec, "
    "then a deterministic Abaqus model.\n\n"
    "Current release: three scenarios (uniaxial tension, uniaxial compression, "
    "three-point bending), a material/model catalog, schema-driven forms, "
    "deterministic validation, prompt + build plan, model build and job status."
)

_SETTINGS_DESCRIPTION = "设置语言、输出目录与 Schema 目录。"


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
    """Register one menu entry per scenario, plus the settings entry."""
    # Abaqus echoes registration text through a console stream that defaults to
    # the ANSI code page; UTF-8 keeps Chinese labels from aborting start-up.
    simspec_i18n.make_console_unicode_safe()
    tr = simspec_i18n.tr
    lang = simspec_i18n.get_language()
    toolset = getAFXApp().getAFXMainWindow().getPluginToolset()
    for schema_id in simspec_schema.list_schema_ids():
        schema = simspec_schema.load_schema(schema_id)
        text = simspec_i18n.console_safe(
            "SimSpec — %s" % schema.title_for(lang),
            "SimSpec — %s" % schema.title_for("en"))
        description = _DESCRIPTION_EN if lang == "en" else _DESCRIPTION
        description = "%s\n\n%s" % (
            description, schema.descriptionEn if lang == "en" else schema.description)
        description = simspec_i18n.console_safe(description, _DESCRIPTION_EN)
        _register_button(toolset, SimSpecForm(toolset, schema_id),
                         text, description)
    _register_button(
        toolset, SimSpecSettingsForm(toolset),
        simspec_i18n.console_safe(tr("SimSpec 设置"), "SimSpec Settings"),
        simspec_i18n.console_safe(
            tr(_SETTINGS_DESCRIPTION),
            "Change the language, output folder and schema folder."))
    _register_button(
        toolset, SimSpecStatusForm(toolset),
        simspec_i18n.console_safe(tr("查看作业状态…"), "Job Status..."),
        simspec_i18n.console_safe(
            tr("读取最近一次建模的作业状态与进度。"),
            "Read status and progress of the latest build job."))
    return toolset


register()
