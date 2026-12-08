"""Write the three demo specs to tests/build/ for the CAE round-trip."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fixtures  # noqa: E402

OUT = os.path.join(HERE, "build")
if not os.path.isdir(OUT):
    os.makedirs(OUT)

for name, factory in (("tensile", fixtures.valid_spec),
                      ("compression", fixtures.compression_spec),
                      ("bending", fixtures.bending_spec)):
    path = os.path.join(OUT, name + "_spec.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(factory(), handle, ensure_ascii=False, indent=2)
    print(path)
