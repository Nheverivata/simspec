"""Main dialog: scenario dropdown + one schema-driven page per scenario.

Nothing in this module knows about specific sections or fields: every page is
derived from a schema by ``FormRenderer``, so adding a field to the JSON is
enough for it to appear here.  Adding an executable scenario to the catalog is
enough for a new page and a new dropdown entry.

GUI text is deliberately kept ASCII when the Windows locale cannot encode
Chinese: Abaqus converts widget strings through the ANSI code page and a
non-ASCII label aborts CAE.  Content language is chosen in Settings and only
affects spec / prompt / report.
"""

from abaqusGui import *

try:  # FXTabBook is missing/NULL on some builds; FXSwitcher is enough here.
    from abaqusGui import FXSwitcher
except ImportError:  # pragma: no cover - very old Abaqus
    FXSwitcher = FXVerticalFrame

import os

import simspec_diag as diag
import simspec_form_renderer as renderer_mod
import simspec_i18n as i18n


def _trace(message):
    diag.trace(message)


class SimSpecDialog(AFXDataDialog):
    def __init__(self, form):
        lang = i18n.get_gui_language()
        # AFXDataDialog does not expose the form as ``self.form``; keep our own
        # reference for processUpdates / getCommandString wiring.
        self.simspec_form = form
        self.lang = lang
        self.renderers = {}
        self.pages = {}
        _trace("dialog init")
        AFXDataDialog.__init__(self, form, "SimSpec - New simulation spec",
                               self.OK | self.CANCEL)
        _trace("dialog base ok")

        AFXNote(self, i18n.gui_tr(
            "场景决定字段集合：每个场景由一份 JSON schema 生成，下拉切换即可换页。"))
        _trace("note 1 ok")

        row = FXHorizontalFrame(self, LAYOUT_FILL_X, 0, 0, 0, 0, 0, 0, 0, 0)
        FXLabel(row, i18n.gui_tr("场景"))
        _trace("label ok")

        self.scenario_note = AFXNote(self, "")
        _trace("scenario note ok")

        self.build_check = FXCheckButton(self, i18n.gui_tr(
            "生成 CAE 模型并写出 inp（校验通过后才执行，耗时数秒）"))
        self.submit_check = FXCheckButton(self, i18n.gui_tr(
            "建模后立即提交作业（后台运行，不阻塞界面）"))
        _trace("checks ok")

        self.switcher = FXSwitcher(self, LAYOUT_FILL_X | LAYOUT_FILL_Y)
        for index, schema_id in enumerate(form.scenario_ids):
            _trace("page %s" % schema_id)
            page = FXVerticalFrame(self.switcher, LAYOUT_FILL_X | LAYOUT_FILL_Y)
            self._build_page(page, form.scenarios_entry_at(index), schema_id, lang)
            _trace("page done %s" % schema_id)
        self.show_scenario(form.active_index)

        _trace("trailer notes")
        AFXNote(self, i18n.gui_tr(
            "点 OK：写出 spec.json，并在内核生成 prompt.md、建模步骤与校验报告。"))
        _trace("dialog done")

    # -- pages --------------------------------------------------------------
    def _build_page(self, page, entry, schema_id, lang):
        form = self.simspec_form
        schema = form.schemas[schema_id]
        spec = form.specs[schema_id]
        content = FXHorizontalFrame(page, LAYOUT_FILL_X | LAYOUT_FILL_Y,
                                    0, 0, 0, 0, 0, 0, 0, 0)
        left = FXVerticalFrame(content, LAYOUT_FILL_X | LAYOUT_FILL_Y)
        right = FXVerticalFrame(content, LAYOUT_FILL_X | LAYOUT_FILL_Y)
        renderer = renderer_mod.FormRenderer(form, lang).bind_schema(schema_id, spec)
        for index, section in enumerate(schema.sections):
            column = left if index % 2 == 0 else right
            _trace("section %s.%s" % (schema_id, section.id))
            title = i18n.gui_safe(section.title_for(lang), section.id)
            group = FXGroupBox(column, title,
                               LAYOUT_FILL_X | LAYOUT_FILL_Y | FRAME_GROOVE)
            renderer.build_section(section, AFXVerticalAligner(group), spec)
            _trace("section done %s.%s" % (schema_id, section.id))
        self.renderers[schema_id] = renderer
        self.pages[schema_id] = page
        return page

    def show_scenario(self, index):
        """Switch the visible page and the note that describes it."""
        if not 0 <= index < len(self.simspec_form.scenario_ids):
            return
        self.switcher.setCurrent(index)
        entry = self.simspec_form.scenarios_entry_at(index)
        self.scenario_note.setText(_note(entry))

    # -- AFX contract -------------------------------------------------------
    def processUpdates(self):
        """Called by AFX before the form is accepted: copy widgets into specs.

        AFX requires ``None`` here (returning anything else is reported as
        "Expected 'processUpdates' to return None" and can abort CAE), and an
        exception raised here also escapes into the C++ dispatch, so failures
        are reported on the message area instead.
        """
        form = self.simspec_form
        try:
            _trace("processUpdates start")
            index = int(self.switcher.getCurrent())
            if 0 <= index < len(form.scenario_ids):
                form.active_index = index
            for schema_id, renderer in self.renderers.items():
                renderer.apply_to(form.specs[schema_id])
            form.build_on_ok = bool(self.build_check.getCheck())
            form.submit_on_ok = bool(self.submit_check.getCheck())
            form.write_spec()
            _trace("processUpdates done")
        except Exception as exc:
            form.last_error = str(exc)
            diag.trace_exc("processUpdates: ")
            message = "SimSpec: processUpdates failed: %s" % exc
            print(message)
            try:
                getAFXApp().getAFXMainWindow().writeToMessageArea(message + "\n")
            except Exception:
                pass


def _label(entry):
    name = (entry.get("name") or {}).get("en") or entry.get("id") or "scenario"
    return name.encode("ascii", "replace").decode("ascii")


def _note(entry):
    summary = (entry.get("summary") or {}).get("en") or ""
    note = "Scenario: %s" % _label(entry)
    if summary:
        note += " - " + summary.encode("ascii", "replace").decode("ascii")
    return note
