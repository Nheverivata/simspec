# -*- coding: utf-8 -*-
"""Generate the M6 scenario catalog and the two extra L1 schemas.

Run:  abaqus.bat python tools/make_catalog_scenarios.py
The generated files are committed; this script exists so the schemas can be
regenerated after a template change instead of hand-editing 500-line JSONs.
"""

import copy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCHEMAS = os.path.join(ROOT, "src", "abaqus_plugins", "simspec", "generated", "schemas")
CATALOG = os.path.join(ROOT, "src", "abaqus_plugins", "simspec", "catalog", "scenarios")


def load(name):
    with open(os.path.join(SCHEMAS, name), "r", encoding="utf-8") as handle:
        return json.load(handle)


def section(doc, section_id):
    for item in doc["sections"]:
        if item["id"] == section_id:
            return item
    raise KeyError(section_id)


def float_field(field_id, label, label_en, unit, required=True, minimum=1,
                maximum=500, default=20):
    out = {"id": field_id, "type": "float", "label": label, "labelEn": label_en,
           "unit": unit, "required": required, "min": minimum, "max": maximum,
           "default": default}
    return out


def tensile_strip():
    doc = copy.deepcopy(load("tensile_uniaxial.json"))
    doc["id"] = "tensile_strip"
    doc["analysisType"] = "tensile_strip"
    doc["title"] = "条状试样拉伸"
    doc["titleEn"] = "Strip tension"
    doc["description"] = ("等宽矩形条状试样（无哑铃过渡），一端固支、另一端施加位移；"
                          "适合薄膜、片材、打印件的快速拉伸对比。")
    doc["descriptionEn"] = ("Rectangular strip without dogbone shoulders, one end fixed, "
                            "the other driven by displacement; a quick comparison for "
                            "films, sheets and printed parts.")
    specimen = section(doc, "specimen")
    keep = ("length", "width", "thickness")
    specimen["fields"] = [field for field in specimen["fields"]
                          if field["id"] in keep]
    doc["checks"] = [check for check in doc["checks"]
                     if str(check.get("a", "")).startswith("step.")]
    return doc


def compression_block():
    doc = copy.deepcopy(load("compression_uniaxial.json"))
    doc["id"] = "compression_block"
    doc["analysisType"] = "compression_block"
    doc["title"] = "块体压缩"
    doc["titleEn"] = "Block compression"
    doc["description"] = ("长方体试样置于两平板之间压缩，底面固支、顶面施加压下位移；"
                          "常用于泡沫、橡胶与打印件的压缩模量/屈服对比。")
    doc["descriptionEn"] = ("Rectangular block compressed between platens, bottom fixed and "
                            "top driven by displacement; a quick compression comparison for "
                            "foams, rubbers and printed parts.")
    specimen = section(doc, "specimen")
    specimen["fields"] = [
        float_field("length", "长（X）", "Length (X)", "mm", default=20),
        float_field("width", "宽（Y）", "Width (Y)", "mm", default=20),
        float_field("height", "高（Z）", "Height (Z)", "mm", default=20),
        {"id": "platenFriction", "type": "float", "label": "压板摩擦系数",
         "labelEn": "Platen friction", "unit": "—", "required": True,
         "min": 0, "max": 1, "default": 0.1},
    ]
    doc["checks"] = [check for check in doc["checks"]
                     if str(check.get("a", "")).startswith("step.")]
    return doc


SCENARIOS = [
    {
        "id": "tensile_uniaxial", "tier": "L1", "schema": "tensile_uniaxial",
        "executable": True, "family": "quasi_static",
        "name": {"zh": "单轴拉伸", "en": "Uniaxial tension"},
        "summary": {"zh": "哑铃形或矩形试样，下端固支、上端位移加载，至断裂或指定位移。",
                    "en": "Dogbone or rectangular specimen, bottom fixed, top displacement-driven."},
        "checks": {
            "zh": ["断裂位置应落在标距段内", "弹性模量取 0.05%–0.25% 应变区间",
                   "检查夹持段是否有明显应力集中"],
            "en": ["Fracture should fall inside the gauge section",
                   "Take the modulus from the 0.05%-0.25% strain window",
                   "Check stress concentration at the grips"]},
        "source": "GB/T 1040.2 / ISO 527-2",
    },
    {
        "id": "tensile_strip", "tier": "L1", "schema": "tensile_strip",
        "executable": True, "family": "quasi_static",
        "name": {"zh": "条状试样拉伸", "en": "Strip tension"},
        "summary": {"zh": "等宽条状试样，适合薄膜/片材/打印件；无哑铃过渡，断裂位置更随机。",
                    "en": "Equal-width strip for films, sheets and printed parts."},
        "checks": {
            "zh": ["条状试样断在夹持根部属夹具效应，需剔除", "建议同时报名义应力-应变与原位视频",
                   "厚宽比 < 1:5 时注意平面应力假设"],
            "en": ["A break at the grip is a fixture effect: discard it",
                   "Report nominal stress-strain and, ideally, in-situ video",
                   "Mind plane-stress assumptions when thickness/width < 1:5"]},
        "source": "ASTM D882 (adapt)",
    },
    {
        "id": "compression_uniaxial", "tier": "L1", "schema": "compression_uniaxial",
        "executable": True, "family": "quasi_static",
        "name": {"zh": "单轴压缩", "en": "Uniaxial compression"},
        "summary": {"zh": "圆柱试样置于压板间压缩，适合泡沫/橡胶/聚合物的模量与屈服对比。",
                    "en": "Cylindrical specimen compressed between platens."},
        "checks": {
            "zh": ["高度/直径 ≥ 2 以减少端部约束影响", "记录压板摩擦（有/无润滑）",
                   "泡沫需报平台应力与致密化应变"],
            "en": ["Height/diameter >= 2 to reduce end constraints",
                   "Record platen friction (lubricated or not)",
                   "For foams report plateau stress and densification strain"]},
        "source": "ASTM D695 / ISO 604",
    },
    {
        "id": "compression_block", "tier": "L1", "schema": "compression_block",
        "executable": True, "family": "quasi_static",
        "name": {"zh": "块体压缩", "en": "Block compression"},
        "summary": {"zh": "长方体试样压缩，几何更接近实际打印件/缓冲块。",
                    "en": "Rectangular block compression, closer to printed or cushioning parts."},
        "checks": {
            "zh": ["长宽不等时注意两个方向的约束差异", "高宽比 < 1 时端部摩擦影响显著",
                   "泡沫/橡胶建议用位移控制并限制最大压缩率"],
            "en": ["Unequal length/width means different constraints per direction",
                   "End friction dominates when height/width < 1",
                   "Use displacement control and cap the compression ratio"]},
        "source": "ISO 604 (adapt)",
    },
    {
        "id": "three_point_bending", "tier": "L1", "schema": "three_point_bending",
        "executable": True, "family": "quasi_static",
        "name": {"zh": "三点弯曲", "en": "Three-point bending"},
        "summary": {"zh": "矩形梁两支点+压头，报弯曲模量与弯曲强度。",
                    "en": "Rectangular beam on two supports with a central punch."},
        "checks": {
            "zh": ["跨距/厚度建议 16:1（ISO 178）", "压头与支点半径会影响局部压痕",
                   "断裂后检查是否伴随层间/剪切破坏"],
            "en": ["Span/thickness around 16:1 (ISO 178)",
                   "Punch and support radii bias local indentation",
                   "After fracture check for delamination or shear failure"]},
        "source": "ISO 178 / ASTM D790",
    },
    {
        "id": "shpb_compression", "tier": "L2", "schema": "", "executable": False,
        "family": "dynamic",
        "name": {"zh": "分离式霍普金森压杆（SHPB）", "en": "Split Hopkinson pressure bar"},
        "summary": {"zh": "高应变率（10^2–10^4 /s）压缩；需入射/透射杆与波形整形，"
                         "当前版本只生成规格与检查清单，不自动建模。",
                    "en": "High-strain-rate compression; bars and pulse shaping are manual "
                          "in this release - spec and checklist only."},
        "checks": {
            "zh": ["一维应力波假设：试样长径比 0.5–1.0", "检查透射信号信噪比与弥散校正",
                   "用三波法或二波法处理，明确所用公式"],
            "en": ["1-D wave assumption: specimen length/diameter 0.5-1.0",
                   "Check transmitted signal SNR and dispersion correction",
                   "State whether two-wave or three-wave reduction is used"]},
        "source": "Kolsky bar practice",
    },
    {
        "id": "double_lap_shear", "tier": "L2", "schema": "", "executable": False,
        "family": "joint",
        "name": {"zh": "双搭接剪切", "en": "Double-lap shear"},
        "summary": {"zh": "胶接/焊接接头的剪切强度；需建胶层或接触，当前只给规格与清单。",
                    "en": "Shear strength of bonded/welded joints; adhesive layer or contact "
                          "is manual in this release."},
        "checks": {
            "zh": ["搭接长度 > 5×胶层厚度以减小端部效应", "记录胶层厚度与固化工艺",
                   "检查偏心加载引起的附加弯矩"],
            "en": ["Overlap > 5x bondline thickness to limit end effects",
                   "Record bondline thickness and cure schedule",
                   "Check secondary bending from eccentric loading"]},
        "source": "ASTM D3528 (adapt)",
    },
    {
        "id": "dma", "tier": "L2", "schema": "", "executable": False,
        "family": "dynamic",
        "name": {"zh": "动态力学分析（DMA）", "en": "Dynamic mechanical analysis"},
        "summary": {"zh": "温度/频率扫描测储能/损耗模量与 tanδ；当前版本给规格与检查清单。",
                    "en": "Temperature/frequency sweeps for storage/loss moduli and tan delta; "
                          "spec and checklist only."},
        "checks": {
            "zh": ["确认线性黏弹区（应变扫描）", "升温速率与频率要记录并保持一致",
                   "tanδ 峰温与玻璃化转变的判定方法要写明"],
            "en": ["Confirm the linear viscoelastic region first",
                   "Record and keep heating rate and frequency consistent",
                   "State how Tg is read from the tan delta peak"]},
        "source": "ISO 6721",
    },
    {
        "id": "creep", "tier": "L2", "schema": "", "executable": False,
        "family": "time_dependent",
        "name": {"zh": "单轴蠕变", "en": "Uniaxial creep"},
        "summary": {"zh": "恒载下的时间相关变形；需 Prony/幂律参数，当前给规格与清单。",
                    "en": "Time-dependent deformation under constant load; Prony/power-law "
                          "parameters are manual in this release."},
        "checks": {
            "zh": ["加载时间要远短于蠕变时间（否则含加载段修正）", "至少 3 个应力水平拟合",
                   "记录环境温度波动"],
            "en": ["Loading time must be much shorter than creep time",
                   "Fit with at least three stress levels",
                   "Log the ambient temperature variation"]},
        "source": "ISO 899-1",
    },
    {
        "id": "biaxial_tension", "tier": "L3", "schema": "", "executable": False,
        "family": "multiaxial",
        "name": {"zh": "双轴拉伸", "en": "Biaxial tension"},
        "summary": {"zh": "十字试样双向加载，用于各向异性/屈服面标定；需自定义夹具与边界。",
                    "en": "Cruciform specimen loaded in two directions for yield-surface "
                          "calibration; custom fixture and BCs required."},
        "checks": {
            "zh": ["十字臂开槽以把应变集中到中心区", "用 DIC 验证中心区应变均匀性",
                   "至少 3 个加载比例（1:0、1:1、0:1、1:-1）"],
            "en": ["Slit the arms so strain concentrates in the centre",
                   "Use DIC to verify centre strain uniformity",
                   "Cover at least three load ratios (1:0, 1:1, 0:1, 1:-1)"]},
        "source": "ISO 16842 (adapt)",
    },
    {
        "id": "fatigue_paris", "tier": "L3", "schema": "", "executable": False,
        "family": "fatigue",
        "name": {"zh": "疲劳裂纹扩展（Paris）", "en": "Fatigue crack growth (Paris)"},
        "summary": {"zh": "预制裂纹 + 循环载荷，拟合 da/dN-ΔK；需 XFEM/VCCT 或用户子程序。",
                    "en": "Pre-crack plus cyclic load to fit da/dN vs delta-K; XFEM/VCCT or "
                          "user subroutines required."},
        "checks": {
            "zh": ["先做裂纹尖端网格收敛", "应力比 R 与频率要记录", "区分门槛区/稳态区/失稳区"],
            "en": ["Run a crack-tip mesh convergence first",
                   "Record stress ratio R and frequency",
                   "Separate threshold, steady and unstable regions"]},
        "source": "ASTM E647",
    },
    {
        "id": "thermal_mechanical", "tier": "L3", "schema": "", "executable": False,
        "family": "multiphysics",
        "name": {"zh": "热-力耦合", "en": "Thermo-mechanical coupling"},
        "summary": {"zh": "温度场与应力场耦合（顺序耦合或全耦合）；需传热参数与热膨胀。",
                    "en": "Coupled thermal-stress analysis (sequential or fully coupled); "
                          "heat-transfer and expansion data required."},
        "checks": {
            "zh": ["先做纯传热验证温度场", "确认参考温度与初始温度", "检查热应变与约束的相互作用"],
            "en": ["Validate the temperature field with a pure heat-transfer run",
                   "Confirm reference and initial temperatures",
                   "Check interaction between thermal strain and constraints"]},
        "source": "Abaqus coupled temperature-displacement",
    },
]


def write_json(path, payload):
    directory = os.path.dirname(path)
    if not os.path.isdir(directory):
        os.makedirs(directory)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def main():
    write_json(os.path.join(SCHEMAS, "tensile_strip.json"), tensile_strip())
    write_json(os.path.join(SCHEMAS, "compression_block.json"), compression_block())
    for entry in SCENARIOS:
        entry.setdefault("schema", "")
        write_json(os.path.join(CATALOG, entry["id"] + ".json"), entry)
    print("schemas: tensile_strip, compression_block")
    print("scenarios: %d" % len(SCENARIOS))


if __name__ == "__main__":
    main()