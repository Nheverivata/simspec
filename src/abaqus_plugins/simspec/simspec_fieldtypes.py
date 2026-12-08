"""Field type registry for schema-driven forms and spec validation.

Every type is a stateless singleton registered in :data:`FIELD_TYPES`:

* :class:`TextType`  -- UTF-8 string
* :class:`IntType`   -- integer
* :class:`FloatType` -- finite real number
* :class:`BoolType`  -- ``true`` / ``false``
* :class:`EnumType`  -- one of a fixed set of string values
* :class:`TableType` -- list of typed rows, e.g. a plasticity table

``check(field, value)`` either returns a :class:`CheckResult` (normalised value
plus soft warnings) or raises :class:`FieldError`. Values are never coerced
silently: ``"3.5"`` is not a number and ``True`` is not an integer.
"""

import math
import numbers

__all__ = [
    "FieldError",
    "CheckResult",
    "FieldType",
    "TextType",
    "IntType",
    "FloatType",
    "BoolType",
    "EnumType",
    "TableType",
    "FIELD_TYPES",
    "get_type",
    "is_number",
    "fmt_bound",
]


class FieldError(Exception):
    """Hard validation failure; the validator turns it into a SPEC_E_* issue."""

    def __init__(self, code, **params):
        Exception.__init__(self, code)
        self.code = code
        self.params = params


class CheckResult(object):
    """Normalised value plus soft warnings (``[(code, params), ...]``)."""

    __slots__ = ("value", "warnings")

    def __init__(self, value, warnings=None):
        self.value = value
        self.warnings = list(warnings or [])


def is_number(value):
    """``True`` for real numbers that are not booleans."""
    return isinstance(value, numbers.Real) and not isinstance(value, bool)


def fmt_bound(value):
    """Format an optional bound for messages: ``None`` becomes ``-inf``/``+inf``."""
    if value is None:
        return "-inf"
    return value


class FieldType(object):
    """Base class: subclasses set :attr:`id` and implement :meth:`check`."""

    id = ""

    def check(self, field, value):
        raise NotImplementedError

    def default(self, field):
        return field.get("default")

    def describe(self, field):
        """Short constraint hint for the form, e.g. ``0 ≤ x ≤ 100 mm``."""
        return ""


class TextType(FieldType):
    id = "text"

    def check(self, field, value):
        if not isinstance(value, str):
            raise FieldError("SPEC_E_TYPE", expected="text", received=type(value).__name__)
        text = value.strip()
        if not text:
            raise FieldError("SPEC_E_EMPTY")
        max_len = field.get("maxLength")
        if max_len is not None and len(text) > max_len:
            raise FieldError("SPEC_E_TEXT_LENGTH", limit=max_len, length=len(text))
        return CheckResult(text)

    def describe(self, field):
        limit = field.get("maxLength")
        return "≤ %d" % limit if limit else ""


class IntType(FieldType):
    id = "int"

    def check(self, field, value):
        if isinstance(value, bool) or not isinstance(value, numbers.Integral):
            raise FieldError("SPEC_E_TYPE", expected="int", received=type(value).__name__)
        number = int(value)
        _check_bounds(field, float(number))
        return CheckResult(number)

    def describe(self, field):
        return _bounds_text(field)


class FloatType(FieldType):
    id = "float"

    def check(self, field, value):
        if not is_number(value):
            raise FieldError("SPEC_E_TYPE", expected="number", received=type(value).__name__)
        number = float(value)
        if not math.isfinite(number):
            raise FieldError("SPEC_E_TYPE", expected="finite number", received=str(number))
        _check_bounds(field, number)
        warnings = []
        soft = field.get("warnOutside")
        if soft and len(soft) == 2 and (number < soft[0] or number > soft[1]):
            warnings.append(("SPEC_W_MAGNITUDE", {
                "value": number, "lo": soft[0], "hi": soft[1],
            }))
        return CheckResult(number, warnings)

    def describe(self, field):
        return _bounds_text(field)


class BoolType(FieldType):
    id = "bool"

    def check(self, field, value):
        if not isinstance(value, bool):
            raise FieldError("SPEC_E_TYPE", expected="bool", received=type(value).__name__)
        return CheckResult(value)


class EnumType(FieldType):
    id = "enum"

    def check(self, field, value):
        if not isinstance(value, str):
            raise FieldError("SPEC_E_TYPE", expected="enum text", received=type(value).__name__)
        allowed = [choice.get("value") for choice in field.get("choices") or []]
        if value not in allowed:
            raise FieldError("SPEC_E_ENUM", value=value, allowed=", ".join(allowed))
        return CheckResult(value)

    def describe(self, field):
        return " | ".join(str(c.get("value")) for c in field.get("choices") or [])


class TableType(FieldType):
    id = "table"

    def check(self, field, value):
        if not isinstance(value, (list, tuple)):
            raise FieldError("SPEC_E_TABLE_SHAPE", row=0, expected=_column_count(field), received=0)
        columns = field.get("columns") or []
        ncols = len(columns)
        min_rows = field.get("minRows", 0)
        max_rows = field.get("maxRows")
        count = len(value)
        if count < min_rows:
            raise FieldError("SPEC_E_TABLE_ROWS", lo=min_rows, hi=fmt_bound(max_rows), count=count)
        if max_rows is not None and count > max_rows:
            raise FieldError("SPEC_E_TABLE_ROWS", lo=min_rows, hi=max_rows, count=count)
        rows = []
        for row_index, row in enumerate(value):
            if not isinstance(row, (list, tuple)):
                raise FieldError("SPEC_E_TABLE_SHAPE", row=row_index + 1,
                                 expected=ncols, received=0)
            if len(row) != ncols:
                raise FieldError("SPEC_E_TABLE_SHAPE", row=row_index + 1,
                                 expected=ncols, received=len(row))
            cells = []
            for col_index, (cell, column) in enumerate(zip(row, columns)):
                column_type = get_type(column.get("type", "float"))
                try:
                    cells.append(column_type.check(column, cell).value)
                except FieldError as exc:
                    params = dict(exc.params)
                    params.setdefault("row", row_index + 1)
                    params.setdefault("column", col_index + 1)
                    raise FieldError(exc.code, **params)
            rows.append(cells)
        return CheckResult(rows)

    def describe(self, field):
        return "%d 列" % _column_count(field)


def _column_count(field):
    return len(field.get("columns") or [])


def _check_bounds(field, number):
    lo = field.get("min")
    hi = field.get("max")
    if lo is not None and number < lo:
        raise FieldError("SPEC_E_RANGE", value=number, lo=lo, hi=fmt_bound(hi))
    if hi is not None and number > hi:
        raise FieldError("SPEC_E_RANGE", value=number, lo=fmt_bound(lo), hi=hi)


def _bounds_text(field):
    lo = field.get("min")
    hi = field.get("max")
    if lo is None and hi is None:
        return ""
    return "%s ≤ x ≤ %s" % (fmt_bound(lo), fmt_bound(hi))


FIELD_TYPES = dict(
    (ftype.id, ftype)
    for ftype in (TextType(), IntType(), FloatType(), BoolType(), EnumType(), TableType())
)


def get_type(type_id):
    try:
        return FIELD_TYPES[type_id]
    except KeyError:
        raise FieldError("SPEC_E_UNKNOWN_TYPE", type=type_id)
