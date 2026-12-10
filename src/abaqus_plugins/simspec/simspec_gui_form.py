"""AFX form for the SimSpec plug-in.

The form owns the spec dictionary and the schema; the dialog only renders it.
On OK the dialog writes ``spec.json`` and the form returns the kernel command
that generates the reviewable package next to it.
"""

import os

from abaqusGui import *  # noqa: F401,F403  (AFXForm)

import simspec_config
import simspec_meta
import simspec_output
import simspec_schema
import simspec_spec
from simspec_gui_dialog import SimSpecDialog

DEFAULT_SCHEMA = "tensile_uniaxial"

#: Field type id -> AFX keyword class. Booleans ride on an integer keyword.
_KEYWORD_TYPES = {"int": AFXIntKeyword, "bool": AFXIntKeyword, "float": AFXFloatKeyword}


def _new_keyword(command, section_id, field):
    # AFX keywords belong to an AFXGuiCommand (official examples do the same);
    # keywords created on the form itself make the C++ constructor return NULL.
    name = ("%s_%s" % (section_id, field.id)).replace("-", "_")
    factory = _KEYWORD_TYPES.get(field.type_id, AFXStringKeyword)
    return factory(command, name, TRUE)


class SimSpecForm(AFXForm):
    """Entry form created once per CAE session by ``simspec_plugin``."""

    def __init__(self, owner, schema_id=DEFAULT_SCHEMA):
        AFXForm.__init__(self, owner)
        self.schema = simspec_schema.load_schema(schema_id)
        self.spec = simspec_spec.default_spec(self.schema)
        self.spec_path = None
        self.dialog = None
        self.build_on_ok = False
        self.submit_on_ok = False
        # AFX command that owns the field keywords; the command string is
        # overridden below, so AFX must not collect keywords into it.
        self.cmd = AFXGuiCommand(self, "run", "simspec_kernel_cmd")
        self.field_keywords = {}
        self._create_keywords()

    def _create_keywords(self):
        """Create every AFX keyword up-front, before any dialog is built.

        AFX keywords must be created on an ``AFXGuiCommand``; asking the C++
        side for a new one on the form (or while a dialog is being built)
        returns NULL without an exception on this build.
        """
        for section in self.schema.sections:
            for field in section.fields:
                if field.type_id == "table":
                    continue  # tables are read-only previews for now
                self.field_keywords[(section.id, field.id)] = _new_keyword(
                    self.cmd, section.id, field)

    def getFirstDialog(self):
        self.dialog = SimSpecDialog(self)
        return self.dialog

    def write_spec(self):
        """Persist the current spec so the kernel command can pick it up.

        Each job gets its own folder under the data root, so the artefacts, the
        input deck and the solver files of one run stay together.
        """
        job = self.spec.get("job") or {}
        folder = simspec_output.job_folder(
            simspec_config.output_dir(), job.get("name"))
        self.spec_path = simspec_output.write_spec(
            self.spec, os.path.join(folder, "spec.json"))
        return self.spec_path

    def getCommandString(self):
        """Kernel command executed after OK (pure Python, no GUI imports)."""
        if not self.spec_path:
            return "pass"
        return ("import sys; sys.path.insert(0, %r); "
                "import simspec_kernel_cmd; "
                "simspec_kernel_cmd.run(%r, build=%r, submit=%r)"
                % (simspec_meta.plugin_dir(), self.spec_path,
                   self.build_on_ok, self.submit_on_ok))
