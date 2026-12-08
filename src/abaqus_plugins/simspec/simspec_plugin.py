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

# CAE modules in which the menu entry stays visible.
_APPLICABLE_MODULES = [
    "Part", "Property", "Assembly", "Step", "Interaction",
    "Load", "Mesh", "Job", "Visualization", "Sketch",
]

_DESCRIPTION = (
    "SimSpec 仿真规格助手：把自然语言仿真需求转成可校验的仿真规格（spec），"
    "再确定性构建 Abaqus 模型。\n\n"
    "当前为 M0 骨架版本。"
)


def register():
    """Register the plug-in menu entry. Safe to call once per session."""
    tr = simspec_i18n.tr
    toolset = getAFXApp().getAFXMainWindow().getPluginToolset()
    toolset.registerGuiMenuButton(
        object=SimSpecForm(toolset),
        buttonText=tr("SimSpec"),
        version=simspec_meta.VERSION,
        author=simspec_meta.AUTHOR,
        applicableModules=_APPLICABLE_MODULES,
        description=tr(_DESCRIPTION),
        helpUrl="",
    )
    return toolset


register()
