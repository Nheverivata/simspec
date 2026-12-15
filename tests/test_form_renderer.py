"""Tests for the schema-driven form renderer, using the stubbed GUI modules.

The renderer is the contract between the JSON catalog and CAE: every field type
must produce exactly one control, and reading the controls back must reproduce
the spec values without conversion surprises.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "stubs"))
sys.path.insert(0, HERE)

import fixtures  # noqa: E402

import abaqusConstants  # noqa: E402  (the stub)
import abaqusGui  # noqa: E402  (the stub)
import simspec_form_renderer as renderer_mod  # noqa: E402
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


class FakeForm(object):
    pass


class FakeParent(object):
    pass


def build(renderer, schema, spec):
    parent = FakeParent()
    for section in schema.sections:
        renderer.build_section(section, parent, spec)
    controls = {}
    for section in schema.sections:
        for control in renderer.controls[section.id]:
            controls[(section.id, control.field["id"])] = control
    return controls


def main():
    schema = schema_mod.load_schema("tensile_uniaxial")
    spec = fixtures.valid_spec()

    renderer = renderer_mod.FormRenderer(FakeForm(), "zh")
    controls = build(renderer, schema, spec)

    expected_fields = len(list(schema.fields()))
    check("one control per field", renderer.count() == expected_fields,
          "%d != %d" % (renderer.count(), expected_fields))

    modulus = controls[("material", "youngsModulus")]
    check("float field uses AFXTextField",
          isinstance(modulus.widget, abaqusGui.AFXTextField))
    check("float label carries units", "[MPa]" in modulus.widget.labelText,
          modulus.widget.labelText)
    check("float widget displays the primed default",
          modulus.widget.getText() in ("3500", "3500.0"), modulus.widget.getText())

    cpus = controls[("job", "cpus")]
    check("int field uses integer text field",
          isinstance(cpus.widget, abaqusGui.AFXTextField)
          and cpus.widget.opts == abaqusConstants.AFXTEXTFIELD_INTEGER)

    name = controls[("material", "name")]
    check("text field uses AFXTextField",
          isinstance(name.widget, abaqusGui.AFXTextField))
    check("text widget displays the primed default", name.widget.getText() == u"PLA",
          name.widget.getText())

    nlgeom = controls[("step", "nlgeom")]
    check("bool field uses FXCheckButton",
          isinstance(nlgeom.widget, abaqusGui.FXCheckButton))
    check("bool field starts checked", nlgeom.widget.getCheck() == 1)

    source_control = controls[("geometry", "source")]
    check("enum field uses AFXComboBox",
          isinstance(source_control.widget, abaqusGui.AFXComboBox))
    check("enum combo lists translated choices",
          source_control.widget.items == [u"已有模型中的部件", u"外部几何文件"],
          source_control.widget.items)
    check("enum combo starts on the spec value",
          source_control.widget.getItemText(source_control.widget.getCurrentItem())
          == u"已有模型中的部件",
          source_control.widget.getCurrentItem())

    table = controls[("material", "plasticTable")]
    check("table field preserves rows", table.get() == [[60.0, 0.0], [65.0, 0.01]])

    # Simulate the user editing widgets and pressing OK.
    name.widget.setText("PLA-X")
    modulus.widget.setText("210000")
    cpus.widget.setText("8")
    nlgeom.widget.setCheck(0)
    source_control.widget.setCurrentItem(u"外部几何文件")

    renderer.apply_to(spec)
    check("text value round-trips", spec["material"]["name"] == "PLA-X",
          spec["material"]["name"])
    check("float value is a float",
          spec["material"]["youngsModulus"] == 210000.0
          and isinstance(spec["material"]["youngsModulus"], float))
    check("int value is an int",
          spec["job"]["cpus"] == 8 and isinstance(spec["job"]["cpus"], int))
    check("bool value round-trips", spec["step"]["nlgeom"] is False,
          spec["step"]["nlgeom"])
    check("enum value maps back to its code", spec["geometry"]["source"] == "file",
          spec["geometry"]["source"])
    check("table rows survive apply", spec["material"]["plasticTable"] == [[60.0, 0.0], [65.0, 0.01]])

    # Untouched spec reproduces its own values.
    fresh = fixtures.valid_spec()
    renderer2 = renderer_mod.FormRenderer(FakeForm(), "en")
    controls2 = build(renderer2, schema, fresh)
    renderer2.apply_to(fresh)
    check("untouched spec keeps its values",
          fresh["material"]["youngsModulus"] == 3500
          and fresh["job"]["name"] == "SimSpec-1"
          and fresh["geometry"]["source"] == "existing")

    check("english labels are used", "Young's modulus" in
          controls2[("material", "youngsModulus")].widget.labelText,
          controls2[("material", "youngsModulus")].widget.labelText)
    check("english enum labels are used",
          controls2[("geometry", "source")].widget.getItemText(
              controls2[("geometry", "source")].widget.getCurrentItem())
          == "Existing model part",
          controls2[("geometry", "source")].widget.getCurrentItem())

    try:
        renderer_mod.create_control(FakeForm(), FakeParent(),
                                    {"id": "x", "type": "bogus"}, None)
    except ValueError:
        check("unknown field type is rejected", True)
    else:
        check("unknown field type is rejected", False)

    print("-" * 60)
    if FAILURES:
        print("%d/%d checks failed" % (len(FAILURES), CHECKS))
        return 1
    print("%d/%d checks passed" % (CHECKS, CHECKS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
