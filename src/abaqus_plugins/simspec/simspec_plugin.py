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

# CAE modules in which the menu entries stay visible.
_APPLICABLE_MODULES = [
    "Part", "Property", "Assembly", "Step", "Interaction",
    "Load", "Mesh", "Job", "Visualization", "Sketch",
]

_DESCRIPTION = (
    "SimSpec 仿真规格助手：把自然语言仿真需求转成可校验的仿真规格（spec），"
    "再确定性构建 Abaqus 模型。\n\n"
    "当前为 M2：三个场景（单轴拉伸/单轴压缩/三点弯曲）、材料与模型目录、"
    "schema 驱动参数界面、确定性校验、prompt 与建模步骤生成。"
)
_DESCRIPTION_EN = (
    "SimSpec turns a plain-language simulation request into a validated spec, "
    "then a deterministic Abaqus model.\n\n"
    "M2: three scenarios (uniaxial tension, uniaxial compression, three-point "
    "bending), a material/model catalog, schema-driven forms, deterministic "
    "validation, and prompt + model-build plan generation."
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
    tr = simspec_i18n.tr
    lang = simspec_i18n.get_language()
    toolset = getAFXApp().getAFXMainWindow().getPluginToolset()
    for schema_id in simspec_schema.list_schema_ids():
        schema = simspec_schema.load_schema(schema_id)
        title = schema.title_for(lang)
        description = schema.descriptionEn if lang == "en" else schema.description
        _register_button(toolset, SimSpecForm(toolset, schema_id),
                         "SimSpec — %s" % title,
                         "%s\n\n%s" % (_DESCRIPTION_EN if lang == "en" else _DESCRIPTION,
                                       description))
    _register_button(toolset, SimSpecSettingsForm(toolset),
                     tr("SimSpec 设置"), tr(_SETTINGS_DESCRIPTION))
    return toolset


register()
