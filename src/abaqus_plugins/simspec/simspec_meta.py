"""SimSpec plug-in metadata.

Keep this module dependency-free so it can be imported by the GUI process,
the Abaqus kernel process, and plain ``abaqus python`` self-tests.
"""

NAME = "SimSpec"
VERSION = "0.11.1"
AUTHOR = "DSHdesign"
PLUGIN_ID = "simspec"

#: Human readable product title, resolved through :mod:`simspec_i18n`.
TITLE_KEY = "SimSpec — 仿真规格助手"


def plugin_dir():
    """Absolute path of the directory that contains this file."""
    import os

    return os.path.dirname(os.path.abspath(__file__))
