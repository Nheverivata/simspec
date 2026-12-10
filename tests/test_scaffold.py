"""Tests for the L2/L3 material scaffolds and the UMAT skeleton."""

import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fixtures  # noqa: E402,F401  (adds the plug-in directory to sys.path)

import simspec_catalog as catalog  # noqa: E402
import simspec_scaffold as scaffold  # noqa: E402

FAILURES = []
CHECKS = 0


def check(name, condition, detail=""):
    global CHECKS
    CHECKS += 1
    if condition:
        print("PASS  %s" % name)
    else:
        FAILURES.append((name, detail))
        print("FAIL  %s  %s" % (name, detail))


def main():
    models = catalog.entries("models")
    ids = [entry["id"] for entry in models]
    check("catalog carries L2/L3 models", {"ogden", "yeoh", "hashin", "cdp", "umat"}.issubset(ids), ids)
    check("every model has bilingual name",
          all(entry["name"].get("zh") and entry["name"].get("en") for entry in models))

    for entry in models:
        if entry["tier"] == "L1":
            continue
        check("%s has a summary" % entry["id"],
              bool((entry.get("summary") or {}).get("zh"))
              and bool((entry.get("summary") or {}).get("en")))
        check("%s has checklist and confirmation in both languages" % entry["id"],
              bool((entry.get("checklist") or {}).get("zh"))
              and bool((entry.get("checklist") or {}).get("en"))
              and bool((entry.get("confirmation") or {}).get("zh"))
              and bool((entry.get("confirmation") or {}).get("en")))
        check("%s declares parameters" % entry["id"],
              bool(entry.get("parameters")), len(entry.get("parameters") or []))

    listed = {entry["id"] for entry in scaffold.list_models()}
    check("scaffold list exposes non-L1 models",
          {"ogden", "yeoh", "hashin", "cdp", "umat"}.issubset(listed), sorted(listed))

    built = scaffold.build_scaffold("ogden")
    text = built["markdown"]
    check("ogden scaffold is titled in Chinese", "材料脚手架" in text and "Ogden" in text)
    check("ogden scaffold lists tier", "(L2)" in text)
    check("ogden scaffold has parameter table", "| `mu1` |" in text and "| `d1` |" in text)
    check("ogden scaffold has checklist", "建模前检查清单" in text and "- [ ] " in text)
    check("ogden scaffold has manual sign-off", "人工确认流程" in text and "签字确认" in text)
    check("ogden scaffold marks manual confirmation", built["manualConfirmation"] is True)
    check("ogden scaffold has no Fortran file", "for" not in built["files"], built["files"])

    english = scaffold.build_scaffold("ogden", lang="en")["markdown"]
    check("english scaffold uses English section titles",
          "Material scaffold" in english and "Pre-run checklist" in english
          and "Manual confirmation" in english)
    check("english scaffold keeps parameter ids", "| `mu1` |" in english)

    umat = scaffold.build_scaffold("umat")
    check("umat scaffold declares the Fortran skeleton",
          umat["files"].get("for") == "umat_stub.for", umat["files"])

    workdir = tempfile.mkdtemp(prefix="simspec_scaffold_")
    try:
        written = scaffold.write_scaffold("umat", workdir)
        check("umat scaffold writes the markdown",
              os.path.isfile(written["markdown"]))
        check("umat scaffold writes the Fortran stub",
              os.path.isfile(written["for"]))
        with open(written["for"], "r", encoding="ascii") as handle:
            stub = handle.read()
        check("stub has the UMAT signature", "SUBROUTINE UMAT(" in stub)
        check("stub includes ABA_PARAM.INC", "INCLUDE 'ABA_PARAM.INC'" in stub)
        check("stub documents PROPS", "PROPS(NPROPS)" in stub)
        check("stub mentions the consistent tangent", "DDSDDE" in stub)

        hashin_dir = os.path.join(workdir, "hashin")
        hashin_written = scaffold.write_scaffold("hashin", hashin_dir, lang="en")
        check("hashin scaffold writes a single markdown",
              os.path.isfile(hashin_written["markdown"])
              and "for" not in hashin_written)
        check("hashin scaffold names L3",
              open(hashin_written["markdown"], encoding="utf-8").read().count("(L3)") >= 1)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    try:
        scaffold.build_scaffold("no_such_model")
        check("unknown model raises", False)
    except scaffold.ScaffoldError:
        check("unknown model raises", True)

    broken_root = tempfile.mkdtemp(prefix="simspec_catalog_")
    try:
        models_dir = os.path.join(broken_root, "models")
        os.makedirs(models_dir)
        with open(os.path.join(models_dir, "bad.json"), "w", encoding="utf-8") as handle:
            json.dump({"id": "bad", "kind": "model", "tier": "L2",
                       "name": {"zh": "坏", "en": "Bad"}}, handle)
        try:
            catalog.entries("models", root=broken_root)
            check("L2 entry without checklist is rejected", False)
        except catalog.CatalogError as exc:
            check("L2 entry without checklist is rejected",
                  "summary" in str(exc) or "checklist" in str(exc), str(exc))
    finally:
        shutil.rmtree(broken_root, ignore_errors=True)

    print("")
    if FAILURES:
        print("FAILED: %d/%d checks" % (len(FAILURES), CHECKS))
        return 1
    print("OK  %d/%d checks passed" % (CHECKS, CHECKS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
