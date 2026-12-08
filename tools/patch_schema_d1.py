"""Add the optional D1 field to the material section of every schema."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(sys.argv[0])) if sys.argv else os.getcwd()
ROOT = os.path.abspath(os.path.join(HERE, "..", "src", "abaqus_plugins",
                                    "simspec", "generated", "schemas"))

OLD = '''          "max": 100000,
          "default": 2.0,
          "requiredIf": {
            "field": "model",
            "equals": "hyperelastic_mooney"
          }
        }
      ]'''

NEW = '''          "max": 100000,
          "default": 2.0,
          "requiredIf": {
            "field": "model",
            "equals": "hyperelastic_mooney"
          }
        },
        {
          "id": "d1",
          "type": "float",
          "label": "D1（0 = 完全不可压缩）",
          "labelEn": "D1 (0 = fully incompressible)",
          "unit": "1/MPa",
          "min": 0.0,
          "max": 1.0,
          "default": 0.0,
          "requiredIf": {
            "field": "model",
            "equals": "hyperelastic_mooney"
          }
        }
      ]'''

patched = 0
for name in sorted(os.listdir(ROOT)):
    if not name.endswith(".json"):
        continue
    path = os.path.join(ROOT, name)
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read()
    count = text.count(OLD)
    if count != 1:
        print("SKIP %s (marker count %d)" % (name, count))
        continue
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text.replace(OLD, NEW))
    patched += 1
    print("patched %s" % name)

print("%d schema(s) patched" % patched)
