# -*- coding: utf-8 -*-
"""Diagnostic dialog: build the risky widget stack step by step, with tracing.

Use it when the real dialog aborts CAE without a message: every step appends a
line to ``<data root>/trace.log`` and python's faulthandler dumps the crashing
stack.  Steps:

1. plain dialog + note
2. two scenario tabs with the full schema-driven page (same renderer as the
   real dialog, same keyword objects)

Nothing is written to disk and the kernel command is ``pass``.
"""

from abaqusGui import *

try:  # FXTabBook is missing/NULL on some builds; FXSwitcher is enough.
    from abaqusGui import FXSwitcher
except ImportError:  # pragma: no cover - very old Abaqus
    FXSwitcher = FXVerticalFrame

import simspec_diag as diag
import simspec_form_renderer as renderer_mod
import simspec_i18n as i18n
import simspec_gui_form as form_mod


class SimSpecDiagForm(AFXForm):
    def __init__(self, owner):
        AFXForm.__init__(self, owner)
        diag.trace("diag form: AFXForm ok")
        self.dialog = None
        self.main = None

    def activate(self, *args, **kwargs):
        diag.trace("diag form: activate called")
        return AFXForm.activate(self, *args, **kwargs)

    def getFirstDialog(self):
        diag.trace("diag form: getFirstDialog")
        self.main = form_mod.SimSpecForm(self.owner)
        diag.trace("diag form: main form ok")
        self.dialog = SimSpecDiagDialog(self)
        return self.dialog

    def processUpdates(self):
        diag.trace("diag form: processUpdates")
        return None

    def getCommandString(self):
        return "pass"


class SimSpecDiagDialog(AFXDataDialog):
    def __init__(self, form):
        AFXDataDialog.__init__(self, form, "SimSpec - Diagnostic", self.OK)
        diag.trace("diag dialog: base ok")
        AFXNote(self, "Diagnostic build. Tracing is written to the SimSpec data folder (trace.log).")
        AFXNote(self, "If CAE aborts, send trace.log; it names the last completed step.")
        diag.trace("diag dialog: notes ok")

        main = form.main
        book = FXSwitcher(self, LAYOUT_FILL_X | LAYOUT_FILL_Y)
        diag.trace("diag dialog: switcher ok")
        for index in range(len(main.scenario_ids)):
            schema_id = main.scenario_ids[index]
            diag.trace("diag dialog: page %d %s" % (index, schema_id))
            page = FXVerticalFrame(book, LAYOUT_FILL_X | LAYOUT_FILL_Y)
            self._build_page(page, main, schema_id)
            diag.trace("diag dialog: page done %s" % schema_id)

        AFXNote(self, "All steps completed. OK to close.")
        diag.trace("diag dialog: done")

    def _build_page(self, page, main, schema_id):
        schema = main.schemas[schema_id]
        spec = main.specs[schema_id]
        content = FXHorizontalFrame(page, LAYOUT_FILL_X | LAYOUT_FILL_Y,
                                    0, 0, 0, 0, 0, 0, 0, 0)
        left = FXVerticalFrame(content, LAYOUT_FILL_X | LAYOUT_FILL_Y)
        right = FXVerticalFrame(content, LAYOUT_FILL_X | LAYOUT_FILL_Y)
        renderer = renderer_mod.FormRenderer(main, "en").bind_schema(schema_id, spec)
        for index, section in enumerate(schema.sections):
            column = left if index % 2 == 0 else right
            diag.trace("diag page: section %s.%s" % (schema_id, section.id))
            group = FXGroupBox(column, i18n.gui_safe(section.title_for("en"), section.id),
                               LAYOUT_FILL_X | LAYOUT_FILL_Y | FRAME_GROOVE)
            renderer.build_section(section, AFXVerticalAligner(group), spec)
        diag.trace("diag page: done %s" % schema_id)


class SimSpecMinForm(AFXForm):
    """Smallest possible form: exercises AFXForm activation + AFXDataDialog only."""

    def __init__(self, owner):
        AFXForm.__init__(self, owner)
        diag.trace("min form: AFXForm ok")
        self.dialog = None

    def activate(self, *args, **kwargs):
        diag.trace("min form: activate called")
        return AFXForm.activate(self, *args, **kwargs)

    def getFirstDialog(self):
        diag.trace("min form: getFirstDialog")
        self.dialog = SimSpecMinDialog(self)
        return self.dialog

    def processUpdates(self):
        diag.trace("min form: processUpdates")
        return None

    def getCommandString(self):
        return "pass"


class SimSpecMinDialog(AFXDataDialog):
    def __init__(self, form):
        AFXDataDialog.__init__(self, form, "SimSpec - Min", self.OK)
        diag.trace("min dialog: base ok")
        AFXNote(self, "Minimal dialog: notes and OK only.")
        diag.trace("min dialog: note ok")
        AFXNote(self, "No tabs, no renderer, no keyword widgets.")
        diag.trace("min dialog: done")
