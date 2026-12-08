"""AFX form for the SimSpec plug-in (M0 skeleton).

An ``AFXForm`` owns validation and command dispatch; the dialog only renders.
In M0 there is nothing to send to the kernel, so ``getCommandString`` returns a
harmless no-op statement.
"""

from abaqusGui import *  # noqa: F401,F403  (AFXForm)

from simspec_gui_dialog import SimSpecDialog


class SimSpecForm(AFXForm):
    """Entry form created once per CAE session by ``simspec_plugin``."""

    def __init__(self, owner):
        AFXForm.__init__(self, owner)

    def getFirstDialog(self):
        return SimSpecDialog(self)

    def getCommandString(self):
        # M0: nothing to build yet. A no-op keeps the OK button harmless.
        return "pass"
