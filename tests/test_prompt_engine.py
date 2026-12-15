"""Tests for the prompt/plan renderer (spec -> prompt.md + plan.md)."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fixtures  # noqa: E402

import simspec_prompt as prompt_mod  # noqa: E402
import simspec_schema as schema_mod  # noqa: E402

FAILURES = []
CHECKS = 0


def check(name, condition, detail=""):
    global CHECKS
    CHECKS += 1
    if condition:
        print("PASS  %s" % name)
    else:
        FAILURES.append((name, detail))
        print("FAIL  %s  %s" % (name, detail))


def main():
    schema = schema_mod.load_schema("tensile_uniaxial")
    spec = fixtures.valid_spec()

    text = prompt_mod.render_prompt(spec, schema, "zh")
    check("prompt has Chinese title", "# 仿真规格说明：单轴拉伸" in text)
    check("prompt contains unit system", "mm-N-MPa" in text)
    check("prompt contains material name", "PLA" in text)
    check("prompt renders modulus value", "| 弹性模量 | 3500 | MPa |" in text, text[:2000])
    check("prompt renders enum label", "已有模型中的部件" in text)
    check("prompt renders plasticity sub-table", "| 60 | 0 |" in text)
    check("prompt reports no validation problems", "无问题" in text)
    check("prompt lists acceptance criteria", "## 验收判据" in text)

    plan = prompt_mod.render_plan(spec, schema, "zh")
    check("plan has ordered steps", "## 1. 部件" in plan and "## 8. 作业" in plan)
    check("plan carries element type", "C3D8R" in plan)
    check("plan carries job name", "SimSpec-1" in plan)
    check("plan carries increment limit", "10000" in plan)
    check("plan summarises table rows", "塑性表 2 行" in plan, plan)

    text_en = prompt_mod.render_prompt(spec, schema, "en")
    check("english prompt title",
          "# Simulation specification: Uniaxial tension" in text_en)
    check("english prompt has validation section", "## Validation" in text_en)
    check("english prompt translates enum label", "Existing model part" in text_en)

    plan_en = prompt_mod.render_plan(spec, schema, "en")
    check("english plan title", "# Build plan: Uniaxial tension" in plan_en)
    check("english plan section", "## 1. Part" in plan_en and "## 8. Job" in plan_en)

    # Auto region picking triggers a review hint (geometry source now external).
    coarse = fixtures.valid_spec()
    coarse["geometry"]["selectionMode"] = "auto"
    hints = prompt_mod.review_hints(coarse, schema, "zh")
    check("auto regions produce a review hint",
          any("包围盒" in hint for hint in hints), hints)
    coarse_text = prompt_mod.render_prompt(coarse, schema, "zh")
    check("hint appears in prompt", "包围盒" in coarse_text)

    # Non-monotonic plasticity table triggers a hint, not an error.
    bad_table = fixtures.valid_spec()
    bad_table["material"]["plasticTable"] = [[65.0, 0.0], [60.0, 0.01]]
    check("non-monotonic table hints",
          any("单调" in hint for hint in prompt_mod.review_hints(bad_table, schema, "zh")))

    # An invalid spec must be flagged in the document itself.
    broken = fixtures.valid_spec()
    broken["material"]["youngsModulus"] = -1
    broken_text = prompt_mod.render_prompt(broken, schema, "zh")
    check("invalid spec is flagged in prompt", "尚未通过校验" in broken_text)
    check("invalid spec lists the error", "SPEC_E_RANGE" in broken_text)

    package = prompt_mod.render_package(spec, schema, "zh")
    check("package has prompt/plan/report",
          set(package) == {"prompt", "plan", "report"})
    check("package report is ok", package["report"]["ok"] is True)

    print("-" * 60)
    if FAILURES:
        print("%d/%d checks failed" % (len(FAILURES), CHECKS))
        return 1
    print("%d/%d checks passed" % (CHECKS, CHECKS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
