"""Minimal stand-in for the real ``abaqusGui`` module.

Used by the headless tests (``test_registration_stub.py``, ``test_form_renderer.py``)
so GUI-facing code can be exercised without launching CAE. Names and signatures
mirror the subset used by the official 2024 examples (see ``docs/ARCH.md`` §1).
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
    def __init__(self, parent=None, text="", *args, **kwargs):
        _Widget.__init__(self, parent)
        self.text = text

    def setText(self, text):
        self.text = text

    def getText(self):
        return self.text


class FXGroupBox(_Widget):
    pass


class FXHorizontalFrame(_Widget):
    pass


class FXVerticalFrame(_Widget):
    pass


class AFXVerticalAligner(_Widget):
    pass


class AFXNote(_Widget):
    pass


class _Keyword(object):
    """Stand-in for AFX keyword targets (``AFXStringKeyword`` & friends)."""

    def __init__(self, owner, name, *args, **kwargs):
        self.owner = owner
        self.name = name
        self._value = None

    def getValue(self):
        return self._value

    def setValue(self, value):
        self._value = value


class AFXStringKeyword(_Keyword):
    pass


class AFXIntKeyword(_Keyword):
    pass


class AFXFloatKeyword(_Keyword):
    pass


class AFXTextField(_Widget):
    def __init__(self, parent, ncols, labelText, tgt, sel=0, opts=0, *args, **kwargs):
        _Widget.__init__(self, parent)
        self.ncols = ncols
        self.labelText = labelText
        self.tgt = tgt
        self.sel = sel
        self.opts = opts
        self._text = ""

    def setText(self, text):
        self._text = text
        if self.tgt is not None and hasattr(self.tgt, "setValue"):
            self.tgt.setValue(text)

    def getText(self):
        return self._text


class AFXComboBox(_Widget):
    def __init__(self, parent, ncols, nvis, labelText, tgt, sel=0, *args, **kwargs):
        _Widget.__init__(self, parent)
        self.ncols = ncols
        self.nvis = nvis
        self.labelText = labelText
        self.tgt = tgt
        self.items = []
        self._index = 0

    def appendItem(self, text):
        self.items.append(text)

    def getCurrentItem(self):
        return self.items[self._index] if self.items else ""

    def setCurrentItem(self, text):
        if text in self.items:
            self._index = self.items.index(text)
        if self.tgt is not None and hasattr(self.tgt, "setValue"):
            self.tgt.setValue(self.getCurrentItem())

    def getCurrentIndex(self):
        return self._index

    def setCurrentIndex(self, index):
        self._index = index
        if self.tgt is not None and hasattr(self.tgt, "setValue"):
            self.tgt.setValue(self.getCurrentItem())


class FXCheckButton(_Widget):
    def __init__(self, parent, text, tgt=None, sel=0, *args, **kwargs):
        _Widget.__init__(self, parent)
        self.text = text
        self.tgt = tgt
        self.sel = sel
        self._checked = 0

    def setCheck(self, flag):
        self._checked = 1 if flag else 0
        if self.tgt is not None and hasattr(self.tgt, "setValue"):
            self.tgt.setValue(self._checked)

    def getCheck(self):
        return self._checked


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
