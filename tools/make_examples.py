"""Write the example specs under ``examples/`` (author tool, not used at runtime).

Run with the bundled Python::

    abaqus python tools/make_examples.py

Every example is a complete spec: load it, edit a few numbers, hand it to the
plug-in (or to ``tests/build_inp_noGUI.py``) and you get a full CAE model.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src", "abaqus_plugins", "simspec"))

import simspec_catalog  # noqa: E402
import simspec_schema  # noqa: E402
import simspec_spec  # noqa: E402

EXAMPLES = (
    # file name, schema, material catalog id, overrides
    ("pla_tensile", "tensile_uniaxial", None,
     {"geometry.source": "file",
      "geometry.geometryFile": "geometry/tensile_plate.step",
      "boundary.topDisplacement": 2.0,
      "job.name": "SimSpec-pla-tensile"}),
    ("tpu_tensile", "tensile_uniaxial", "tpu",
     {"material.name": "TPU", "geometry.source": "file",
      "geometry.geometryFile": "geometry/tensile_plate.step",
      "boundary.topDisplacement": 10.0, "job.name": "SimSpec-tpu-tensile"}),
    ("pla_compression", "compression_uniaxial", None,
     {"geometry.source": "file",
      "geometry.geometryFile": "geometry/compression_cylinder.step",
      "boundary.topDisplacement": 2.0, "job.name": "SimSpec-pla-compression"}),
    ("tpu_compression", "compression_uniaxial", "tpu",
     {"material.name": "TPU", "geometry.source": "file",
      "geometry.geometryFile": "geometry/compression_cylinder.step",
      "boundary.topDisplacement": 6.0,
      "job.name": "SimSpec-tpu-compression"}),
    ("pla_bending", "three_point_bending", None,
     {"geometry.source": "file",
      "geometry.geometryFile": "geometry/bending_beam.step",
      "boundary.punchDisplacement": 3.0,
      "job.name": "SimSpec-pla-bending"}),
)


def deep_set(spec, dotted, value):
    section, field = dotted.split(".", 1)
    if section not in spec:
        spec[section] = {}
    spec[section][field] = value


def main():
    outdir = os.path.join(ROOT, "examples")
    if not os.path.isdir(outdir):
        os.makedirs(outdir)
    for name, schema_id, material_id, overrides in EXAMPLES:
        schema = simspec_schema.load_schema(schema_id)
        spec = simspec_spec.default_spec(schema)
        if material_id:
            entry = simspec_catalog.get_entry("materials", material_id)
            simspec_catalog.apply_document(entry, spec)
        for dotted, value in overrides.items():
            deep_set(spec, dotted, value)
        path = os.path.join(outdir, name + ".json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(spec, handle, ensure_ascii=False, indent=2)
        report = simspec_spec.validate_spec(spec, schema)
        print("%-18s %s  (%d issues)" % (name, path, len(report.issues)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
