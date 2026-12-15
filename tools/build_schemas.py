"""Authoring tool: generate the scenario schemas under ``generated/schemas/``.

Schemas are plain JSON at run time; this script only exists so the three
scenarios share one definition of the common sections (material, mesh, step,
output, job) and stay consistent.  After editing, run::

    D:\\SIMULIA\\Commands\\abaqus.bat python tools\\build_schemas.py

and commit both this script and the generated JSON.
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "src", "abaqus_plugins", "simspec",
                       "generated", "schemas")

SCHEMA_VERSION = "1.0"
UNIT_SYSTEM = "mm-N-MPa"


def field(field_id, field_type, label, label_en, **extra):
    data = {"id": field_id, "type": field_type, "label": label,
            "labelEn": label_en}
    data.update(extra)
    return data


def section(section_id, title, title_en, fields):
    return {"id": section_id, "title": title, "titleEn": title_en,
            "fields": fields}


def enum(field_id, label, label_en, choices, **extra):
    return field(field_id, "enum", label, label_en,
                 choices=[{"value": value, "label": zh, "labelEn": en}
                          for value, zh, en in choices], **extra)


def material_section():
    return section("material", "材料", "Material", [
        field("name", "text", "材料名称", "Material name", required=True,
              maxLength=40, default="PLA", catalog="materials"),
        enum("model", "本构模型", "Constitutive model", [
            ("linear_elastic", "线弹性", "Linear elastic"),
            ("isotropic_plastic", "各向同性弹塑性", "Isotropic plasticity"),
            ("hyperelastic_mooney", "超弹性 Mooney-Rivlin",
             "Hyperelastic Mooney-Rivlin"),
        ], required=True, default="isotropic_plastic"),
        field("density", "float", "密度", "Density", unit="t/mm^3",
              min=1e-12, max=1e-3, default=1.24e-9),
        field("youngsModulus", "float", "弹性模量", "Young's modulus",
              unit="MPa", required=True, min=1, max=1000000, default=3500,
              warnOutside=[100, 500000]),
        field("poissonRatio", "float", "泊松比", "Poisson ratio",
              required=True, min=-0.999, max=0.4999, default=0.35),
        field("yieldStrength", "float", "屈服强度", "Yield stress", unit="MPa",
              min=0.1, max=5000, default=60,
              requiredIf={"field": "model", "equals": "isotropic_plastic"}),
        field("plasticTable", "table", "塑性表（真应力 / 塑性应变）",
              "Plasticity table (true stress / plastic strain)",
              minRows=1, maxRows=200,
              requiredIf={"field": "model", "equals": "isotropic_plastic"},
              default=[[60.0, 0.0], [65.0, 0.01]],
              columns=[
                  {"id": "stress", "type": "float", "label": "真应力 MPa",
                   "labelEn": "True stress MPa", "unit": "MPa",
                   "min": 0.1, "max": 100000},
                  {"id": "plasticStrain", "type": "float", "label": "塑性应变",
                   "labelEn": "Plastic strain", "min": 0, "max": 10},
              ]),
        field("c10", "float", "C10", "C10", unit="MPa", min=1e-6, max=100000,
              default=8.0,
              requiredIf={"field": "model", "equals": "hyperelastic_mooney"}),
        field("c01", "float", "C01", "C01", unit="MPa", min=0.0, max=100000,
              default=2.0,
              requiredIf={"field": "model", "equals": "hyperelastic_mooney"}),
        field("d1", "float", "D1（0 = 完全不可压缩）", "D1 (0 = fully incompressible)",
              unit="1/MPa", min=0.0, max=1.0, default=0.0,
              requiredIf={"field": "model", "equals": "hyperelastic_mooney"}),
    ])


def mesh_section():
    return section("mesh", "网格", "Mesh", [
        field("elementSize", "float", "全局单元尺寸", "Global element size",
              unit="mm", min=0.05, max=100, default=1.0),
        enum("elementType", "单元类型", "Element type", [
            ("C3D8R", "C3D8R 减缩积分", "C3D8R reduced integration"),
            ("C3D8", "C3D8 完全积分", "C3D8 full integration"),
            ("C3D10", "C3D10 二阶四面体", "C3D10 quadratic tet"),
        ], default="C3D8R"),
        enum("hourglassControl", "沙漏控制", "Hourglass control", [
            ("enhanced", "增强型", "Enhanced"),
            ("stiffness", "刚度型", "Stiffness"),
            ("viscous", "粘性", "Viscous"),
        ], default="enhanced"),
    ])


def step_section():
    return section("step", "分析步", "Step", [
        enum("type", "分析类型", "Analysis type", [
            ("static_general", "通用静力", "Static, general"),
        ], required=True, default="static_general"),
        field("timePeriod", "float", "加载时长", "Time period", unit="s",
              min=1e-6, max=10000, default=1.0),
        field("initialInc", "float", "初始增量步", "Initial increment",
              unit="s", min=1e-9, max=10000, default=0.01),
        field("minInc", "float", "最小增量步", "Minimum increment", unit="s",
              min=1e-12, max=10000, default=1e-8),
        field("maxInc", "float", "最大增量步", "Maximum increment", unit="s",
              min=1e-9, max=10000, default=0.1),
        field("maxNumInc", "int", "最大增量步数", "Maximum increments",
              min=10, max=1000000, default=10000),
        field("nlgeom", "bool", "几何非线性", "Nonlinear geometry", default=True),
    ])


def output_section():
    return section("output", "输出请求", "Output requests", [
        field("fieldOutput", "bool", "场输出（S / E / PE）",
              "Field output (S / E / PE)", default=True),
        field("historyOutput", "bool", "历史输出（RF-位移）",
              "History output (RF-displacement)", default=True),
        field("energy", "bool", "能量输出", "Energy output", default=True),
    ])


def job_section():
    return section("job", "作业", "Job", [
        field("name", "text", "作业名", "Job name", required=True,
              maxLength=40, default="SimSpec-1"),
        field("cpus", "int", "并行核数", "CPUs", min=1, max=64, default=4),
        field("memoryPercent", "int", "内存占用上限 %", "Memory limit %",
              min=10, max=90, default=80),
    ])


def geometry_section(extra_fields):
    """External geometry (file or an existing model part) + region choice."""
    fields = [
        enum("source", "几何来源", "Geometry source", [
            ("existing", "已有模型中的部件", "Existing model part"),
            ("file", "外部几何文件", "Geometry file"),
        ], required=True, default="existing"),
        field("sourceModel", "text", "源模型名", "Source model name",
              requiredIf={"field": "source", "equals": "existing"},
              maxLength=40, default="Model-1"),
        field("partName", "text", "部件名", "Part name", required=True,
              maxLength=40, default="Specimen"),
        field("instanceName", "text", "实例名", "Instance name", required=True,
              maxLength=40, default="Specimen-1"),
        field("geometryFile", "text", "几何文件路径", "Geometry file path",
              requiredIf={"field": "source", "equals": "file"}, maxLength=500,
              help="支持 STEP/IGES/ACIS/Parasolid/CATIA/SolidWorks/ProE；"
                   "相对路径相对 spec.json 所在目录",
              helpEn="STEP/IGES/ACIS/Parasolid/CATIA/SolidWorks/ProE; "
                     "relative paths resolve against the spec.json folder"),
        field("scale", "float", "几何缩放系数", "Geometry scale",
              min=0.001, max=100, default=1.0),
        enum("selectionMode", "边界区域选择方式", "Region selection", [
            ("auto", "按包围盒自动选择", "Auto (bounding box)"),
            ("named", "使用已命名集合", "Named sets"),
        ], required=True, default="auto"),
    ]
    fields.extend(extra_fields)
    return section("geometry", "几何与区域", "Geometry and regions", fields)


def named_set_fields(prefix, labels):
    fields = []
    for suffix, (label, label_en, default) in labels.items():
        fields.append(field(prefix + suffix, "text", label, label_en,
                            requiredIf={"field": "selectionMode",
                                        "equals": "named"},
                            maxLength=80, default=default))
    return fields


COMMON_CHECKS = [
    {
        "type": "less_than", "a": "step.minInc", "b": "step.initialInc",
        "message": "最小增量步必须小于初始增量步",
        "messageEn": "Minimum increment must be smaller than the initial increment",
    },
    {
        "type": "less_or_equal", "a": "step.initialInc", "b": "step.maxInc",
        "message": "初始增量步必须不大于最大增量步",
        "messageEn": "Initial increment must not exceed the maximum increment",
    },
]


def schema(schema_id, title, title_en, description, description_en,
           geometry, boundary, checks):
    return {
        "schemaVersion": SCHEMA_VERSION,
        "id": schema_id,
        "analysisType": schema_id,
        "title": title,
        "titleEn": title_en,
        "description": description,
        "descriptionEn": description_en,
        "unitSystem": UNIT_SYSTEM,
        "sections": [geometry, material_section(), mesh_section(),
                     step_section(), boundary, output_section(), job_section()],
        "checks": list(checks) + list(COMMON_CHECKS),
    }


def tensile_schema():
    geometry = geometry_section(named_set_fields("", {
        "bottomSet": ("底端集合名", "Bottom set name", "Bottom"),
        "topSet": ("顶端集合名", "Top set name", "Top"),
    }))
    boundary = section("boundary", "边界与载荷", "Boundary and load", [
        enum("bottomCondition", "底端约束", "Bottom constraint", [
            ("encastre", "完全固定", "Encastre"),
            ("symmetry", "对称约束", "Symmetry"),
        ], required=True, default="encastre"),
        field("topDisplacement", "float", "顶端位移", "Top displacement",
              unit="mm", required=True, min=1e-6, max=1000, default=5),
    ])
    checks = []
    return schema("tensile_uniaxial", "单轴拉伸", "Uniaxial tension",
                  "使用已有部件或外部几何文件，一端固定、另一端施加位移载荷，加载至断裂或指定位移。",
                  "Uses an existing part or an external geometry file, bottom fixed, top driven by displacement until fracture or a given displacement.",
                  geometry, boundary, checks)


def compression_schema():
    geometry = geometry_section(named_set_fields("", {
        "bottomSet": ("底端集合名", "Bottom set name", "Bottom"),
        "topSet": ("顶端集合名", "Top set name", "Top"),
    }))
    boundary = section("boundary", "边界与载荷", "Boundary and load", [
        enum("bottomCondition", "底端约束", "Bottom constraint", [
            ("encastre", "完全固定", "Encastre"),
            ("roller", "只约束法向", "Normal only"),
        ], required=True, default="encastre"),
        field("topDisplacement", "float", "压缩位移", "Compression displacement",
              unit="mm", required=True, min=1e-6, max=1000, default=5),
        field("platenFriction", "float", "压板摩擦系数", "Platen friction",
              min=0.0, max=1.0, default=0.1),
    ])
    checks = []
    return schema("compression_uniaxial", "单轴压缩", "Uniaxial compression",
                  "使用已有部件或外部几何文件置于两压板之间，下端固定、上端压缩，记录载荷-位移与横向膨胀。",
                  "Uses an existing part or an external geometry file between two platens, bottom fixed, top compressed; records load-displacement and lateral expansion.",
                  geometry, boundary, checks)


def bending_schema():
    geometry = geometry_section(
        named_set_fields("", {
            "supportLeftSet": ("左支座集合名", "Left support set name",
                               "Support-L"),
            "supportRightSet": ("右支座集合名", "Right support set name",
                                "Support-R"),
            "punchSet": ("压头集合名", "Punch set name", "Punch"),
        }) + [
            field("span", "float", "跨距（自动选择用）", "Support span (auto)",
                  unit="mm", min=1, max=5000, default=60,
                  requiredIf={"field": "selectionMode", "equals": "auto"}),
            field("punchRadius", "float", "压头半径（自动选择用）",
                  "Punch radius (auto)", unit="mm", min=0.05, max=500,
                  default=5,
                  requiredIf={"field": "selectionMode", "equals": "auto"}),
        ])
    boundary = section("boundary", "边界与载荷", "Boundary and load", [
        enum("supportType", "支撑类型", "Support type", [
            ("rollers", "滚动支撑", "Roller supports"),
            ("fixed", "固定支撑", "Fixed supports"),
        ], required=True, default="rollers"),
        field("punchDisplacement", "float", "压头位移", "Punch displacement",
              unit="mm", required=True, min=1e-6, max=1000, default=10),
    ])
    checks = [
        {"type": "less_than", "a": "geometry.punchRadius", "b": "geometry.span",
         "message": "压头半径必须小于跨距",
         "messageEn": "Punch radius must be smaller than the support span"},
    ]
    return schema("three_point_bending", "三点弯曲", "Three-point bending",
                  "使用已有部件或外部几何文件，在三点弯曲夹具下压至指定位移，用于测定弯曲模量与层间强度。",
                  "Uses an existing part or an external geometry file under a three-point bending fixture driven to a given displacement; used for flexural modulus and interlaminar strength.",
                  geometry, boundary, checks)


def write_schema(doc):
    path = os.path.join(OUT_DIR, doc["id"] + ".json")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(doc, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return path


def main():
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    for builder in (tensile_schema, compression_schema, bending_schema):
        path = write_schema(builder())
        print("wrote %s" % path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
