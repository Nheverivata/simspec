# -*- coding: utf-8 -*-
"""Headless checks for the pure-Python catalog search."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN_DIR = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")
sys.path.insert(0, PLUGIN_DIR)

import simspec_catalog  # noqa: E402
import simspec_search  # noqa: E402

FAILURES = []


def check(name, condition, detail=""):
    if condition:
        print("PASS  %s" % name)
    else:
        FAILURES.append(name)
        print("FAIL  %s  %s" % (name, detail))


def ids(results):
    return [item["id"] for item in results]


def main():
    catalog = simspec_catalog.load_catalog()
    expected_total = sum(len(items) for items in catalog.values())

    results = simspec_search.search("", "all")
    check("empty query lists every catalog entry",
          len(results) == expected_total, (len(results), expected_total))
    by_kind = {}
    for item in results:
        by_kind[item["kind"]] = by_kind.get(item["kind"], 0) + 1
    check("empty query keeps each kind",
          by_kind == {kind: len(items) for kind, items in catalog.items()},
          by_kind)
    check("results expose display fields",
          all(item.get("kind_label") and item.get("id")
              and item.get("name_en") for item in results))

    models = simspec_search.search("", "models")
    check("scope models lists only models",
          len(models) == len(catalog["models"])
          and all(item["kind"] == "models" for item in models),
          len(models))
    materials = simspec_search.search("", "materials")
    check("scope materials lists only materials",
          len(materials) == len(catalog["materials"])
          and all(item["kind"] == "materials" for item in materials),
          ids(materials))
    unknown = simspec_search.search("", "nonsense")
    check("unknown scope behaves like all", len(unknown) == expected_total,
          len(unknown))

    found = simspec_search.search("OGDEN", "all")
    check("case-insensitive name hit", found and found[0]["id"] == "ogden",
          ids(found[:3]))
    check("L2 model points at its scaffold entry",
          found and found[0]["where"].startswith("Scaffold:"),
          found[0]["where"] if found else "")

    found = simspec_search.search("pla", "all")
    check("material hit ranks first", found and found[0]["id"] == "pla",
          ids(found[:3]))
    check("material hit is the material kind",
          found and found[0]["kind"] == "materials",
          found[0]["kind"] if found else "")

    found = simspec_search.search("concrete plasticity", "all")
    check("multi-word AND query finds CDP", "cdp" in ids(found), ids(found))
    check("CDP ranks above unrelated hits",
          found and found[0]["id"] == "cdp", ids(found[:3]))

    found = simspec_search.search("聚乳酸", "all")
    check("Chinese alias hit", "pla" in ids(found), ids(found))

    found = simspec_search.search("compression", "scenarios")
    check("scenario summary/name search", len(found) >= 3, ids(found))
    executable = [item for item in found if item["executable"]]
    catalog_only = [item for item in found if not item["executable"]]
    check("executable scenario points at its own menu entry",
          bool(executable) and all(
              item["where"] == "New simulation spec: %s" % item["name_en"]
              for item in executable),
          [item["where"] for item in executable])
    check("non-executable scenario is labelled catalog-only",
          bool(catalog_only) and all(
              item["where"] == "Scenario catalog (checklist only)"
              for item in catalog_only),
          [item["where"] for item in catalog_only])

    found = simspec_search.search("definitely-not-there", "all")
    check("no hit returns an empty list", found == [], found)

    print("-" * 60)
    if FAILURES:
        print("%d checks failed" % len(FAILURES))
        return 1
    print("search test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
