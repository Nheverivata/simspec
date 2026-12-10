"""L2/L3 material scaffold entries.

One menu item per non-L1 material model in the catalog.  The dialog is
read-only: it shows the tier, the parameter contract size and the number of
sign-off steps, and OK writes the Markdown scaffold (plus the UMAT skeleton for
the subroutine entry) into the output folder.

Widget text is English by default for the reason documented in
``simspec_gui_dialog``: Abaqus converts it through the Windows ANSI code page.
"""

import os
import textwrap

from abaqusGui import *

import simspec_i18n as i18n
import simspec_diag as diag
import simspec_scaffold

_HERE = os.path.dirname(os.path.abspath(__file__))


def _wrap(text, width=62):
    try:
        return "\n".join(textwrap.wrap(text, width))
    except Exception:
        return text


def _ascii(text, fallback):
    try:
        (text or "").encode("ascii")
        return text
    except UnicodeEncodeError:
        return fallback


class SimSpecScaffoldForm(AFXForm):
    def __init__(self, owner, model_id):
        AFXForm.__init__(self, owner)
        diag.trace("scaffold form: AFXForm ok %s" % model_id)
        self.model_id = model_id

    def activate(self, *args, **kwargs):
        diag.trace("scaffold form: activate %s" % self.model_id)
        return AFXForm.activate(self, *args, **kwargs)

    def getFirstDialog(self):
        diag.trace("scaffold form: getFirstDialog %s" % self.model_id)
        return SimSpecScaffoldDialog(self)

    def getCommandString(self):
        # Written as a string because the dialog's OK runs it in the kernel.
        return ("import sys; sys.path.insert(0, %r); import simspec_kernel_cmd; "
                "simspec_kernel_cmd.scaffold(%r)" % (_HERE, self.model_id))


class SimSpecScaffoldDialog(AFXDataDialog):
    def __init__(self, form):
        AFXDataDialog.__init__(self, form, "SimSpec - Material scaffold",
                               self.OK | self.CANCEL)
        built = simspec_scaffold.build_scaffold(form.model_id)
        entry = simspec_scaffold.get_model(form.model_id)
        en_name = _ascii(entry["name"].get("en"), entry["id"])
        AFXNote(self, "Model: %s  (tier %s)" % (en_name, built["tier"]))
        summary_zh = (entry.get("summary") or {}).get("zh") or ""
        summary_en = (entry.get("summary") or {}).get("en") or ""
        AFXNote(self, _wrap(_ascii(summary_zh, summary_en)))
        parameters = entry.get("parameters") or []
        required = len([p for p in parameters if p.get("required", True)])
        AFXNote(self, "Parameters: %d (%d required)"
                % (len(parameters), required))
        steps = len((entry.get("confirmation") or {}).get("zh") or [])
        AFXNote(self, "Manual confirmation steps: %d" % steps)
        if "for" in built["files"]:
            AFXNote(self, "OK writes material_%s.md and umat_stub.for to the output "
                          "folder." % form.model_id)
        else:
            AFXNote(self, "OK writes material_%s.md to the output folder."
                    % form.model_id)
