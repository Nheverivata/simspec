"""Read-only catalog of materials and constitutive models.

A catalog entry is a small JSON document under ``catalog/<kind>/<id>.json``::

    {
      "id": "pla",
      "kind": "material",
      "tier": "L1",
      "name": {"zh": "PLA 聚乳酸", "en": "PLA (polylactide)"},
      "aliases": ["PLA", "聚乳酸"],
      "document": {"material.youngsModulus": 3500.0},
      "notes": {"zh": "...", "en": "..."},
      "source": "..."
    }

``document`` maps dotted spec paths to values, so a single entry can pre-fill
several fields. The catalog is never queried for correctness scoring: it gives
the prompt a controlled vocabulary, lets the validator warn about unknown
material names, and (later) drives picker dialogs.
"""

import copy
import json
import os

__all__ = [
    "CATALOG_SUBDIR",
    "KINDS",
    "CatalogError",
    "catalog_root",
    "load_catalog",
    "entries",
    "list_ids",
    "get_entry",
    "find",
    "apply_document",
]

CATALOG_SUBDIR = "catalog"
KINDS = ("materials", "models", "scenarios")
_HERE = os.path.dirname(os.path.abspath(__file__))

_SCENARIO_TIERS = ("L1", "L2", "L3")

_MODEL_TIERS = ("L1", "L2", "L3")

_ENTRY_KEYS = {
    "materials": ("id", "kind", "tier", "name", "aliases", "document", "notes",
                  "source", "schemaModels"),
    "models": ("id", "kind", "tier", "name", "aliases", "document", "notes",
               "source", "schemaModels", "summary", "parameters", "checklist",
               "confirmation"),
    "scenarios": ("id", "kind", "tier", "schema", "executable", "family",
                  "name", "summary", "checks", "source"),
}


class CatalogError(Exception):
    """Raised when a catalog entry cannot be read or is malformed."""


def catalog_root(root=None):
    return root or os.path.join(_HERE, CATALOG_SUBDIR)


def load_catalog(root=None):
    """Return ``{kind: [entry, ...]}`` sorted by id (missing kinds are empty)."""
    catalog = {}
    for kind in KINDS:
        catalog[kind] = _load_kind(kind, root)
    return catalog


def entries(kind, root=None):
    if kind not in KINDS:
        raise CatalogError("unknown catalog kind: %r (expected one of %s)"
                           % (kind, ", ".join(KINDS)))
    return _load_kind(kind, root)


def list_ids(kind, root=None):
    return [entry["id"] for entry in entries(kind, root)]


def get_entry(kind, entry_id, root=None):
    for entry in entries(kind, root):
        if entry["id"] == entry_id:
            return entry
    return None


def find(kind, text, root=None):
    """Find an entry by id, alias or localized name (case-insensitive)."""
    if not isinstance(text, str):
        return None
    needle = text.strip().casefold()
    if not needle:
        return None
    for entry in entries(kind, root):
        if needle == entry["id"].casefold():
            return entry
        for alias in entry.get("aliases") or []:
            if needle == str(alias).casefold():
                return entry
        for name in (entry.get("name") or {}).values():
            if needle == str(name).casefold():
                return entry
    return None


def apply_document(entry, spec):
    """Merge the entry's dotted ``document`` into ``spec`` (returns ``spec``)."""
    for dotted, value in (entry.get("document") or {}).items():
        parts = dotted.split(".")
        node = spec
        for part in parts[:-1]:
            child = node.get(part)
            if not isinstance(child, dict):
                child = {}
                node[part] = child
            node = child
        node[parts[-1]] = copy.deepcopy(value)
    return spec


def _load_kind(kind, root=None):
    directory = os.path.join(catalog_root(root), kind)
    if not os.path.isdir(directory):
        return []
    collected = []
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(directory, name)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                raw = json.load(handle)
        except (IOError, OSError) as exc:
            raise CatalogError("cannot read %s: %s" % (path, exc))
        except ValueError as exc:
            raise CatalogError("%s is not valid JSON: %s" % (path, exc))
        collected.append(_normalise_entry(raw, path, kind))
    collected.sort(key=lambda entry: entry["id"])
    return collected


def _normalise_entry(raw, path, kind):
    if not isinstance(raw, dict):
        raise CatalogError("%s: entry must be a JSON object" % path)
    for key in raw:
        if key not in _ENTRY_KEYS[kind]:
            raise CatalogError("%s: unknown entry key %r" % (path, key))
    entry_id = raw.get("id")
    if not entry_id or not isinstance(entry_id, str):
        raise CatalogError("%s: missing string id" % path)
    expected = {"materials": "material", "models": "model",
                "scenarios": "scenario"}[kind]
    declared = raw.get("kind", expected)
    if declared != expected:
        raise CatalogError("%s: kind %r does not match folder %r"
                           % (path, declared, kind))
    name = raw.get("name")
    if not isinstance(name, dict) or not name.get("zh") or not name.get("en"):
        raise CatalogError("%s: name must carry zh and en text" % path)
    entry = dict(raw)
    entry["kind"] = expected
    entry["aliases"] = list(raw.get("aliases") or [])
    entry.setdefault("tier", "L1")
    if kind == "scenarios":
        _normalise_scenario(entry, path)
    elif kind == "models":
        document = raw.get("document", {})
        if not isinstance(document, dict):
            raise CatalogError("%s: document must be an object" % path)
        entry["document"] = document
        _normalise_model(entry, path)
    else:
        document = raw.get("document", {})
        if not isinstance(document, dict):
            raise CatalogError("%s: document must be an object" % path)
        entry["document"] = document
    return entry


def _normalise_model(entry, path):
    if entry["tier"] not in _MODEL_TIERS:
        raise CatalogError("%s: model tier must be one of %s"
                           % (path, ", ".join(_MODEL_TIERS)))
    if entry["tier"] == "L1":
        entry["parameters"] = list(entry.get("parameters") or [])
        return
    _require_bilingual(entry, "summary", path)
    _require_bilingual_list(entry, "checklist", path)
    _require_bilingual_list(entry, "confirmation", path)
    parameters = entry.get("parameters")
    if not isinstance(parameters, list) or not parameters:
        raise CatalogError("%s: %s model needs a non-empty parameters list"
                           % (path, entry["tier"]))
    for index, parameter in enumerate(parameters):
        where = "%s: parameters[%d]" % (path, index)
        if not isinstance(parameter, dict):
            raise CatalogError("%s must be an object" % where)
        if not isinstance(parameter.get("id"), str) or not parameter["id"]:
            raise CatalogError("%s: missing string id" % where)
        if not isinstance(parameter.get("unit"), str):
            raise CatalogError("%s: missing string unit" % where)
        _require_bilingual(parameter, "label", where)
        required = parameter.get("required", True)
        if not isinstance(required, bool):
            raise CatalogError("%s: required must be a boolean" % where)
        parameter["required"] = required
    entry["parameters"] = parameters


def _require_bilingual(entry, key, path):
    value = entry.get(key)
    if not isinstance(value, dict) or not value.get("zh") or not value.get("en"):
        raise CatalogError("%s: %s must carry zh and en text" % (path, key))


def _require_bilingual_list(entry, key, path):
    value = entry.get(key)
    if not isinstance(value, dict) or not isinstance(value.get("zh"), list) \
            or not isinstance(value.get("en"), list) \
            or not value["zh"] or not value["en"]:
        raise CatalogError("%s: %s must be {zh: [...], en: [...]}" % (path, key))


def _normalise_scenario(entry, path):
    if entry["tier"] not in _SCENARIO_TIERS:
        raise CatalogError("%s: tier must be one of %s"
                           % (path, ", ".join(_SCENARIO_TIERS)))
    summary = entry.get("summary")
    if not isinstance(summary, dict) or not summary.get("zh") or not summary.get("en"):
        raise CatalogError("%s: summary must carry zh and en text" % path)
    checks = entry.get("checks")
    if not isinstance(checks, dict) or not isinstance(checks.get("zh"), list) \
            or not isinstance(checks.get("en"), list):
        raise CatalogError("%s: checks must be {zh: [...], en: [...]}" % path)
    entry["schema"] = str(entry.get("schema") or "")
    entry["executable"] = bool(entry.get("executable", False))
    entry["family"] = str(entry.get("family") or "")
    if entry["executable"] and not entry["schema"]:
        raise CatalogError("%s: executable scenario needs a schema id" % path)
