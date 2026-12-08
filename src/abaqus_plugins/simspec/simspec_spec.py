"""The simulation spec: single source of truth for every generated artefact.

A spec is a JSON object with four reserved keys and one block per schema
section::

    {
      "specVersion": "1.0",
      "analysisType": "tensile_uniaxial",
      "unitSystem": "mm-N-MPa",
      "meta": {"title": "...", "confidence": "L1", "notes": []},
      "specimen": {...},
      "material": {...}
    }

This module validates a spec against a :class:`simspec_schema.Schema`. It is
deliberately strict: unknown sections and fields are errors, because specs may
come from a language model and silent extras would turn into silent mistakes.

Messages carry both Chinese and English text; ``issue.render(lang)`` picks one.
"""

import copy

import simspec_catalog as catalog
import simspec_fieldtypes as fieldtypes

__all__ = [
    "SPEC_VERSION",
    "SUPPORTED_UNIT_SYSTEMS",
    "CONFIDENCE_LEVELS",
    "RESERVED_KEYS",
    "MESSAGES",
    "ValidationIssue",
    "ValidationReport",
    "validate_spec",
    "default_spec",
    "parse_version",
]

SPEC_VERSION = "1.0"


def _version_tuple(text):
    if not isinstance(text, str):
        return None
    parts = text.split(".")
    if not all(part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts)


parse_version = _version_tuple

SUPPORTED_UNIT_SYSTEMS = ("mm-N-MPa",)
CONFIDENCE_LEVELS = ("L1", "L2", "L3")
RESERVED_KEYS = ("specVersion", "analysisType", "unitSystem", "meta")

#: issue code -> (Chinese text, English text); ``str.format`` placeholders.
MESSAGES = {
    "SPEC_E_PREFIX": ("spec 必须是 JSON 对象", "spec must be a JSON object"),
    "SPEC_E_VERSION": (
        "不支持的 specVersion：{version}（当前支持 {supported}）",
        "Unsupported specVersion: {version} (supported: {supported})",
    ),
    "SPEC_E_ANALYSIS_TYPE": (
        "analysisType 与场景不一致：{value} ≠ {expected}",
        "analysisType does not match the scenario: {value} != {expected}",
    ),
    "SPEC_E_UNIT_SYSTEM": (
        "不支持的单位制：{value}（支持：{supported}）",
        "Unsupported unit system: {value} (supported: {supported})",
    ),
    "SPEC_E_META": ("meta 必须是对象", "meta must be an object"),
    "SPEC_E_META_FIELD": (
        "meta.{key} 类型不正确，应为 {expected}",
        "meta.{key} has the wrong type, expected {expected}",
    ),
    "SPEC_E_CONFIDENCE": (
        "置信度必须是 {levels} 之一，收到 {value}",
        "confidence must be one of {levels}, got {value}",
    ),
    "SPEC_E_UNKNOWN_SECTION": ("未知的段：{name}", "Unknown section: {name}"),
    "SPEC_E_UNKNOWN_FIELD": ("段 {section} 中的未知字段：{name}",
                             "Unknown field in section {section}: {name}"),
    "SPEC_E_SECTION_TYPE": ("段 {name} 必须是对象", "Section {name} must be an object"),
    "SPEC_E_MISSING": ("缺少必填项：{name}", "Missing required value: {name}"),
    "SPEC_E_EMPTY": ("必填文本为空", "Required text is empty"),
    "SPEC_E_TYPE": (
        "类型错误，应为 {expected}，收到 {received}",
        "Wrong type: expected {expected}, got {received}",
    ),
    "SPEC_E_RANGE": (
        "超出范围 [{lo}, {hi}]，收到 {value}",
        "Out of range [{lo}, {hi}], got {value}",
    ),
    "SPEC_E_ENUM": (
        "取值不在允许集合内：{value}（允许：{allowed}）",
        "Value not allowed: {value} (allowed: {allowed})",
    ),
    "SPEC_E_TEXT_LENGTH": (
        "文本过长：{length} 字符（上限 {limit}）",
        "Text too long: {length} characters (limit {limit})",
    ),
    "SPEC_E_TABLE_SHAPE": (
        "表格第 {row} 行应为 {expected} 列，收到 {received} 列",
        "Table row {row} must have {expected} columns, got {received}",
    ),
    "SPEC_E_TABLE_ROWS": (
        "表格行数应在 [{lo}, {hi}] 之间，收到 {count}",
        "Table needs between {lo} and {hi} rows, got {count}",
    ),
    "SPEC_E_UNKNOWN_TYPE": ("未知字段类型：{type}", "Unknown field type: {type}"),
    "SPEC_E_CHECK_TYPE": (
        "schema 中的校验规则类型未知：{type}",
        "Unknown schema check type: {type}",
    ),
    "SPEC_E_CROSS": ("字段约束不满足", "Cross-field constraint violated"),
    "SPEC_W_MAGNITUDE": (
        "数值量级可疑：{value} 不在常用区间 [{lo}, {hi}]",
        "Suspicious magnitude: {value} is outside the usual range [{lo}, {hi}]",
    ),
    "SPEC_W_CATALOG": (
        "{value} 不在目录 {kind} 中（可选：{allowed}）",
        "{value} is not in catalog {kind} (available: {allowed})",
    ),
}

_CHECK_OPS = {
    "less_than": lambda a, b: a < b,
    "less_or_equal": lambda a, b: a <= b,
    "greater_than": lambda a, b: a > b,
    "greater_or_equal": lambda a, b: a >= b,
}


class ValidationIssue(object):
    __slots__ = ("code", "path", "severity", "params")

    def __init__(self, code, path="", severity="error", **params):
        self.code = code
        self.path = path
        self.severity = severity
        self.params = params

    def render(self, lang="zh"):
        if self.code == "SPEC_E_CROSS":
            text = (self.params.get("messageEn") if lang == "en"
                    else self.params.get("message"))
            if text:
                return text.format(**self.params)
        zh, en = MESSAGES.get(self.code, (self.code, self.code))
        template = en if lang == "en" else zh
        try:
            return template.format(**self.params)
        except (KeyError, IndexError):
            return template

    def as_dict(self):
        data = {"code": self.code, "path": self.path, "severity": self.severity}
        data.update(self.params)
        return data

    def __repr__(self):
        return "<ValidationIssue %s %s %s>" % (self.severity, self.path, self.code)


class ValidationReport(object):
    """Collected issues; ``ok()`` is false when any error exists."""

    def __init__(self):
        self.issues = []

    def add(self, issue):
        self.issues.append(issue)
        return issue

    def error(self, code, path="", **params):
        return self.add(ValidationIssue(code, path, "error", **params))

    def warning(self, code, path="", **params):
        return self.add(ValidationIssue(code, path, "warning", **params))

    @property
    def errors(self):
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self):
        return [issue for issue in self.issues if issue.severity == "warning"]

    def ok(self):
        return not self.errors

    def format(self, lang="zh"):
        return "\n".join(
            "[%s] %s: %s" % (issue.severity, issue.path or "-", issue.render(lang))
            for issue in self.issues
        )

    def as_dict(self, lang="zh"):
        return {
            "ok": self.ok(),
            "issues": [dict(issue.as_dict(), message=issue.render(lang))
                       for issue in self.issues],
        }

    def __repr__(self):
        return "<ValidationReport %d error(s), %d warning(s)>" % (
            len(self.errors), len(self.warnings))


def validate_spec(spec, schema):
    """Validate ``spec`` (a dict) against ``schema`` and return a report."""
    report = ValidationReport()
    if not isinstance(spec, dict):
        report.error("SPEC_E_PREFIX")
        return report

    _validate_header(spec, schema, report)
    _validate_meta(spec, report)
    _validate_sections(spec, schema, report)
    _run_checks(spec, schema, report)
    return report


def _validate_header(spec, schema, report):
    version = spec.get("specVersion")
    parsed = _version_tuple(version)
    current = _version_tuple(SPEC_VERSION)
    if parsed is None or parsed[0] != current[0] or parsed[1] > current[1]:
        report.error("SPEC_E_VERSION", path="specVersion",
                     version=version, supported=SPEC_VERSION)

    analysis_type = spec.get("analysisType")
    if analysis_type != schema.analysis_type:
        report.error("SPEC_E_ANALYSIS_TYPE", path="analysisType",
                     value=analysis_type, expected=schema.analysis_type)

    unit_system = spec.get("unitSystem")
    if unit_system not in SUPPORTED_UNIT_SYSTEMS:
        report.error("SPEC_E_UNIT_SYSTEM", path="unitSystem", value=unit_system,
                     supported=", ".join(SUPPORTED_UNIT_SYSTEMS))


def _validate_meta(spec, report):
    meta = spec.get("meta")
    if meta is None:
        return
    if not isinstance(meta, dict):
        report.error("SPEC_E_META", path="meta")
        return
    title = meta.get("title")
    if title is not None and not isinstance(title, str):
        report.error("SPEC_E_META_FIELD", path="meta.title", key="title", expected="text")
    notes = meta.get("notes")
    if notes is not None and not (isinstance(notes, list)
                                  and all(isinstance(note, str) for note in notes)):
        report.error("SPEC_E_META_FIELD", path="meta.notes", key="notes",
                     expected="text list")
    confidence = meta.get("confidence")
    if confidence is not None and confidence not in CONFIDENCE_LEVELS:
        report.error("SPEC_E_CONFIDENCE", path="meta.confidence", value=confidence,
                     levels=", ".join(CONFIDENCE_LEVELS))


def _validate_sections(spec, schema, report):
    known_sections = set(section.id for section in schema.sections)
    for key in spec:
        if key in RESERVED_KEYS or key in known_sections:
            continue
        report.error("SPEC_E_UNKNOWN_SECTION", path=key, name=key)

    for section in schema.sections:
        body = spec.get(section.id)
        if body is None:
            for field in section.fields:
                if field["required"]:
                    report.error("SPEC_E_MISSING", path="%s.%s" % (section.id, field["id"]),
                                 name="%s.%s" % (section.id, field["id"]))
            continue
        if not isinstance(body, dict):
            report.error("SPEC_E_SECTION_TYPE", path=section.id, name=section.id)
            continue
        _validate_section_body(section, body, report)


def _validate_section_body(section, body, report):
    known_fields = set(field["id"] for field in section.fields)
    for key in body:
        if key not in known_fields:
            report.error("SPEC_E_UNKNOWN_FIELD", path="%s.%s" % (section.id, key),
                         section=section.id, name=key)

    for field in section.fields:
        field_id = field["id"]
        path = "%s.%s" % (section.id, field_id)
        if field_id not in body:
            if _is_required(field, body):
                report.error("SPEC_E_MISSING", path=path, name=path)
            continue
        value = body[field_id]
        if value is None:
            if _is_required(field, body):
                report.error("SPEC_E_MISSING", path=path, name=path)
            continue
        field_type = fieldtypes.get_type(field["type"])
        try:
            result = field_type.check(field, value)
        except fieldtypes.FieldError as exc:
            report.error(exc.code, path=path, **exc.params)
            continue
        for code, params in result.warnings:
            report.warning(code, path=path, **params)
        catalog_kind = field.get("catalog")
        if catalog_kind:
            _check_catalog(catalog_kind, value, path, report)


def _check_catalog(kind, value, path, report):
    """Warn when a catalog-linked text value is not a known entry."""
    try:
        found = catalog.find(kind, value)
        allowed = ", ".join(catalog.list_ids(kind))
    except catalog.CatalogError:
        return
    if allowed and found is None:
        report.warning("SPEC_W_CATALOG", path=path, value=value, kind=kind,
                       allowed=allowed)


def _is_required(field, body):
    if field.get("required"):
        return True
    condition = field.get("requiredIf")
    if isinstance(condition, dict):
        other = body.get(condition.get("field"))
        return other == condition.get("equals")
    return False


def _run_checks(spec, schema, report):
    for check in schema.checks:
        check_type = check.get("type")
        operator = _CHECK_OPS.get(check_type)
        if operator is None:
            report.error("SPEC_E_CHECK_TYPE", type=check_type)
            continue
        left = _resolve(spec, check.get("a"))
        right = _resolve(spec, check.get("b"))
        if left is None or right is None:
            continue
        try:
            satisfied = operator(left, right)
        except TypeError:
            continue
        if not satisfied:
            report.error(
                "SPEC_E_CROSS", path=check.get("a", ""),
                a=left, b=right, op=check_type,
                message=check.get("message") or MESSAGES["SPEC_E_CROSS"][0],
                messageEn=check.get("messageEn") or MESSAGES["SPEC_E_CROSS"][1],
            )


def _resolve(spec, dotted):
    if not dotted:
        return None
    node = spec
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def default_spec(schema):
    """Build a spec skeleton from schema defaults (incomplete on purpose)."""
    spec = {
        "specVersion": SPEC_VERSION,
        "analysisType": schema.analysis_type,
        "unitSystem": SUPPORTED_UNIT_SYSTEMS[0],
        "meta": {"title": "", "confidence": "L1", "notes": []},
    }
    for section in schema.sections:
        body = {}
        for field in section.fields:
            field_type = fieldtypes.get_type(field["type"])
            value = field_type.default(field)
            if value is not None:
                body[field["id"]] = copy.deepcopy(value)
        if body:
            spec[section.id] = body
    return spec
