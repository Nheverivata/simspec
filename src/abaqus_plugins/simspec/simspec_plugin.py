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

import simspec_diag  # noqa: E402

# Crash tracing: faulthandler + <data root>/trace.log, enabled before any
# widget is built so a GUI abort leaves evidence on the real machine.
simspec_diag.enable()
simspec_diag.trace("plugin: import begin")

import simspec_i18n  # noqa: E402
import simspec_meta  # noqa: E402

simspec_diag.trace("plugin: core modules imported")

from simspec_gui_form import SimSpecForm, scenario_entries  # noqa: E402

simspec_diag.trace("plugin: main form module imported")

from simspec_gui_diag import SimSpecDiagForm, SimSpecMinForm  # noqa: E402

simspec_diag.trace("plugin: diag form module imported")

from simspec_gui_scaffold import SimSpecScaffoldForm  # noqa: E402

simspec_diag.trace("plugin: scaffold form module imported")

from simspec_gui_search import SimSpecSearchForm  # noqa: E402
from simspec_gui_settings import SimSpecSettingsForm  # noqa: E402
from simspec_gui_status import SimSpecStatusForm  # noqa: E402
import simspec_scaffold  # noqa: E402
simspec_diag.trace("plugin: remaining modules imported")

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

# All entries live in one Plug-ins submenu named "SimSpec"; Abaqus splits the
# button text on "|" and groups identical prefixes (official example pattern).
_MENU_PREFIX = "SimSpec|"


def _register_button(toolset, form, text, description):
    simspec_diag.trace("register: %s" % form.__class__.__name__)
    # The ANSI menu encoder aborts CAE on any non-ASCII char (0.11.4 start-up
    # crash: a missing translation fell back to the Chinese msgid), so every
    # registered string is forced through the ASCII guard here.
    leaf = simspec_i18n.menu_safe(text, "item")
    toolset.registerGuiMenuButton(
        object=form,
        buttonText=_MENU_PREFIX + leaf,
        version=simspec_meta.VERSION,
        author=simspec_meta.AUTHOR,
        applicableModules=_APPLICABLE_MODULES,
        description=simspec_i18n.menu_safe(description, ""),
        helpUrl="",
    )
    simspec_diag.trace("registered: %s" % form.__class__.__name__)


def register():
    """Register the single scenario entry, plus settings and job status."""
    simspec_diag.trace("plugin: register begin")
    # Abaqus echoes registration text through a console stream that defaults to
    # the ANSI code page; UTF-8 keeps Chinese labels from aborting start-up.
    simspec_i18n.make_console_unicode_safe()
    # Menu and tooltip text is widget text: keep it ASCII for the reason
    # documented in simspec_gui_dialog (ANSI conversion aborts CAE).
    toolset = getAFXApp().getAFXMainWindow().getPluginToolset()
    simspec_diag.trace("plugin: toolset obtained")

    entries = scenario_entries()
    if not entries:
        entries = [{"schema": None, "name": {"en": ""}}]
    for entry in entries:
        schema_id = entry.get("schema")
        name = ((entry.get("name") or {}).get("en") or schema_id or "scenario")
        name = name.encode("ascii", "replace").decode("ascii")
        _register_button(
            toolset, SimSpecForm(toolset, schema_id),
            "New simulation spec: %s" % name,
            _DESCRIPTION_EN)
    _register_button(
        toolset, SimSpecSearchForm(toolset),
        simspec_i18n.gui_tr("搜索") + "...",
        "Search the SimSpec catalog by keyword (name, alias, summary or "
        "parameter) across scenarios, materials and models.")
    _register_button(
        toolset, SimSpecSettingsForm(toolset),
        simspec_i18n.gui_tr("SimSpec 设置"),
        "Change the content language, output folder and schema folder.")
    _register_button(
        toolset, SimSpecStatusForm(toolset),
        simspec_i18n.gui_tr("查看作业状态…"),
        "Read status and progress of the latest build job.")
    _register_button(
        toolset, SimSpecMinForm(toolset),
        "diag - minimal dialog...",
        "The smallest possible AFX dialog (notes + OK, no tabs, no renderer). "
        "Use it to tell whether the crash is in the dialog stack or in the "
        "form activation path.")
    _register_button(
        toolset, SimSpecDiagForm(toolset),
        simspec_i18n.gui_tr("SimSpec 诊断…"),
        "Build the dialog widget stack step by step; writes trace.log into the "
        "SimSpec data folder. Use it when the main dialog aborts CAE.")
    _register_scaffolds(toolset)
    simspec_diag.trace("plugin: register end")
    return toolset


def _register_scaffolds(toolset):
    """One entry per L2/L3 material model (scaffold sheet, never a build)."""
    try:
        models = simspec_scaffold.list_models()
    except Exception:  # a broken catalog must not prevent CAE from starting
        return
    for entry in models:
        if entry.get("tier") not in ("L2", "L3"):
            continue
        simspec_diag.trace("scaffold: %s" % entry["id"])
        title = entry["name"].get("en") or entry["id"]
        try:
            title.encode("ascii")
        except UnicodeEncodeError:
            title = entry["id"]
        _register_button(
            toolset, SimSpecScaffoldForm(toolset, entry["id"]),
            "Scaffold: %s" % title,
            "Generate the %s material scaffold (tier %s): parameter contract, "
            "checklist and manual sign-off steps." % (title, entry["tier"]))


register()
