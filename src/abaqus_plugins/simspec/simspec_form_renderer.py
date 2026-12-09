"""Schema-driven form rendering.

A schema section is turned into native AFX controls: one control is created per
field from the declared field type, so adding or reordering a field in the JSON
catalog never requires GUI code.  Values flow back into the spec dictionary
without any implicit conversion (widget getters already return typed values).
"""

from abaqusGui import *
from abaqusConstants import *

import os

import simspec_i18n as i18n

_COUNTER = [0]
_NCOLS = 14


def _trace(message):
    path = os.environ.get("SIMSPEC_TRACE")
    if not path:
        return
    try:
        with open(path, "a") as handle:
            handle.write(message + "\n")
    except Exception:
        pass


def _kw_name():
    _COUNTER[0] += 1
    return "simspec_kw_%d" % _COUNTER[0]


def _safe_gui(text, fallback, lang):
    """Widget text is ASCII-only when the GUI language is English."""
    if lang == "en":
        return i18n.gui_safe(text, fallback)
    return text


def _label(field, lang):
    text = _safe_gui(field.label(lang), field.get("id"), lang)
    unit = field.get("unit")
    if unit:
        text = "%s [%s]" % (text, unit)
    return text


class Control(object):
    """One field bound to one (or a few) native widgets."""

    def __init__(self, field, widget, getter, setter):
        self.field = field
        self.widget = widget
        self._getter = getter
        self._setter = setter

    def get(self):
        return self._getter()

    def set(self, value):
        if value is not None:
            self._setter(value)


def _text_control(form, parent, field, value, lang, keyword=None):
    kw = keyword if keyword is not None else AFXStringKeyword(form, _kw_name())
    # The keyword value is what the widget displays: prime it *before* creation,
    # otherwise the dialog opens with empty boxes (v0.6.3 user report).
    if value is not None:
        kw.setValue(str(value))
    widget = AFXTextField(parent, _NCOLS, _label(field, lang), kw, 0)
    if value is not None:
        widget.setText(str(value))
    return Control(field, widget, lambda: kw.getValue(), lambda v: widget.setText(str(v)))


def _number_control(form, parent, field, value, lang, is_int, keyword=None):
    if keyword is not None:
        kw = keyword
    else:
        kw = AFXIntKeyword(form, _kw_name()) if is_int else AFXFloatKeyword(form, _kw_name())
    flags = AFXTEXTFIELD_INTEGER if is_int else AFXTEXTFIELD_FLOAT
    if value is not None:
        kw.setValue(int(value) if is_int else float(value))
    widget = AFXTextField(parent, _NCOLS, _label(field, lang), kw, 0, flags)

    def get():
        raw = kw.getValue()
        if raw is None or raw == "":
            return None
        if is_int:
            return int(float(raw)) if isinstance(raw, str) else int(raw)
        return float(raw)

    if value is not None:
        widget.setText(str(value))
    return Control(field, widget, get, lambda v: widget.setText(str(v)))


def _bool_control(form, parent, field, value, lang, keyword=None):
    kw = keyword if keyword is not None else AFXIntKeyword(form, _kw_name())
    kw.setValue(1 if value else 0)
    widget = FXCheckButton(parent, _label(field, lang), kw, 0)
    widget.setCheck(1 if value else 0)
    return Control(field, widget, lambda: bool(kw.getValue()),
                   lambda v: widget.setCheck(1 if v else 0))


def choice_label(choice, lang):
    text = (choice.get("labelEn") if lang == "en" else choice.get("label")) \
        or choice.get("value")
    return _safe_gui(text, choice.get("value"), lang)


def label_for_value(choices, value, lang):
    for choice in choices:
        if choice.get("value") == value:
            return choice_label(choice, lang)
    return None


def value_for_label(choices, label, lang):
    for choice in choices:
        if choice_label(choice, lang) == label:
            return choice.get("value")
    return label


def _enum_control(form, parent, field, value, lang, keyword=None):
    kw = keyword if keyword is not None else AFXStringKeyword(form, _kw_name())
    choices = field.get("choices") or []
    nvis = max(3, min(len(choices), 8))
    if choices and value is not None:
        label = label_for_value(choices, value, lang)
        if label:
            kw.setValue(label)
    widget = AFXComboBox(parent, _NCOLS, nvis, _label(field, lang), kw, 0)
    for choice in choices:
        widget.appendItem(choice_label(choice, lang))
    index = 0
    for position, choice in enumerate(choices):
        if choice.get("value") == value:
            index = position
            break
    if choices:
        widget.setCurrentItem(index)

    def get():
        current = widget.getCurrentItem()
        if isinstance(current, int) and 0 <= current < len(choices):
            return choices[current].get("value")
        return None

    def set_(new_value):
        for position, choice in enumerate(choices):
            if choice.get("value") == new_value:
                widget.setCurrentItem(position)
                return

    return Control(field, widget, get, set_)


def _table_control(form, parent, field, value, lang):
    rows = value if isinstance(value, list) else []
    tip = (u"%s：%d 行（M1 只读预览，表格编辑在 M2 提供）"
           if lang != "en" else "%s: %d rows (read-only in M1, editing lands in M2)")
    widget = AFXNote(parent, tip % (_label(field, lang), len(rows)))
    for row in rows[:3]:
        if isinstance(row, list):
            cells = [("%g" % cell) if isinstance(cell, float) else str(cell) for cell in row]
            AFXNote(parent, "    " + " / ".join(cells))
    return Control(field, widget, lambda: list(rows), lambda v: None)


def create_control(form, parent, field, value, lang="zh", keyword=None):
    field_type = field.get("type")
    _trace("control %s type=%s" % (field.get("id"), field_type))
    if field_type == "text":
        return _text_control(form, parent, field, value, lang, keyword)
    if field_type == "int":
        return _number_control(form, parent, field, value, lang, True, keyword)
    if field_type == "float":
        return _number_control(form, parent, field, value, lang, False, keyword)
    if field_type == "bool":
        return _bool_control(form, parent, field, value, lang, keyword)
    if field_type == "enum":
        return _enum_control(form, parent, field, value, lang, keyword)
    if field_type == "table":
        return _table_control(form, parent, field, value, lang)
    raise ValueError("unsupported field type: %r" % (field_type,))


class FormRenderer(object):
    """Builds controls for schema sections and reads them back into a spec."""

    def __init__(self, form, lang="zh"):
        self.form = form
        self.lang = lang
        self.controls = {}

    def build_section(self, section, parent, spec):
        body = spec.get(section.id) or {}
        controls = []
        keywords = getattr(self.form, "field_keywords", {})
        for field in section.fields:
            _trace("build %s.%s" % (section.id, field.get("id")))
            controls.append(create_control(
                self.form, parent, field, body.get(field.get("id")), self.lang,
                keywords.get((section.id, field.get("id")))))
            _trace("done %s.%s" % (section.id, field.get("id")))
        self.controls[section.id] = controls
        return controls

    def apply_to(self, spec):
        """Copy widget values into ``spec`` (section bodies created on demand)."""
        for section_id, controls in self.controls.items():
            body = spec.setdefault(section_id, {})
            for control in controls:
                body[control.field.get("id")] = control.get()
        return spec

    def count(self):
        return sum(len(items) for items in self.controls.values())
