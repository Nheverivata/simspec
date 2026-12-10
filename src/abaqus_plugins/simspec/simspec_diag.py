# -*- coding: utf-8 -*-
"""Crash tracing for the GUI process.

Abaqus/CAE aborts the whole GUI on a bad widget and the console often shows
nothing useful.  ``enable()`` starts ``faulthandler`` (Python stack of the
crashing thread) and opens an append-only log, so the next real-machine crash
leaves a file that says how far the dialog got.

The log lives next to the user data (``<data root>/trace.log``) and is ASCII
only: the CAE console cannot encode Chinese.
"""

import io
import os
import sys
import traceback

try:
    import faulthandler
except ImportError:  # pragma: no cover - Python 2 style interpreters
    faulthandler = None

import simspec_config as config


_PATH = None
_ENABLED = False


def trace_path():
    return os.path.join(config.app_dir(), "trace.log")


def _open_log():
    global _PATH
    path = trace_path()
    try:
        if not os.path.isdir(os.path.dirname(path)):
            os.makedirs(os.path.dirname(path))
    except Exception:
        pass
    _PATH = path
    return path


def enable():
    """Enable always-on tracing (idempotent)."""
    global _ENABLED
    if _ENABLED:
        return trace_path()
    try:
        path = _open_log()
        stream = io.open(path, "a", encoding="ascii", errors="replace")
        if faulthandler is not None:
            faulthandler.enable(stream, all_threads=True)
        _ENABLED = True
        trace("trace enabled pid=%s python=%s" % (os.getpid(), sys.version.split()[0]))
    except Exception:
        _ENABLED = False
    return trace_path()


def trace(message):
    """Append one ASCII marker line; never raises."""
    if not _ENABLED:
        return
    try:
        with io.open(_PATH or trace_path(), "a", encoding="ascii", errors="replace") as handle:
            handle.write("%s\n" % message)
            handle.flush()
    except Exception:
        pass


def trace_exc(prefix=""):
    for line in traceback.format_exc().splitlines():
        trace((prefix + line)[:400])


def write_status(message):
    """Best-effort console + message area line (ASCII only)."""
    text = str(message).encode("ascii", "replace").decode("ascii")
    try:
        print(text)
    except Exception:
        pass
    try:
        from abaqusGui import getAFXApp
        getAFXApp().getAFXMainWindow().writeToMessageArea(text + "\n")
    except Exception:
        pass
