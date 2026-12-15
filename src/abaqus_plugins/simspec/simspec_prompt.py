"""Render a validated spec into the two human/LLM-facing artefacts.

* ``prompt.md`` -- the readable specification: parameters, units, validation
  result, review hints and acceptance criteria.
* ``plan.md``   -- the deterministic build order with the actual numbers.

Both are derived from the spec only; neither calls Abaqus. This keeps the
"one spec -> everything" contract and makes the output diffable in git.
"""

import simspec_catalog as catalog
import simspec_fieldtypes as fieldtypes
import simspec_spec as spec_mod

__all__ = ["render_prompt", "render_plan", "render_package", "review_hints"]

_L10N = {
    "zh": {
        "doc_title": "# 仿真规格说明：%s",
        "meta": "## 元信息",
        "params": "## 参数",
        "catalog": "## 目录候选（%s · %s）",
        "catalog_item": "- %s（%s）",
        "validation": "## 校验结果",
        "review": "## 审阅建议",
        "acceptance": "## 验收判据",
        "plan_title": "# 建模步骤：%s",
        "col_item": "项目", "col_value": "取值", "col_unit": "单位", "col_note": "说明",
        "col_field": "字段", "col_param": "参数",
        "ok": "通过", "failed": "未通过",
        "pending": "待填",
        "rows": "%d 行",
        "no_issues": "无问题",
        "no_hints": "无",
        "errors_block": "> 该 spec 尚未通过校验，以下问题必须先修复，不能直接用于建模。",
        "version": "spec 版本", "analysis": "场景", "units": "单位制",
        "confidence": "置信级别", "summary": "问题统计",
        "step": "步骤",
        "scenario": "## 场景说明",
        "scenario_checks": "检查清单",
        "scenario_source": "依据",
        "scenario_only_spec": "> 本版本只生成规格与检查清单，不自动建模。",
    },
    "en": {
        "doc_title": "# Simulation specification: %s",
        "meta": "## Metadata",
        "params": "## Parameters",
        "catalog": "## Catalog candidates (%s · %s)",
        "catalog_item": "- %s (%s)",
        "validation": "## Validation",
        "review": "## Review hints",
        "acceptance": "## Acceptance criteria",
        "plan_title": "# Build plan: %s",
        "col_item": "Item", "col_value": "Value", "col_unit": "Unit", "col_note": "Note",
        "col_field": "Field", "col_param": "Parameter",
        "ok": "passed", "failed": "failed",
        "pending": "pending",
        "rows": "%d rows",
        "no_issues": "none",
        "no_hints": "none",
        "errors_block": "> This spec has not passed validation; fix the issues below before building.",
        "version": "spec version", "analysis": "Scenario", "units": "Unit system",
        "confidence": "Confidence", "summary": "Issue summary",
        "step": "Step",
        "scenario": "## Scenario",
        "scenario_checks": "Checklist",
        "scenario_source": "Reference",
        "scenario_only_spec": "> This release only renders the spec and checklist; it does not build the model.",
    },
}


def _t(lang):
    return _L10N["en" if lang == "en" else "zh"]


def _label(field, lang):
    return field.get("labelEn") if lang == "en" else field.get("label")


def _fmt(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return "%.6g" % value
    if isinstance(value, int):
        return str(value)
    return str(value)


def _cell(value):
    """Escape a markdown table cell."""
    return _fmt(value).replace("|", "\\|").replace("\n", " ")


def _section_body(spec, section_id, schema=None):
    body = spec.get(section_id)
    return body if isinstance(body, dict) else {}


def render_prompt(spec, schema, lang="zh"):
    """Return the markdown specification text."""
    text = _t(lang)
    report = spec_mod.validate_spec(spec, schema)
    lines = [text["doc_title"] % schema.title_for(lang), ""]

    lines.extend([
        text["meta"], "",
        "| %s | %s |" % (text["col_item"], text["col_value"]),
        "| --- | --- |",
        "| %s | %s |" % (text["version"], spec.get("specVersion")),
        "| %s | %s |" % (text["analysis"], schema.analysis_type),
        "| %s | %s |" % (text["units"], spec.get("unitSystem")),
        "| %s | %s |" % (text["confidence"],
                         _section_body(spec, "meta").get("confidence", "L1")),
        "| %s | %d error / %d warning |" % (
            text["summary"], len(report.errors), len(report.warnings)),
        "",
    ])

    if not report.ok():
        lines.extend([text["errors_block"], ""])

    lines.extend([text["params"], ""])
    for section in schema.sections:
        lines.append("### %s" % section.title_for(lang))
        lines.append("")
        lines.append("| %s | %s | %s |" % (text["col_param"], text["col_value"], text["col_unit"]))
        lines.append("| --- | --- | --- |")
        body = _section_body(spec, section.id)
        for field in section.fields:
            value = body.get(field["id"])
            unit = field.get("unit") or ""
            if value is None:
                shown = "—（%s）" % text["pending"] if lang != "en" else "— (%s)" % text["pending"]
            elif field["type"] == "table":
                shown = text["rows"] % len(value)
            elif field["type"] == "enum":
                shown = _enum_label(field, value, lang)
            else:
                shown = _cell(value)
            lines.append("| %s | %s | %s |" % (_label(field, lang), shown, unit))
        lines.append("")
        for field in section.fields:
            value = body.get(field["id"])
            if field["type"] == "table" and isinstance(value, list):
                lines.extend(_table_block(field, value, lang))
                lines.append("")

    lines.extend(_scenario_block(schema, lang))
    lines.extend(_catalog_block(schema, lang))

    lines.extend([text["validation"], ""])
    if report.issues:
        for issue in report.issues:
            lines.append("- [%s] `%s` (%s) %s"
                         % (issue.severity, issue.path, issue.code, issue.render(lang)))
    else:
        lines.append(text["no_issues"])
    lines.append("")

    lines.extend([text["review"], ""])
    hints = review_hints(spec, schema, lang)
    lines.extend(["- " + hint for hint in hints] if hints else [text["no_hints"]])
    lines.append("")

    lines.extend([text["acceptance"], ""])
    lines.extend(["- " + item for item in _acceptance(spec, schema, lang)])
    lines.append("")
    return "\n".join(lines)


def _scenario_block(schema, lang):
    """Describe the catalog scenario this schema belongs to (when known)."""
    text = _t(lang)
    try:
        entry = catalog.get_entry("scenarios", schema.analysis_type)
    except catalog.CatalogError:
        entry = None
    if not entry:
        return []
    lines = ["%s（%s）" % (text["scenario"], entry["id"]), ""]
    lines.append(entry["name"].get(lang) or entry["name"]["zh"])
    lines.append("")
    summary = entry["summary"].get(lang) or entry["summary"]["zh"]
    lines.append(summary)
    lines.append("")
    lines.append("%s：" % text["scenario_checks"])
    checks = entry["checks"].get(lang) or entry["checks"]["zh"]
    for item in checks:
        lines.append("- " + item)
    if entry.get("source"):
        lines.append("")
        lines.append("%s：%s" % (text["scenario_source"], entry["source"]))
    if not entry.get("executable"):
        lines.append("")
        lines.append(text["scenario_only_spec"])
    lines.append("")
    return lines


def _catalog_block(schema, lang):
    """List catalog candidates for every catalog-linked field of the schema."""
    text = _t(lang)
    lines = []
    for section, field in schema.fields():
        kind = field.get("catalog")
        if not kind:
            continue
        try:
            candidates = catalog.entries(kind)
        except catalog.CatalogError:
            candidates = []
        if not candidates:
            continue
        lines.extend([text["catalog"] % (section.title_for(lang),
                                         field.label(lang)), ""])
        for entry in candidates:
            name = entry["name"].get(lang) or entry["name"].get("zh")
            lines.append(text["catalog_item"] % (name, entry["id"]))
        lines.append("")
    return lines


def _enum_label(field, value, lang):
    for choice in field.get("choices") or []:
        if choice.get("value") == value:
            return choice.get("labelEn") if lang == "en" else choice.get("label")
    return _fmt(value)


def _table_block(field, rows, lang):
    lines = []
    columns = field.get("columns") or []
    header = "| " + " | ".join(
        (column.get("labelEn") if lang == "en" else column.get("label")) or column.get("id")
        for column in columns) + " |"
    lines.append(header)
    lines.append("| " + " | ".join("---" for _ in columns) + " |")
    for row in rows:
        lines.append("| " + " | ".join(_cell(cell) for cell in row) + " |")
    return lines


def _acceptance(spec, schema, lang):
    zh = lang != "en"
    items = []
    if zh:
        items.append("加载过程中的动能与内能之比 ALLKE/IE 应小于 5%（准静态判据）。")
        items.append("底端与顶端反力之和应近似为零（力平衡）。")
        items.append("分析步全程无 cut-back 警告；出现则先减小初始增量步。")
        items.append("在标距段提取名义应力-应变：σ = RF/A₀，ε = ΔL/L₀。")
        if schema.analysis_type == "tensile_uniaxial":
            items.append("终止条件：载荷降至峰值的 60% 或达到指定位移。")
    else:
        items.append("Kinetic/internal energy ratio ALLKE/IE must stay below 5% (quasi-static).")
        items.append("Reaction forces at bottom and top must sum to zero (force balance).")
        items.append("No cut-back warnings during the step; reduce the initial increment if any appear.")
        items.append("Extract nominal stress-strain in the gauge section: σ = RF/A0, ε = ΔL/L0.")
        if schema.analysis_type == "tensile_uniaxial":
            items.append("Stop at 60% of peak load or at the specified displacement.")
    return items


def review_hints(spec, schema, lang):
    """Deterministic review hints; returns a list of localized strings."""
    zh = lang != "en"
    hints = []
    geometry = _section_body(spec, "geometry")
    mesh = _section_body(spec, "mesh")
    step = _section_body(spec, "step")
    material = _section_body(spec, "material")
    output = _section_body(spec, "output")
    boundary = _section_body(spec, "boundary")

    if geometry.get("selectionMode") == "auto":
        hints.append("边界区域按包围盒自动选择；若几何摆放/坐标与默认假设不符，请改用已命名集合。"
                     if zh else
                     "Regions are picked from the bounding box; use named sets if the "
                     "part is not aligned with the global axes.")
    if geometry.get("source") == "file":
        hints.append("几何文件路径相对 spec.json 所在目录解析；该模式需要 CAE 图形会话。"
                     if zh else
                     "Geometry file paths resolve against the spec.json folder; "
                     "this source needs an Abaqus/CAE GUI session.")

    table = material.get("plasticTable")
    if isinstance(table, list) and table:
        stresses = [row[0] for row in table]
        if any(b < a for a, b in zip(stresses, stresses[1:])):
            hints.append("塑性表的真应力应单调不减。" if zh
                         else "True stress in the plasticity table must be non-decreasing.")
        if abs(table[0][1]) > 1e-12:
            hints.append("塑性表第一行的塑性应变应为 0。" if zh
                         else "The first plasticity row must start at zero plastic strain.")

    period = step.get("timePeriod")
    increment = step.get("initialInc")
    if period and increment and period / float(increment) > 1e6:
        hints.append("按初始增量步推算的步数过多，建议增大初始增量步。" if zh
                     else "Estimated step count is very high; increase the initial increment.")

    if output and output.get("energy") is False:
        hints.append("未开启能量输出，无法检查准静态能量比。" if zh
                     else "Energy output is off, so the quasi-static energy check is impossible.")

    displacement = boundary.get("topDisplacement")
    if displacement is None:
        displacement = boundary.get("punchDisplacement")
    span = geometry.get("span")
    if (step and step.get("nlgeom") is False and displacement and span
            and float(displacement) > 0.1 * float(span)):
        hints.append("位移较大但未开启几何非线性。" if zh
                     else "Displacement is large but nonlinear geometry is off.")
    return hints


def _part_bullets(spec, schema, lang):
    """Describe the geometry source (existing part or external file)."""
    zh = lang != "en"
    geometry = _section_body(spec, "geometry")

    def g(key):
        value = geometry.get(key)
        return _fmt(value) if value is not None else "—"

    source_field = specimen_field(schema, "geometry", "source")
    mode_field = specimen_field(schema, "geometry", "selectionMode")
    selection = _enum_label(mode_field, geometry.get("selectionMode"), lang)
    if geometry.get("source") == "file":
        head = ("从外部几何文件导入部件 %s（缩放 %s，路径 %s）。"
                % (g("partName"), g("scale"), g("geometryFile"))) if zh else \
               ("Import part %s from geometry file %s (scale %s)."
                % (g("partName"), g("geometryFile"), g("scale")))
    else:
        head = ("复制已有模型 %s 中的部件 %s（缩放 %s）。"
                % (g("sourceModel"), g("partName"), g("scale"))) if zh else \
               ("Copy part %s from existing model %s (scale %s)."
                % (g("partName"), g("sourceModel"), g("scale")))
    items = [head, ("装配实例 %s；边界区域选择方式：%s（%s）。"
                    % (g("instanceName"), selection,
                       source_field.get("id") and _enum_label(source_field, geometry.get("source"), lang)))
             if zh else
             ("Instance %s; region selection: %s." % (g("instanceName"), selection))]
    if schema.analysis_type == "three_point_bending" and \
            geometry.get("selectionMode") == "auto":
        items.append(("自动选择跨距 %s mm、压头半径 %s mm。"
                      % (g("span"), g("punchRadius"))) if zh else
                     ("Auto regions use span %s mm, punch radius %s mm."
                      % (g("span"), g("punchRadius"))))
    return items


def render_plan(spec, schema, lang="zh"):
    """Return the deterministic build plan (markdown)."""
    text = _t(lang)
    zh = lang != "en"
    material = _section_body(spec, "material")
    mesh = _section_body(spec, "mesh")
    step = _section_body(spec, "step")
    boundary = _section_body(spec, "boundary")
    output = _section_body(spec, "output")
    job = _section_body(spec, "job")

    def g(body, key, default="—"):
        value = body.get(key)
        return _fmt(value) if value is not None else default

    lines = [text["plan_title"] % schema.title_for(lang), ""]
    steps = []
    if zh:
        steps.append(("1. 部件", _part_bullets(spec, schema, "zh")))
        steps.append(("2. 材料", [
            "名称 %s；本构 %s。" % (g(material, "name"),
                                  _enum_label(specimen_field(schema, "material", "model"), material.get("model"), "zh")),
            "密度 %s t/mm³，弹性模量 %s MPa，泊松比 %s。"
            % (g(material, "density"), g(material, "youngsModulus"), g(material, "poissonRatio")),
            "屈服强度 %s MPa；塑性表 %s。"
            % (g(material, "yieldStrength", "—"), _table_text(material, "plasticTable", "zh")),
        ]))
        steps.append(("3. 截面与装配", ["创建均质实体截面并指派到部件，装配一个实例。"]))
        steps.append(("4. 分析步", [
            "通用静力分析，时长 %s s，初始增量 %s，最小 %s，最大 %s，上限 %s 步。"
            % (g(step, "timePeriod"), g(step, "initialInc"), g(step, "minInc"),
               g(step, "maxInc"), g(step, "maxNumInc")),
            "几何非线性：%s。" % g(step, "nlgeom"),
        ]))
        if schema.analysis_type == "three_point_bending":
            steps.append(("5. 边界与载荷", [
                "支撑类型：%s。"
                % _enum_label(specimen_field(schema, "boundary", "supportType"),
                              boundary.get("supportType"), "zh"),
                "压头位移 %s mm。" % g(boundary, "punchDisplacement"),
            ]))
        else:
            steps.append(("5. 边界与载荷", [
                "底端：%s。" % _enum_label(specimen_field(schema, "boundary", "bottomCondition"),
                                          boundary.get("bottomCondition"), "zh"),
                "顶端施加位移 %s mm。" % g(boundary, "topDisplacement"),
            ]))
        steps.append(("6. 网格", [
            "全局单元尺寸 %s mm；单元类型 %s；沙漏控制 %s。"
            % (g(mesh, "elementSize"),
               _enum_label(specimen_field(schema, "mesh", "elementType"), mesh.get("elementType"), "zh"),
               _enum_label(specimen_field(schema, "mesh", "hourglassControl"), mesh.get("hourglassControl"), "zh")),
        ]))
        steps.append(("7. 输出", [
            "场输出：%s；历史输出 RF-位移：%s；能量：%s。"
            % (g(output, "fieldOutput"), g(output, "historyOutput"), g(output, "energy")),
        ]))
        steps.append(("8. 作业", ["作业名 %s；并行核数 %s；内存上限 %s%%。"
                                % (g(job, "name"), g(job, "cpus"), g(job, "memoryPercent"))]))
    else:
        steps.append(("1. Part", _part_bullets(spec, schema, "en")))
        steps.append(("2. Material", [
            "Name %s; model %s." % (g(material, "name"),
                                    _enum_label(specimen_field(schema, "material", "model"), material.get("model"), "en")),
            "Density %s t/mm^3, E %s MPa, nu %s."
            % (g(material, "density"), g(material, "youngsModulus"), g(material, "poissonRatio")),
            "Yield %s MPa; plasticity table %s."
            % (g(material, "yieldStrength", "—"), _table_text(material, "plasticTable", "en")),
        ]))
        steps.append(("3. Section and assembly", ["Create a homogeneous solid section, assign it, instance once."]))
        steps.append(("4. Step", [
            "Static general, period %s s, initial %s, min %s, max %s, %s increments max."
            % (g(step, "timePeriod"), g(step, "initialInc"), g(step, "minInc"),
               g(step, "maxInc"), g(step, "maxNumInc")),
            "NLGEOM: %s." % g(step, "nlgeom"),
        ]))
        if schema.analysis_type == "three_point_bending":
            steps.append(("5. Boundary and load", [
                "Support type: %s."
                % _enum_label(specimen_field(schema, "boundary", "supportType"),
                              boundary.get("supportType"), "en"),
                "Punch displacement %s mm." % g(boundary, "punchDisplacement"),
            ]))
        else:
            steps.append(("5. Boundary and load", [
                "Bottom: %s." % _enum_label(specimen_field(schema, "boundary", "bottomCondition"),
                                            boundary.get("bottomCondition"), "en"),
                "Top displacement %s mm." % g(boundary, "topDisplacement"),
            ]))
        steps.append(("6. Mesh", [
            "Global size %s mm; element %s; hourglass %s."
            % (g(mesh, "elementSize"),
               _enum_label(specimen_field(schema, "mesh", "elementType"), mesh.get("elementType"), "en"),
               _enum_label(specimen_field(schema, "mesh", "hourglassControl"), mesh.get("hourglassControl"), "en")),
        ]))
        steps.append(("7. Output", [
            "Field: %s; history RF-U: %s; energy: %s."
            % (g(output, "fieldOutput"), g(output, "historyOutput"), g(output, "energy")),
        ]))
        steps.append(("8. Job", ["Name %s; cpus %s; memory %s%%."
                                % (g(job, "name"), g(job, "cpus"), g(job, "memoryPercent"))]))

    for title, body in steps:
        lines.append("## " + title)
        for item in body:
            lines.append("- " + item)
        lines.append("")
    return "\n".join(lines)


def specimen_field(schema, section_id, field_id):
    """Look up a field dict for enum labelling (``{}`` when absent)."""
    section = schema.section(section_id)
    if section is None:
        return {}
    return section.field(field_id) or {}


def _table_text(body, key, lang):
    value = body.get(key)
    if not isinstance(value, list):
        return "—"
    return ("%d rows" % len(value)) if lang == "en" else ("%d 行" % len(value))


def render_package(spec, schema, lang="zh"):
    """Return ``{"prompt": str, "plan": str, "report": dict}`` for one spec."""
    report = spec_mod.validate_spec(spec, schema)
    return {
        "prompt": render_prompt(spec, schema, lang),
        "plan": render_plan(spec, schema, lang),
        "report": report.as_dict(lang),
    }
