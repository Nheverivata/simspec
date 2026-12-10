"""AFX form for the SimSpec plug-in.

One form owns every executable scenario from the catalog: the dialog shows a
scenario dropdown and one switcher page per scenario, and the form keeps one
schema, one spec and one keyword set per page.  On OK the dialog writes the
active page's ``spec.json`` and the form returns the kernel command that
generates the reviewable package next to it.

Keywords are created once, at form construction: AFX keywords belong to an
``AFXGuiCommand`` and asking the C++ side for a new keyword while a dialog is
being built returns NULL without an exception on this build.
"""

import os

from abaqusGui import *  # noqa: F401,F403  (AFXForm, FXMAPFUNC, keywords)

import simspec_catalog
import simspec_config
import simspec_meta
import simspec_output
import simspec_schema
import simspec_spec
from simspec_gui_dialog import SimSpecDialog

DEFAULT_SCHEMA = "tensile_uniaxial"

#: Display order of scenario pages, by schema id prefix (catalog ``family`` is
#: the analysis class, not a display grouping).
_SCHEMA_ORDER = ("tensile", "compression", "bending")

#: Field type id -> AFX keyword class. Booleans ride on an integer keyword.
_KEYWORD_TYPES = {"int": AFXIntKeyword, "bool": AFXIntKeyword, "float": AFXFloatKeyword}


def _new_keyword(command, name, field):
    factory = _KEYWORD_TYPES.get(field.type_id, AFXStringKeyword)
    return factory(command, name, TRUE)


def _order_key(entry):
    schema_id = entry.get("schema") or ""
    for index, prefix in enumerate(_SCHEMA_ORDER):
        if schema_id.startswith(prefix):
            return (index, entry.get("id") or "")
    return (len(_SCHEMA_ORDER), entry.get("id") or "")


def scenario_entries():
    """Executable scenarios from the catalog, in display order."""
    try:
        entries = [entry for entry in simspec_catalog.entries("scenarios")
                   if entry.get("executable") and entry.get("schema")]
    except Exception:
        entries = []
    entries.sort(key=_order_key)
    unique = []
    seen = set()
    for entry in entries:
        if entry["schema"] not in seen:
            seen.add(entry["schema"])
            unique.append(entry)
    return unique


def _scenario_label(entry):
    """Dropdown labels are widget text and therefore stay ASCII."""
    name = (entry.get("name") or {}).get("en") or entry.get("id") or "scenario"
    return name.encode("ascii", "replace").decode("ascii")


def _scenario_note(entry):
    summary = (entry.get("summary") or {}).get("en") or ""
    note = "Scenario: %s" % _scenario_label(entry)
    if summary:
        note += " - " + summary.encode("ascii", "replace").decode("ascii")
    return note


class SimSpecForm(AFXForm):
    """Entry form created once per CAE session by ``simspec_plugin``."""

    [ID_SCENARIO] = list(range(AFXForm.ID_LAST, AFXForm.ID_LAST + 1))

    def __init__(self, owner, schema_id=None):
        AFXForm.__init__(self, owner)
        FXMAPFUNC(self, SEL_COMMAND, self.ID_SCENARIO, SimSpecForm.onScenarioChanged)
        self.dialog = None
        self.spec_path = None
        self.build_on_ok = False
        self.submit_on_ok = False
        self.scenario_entries = scenario_entries()
        self.scenario_ids = [entry["schema"] for entry in self.scenario_entries]
        if not self.scenario_ids:
            self.scenario_entries = [{"id": DEFAULT_SCHEMA, "schema": DEFAULT_SCHEMA,
                                      "name": {"en": DEFAULT_SCHEMA},
                                      "summary": {"en": ""}}]
            self.scenario_ids = [DEFAULT_SCHEMA]
        self.active_index = 0
        if schema_id and schema_id in self.scenario_ids:
            self.active_index = self.scenario_ids.index(schema_id)
        self.schemas = {}
        self.specs = {}
        self.keywords = {}
        self._create_commands()

    # -- keyword set-up -----------------------------------------------------
    def _create_commands(self):
        self.cmd = AFXGuiCommand(self, "run", "simspec_kernel_cmd")
        counter = [0]
        for schema_id in self.scenario_ids:
            schema = simspec_schema.load_schema(schema_id)
            self.schemas[schema_id] = schema
            self.specs[schema_id] = simspec_spec.default_spec(schema)
            keywords = {}
            for section in schema.sections:
                for field in section.fields:
                    if field.type_id == "table":
                        continue  # tables live entirely in their AFXTable widget
                    counter[0] += 1
                    keywords[(section.id, field.id)] = _new_keyword(
                        self.cmd, "kw_%d" % counter[0], field)
            self.keywords[schema_id] = keywords

    # -- active scenario ----------------------------------------------------
    @property
    def schema(self):
        return self.schemas[self.scenario_ids[self.active_index]]

    @property
    def spec(self):
        return self.specs[self.scenario_ids[self.active_index]]

    def scenarios_entry_at(self, index):
        """Catalog entry behind page ``index`` (dialog labels/notes)."""
        if not 0 <= index < len(self.scenario_entries):
            index = 0
        return self.scenario_entries[index]

    def set_scenario(self, index):
        if not 0 <= index < len(self.scenario_ids):
            return None
        self.active_index = index
        if self.dialog is not None:
            self.dialog.show_scenario(index)
        return self.scenario_ids[index]

    def onScenarioChanged(self, sender, sel, ptr):
        if self.dialog is None:
            return 0
        current = self.dialog.combo.getCurrentItem()
        if isinstance(current, str):
            try:
                current = int(current)
            except ValueError:
                return 0
        self.set_scenario(current)
        return 1

    # -- AFX contract -------------------------------------------------------
    def getFirstDialog(self):
        self.dialog = SimSpecDialog(self)
        return self.dialog

    def write_spec(self):
        """Persist the active page's spec so the kernel command can read it.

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
