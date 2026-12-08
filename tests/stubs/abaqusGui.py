"""Minimal stand-in for the real ``abaqusGui`` module.

Used by ``tests/test_registration_stub.py`` so the plug-in entry point can be
exercised without launching CAE. Names and signatures mirror the subset used by
the official 2024 examples (see ``docs/ARCH.md`` §1).
"""

LAYOUT_FILL_X = 0x0001
LAYOUT_FILL_Y = 0x0002
FRAME_GROOVE = 0x0004

CALLS = []


class _Widget(object):
    def __init__(self, parent=None, *args, **kwargs):
        self.parent = parent
        self.args = args
        self.kwargs = kwargs


class FXLabel(_Widget):
    pass


class FXGroupBox(_Widget):
    pass


class FXHorizontalFrame(_Widget):
    pass


class AFXNote(_Widget):
    pass


class AFXDataDialog(object):
    OK = 0x01
    CANCEL = 0x02
    APPLY = 0x04

    def __init__(self, form, title, flags=0):
        self.form = form
        self.title = title
        self.flags = flags


class AFXForm(object):
    def __init__(self, owner=None):
        self.owner = owner

    def getFirstDialog(self):
        raise NotImplementedError


class _Toolset(object):
    def registerGuiMenuButton(self, **kwargs):
        CALLS.append(kwargs)
        return True


class _MainWindow(object):
    def getPluginToolset(self):
        return _Toolset()


class _App(object):
    def getAFXMainWindow(self):
        return _MainWindow()


def getAFXApp():
    return _App()
