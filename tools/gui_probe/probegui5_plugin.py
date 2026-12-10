# -*- coding: utf-8 -*-
"""GUI probe: build the real SimSpec dialog inside the CAE GUI process.

Usage (no manual clicking needed)::

    mkdir %USERPROFILE%\\abaqus_plugins\\probegui5
    copy tools\\gui_probe\\probegui5_plugin.py %USERPROFILE%\\abaqus_plugins\\probegui5\\
    set SIMSPEC_PROBE_LOG=%TEMP%\\probe5.log
    D:\\SIMULIA\\Commands\\abq2024.bat cae

A healthy run ends with ``ALL OK`` in the log and CAE stays open.  The probe
imports the installed plug-in (``%USERPROFILE%\\abaqus_plugins\\simspec`` by
default), builds ``SimSpecForm``, opens its dialog, then switches every
scenario page.  Delete the ``probegui5`` directory afterwards: Abaqus would
keep loading it at every start.
"""
import faulthandler
import os
import sys
import traceback

LOG = os.environ.get("SIMSPEC_PROBE_LOG",
                     os.path.join(os.environ.get("TEMP", "."), "simspec_probe5.log"))
SRC = os.environ.get("SIMSPEC_PLUGIN_DIR",
                     os.path.join(os.environ.get("USERPROFILE", "."),
                                  "abaqus_plugins", "simspec"))
sys.path.insert(0, SRC)


def w(msg):
    try:
        handle = open(LOG, "a")
        try:
            handle.write(msg + "\n")
            handle.flush()
        finally:
            handle.close()
    except Exception:
        pass


try:
    stream = open(LOG, "a")
    faulthandler.enable(stream, all_threads=True)
except Exception:
    stream = None

w("start probe")
try:
    from abaqusGui import getAFXApp

    toolset = getAFXApp().getAFXMainWindow().getPluginToolset()
    w("toolset ok")
    from simspec_gui_form import SimSpecForm, scenario_entries

    entries = scenario_entries()
    w("scenario entries: %d" % len(entries))
    form = SimSpecForm(toolset)
    w("form constructed")
    dialog = form.getFirstDialog()
    w("dialog built")
    dialog.show()
    w("dialog shown")
    for index in range(len(entries)):
        dialog.show_scenario(index)
        w("page %d shown: %s" % (index, entries[index]["id"]))
    w("ALL OK")
except Exception:
    w("EXC:\n" + traceback.format_exc())
