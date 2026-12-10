"""SimSpec plug-in metadata.

Keep this module dependency-free so it can be imported by the GUI process,
the Abaqus kernel process, and plain ``abaqus python`` self-tests.
"""

NAME = "SimSpec"
VERSION = "0.11.4"
AUTHOR = "DSHdesign"
PLUGIN_ID = "simspec"

#: Human readable product title, resolved through :mod:`simspec_i18n`.
TITLE_KEY = "SimSpec 鈥?浠跨湡瑙勬牸鍔╂墜"


def plugin_dir():
    """Absolute path of the directory that contains this file."""
    import os

    return os.path.dirname(os.path.abspath(__file__))
