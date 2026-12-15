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
        "geometry": {
            "source": "existing", "sourceModel": "Model-1",
            "partName": "Specimen", "instanceName": "Specimen-1",
            "scale": 1.0, "selectionMode": "named",
            "bottomSet": "Bottom", "topSet": "Top",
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


def compression_spec():
    """Valid compression scenario (cylinder PLA specimen)."""
    return {
        "specVersion": "1.0",
        "analysisType": "compression_uniaxial",
        "unitSystem": "mm-N-MPa",
        "meta": {"title": "PLA 压缩", "confidence": "L1", "notes": []},
        "geometry": {
            "source": "existing", "sourceModel": "Model-1",
            "partName": "Specimen", "instanceName": "Specimen-1",
            "scale": 1.0, "selectionMode": "named",
            "bottomSet": "Bottom", "topSet": "Top",
        },
        "material": {
            "name": "PLA", "model": "isotropic_plastic", "density": 1.24e-9,
            "youngsModulus": 3500, "poissonRatio": 0.35, "yieldStrength": 60,
            "plasticTable": [[60.0, 0.0], [65.0, 0.01]],
        },
        "mesh": {"elementSize": 1.0, "elementType": "C3D8R",
                 "hourglassControl": "enhanced"},
        "step": {
            "type": "static_general", "timePeriod": 1.0, "initialInc": 0.01,
            "minInc": 1e-8, "maxInc": 0.1, "maxNumInc": 10000, "nlgeom": True,
        },
        "boundary": {"bottomCondition": "encastre", "topDisplacement": 3,
                     "platenFriction": 0.1},
        "output": {"fieldOutput": True, "historyOutput": True, "energy": True},
        "job": {"name": "SimSpec-2", "cpus": 4, "memoryPercent": 80},
    }


def bending_spec():
    """Valid three-point bending scenario (beam PLA specimen)."""
    return {
        "specVersion": "1.0",
        "analysisType": "three_point_bending",
        "unitSystem": "mm-N-MPa",
        "meta": {"title": "PLA 三点弯", "confidence": "L1", "notes": []},
        "geometry": {
            "source": "existing", "sourceModel": "Model-1",
            "partName": "Specimen", "instanceName": "Specimen-1",
            "scale": 1.0, "selectionMode": "named",
            "supportLeftSet": "Support-L", "supportRightSet": "Support-R",
            "punchSet": "Punch",
        },
        "material": {
            "name": "PLA", "model": "isotropic_plastic", "density": 1.24e-9,
            "youngsModulus": 3500, "poissonRatio": 0.35, "yieldStrength": 60,
            "plasticTable": [[60.0, 0.0], [65.0, 0.01]],
        },
        "mesh": {"elementSize": 1.0, "elementType": "C3D8R",
                 "hourglassControl": "enhanced"},
        "step": {
            "type": "static_general", "timePeriod": 1.0, "initialInc": 0.01,
            "minInc": 1e-8, "maxInc": 0.1, "maxNumInc": 10000, "nlgeom": True,
        },
        "boundary": {"supportType": "rollers", "punchDisplacement": 5},
        "output": {"fieldOutput": True, "historyOutput": True, "energy": True},
        "job": {"name": "SimSpec-3", "cpus": 4, "memoryPercent": 80},
    }
