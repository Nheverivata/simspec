# -*- coding: utf-8 -*-
"""GUI probe: build and show the catalog search dialog inside the real CAE GUI.

Usage (no manual clicking needed)::

    mkdir %USERPROFILE%\\abaqus_plugins\\probegui6
    copy tools\\gui_probe\\probegui6_plugin.py %USERPROFILE%\\abaqus_plugins\\probegui6\\
    set SIMSPEC_PROBE_LOG=%TEMP%\\probe6.log
    set SIMSPEC_PLUGIN_DIR=<repo>\\src\\abaqus_plugins\\simspec
    D:\\SIMULIA\\Commands\\abq2024.bat cae

A healthy run ends with ``ALL OK`` in the log and CAE stays open.  Delete the
``probegui6`` directory afterwards: Abaqus would keep loading it at every start.
"""
import faulthandler
import os
import sys
import traceback

LOG = os.environ.get("SIMSPEC_PROBE_LOG",
                     os.path.join(os.environ.get("TEMP", "."), "simspec_probe6.log"))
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

w("start search probe")
try:
    from abaqusGui import getAFXApp

    toolset = getAFXApp().getAFXMainWindow().getPluginToolset()
    w("toolset ok")
    from simspec_gui_search import SimSpecSearchForm

    form = SimSpecSearchForm(toolset)
    w("search form constructed")
    dialog = form.getFirstDialog()
    w("search dialog built")
    dialog.show()
    w("search dialog shown")
    form.query_kw.setValue("ogden")
    dialog.refresh()
    w("refresh results=%d ids=%s" % (len(dialog.results),
                                     ",".join(item["id"] for item in dialog.results)))
    dialog.onSearch(None, 0, None)
    w("search handler ok")
    w("ALL OK")
except Exception:
    w("EXC:\n" + traceback.format_exc())
