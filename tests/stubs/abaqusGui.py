"""Minimal stand-in for the real ``abaqusGui`` module.

Used by the headless tests (``test_registration_stub.py``, ``test_form_renderer.py``)
so GUI-facing code can be exercised without launching CAE. Names and signatures
mirror the subset used by the official 2024 examples (see ``docs/ARCH.md`` §1).
"""

LAYOUT_FILL_X = 0x0001
LAYOUT_FILL_Y = 0x0002
FRAME_GROOVE = 0x0004
TRUE = 1
FALSE = 0
SEL_COMMAND = 0
MKUINT = lambda message, ident=0: (message, ident)
SELID = lambda code: code[1]
SELTYPE = lambda code: code[0]

CALLS = []


class _Widget(object):
    def __init__(self, parent=None, *args, **kwargs):
        self.parent = parent
        self.args = args
        self.kwargs = kwargs


def FXMAPFUNC(obj, sel, ident, func):
    """Stand-in: the real macro installs a message-table entry on ``obj``."""
    entries = getattr(obj, "_fxmapfuncs", None)
    if entries is None:
        entries = []
        obj._fxmapfuncs = entries
    entries.append((sel, ident, func))
    return True


class FXSwitcher(_Widget):
    """Pages stack; ``setCurrent`` chooses the visible one."""

    def __init__(self, parent=None, *args, **kwargs):
        _Widget.__init__(self, parent)
        self.pages = []
        self._current = 0

    def setCurrent(self, index):
        self._current = int(index)

    def getCurrent(self):
        return self._current


class FXTabBook(FXSwitcher):
    """Tabbed page stack; ``FXTabItem`` adds the tab above each page."""

    def __init__(self, parent=None, *args, **kwargs):
        FXSwitcher.__init__(self, parent)
        self.tabs = []


class FXTabItem(_Widget):
    def __init__(self, parent, text=""):
        _Widget.__init__(self, parent)
        self.text = text
        parent.tabs.append(text)


class AFXTable(_Widget):
    """Editable grid mirroring the Qt table: rows of text, indexed from zero."""

    def __init__(self, parent, *args, **kwargs):
        _Widget.__init__(self, parent)
        self.nrows = 0
        self.ncols = 0
        self.cells = {}
        self.column_texts = {}

    def setTableSize(self, nrows, ncols):
        self.nrows = int(nrows)
        self.ncols = int(ncols)
        return True

    def setItemText(self, row, column, text):
        self.cells[(int(row), int(column))] = text

    def getItemText(self, row, column):
        return self.cells.get((int(row), int(column)), "")

    def setColumnText(self, column, text):
        self.column_texts[int(column)] = text

    def setColumnWidth(self, column, width):
        return True


class AFXGuiCommand(object):
    """Stand-in for ``AFXGuiCommand``: a kernel function plus its keywords."""

    def __init__(self, form, name, module):
        self.form = form
        self.name = name
        self.module = module
        self.keywords = []

    def getCommandString(self):
        return "%s.%s()" % (self.module, self.name)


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
    def __init__(self, parent=None, text="", *args, **kwargs):
        _Widget.__init__(self, parent)
        self.text = text

    def setText(self, text):
        self.text = text

    def getText(self):
        return self.text


class _Keyword(object):
    """Stand-in for AFX keyword targets (``AFXStringKeyword`` & friends)."""

    def __init__(self, owner, name, required=True, *args, **kwargs):
        self.owner = owner
        self.name = name
        self.required = required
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
        # The real widget displays its keyword value; mirror that so tests catch
        # "dialog opens empty" regressions (v0.6.4 priming fix).
        if self.tgt is not None and hasattr(self.tgt, "getValue"):
            value = self.tgt.getValue()
            if value is not None and value != "":
                return str(value)
        return self._text


class AFXComboBox(_Widget):
    """Mirror of the real widget: items are addressed by integer index."""

    def __init__(self, parent, ncols, nvis, labelText, tgt, sel=0, *args, **kwargs):
        _Widget.__init__(self, parent)
        self.ncols = ncols
        self.nvis = nvis
        self.labelText = labelText
        self.tgt = tgt
        self.items = []
        self._index = 0
        self.target = None
        self.selector = 0

    def setTarget(self, target):
        self.target = target

    def setSelector(self, selector):
        self.selector = selector

    def appendItem(self, text):
        self.items.append(text)

    def getItemText(self, index):
        if 0 <= int(index) < len(self.items):
            return self.items[int(index)]
        return ""

    def getCurrentItem(self):
        return self._index

    def getCurrentIndex(self):
        return self._index

    def setCurrentItem(self, index):
        if isinstance(index, str):
            index = self.items.index(index) if index in self.items else 0
        self._index = int(index)
        if self.tgt is not None and hasattr(self.tgt, "setValue"):
            self.tgt.setValue(self.getItemText(self._index))

    def setCurrentIndex(self, index):
        self.setCurrentItem(index)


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


class FXButton(_Widget):
    def __init__(self, parent=None, text="", target=None, selector=0, *args, **kwargs):
        _Widget.__init__(self, parent)
        self.text = text
        self.target = target
        self.selector = selector


class AFXDataDialog(object):
    OK = 0x01
    CANCEL = 0x02
    APPLY = 0x04
    DISMISS = 0x08
    ID_LAST = 100

    def __init__(self, form, title, flags=0):
        self.form = form
        self.title = title
        self.flags = flags
        self.action_buttons = []

    def appendActionButton(self, *args):
        text = args[0] if args and isinstance(args[0], str) else ""
        target = args[1] if len(args) > 1 else None
        selector = args[2] if len(args) > 2 else 0
        button = FXButton(self, text, target, selector)
        self.action_buttons.append(button)
        return button


class AFXForm(object):
    ID_LAST = 13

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
