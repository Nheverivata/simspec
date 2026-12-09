"""Schema documents: loading, structural validation and default specs.

A schema is plain JSON so that a new simulation scenario is *data*, not code::

    generated/schemas/tensile_uniaxial.json

Its sections and fields drive the form, the validator and (in M2) the prompt.
Field dictionaries are normalised on load so callers can rely on ``label``,
``labelEn``, ``required``, normalised ``choices`` and normalised ``columns``.

The schema itself is versioned by ``schemaVersion`` (document shape); the spec
it produces is versioned by ``specVersion`` (see :mod:`simspec_spec`).
"""

import json
import os

import simspec_catalog as catalog
import simspec_fieldtypes as fieldtypes

__all__ = [
    "SCHEMA_VERSION",
    "SchemaError",
    "Field",
    "Section",
    "Schema",
    "schemas_root",
    "list_schema_ids",
    "load_schema",
    "load_schema_file",
    "validate_schema",
]

SCHEMA_VERSION = "1.0"
_HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_SUBDIR = os.path.join("generated", "schemas")

#: Keys that may appear in a schema document besides ``sections``.
_DOC_KEYS = ("schemaVersion", "id", "analysisType", "title", "titleEn",
             "description", "descriptionEn", "unitSystem", "sections", "checks")


class SchemaError(Exception):
    """Raised when a schema document cannot be read or is structurally invalid."""


class Field(dict):
    """A normalised field dictionary (plain ``dict`` with guaranteed keys)."""

    @property
    def id(self):
        return self["id"]

    @property
    def type_id(self):
        return self["type"]

    @property
    def required(self):
        return bool(self.get("required"))

    def label(self, lang="zh"):
        return self.get("labelEn") if lang == "en" else self.get("label")

    def choices(self):
        return self.get("choices") or []


class Section(object):
    def __init__(self, raw):
        self.id = raw["id"]
        self.title = raw.get("title") or self.id
        self.title_en = raw.get("titleEn") or self.title
        self.description = raw.get("description") or ""
        self.fields = [_normalise_field(self.id, f) for f in raw["fields"]]

    def field(self, field_id):
        for field in self.fields:
            if field["id"] == field_id:
                return field
        return None

    def title_for(self, lang="zh"):
        return self.title_en if lang == "en" else self.title


class Schema(object):
    def __init__(self, doc, path=None):
        self.doc = doc
        self.path = path
        self.id = doc["id"]
        self.analysis_type = doc.get("analysisType") or self.id
        self.title = doc.get("title") or self.id
        self.title_en = doc.get("titleEn") or self.title
        self.description = doc.get("description") or ""
        self.description_en = doc.get("descriptionEn") or self.description
        self.unit_system = doc.get("unitSystem")
        self.sections = [Section(s) for s in doc["sections"]]
        self.checks = list(doc.get("checks") or [])

    def section(self, section_id):
        for section in self.sections:
            if section.id == section_id:
                return section
        return None

    def fields(self):
        """Iterate ``(section, field)`` pairs in document order."""
        for section in self.sections:
            for field in section.fields:
                yield section, field

    def title_for(self, lang="zh"):
        return self.title_en if lang == "en" else self.title


def schemas_root(root=None):
    return root or os.path.join(_HERE, SCHEMA_SUBDIR)


def list_schema_ids(root=None):
    directory = schemas_root(root)
    if not os.path.isdir(directory):
        return []
    return sorted(name[:-5] for name in os.listdir(directory)
                  if name.endswith(".json"))


def load_schema(schema_id, root=None):
    path = os.path.join(schemas_root(root), schema_id + ".json")
    return load_schema_file(path)


def load_schema_file(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            doc = json.load(handle)
    except (IOError, OSError) as exc:
        raise SchemaError("cannot read %s: %s" % (path, exc))
    except ValueError as exc:
        raise SchemaError("%s is not valid JSON: %s" % (path, exc))
    problems = validate_schema(doc)
    if problems:
        raise SchemaError("invalid schema %s: %s" % (path, "; ".join(problems)))
    return Schema(doc, path)


def validate_schema(doc):
    """Return a list of human-readable structural problems (empty = valid)."""
    problems = []
    if not isinstance(doc, dict):
        return ["root must be a JSON object"]
    version = doc.get("schemaVersion")
    if version != SCHEMA_VERSION:
        problems.append("schemaVersion must be %r, got %r" % (SCHEMA_VERSION, version))
    if not doc.get("id"):
        problems.append("missing id")
    for key in doc:
        if key not in _DOC_KEYS:
            problems.append("unknown document key: %s" % key)
    sections = doc.get("sections")
    if not isinstance(sections, list) or not sections:
        return problems + ["sections must be a non-empty list"]
    section_ids = set()
    for index, section in enumerate(sections):
        if not isinstance(section, dict):
            problems.append("sections[%d] must be an object" % index)
            continue
        section_id = section.get("id")
        if not section_id:
            problems.append("sections[%d] missing id" % index)
            continue
        if section_id in section_ids:
            problems.append("duplicate section id: %s" % section_id)
        section_ids.add(section_id)
        fields = section.get("fields")
        if not isinstance(fields, list) or not fields:
            problems.append("section %s must have a non-empty fields list" % section_id)
            continue
        # Field ids only need to be unique inside their section: paths are
        # "section.field", so material.name and job.name may coexist.
        field_ids = set()
        for position, field in enumerate(fields):
            if not isinstance(field, dict) or not field.get("id"):
                problems.append("section %s fields[%d] missing id" % (section_id, position))
                continue
            field_id = field["id"]
            if field_id in field_ids:
                problems.append("duplicate field id in section %s: %s"
                                % (section_id, field_id))
            field_ids.add(field_id)
            type_id = field.get("type")
            if type_id not in fieldtypes.FIELD_TYPES:
                problems.append("field %s has unknown type %r" % (field_id, type_id))
            if type_id == "enum" and not field.get("choices"):
                problems.append("enum field %s has no choices" % field_id)
            if type_id == "table" and not field.get("columns"):
                problems.append("table field %s has no columns" % field_id)
            catalog_kind = field.get("catalog")
            if catalog_kind is not None:
                if catalog_kind not in catalog.KINDS:
                    problems.append(
                        "field %s has unknown catalog %r (expected one of %s)"
                        % (field_id, catalog_kind, ", ".join(catalog.KINDS)))
                elif type_id != "text":
                    problems.append(
                        "field %s uses catalog %r but is not a text field"
                        % (field_id, catalog_kind))
    return problems


def _normalise_field(section_id, raw):
    field = Field(raw)
    field.setdefault("label", field["id"])
    field.setdefault("labelEn", field.get("label"))
    field["required"] = bool(field.get("required"))
    if field.get("type") == "enum":
        field["choices"] = [_normalise_choice(c) for c in field["choices"]]
    if field.get("type") == "table":
        field["columns"] = [_normalise_column(c) for c in field["columns"]]
    return field


def _normalise_choice(raw):
    if isinstance(raw, dict):
        choice = dict(raw)
    else:
        choice = {"value": raw, "label": str(raw)}
    choice.setdefault("label", choice["value"])
    choice.setdefault("labelEn", choice["label"])
    return choice


def _normalise_column(raw):
    column = dict(raw)
    column.setdefault("type", "float")
    column.setdefault("label", column.get("id", ""))
    column.setdefault("labelEn", column["label"])
    return column
