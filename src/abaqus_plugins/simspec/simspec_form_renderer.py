"""Schema-driven form rendering.

A schema section is turned into native AFX controls: one control is created per
field from the declared field type, so adding or reordering a field in the JSON
catalog never requires GUI code.  Values flow back into the spec dictionary
without any implicit conversion (widget getters already return typed values).
"""

from abaqusGui import *
from abaqusConstants import *

_COUNTER = [0]
_NCOLS = 14


def _kw_name():
    _COUNTER[0] += 1
    return "simspec_kw_%d" % _COUNTER[0]


def _label(field, lang):
    text = field.label(lang)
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


def _text_control(form, parent, field, value, lang):
    kw = AFXStringKeyword(form, _kw_name())
    widget = AFXTextField(parent, _NCOLS, _label(field, lang), kw, 0)
    if value is not None:
        widget.setText(str(value))
    return Control(field, widget, lambda: kw.getValue(), lambda v: widget.setText(str(v)))


def _number_control(form, parent, field, value, lang, is_int):
    kw = AFXIntKeyword(form, _kw_name()) if is_int else AFXFloatKeyword(form, _kw_name())
    flags = AFXTEXTFIELD_INTEGER if is_int else AFXTEXTFIELD_FLOAT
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


def _bool_control(form, parent, field, value, lang):
    kw = AFXIntKeyword(form, _kw_name())
    kw.setValue(1 if value else 0)
    widget = FXCheckButton(parent, _label(field, lang), kw, 0)
    widget.setCheck(1 if value else 0)
    return Control(field, widget, lambda: bool(kw.getValue()),
                   lambda v: widget.setCheck(1 if v else 0))


def choice_label(choice, lang):
    return (choice.get("labelEn") if lang == "en" else choice.get("label")) \
        or choice.get("value")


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


def _enum_control(form, parent, field, value, lang):
    kw = AFXStringKeyword(form, _kw_name())
    choices = field.get("choices") or []
    nvis = max(3, min(len(choices), 8))
    widget = AFXComboBox(parent, _NCOLS, nvis, _label(field, lang), kw, 0)
    for choice in choices:
        widget.appendItem(choice_label(choice, lang))
    initial = label_for_value(choices, value, lang)
    if initial is not None:
        widget.setCurrentItem(initial)
    return Control(field, widget,
                   lambda: value_for_label(choices, widget.getCurrentItem(), lang),
                   lambda v: widget.setCurrentItem(label_for_value(choices, v, lang)))


def _table_control(form, parent, field, value, lang):
    rows = value if isinstance(value, list) else []
    tip = (u"%s：%d 行（M1 只读预览，表格编辑在 M2 提供）"
           if lang != "en" else "%s: %d rows (read-only in M1, editing lands in M2)")
    widget = AFXNote(parent, tip % (field.label(lang), len(rows)))
    for row in rows[:3]:
        if isinstance(row, list):
            cells = [("%g" % cell) if isinstance(cell, float) else str(cell) for cell in row]
            AFXNote(parent, "    " + " / ".join(cells))
    return Control(field, widget, lambda: list(rows), lambda v: None)


def create_control(form, parent, field, value, lang="zh"):
    field_type = field.get("type")
    if field_type == "text":
        return _text_control(form, parent, field, value, lang)
    if field_type == "int":
        return _number_control(form, parent, field, value, lang, True)
    if field_type == "float":
        return _number_control(form, parent, field, value, lang, False)
    if field_type == "bool":
        return _bool_control(form, parent, field, value, lang)
    if field_type == "enum":
        return _enum_control(form, parent, field, value, lang)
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
        controls = [create_control(self.form, parent, field,
                                   body.get(field.get("id")), self.lang)
                    for field in section.fields]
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
