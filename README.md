# SimSpec — Abaqus Simulation Spec Assistant

> An Abaqus/CAE plug-in that turns a simulation request into a **strict, machine-checkable
> specification**, then into a complete Abaqus model — without letting a language model
> invent parameters.

Status: **M6 done (v0.12.1)** — five executable L1 scenarios (tension,
strip tension, compression, block compression, three-point bending) across two material
families, each opened from its own entry under **Plug-ins → SimSpec**, verified
end-to-end inside Abaqus/CAE 2024. Seven L2/L3 scenarios are catalogued as spec +
checklist only (`catalog/scenarios/`).

## Why

Free-form "ask an LLM to write an Abaqus script" fails in ways that are hard to notice:
invented parameters, unit drift, silently wrong element types. SimSpec inverts the flow:

1. collect a **spec** (`spec.json`) with controlled vocabulary, units and ranges;
2. validate it (missing values are errors, not guesses);
3. derive a human-readable prompt, an execution plan and a report;
4. build the model **deterministically** from the plan and write a runnable input deck.

Same spec in, same model out.

## Architecture at a glance

```
GUI (AFX form, schema-driven)          plain Python, no CAE needed
   │  spec.json / prompt.md / plan.md / report.md
   ▼
simspec_model.build_plan(spec, schema) → ModelPlan (op list, approximations)
   │
   ▼
simspec_executor.execute_plan(plan)    CAE kernel only
   │
   ▼
SimSpec-<n>.inp → Abaqus/Standard
```

Adding an analysis type is a JSON schema + one builder function; the form, the prompt,
the validation and the report follow automatically.

## Install (Windows, Abaqus 2024)

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\install.ps1
```

The plug-in lands in `%USERPROFILE%\abaqus_plugins\simspec` (user scope, no admin rights).
An existing installation is backed up to `simspec.bak-<timestamp>` first; remove it with
`tools\uninstall.ps1`. Then start Abaqus/CAE and look for **Plug-ins → SimSpec**.

## Quick start

1. **Plug-ins → SimSpec → New simulation spec: <scenario>** (one entry per
   executable scenario).
2. Fill in the form (specimen / material / mesh / step / boundary / output / job).
3. Tick *Build CAE model and write the input deck*, then **OK**.
4. Open `%USERPROFILE%\.simspec\out\<job-name>\report.md`.
5. Need to find a scenario, material or model? **Plug-ins → SimSpec → Search...**
   accepts keywords (AND across id, names, aliases, summaries, parameters) with a
   scope filter.  Every plug-in entry now lives under the single **SimSpec**
   submenu.

Five ready-to-use specs live in `examples/`: PLA/TPU × tension/compression, plus a
three-point bending case.

## Capability tiers

| Tier | Meaning | Examples |
|---|---|---|
| L1 | generated and regression-tested | isotropic/kinematic hardening, Johnson-Cook, hyperelasticity, Prony, DP/MC, Cam-clay, CDP, crushable foam, Hyperfoam, SMA, piezoelectric, Hashin/Tsai-Wu, thermo-mechanical |
| L2 | generated, key items need human confirmation | VCCT, cohesive delamination, progressive damage, Mullins/hysteresis, coupled heating, additive paths |
| L3 | spec + checklist + placeholder input only | UMAT / VUMAT / UMATHT / VUMATHT / UEL / USDFLD (need a Fortran compiler) |

Today the working set is deliberately small: single-step static tension/compression/
bending (incl. strip and block geometry variants) with `linear_elastic`,
`isotropic_plastic` and `hyperelastic_mooney`. Everything else is catalogued and
**refuses to build** instead of silently degrading.

## Material scaffolds (L2/L3)

Higher-order hyperelasticity, damage (Hashin/CDP) and UMAT demand calibrated
parameters and a formal review, so the plug-in **never builds them**. Instead each
model gets its own entry under `Plug-ins -> SimSpec -> Scaffold: <model>`
(currently Ogden, Yeoh, Hashin, CDP, UMAT):

- the dialog shows the tier, how many parameters are required and how many
  manual sign-off steps the model carries;
- OK writes `out\scaffold\material_<id>.md`: the parameter contract (meaning,
  unit, required), the pre-run checklist, the manual confirmation and sign-off
  flow, and the reference;
- UMAT additionally writes `umat_stub.for`, a fixed-format Abaqus/Standard
  skeleton with the `SUBROUTINE UMAT` signature, `ABA_PARAM.INC` and a PROPS
  contract comment.

Do not build until every checklist item is signed off; L2 coefficients must come
from test fitting - the plug-in only puts the contract and the checkpoints on the
table.

## Known approximations (always reported)

| Code | Meaning |
|---|---|
| `APPROX_DOGBONE_STEPPED` | stepped shoulders instead of a filleted dogbone |
| `APPROX_PLATEN_FRICTION` | rigid platen + Coulomb friction instead of real grips |
| `APPROX_PUNCH_STRIP` | punch approximated as a face strip (not a cylinder) |
| `APPROX_SUPPORT_EDGE` | supports approximated as bottom edge constraints |
| `APPROX_HYBRID_ELEMENTS` | D1 = 0 hyperelasticity switches to `C3D8RH/C3D8H/C3D10H` hybrid elements |

## Docs

- `README.zh-CN.md` — Chinese reference README (kept in sync with this file)
- `docs/使用手册.md` — full user manual (Chinese)
- `docs/COMPAT.md` — release / Python compatibility matrix
- `docs/ARCH.md` — architecture and decisions
- `docs/PROGRESS.md` — hand-off state, pending work, lessons learned

## Data root (relocatable)

Settings, generated packages and job files live under one root, found in this order:

1. the SIMSPEC_HOME environment variable,
2. the absolute path written in one line of `%USERPROFILE%\.simspec\home.txt`,
3. the default `%USERPROFILE%\.simspec`.

To move it (takes effect on the next CAE start, no logoff needed):

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\set_data_root.ps1 -Path 'E:\Abaqus\simspec'
```

The layout is `<root>\settings.json` and `<root>\out\<job>\` - one folder per
job holding spec, prompt, plan, report, input deck and solver files.

You can also pick the root at install time:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -DataRoot 'D:\Abaqus\simspec'
```

## License

Licensed under the **Apache License 2.0** — see [LICENSE](LICENSE) and [NOTICE](NOTICE).
Commercial use, modification and private redistribution are permitted provided the
notices and a copy of the license are kept. The license includes an express patent
grant and a patent-retaliation clause.

Copyright 2026 Nheverivata.
