"""Catalog tests: loading, lookup, document application and spec warnings."""

import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN_DIR = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")
sys.path.insert(0, PLUGIN_DIR)
sys.path.insert(0, HERE)

import fixtures  # noqa: E402
import simspec_catalog as catalog  # noqa: E402
import simspec_schema  # noqa: E402
import simspec_spec  # noqa: E402

FAILURES = []


def check(name, condition, detail=""):
    if condition:
        print("PASS  %s" % name)
    else:
        FAILURES.append(name)
        print("FAIL  %s  %s" % (name, detail))


def main():
    data = catalog.load_catalog()
    check("two kinds are loaded", set(data) == {"materials", "models"}, sorted(data))
    check("bundled materials include PLA and TPU",
          {"pla", "tpu"} <= {m["id"] for m in data["materials"]},
          sorted(m["id"] for m in data["materials"]))
    check("bundled models include the three presets",
          {"von_mises_plastic", "mooney_rivlin", "ogden"} <= {m["id"] for m in data["models"]},
          sorted(m["id"] for m in data["models"]))

    check("every entry carries both names",
          all(m["name"].get("zh") and m["name"].get("en") for m in data["materials"]))
    check("entries are discovered with a stable id",
          catalog.get_entry("materials", "pla")["id"] == "pla")

    check("lookup is case-insensitive", catalog.find("materials", "PLA") is not None)
    check("lookup matches aliases", catalog.find("materials", "聚乳酸") is not None)
    check("lookup misses unknown names", catalog.find("materials", "unobtainium") is None)

    schema = simspec_schema.load_schema("tensile_uniaxial")
    spec = fixtures.valid_spec()
    check("default spec carries the PLA name", spec["material"]["name"] == "PLA")

    pla = catalog.get_entry("materials", "pla")
    before = copy.deepcopy(pla)
    catalog.apply_document(pla, spec)
    check("material preset fills properties",
          spec["material"]["youngsModulus"] == 3500, spec["material"].get("youngsModulus"))
    check("applying a preset does not mutate the catalog", pla == before)

    tpu_spec = simspec_spec.default_spec(schema)
    catalog.apply_document(catalog.get_entry("materials", "tpu"), tpu_spec)
    check("TPU preset switches the material model",
          tpu_spec["material"]["model"] == "hyperelastic_mooney",
          tpu_spec["material"].get("model"))
    check("TPU preset fills the Mooney constants",
          tpu_spec["material"]["c10"] == 8.0 and tpu_spec["material"]["c01"] == 2.0,
          tpu_spec["material"].get("c10"))

    report = simspec_spec.validate_spec(fixtures.valid_spec(), schema)
    check("known material name produces no catalog warning",
          all(issue.code != "SPEC_W_CATALOG" for issue in report.warnings),
          [issue.render("zh") for issue in report.warnings])

    bad = fixtures.valid_spec()
    bad["material"]["name"] = "UNOBTAINIUM-42"
    report = simspec_spec.validate_spec(bad, schema)
    catalog_warnings = [w for w in report.warnings if w.code == "SPEC_W_CATALOG"]
    check("unknown material name warns", len(catalog_warnings) == 1, len(catalog_warnings))
    check("warning names the offending path",
          catalog_warnings[0].path == "material.name", catalog_warnings[0].path)
    check("warning names the unknown value",
          "UNOBTAINIUM-42" in catalog_warnings[0].render("zh"),
          catalog_warnings[0].render("zh"))

    bad_schema = copy.deepcopy(schema.doc)
    for section in bad_schema["sections"]:
        for field in section["fields"]:
            if field["id"] == "name" and section["id"] == "material":
                field["catalog"] = "widgets"
    problems = simspec_schema.validate_schema(bad_schema)
    check("unknown catalog kind is rejected",
          any("widgets" in problem for problem in problems), problems)

    check("models expose their tier",
          catalog.get_entry("models", "ogden")["tier"] in ("L1", "L2", "L3"))

    print("-" * 60)
    if FAILURES:
        print("%d checks failed" % len(FAILURES))
        return 1
    print("catalog test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
