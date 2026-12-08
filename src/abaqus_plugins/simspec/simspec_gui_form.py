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

    def getFirstDialog(self):
        self.dialog = SimSpecDialog(self)
        return self.dialog

    def write_spec(self):
        """Persist the current spec so the kernel command can pick it up."""
        outdir = simspec_config.output_dir()
        self.spec_path = simspec_output.write_spec(
            self.spec, os.path.join(outdir, "spec.json"))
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
