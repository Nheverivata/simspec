# -*- coding: utf-8 -*-
"""Keyword search across the SimSpec catalog.

Pure Python (no ``abaqusGui`` import) so the GUI dialog and the headless tests
share one implementation.  A query is split on whitespace; every word must
match somewhere in the entry (case-insensitive).  Matches on the id, an alias
or a localized name rank above full-text matches.

The public entry point is :func:`search`, which returns a list of plain dicts
(JSON-friendly) with the fields the search dialog renders.
"""

import simspec_catalog

SCOPES = ("all", "scenarios", "materials", "models")

KIND_LABELS = {
    "scenarios": "Scenario",
    "materials": "Material",
    "models": "Model",
}

_KIND_ORDER = {"scenarios": 0, "materials": 1, "models": 2}
_TIER_ORDER = {"L1": 0, "L2": 1, "L3": 2}


def _text_values(value):
    """Yield every string nested in ``value`` (dict/list/str)."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            for text in _text_values(item):
                yield text
    elif isinstance(value, (list, tuple)):
        for item in value:
            for text in _text_values(item):
                yield text


def _localized(entry, key):
    value = entry.get(key)
    if isinstance(value, dict):
        return value.get("zh") or "", value.get("en") or ""
    if isinstance(value, str):
        return value, value
    return "", ""


def _summary(entry):
    zh, en = _localized(entry, "summary")
    if not (zh or en):
        zh, en = _localized(entry, "notes")
    return zh, en


def _names(entry):
    return _localized(entry, "name")


def display_name(result, lang="zh"):
    if (lang or "zh").strip().lower() == "en":
        return result.get("name_en") or result.get("name_zh") or result.get("id", "")
    return result.get("name_zh") or result.get("name_en") or result.get("id", "")


def display_summary(result, lang="zh"):
    if (lang or "zh").strip().lower() == "en":
        return result.get("summary_en") or result.get("summary_zh") or ""
    return result.get("summary_zh") or result.get("summary_en") or ""


def _where(kind, entry, name):
    """Short ASCII hint telling the user which menu entry opens this item."""
    if kind == "scenarios":
        if entry.get("executable"):
            return "New simulation spec: %s" % (name or entry.get("id", ""))
        return "Scenario catalog (checklist only)"
    if kind == "models" and entry.get("tier") in ("L2", "L3"):
        return "Scaffold: %s" % (name or entry.get("id", ""))
    return "New simulation spec..."


def _primary_text(entry):
    parts = [entry.get("id", "")]
    parts.extend(str(alias) for alias in (entry.get("aliases") or []))
    name_zh, name_en = _names(entry)
    parts.extend([name_zh, name_en])
    return " | ".join(part for part in parts if part).casefold()


def search(query="", scope="all", root=None):
    """Return matching catalog entries as dictionaries.

    ``scope`` is one of :data:`SCOPES`; an unknown scope behaves like ``all``.
    An empty query lists the whole scope.  Entries that fail to load are
    skipped rather than aborting the search.
    """
    scope = (scope or "all").strip().lower()
    if scope not in SCOPES:
        scope = "all"
    kinds = simspec_catalog.KINDS if scope == "all" else (scope,)
    needle = (query or "").strip().casefold()
    terms = [term for term in needle.split() if term]

    results = []
    for kind in kinds:
        try:
            entries = simspec_catalog.entries(kind, root)
        except Exception:
            continue
        for entry in entries:
            primary = _primary_text(entry)
            texts = [text.casefold() for text in _text_values(entry)]
            if terms and not all(any(term in text for text in texts) for term in terms):
                continue

            name_zh, name_en = _names(entry)
            if not terms:
                rank = 3
            elif needle == entry.get("id", "").casefold() \
                    or needle == name_zh.casefold() or needle == name_en.casefold() \
                    or any(needle == str(alias).casefold()
                           for alias in (entry.get("aliases") or [])):
                rank = 0
            elif all(term in primary for term in terms):
                rank = 1
            else:
                rank = 2

            summary_zh, summary_en = _summary(entry)
            results.append({
                "rank": rank,
                "kind": kind,
                "kind_label": KIND_LABELS.get(kind, kind),
                "id": entry.get("id", ""),
                "tier": entry.get("tier", ""),
                "name_zh": name_zh,
                "name_en": name_en,
                "summary_zh": summary_zh,
                "summary_en": summary_en,
                "schema": entry.get("schema", "") or "",
                "executable": bool(entry.get("executable")),
                "where": _where(kind, entry, name_en or name_zh),
            })

    results.sort(key=lambda item: (
        item["rank"],
        _KIND_ORDER.get(item["kind"], 9),
        _TIER_ORDER.get(item["tier"], 9),
        item["id"],
    ))
    return results
