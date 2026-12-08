"""Shared test fixtures: import the plug-in modules and build a valid spec."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN_DIR = os.path.join(ROOT, "src", "abaqus_plugins", "simspec")
if PLUGIN_DIR not in sys.path:
    sys.path.insert(0, PLUGIN_DIR)


def valid_spec():
    """A complete, valid tensile spec used by several test modules."""
    return {
        "specVersion": "1.0",
        "analysisType": "tensile_uniaxial",
        "unitSystem": "mm-N-MPa",
        "meta": {"title": "PLA 拉伸", "confidence": "L1", "notes": []},
        "specimen": {
            "form": "dogbone", "length": 115, "width": 25, "thickness": 4,
            "gaugeLength": 50, "gaugeWidth": 6,
        },
        "material": {
            "name": "PLA", "model": "isotropic_plastic", "density": 1.24e-9,
            "youngsModulus": 3500, "poissonRatio": 0.35, "yieldStrength": 60,
            "plasticTable": [[60.0, 0.0], [65.0, 0.01]],
        },
        "mesh": {"elementSize": 1.0, "elementType": "C3D8R", "hourglassControl": "enhanced"},
        "step": {
            "type": "static_general", "timePeriod": 1.0, "initialInc": 0.01,
            "minInc": 1e-8, "maxInc": 0.1, "maxNumInc": 10000, "nlgeom": True,
        },
        "boundary": {"bottomCondition": "encastre", "topDisplacement": 5},
        "output": {"fieldOutput": True, "historyOutput": True, "energy": True},
        "job": {"name": "SimSpec-1", "cpus": 4, "memoryPercent": 80},
    }
