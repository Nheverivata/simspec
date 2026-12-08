"""Plan snapshot regression (pure Python, no CAE).

``simspec_model.build_plan`` must be deterministic: the same spec has to produce
the same op list, warnings and job name.  Snapshots live in ``tests/snapshots/``
and are regenerated with::

    abaqus python tests\\inp_snapshot.py --update

Review a snapshot diff like a code review: it is exactly what a changed builder
would do to every user's model.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PLUGIN = os.path.join(REPO, "src", "abaqus_plugins", "simspec")
sys.path.insert(0, HERE)
sys.path.insert(0, PLUGIN)

import fixtures  # noqa: E402
import simspec_model  # noqa: E402
import simspec_schema  # noqa: E402

SNAPSHOTS = os.path.join(HERE, "snapshots")

CASES = (
    ("tensile_uniaxial", fixtures.valid_spec),
    ("compression_uniaxial", fixtures.compression_spec),
    ("three_point_bending", fixtures.bending_spec),
)


def payload(schema_id, spec):
    plan = simspec_model.build_plan(
        spec, simspec_schema.load_schema(schema_id), "zh")
    return {
        "name": plan.name,
        "ops": plan.ops,
        "warnings": [warning.get("code") for warning in plan.warnings],
    }


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv):
    update = "--update" in argv
    if not os.path.isdir(SNAPSHOTS):
        os.makedirs(SNAPSHOTS)
    failures = 0
    for schema_id, factory in CASES:
        path = os.path.join(SNAPSHOTS, schema_id + ".json")
        text = dump(payload(schema_id, factory()))
        if update:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
            print("updated %s" % path)
            continue
        if not os.path.isfile(path):
            print("FAIL %s: snapshot missing (run with --update)" % schema_id)
            failures += 1
            continue
        with open(path, "r", encoding="utf-8") as handle:
            stored = handle.read()
        if stored == text:
            print("ok   %s" % schema_id)
            continue
        failures += 1
        print("FAIL %s: plan differs from the snapshot" % schema_id)
        for old, new in zip(stored.splitlines(), text.splitlines()):
            if old != new:
                print("  snapshot: %s" % old[:160])
                print("  current : %s" % new[:160])
                break
    print()
    if update:
        return 0
    if failures:
        print("%d snapshot(s) differ; review the diff and run with --update "
              "if the change is intended" % failures)
        return 1
    print("plan snapshots match")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
