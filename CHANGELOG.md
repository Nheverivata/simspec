# Changelog

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/), versioning is [SemVer](https://semver.org/).

## [0.13.1] - 2026-12-16

### Fixed

- Regenerated L1 schemas: `tensile_strip.json` and `compression_block.json` were missing
  the `material.d1` field that the other three schemas already had; both now match the
  generator output.
- Documentation correctness: `report.md` references corrected to `report.json`
  (READMEs, user manual, marketplace copy); capability-tier tables in both READMEs now
  describe the actual coverage (5 executable L1 scenarios and 3 material models; L2/L3
  are catalogue/scaffold only) instead of aspirational model lists; the Chinese README
  no longer claims that the GUI language can be switched (GUI text is fixed English;
  spec/prompt/report content language is switchable).
- User manual: five scenarios (not three), `catalog/models/*.json` extension path,
  corrected CLI examples (`dump_specs.py` only writes test specs; run the kernel command
  for four-artefact output), GUI job-folder note for relative `geometryFile` paths, and
  the spec-reuse FAQ now shows the real command.
- Release package now ships the complete `docs/` tree (README links to ARCH/PROGRESS
  resolve) and mirrors `install.ps1` / `uninstall.ps1` / `set_data_root.ps1` under
  `tools\` as well as the package root, matching both documented invocations.
- Removed obsolete helper scripts `tools/patch_schema_d1.py` and
  `tools/make_release_payload.py`; `.gitignore` now ignores `tmp_release.json`; cleaned
  stale docstrings in `simspec_spec.py` and `simspec_executor.py`.

### Verified

- All 16 pure-Python test files and `tests/smoke_test.py` pass; installed-copy test
  passes after reinstalling 0.13.1; release zip verified.

## [0.13.0] - 2026-12-16

### Changed

- **Geometry source refactor** — SimSpec no longer generates specimen geometry.
  Every executable L1 scenario now takes geometry from either a part that already
  exists in an Abaqus model (`geometry.source = "existing"`) or an external geometry
  file (`geometry.source = "file"`, STEP/IGES/SAT/Parasolid/VDA ...; import needs a
  CAE GUI session). New `geometry` schema section: `sourceModel`, `partName`,
  `instanceName`, `geometryFile`, `scale`, `selectionMode` (`named` sets or `auto`
  bounding-box pick), named region fields, bending `span`/`punchRadius`. The
  `specimen` sections were removed from all five L1 schemas.
- Model plan v2: op vocabulary changed to `geometry` / `region` / `partition`;
  named regions resolve from instance / rootAssembly / part sets, auto regions pick
  faces/edges from the part cell bounding box and emit `APPROX_AUTO_REGIONS`.
  Removed `APPROX_DOGBONE_STEPPED`; `APPROX_PLATEN_FRICTION` now states that platen
  friction is not modelled.
- Examples use external STEP files under `examples/geometry/`
  (`tensile_plate.step`, `compression_cylinder.step`, `bending_beam.step`), generated
  by `tools/make_sample_geometry_noGUI.py`. `geometryFile` resolves relative to the
  spec file. Added `tools/build_spec_gui.py` (CAE GUI script builder for file geometry).
- Catalog scenarios / prompt / docs / user manual updated for geometry sources and
  the new approximations; tests and `tests/cae_source_geometry.py` adapted; new
  `tests/auto_geometry_noGUI.py` and `tests/gui_file_import.py`.
- GitHub main `README.md` is now English; the Chinese version lives in
  `README.zh-CN.md` and is mirrored to a live desktop link for reference.
- `README.en.md` removed (renamed to `README.md`); package includes both READMEs.
- README corrected: scenarios are opened from their own menu entries, not from a
  scenario dropdown (removed in v0.12.0).

## [0.12.1] - 2026-12-15

### Fixed

- Main dialog no longer claims a non-existent scenario drop-down: the dead
  "Scenario" label row is removed and the note explains that each scenario is
  opened from its menu entry.  The dialog DOCstring matches the actual
  single-active-page behaviour.
- Catalog search `where` hints now match the real menu: an executable scenario
  says `New simulation spec: <name>`, a non-executable scenario says
  `Scenario catalog (checklist only)`, and L2/L3 models keep `Scaffold: <name>`.
- Removed unused helpers `_scenario_label` / `_scenario_note` from
  `simspec_gui_form`.
- Documentation alignment after the 0.12.0 menu refactor (README quick starts,
  architecture diagram, roadmap note about the removed drop-down, release
  notes, user manual version).

## [0.12.0] - 2026-12-15

### Added

- Catalog search: **Plug-ins → SimSpec → Search...** opens a search dialog over
  scenarios, materials and models.  Keywords combine with AND across id, Chinese
  and English names, aliases, summaries and parameters; a scope filter switches
  between all entries and one kind; results are shown in a six-column table
  (kind / id / name / tier / menu entry / summary) with a match counter.
  The lookup itself is the pure-Python module `simspec_search` (usable without
  CAE).
- `tests/test_search.py` (catalog lookup: totals, scope filter, case folding,
  Chinese aliases, AND semantics, menu-entry hints, no-match) and
  `tests/test_search_gui.py` (stub dialog: columns, initial full list, search
  button target/selector, `FXMAPFUNC` registration, filtered results, empty
  result, ASCII widget text).
- Real-CAE GUI probe `tools/gui_probe/probegui6_plugin.py`: the search form is
  constructed, the dialog is shown, `ogden` returns one row, the search handler
  runs and the CAE process stays alive.

### Changed

- Every menu entry now lives in a single submenu: **Plug-ins → SimSpec → ...**
  (main dialog, Search, Settings, Job status, Diagnostics, and the five
  material scaffolds) instead of eleven top-level Plug-ins entries.  Abaqus
  groups `SimSpec|<label>` button texts under one menu (official example
  pattern).  Each executable scenario also has its own entry
  ("New simulation spec: <scenario>") so all five L1 scenarios are reachable
  from the menu; the main dialog now defaults to `tensile_uniaxial`.

## [0.11.6] - 2026-12-10

### Fixed

- **Opening the main dialog aborted CAE** (same
  `Failed to encode Unicode object to locale` family): the scenario note and
  the "Scenario" label passed the Chinese msgids "场景决定字段集合…" and "场景"
  through `gui_tr`, whose English translations were missing, so the ANSI
  widget encoder killed the GUI while `AFXDataDialog` was being built.  Both
  translations are added.
- `gui_tr` no longer falls back to the Chinese msgid when a translation is
  missing: it degrades to the ASCII remainder (normally `...`), so one
  forgotten string can never abort CAE again.
- `FXTabBook` returns NULL in a plug-in dialog on this build
  (`SystemError: ... returned NULL without setting an exception`); the
  scenario pages now live in an `FXSwitcher`, which the same probe builds and
  switches reliably.  The diagnostic dialog uses it too.

### Tests

- `test_gui_strings` now scans every module for `gui_tr`/`gui_trf` call sites
  (not just three dialog modules) and asserts each msgid has an ASCII English
  translation, plus that a missing translation degrades to ASCII.
- Automated GUI probe: the real `SimSpecForm` dialog is built, shown and all
  five scenario pages are switched inside a live CAE GUI process.

### Tooling

- `install.ps1` stages the copy outside the plug-in search path, verifies it,
  then swaps it in; backup names get a numeric suffix on collision.  A failed
  reinstall can no longer leave the plug-in directory missing.

## [0.11.5] - 2026-12-10

### Fixed

- **CAE start-up abort "Failed to encode Unicode object to locale"**: the
  diagnostics entry passed `gui_tr("SimSpec 诊断…")` and that msgid had no
  English translation, so the Chinese label reached the ANSI menu encoder and
  aborted the GUI right after registration (trace ended at `plugin: register
  end`). The translation is added, and `_register_button` now forces every
  `buttonText`/`description` through `simspec_i18n.menu_safe` so a
  missing translation or a Chinese catalog label can never take CAE down.
- `simspec_meta.TITLE_KEY` restored (it had been stored as mojibake).

### Tests

- `test_registration_stub` now asserts every registered menu string is
  ASCII; full suite green.
## [0.11.4] - 2026-12-10

### Fixed
- 注册/对话框桩测试不再污染真实数据根的 `trace.log`：测试在导入插件前把 `SIMSPEC_HOME` 指到临时目录。此前 test-registration 的桩对话框会写入 `E:\Abaqus\simspec\trace.log`，导致真机崩溃取证被测试噪声淹没（曾误判为“对话框已跑通”）。

## [0.11.3] - 2026-12-10

### Added
- 分阶段取证明细：`simspec_plugin` 记录 import 阶段、取 toolset、逐个表单注册；每个表单的 `activate()` 覆写记录“点击已到达 Python”；每个 scaffold 表单记录模型 id。
- 菜单新增 `SimSpec diag - minimal dialog...`：仅 `AFXNote` + OK 的最小对话框，用来二分“是对话框控件栈还是表单激活路径”。

### Changed
- 注册表检查更新为 10 个菜单项（主入口、设置、作业状态、最小诊断、完整诊断 + 五个 scaffold）。

## [0.11.2] - 2026-12-10

### Added
- 崩溃取证：`simspec_diag.py` 在插件加载时启用 `faulthandler` 并持续写 `<数据根>\trace.log`（ASCII 标记 + 崩溃线程的 Python 栈）；对话框、表单、渲染器各阶段都有进度标记。
- 菜单新增 `SimSpec 诊断…`：以与正式对话框相同的控件栈逐步构建全部 5 个场景页（不落盘、内核命令为 `pass`）；若正式对话框崩溃，trace.log 会指出停在哪一页/哪个 section。

### Changed
- `simspec_form_renderer` 的跟踪改走 `simspec_diag`，不再依赖环境变量 `SIMSPEC_TRACE`。

## [0.11.1] - 2026-12-10

### Added
- `docs/RELEASE_NOTES.md`（GitHub Release 正文）与 `docs/市场文案.md`（一句话/短长描述/Topics/截图清单/英文 blurb）；GitHub Release `v0.11.1` 已发布并上传 `simspec-0.11.1.zip` 资产。

### Fixed
- 场景对话框打开即崩溃（控制台循环打印 `Expected 'processUpdates' to return None` / `Exception in dispatched Python method 2` 后 `ABQcaeK ... ABORT signal`）：`SimSpecDialog.processUpdates` 不再返回值——AFX 要求返回 `None`；异常改为写入消息区并记入 `form.last_error`，不再抛回 C++ 派发。
- 对话框布局从「未绑定关键字的 `AFXComboBox` + `FXSwitcher`」改为原生 `FXTabBook` / `FXTabItem` 分页：场景切换由 FOX 原生标签处理，不再依赖关键字派发；OK 时以当前分页索引为准更新 `form.active_index`。
- `getCommandString` 在 `form.last_error` 存在时返回 `pass`，避免用坏 spec 继续执行内核命令。

## [0.11.0] - 2026-12-10

### Added
- 材料脚手架（L2/L3）：`simspec_scaffold.py` 生成中英双语 Markdown（参数契约表、建模前检查清单、人工确认与签字流程、参考依据），`write_scaffold()` 落盘；UMAT 另生成 `umat_stub.for`（Abaqus/Standard 固定格式骨架、`SUBROUTINE UMAT` 签名、`ABA_PARAM.INC`、PROPS 约定注释）。
- 材料目录扩充：`ogden`（L2）、`yeoh`（L2）、`hashin`（L3）、`cdp`（L3）、`umat`（L3），每条带双语摘要、参数表（含义/单位/必填）、检查清单、人工确认步骤。
- 菜单：每个 L2/L3 模型一条 `SimSpec - Scaffold: <模型>`；对话框显示能力级别、参数/必填数、确认步骤数，OK 把脚手架写进 `out\scaffold\`；内核命令 `simspec_kernel_cmd.scaffold(model_id, outdir=None, lang=None)`。

### Changed
- `simspec_catalog` 校验增强：models 的 L2/L3 条目必须携带 summary / checklist / confirmation / parameters，缺一项即拒绝加载。
- 使用手册 3.1 更新为「单对话框下拉切换」；新增 3.2 材料脚手架；README 中英文各加一节。
- `tests/test_scaffold.py`（38 项）；`test_registration_stub.py` 扩到 8 个按钮（含 5 个脚手架）并验证命令字符串与落盘。

## [0.10.0] - 2026-12-10

### Added
- 单入口对话框：`Plug-ins → SimSpec - New simulation spec...` 一个入口，顶部场景下拉在 5 个可执行场景间切换，每场景一页、参数仍由 schema 生成；下拉按拉伸 → 压缩 → 弯曲排序。
- 表格字段可编辑：材料塑性/超弹表改为 `AFXTable` 网格（中英列头，末尾留空行可追加），OK 时把网格内容写回 spec。
- `SimSpecForm` 多场景状态：`scenarios_entry_at()`、`set_scenario()`、按 schema 分组的 `keywords`；对话框改由 `FXSwitcher` 分页。
- 测试：`test_registration_stub.py` 重写为「单入口 3 按钮 + 5 页渲染 + 切页写 spec」；测试桩补 `FXSwitcher` / `AFXTable` / `FXMAPFUNC` / `AFXForm.ID_LAST`。

### Changed
- `simspec_plugin` 不再为每个 schema 注册菜单项（此前 5 个场景 5 个按钮），设置与作业状态入口保留。
- `FormRenderer.bind_schema()`：渲染器显式绑定 schema/spec，关键字按页隔离；`build_section` 支持预绑定关键字。

### Known issues
- 场景下拉的切换依赖 `FXMAPFUNC` 消息分派（按官方 `gettingStarted_plugin.py` 模式编写）；本机 CAE 在验证阶段无法新开会话（内核 `ipc_CONNECTION_BROKEN`），**下拉真机点击待用户在可用 CAE 中确认**。若失效，退回「每场景一个菜单按钮」或改用 `FXTabBook` 原生分页。

## [0.9.0] - 2026-12-10

### Added
- 场景目录 `catalog/scenarios/`：12 类实验场景（单轴拉伸、条状拉伸、单轴压缩、块体压缩、
  三点弯曲、SHPB 压缩、双搭接剪切、DMA、单轴蠕变、双轴拉伸、疲劳裂纹扩展、热-力耦合），
  每条含中英文名称/摘要/检查清单/依据标准与能力级别；5 个 L1 场景可自动建模。
- 两份新 schema：`tensile_strip`（条状试样拉伸）、`compression_block`（块体压缩），
  由 `tools/make_catalog_scenarios.py` 生成，菜单按钮自动出现。
- `simspec_model` 新增 `_strip_ops` / `_block_compression_ops` 建模分派；条状试样按
  等宽 box 建几何，块体压缩按长方箱建几何并施加负向压下位移。
- `simspec_prompt`：`prompt.md` 新增「场景说明」段（名称、摘要、检查清单、依据、能力级别），
  `plan.md` 的部件描述按场景几何族（拉伸/压缩/弯曲）分别生成，不再出现空占位。
- `tests/test_catalog.py`（67 项）：场景目录结构、schema 交叉引用、两个新 builder 的
  op 断言、prompt/plan 文案断言、目录条目非法值拒绝。

### Changed
- `simspec_catalog`：`KINDS` 增加 `scenarios`，条目键与校验按 kind 分派
  （`executable` 场景必须带 schema，`tier` 限定 L1/L2/L3，`checks` 必须中英双语）。

## [0.8.0] - 2026-12-10

### Added
- 每次运行的数据放在按作业名命名的子目录：`out\<作业名>\` 内含 spec / prompt /
  plan / report、`inp` 与 Abaqus 求解文件；同名作业重跑覆盖该目录。
- 建模完成后自动把新模型切到视口并 fitView（此前模型已在模型树里，但视口空白）。
- `install.ps1 -DataRoot <path>`：安装时即可指定数据根，适合换盘与多用户。

### Changed
- `simspec_output.job_folder()`：作业名安全化（非法字符转 `_`，空名回退 `run`）。
- 对话框写 `spec.json` 前先建作业目录；状态菜单按作业目录读取。

### Fixed
- “勾选建模后看不到东西”：模型其实已经建好（模型树多出 SimSpec-1），只是视口
  没有切换；现在建模结束会自动显示。
## [0.7.0] - 2026-12-10

### Added
- 可迁移数据根：`SIMSPEC_HOME` 环境变量或 `%USERPROFILE%\.simspec\home.txt` 指针；
  `tools/set_data_root.ps1` 一键迁移（含已有 `settings.json` 与 `out\`，原目录只留指针）。
- README 中英文新增「数据目录」章节；用户手册新增第 10 节。
- 发布包内置 `set_data_root.ps1`。

### Changed
- `simspec_config.app_dir()`：override → `SIMSPEC_HOME` → `home.txt` → 默认 `%USERPROFILE%\.simspec`；
  `tests/test_config.py` 扩到 11 项（指针解析、环境变量优先级）。

## [0.6.5] - 2026-12-10

### Added
- LICENSE（Apache License 2.0，全文）与 NOTICE（版权声明）。
- README 中英文补充许可证与使用条款说明。
- 首次发布到 GitHub：<https://github.com/Nheverivata/simspec>。
## [0.6.4] - 2026-12-09

### Fixed
- OK 按钮报 `AttributeError: 'SimSpecDialog' object has no attribute 'form'`：AFXDataDialog 不暴露原生 form 属性，现在对话框自己保存 `simspec_form`。
- 对话框打开后所有字段空白：关键字值才是控件显示值，现在在创建控件之前先把 spec 默认值写回 keyword（文本/数字/布尔/枚举）。
- 新增渲染器回归检查：文本/浮点控件必须显示已写入的默认值（renderer 23/23）。
## [0.6.3] - 2026-12-09

### Fixed

- **点场景菜单后 CAE 消失**：`AFXDataDialog` 子控件里的 `AFXStringKeyword(form, ...)`
  以表单为父对象创建，Abaqus 返回 NULL 并抛 `SystemError: new_AFXStringKeyword
  returned NULL`，GUI 进程直接终止。关键字现在挂在 `AFXGuiCommand` 上、带
  `isRequired=True`（官方 `plate_plugin.py` 写法），场景对话框、设置对话框均已修复。
- **中文控件文本会杀掉 GUI**：Abaqus 按 Windows 非 Unicode 代码页（本机 cp1252）
  转换控件字符串，非 ASCII 即 `Failed to encode Unicode object to locale`。界面文字
  改为固定 ASCII（默认英文），`spec`、`prompt`、报告内容语言不受影响；可用
  `SIMSPEC_GUI_LANG=zh` 在中文代码页机器上恢复中文界面。
- `AFXComboBox.setCurrentItem` 只接受整数索引：枚举控件与设置对话框改按索引读写，
  取文本用 `getItemText(index)`。
- 设置对话框的 schema/输出目录关键字同样改挂 `AFXGuiCommand`，保存逻辑不变。

### Added

- `tests/test_gui_strings.py`：校验所有 GUI msgid 的英文译文与三个 schema 的英文
  标签都是 ASCII，防止再次把非 ASCII 文本塞进控件。
- `simspec_i18n.gui_tr/gui_trf/gui_safe`：GUI 文本专用翻译与 ASCII 兜底。

## [0.6.2] - 2026-12-09

### Fixed

- **CAE 启动即崩溃**（控制台 `Failed to encode Unicode object to locale` → `Abaqus/CAE GUI
  exited with an error`）：Abaqus 用系统 ANSI 代码页（英文机 cp1252）回显插件注册文本，
  中文菜单名编码失败直接终止 GUI 进程。插件注册前现在把 `stdout/stderr` 切到
  UTF-8（`errors="replace"`），并新增 `console_safe()` 在流仍不支持非 ASCII 时自动
  退到英文菜单/描述，保证 CAE 一定能启动。`tests/test_i18n_console.py` 覆盖 cp1252 回退。
- 英文界面下插件菜单描述仍显示中文（`tr(_DESCRIPTION)` 没有英文条目）；现在按语言显式选择。
- `tools/install.ps1` 把旧版本备份放在 `%USERPROFILE%\abaqus_plugins` 搜索路径内，
  Abaqus 会把 `simspec.bak-*/simspec_plugin.py` 当额外插件重复注册；备份改到
  `%USERPROFILE%\simspec_backups\`，并自动把搜索路径内遗留的备份移走。

### Added

- `tests/rebuild_noGUI.py` 之外补充 `tests/test_i18n_console.py`（5 项编码回退单测）。

## [0.6.1] - 2026-12-09

### Added

- **"查看作业状态…"菜单**：读取最近一次建模的作业（记录在 `settings.json` 的
  `lastJobDir` / `lastJobName`），按 `.sta/.dat/.msg/.odb/.lck` 判断
  none / submitted / running / completed / failed，并显示步/增量进度与首个错误行。
- `simspec_job.py`（纯 Python）：`read_status()`、`render_status()`，GUI、内核命令与脚本共用。
- 内核命令建模后自动记录最近作业，虚拟状态写入 `paths["status"]`。
- `tests/test_job.py`（11 项文件状态单测）与 `tests/status_roundtrip_noGUI.py`
  （CAE 内建模→提交→轮询到完成的端到端回归）。
- `tests/inp_snapshot.py` + `tests/snapshots/`：三场景 `build_plan` 快照回归，
  防止后续改执行器时无意改变模型结构（`abaqus python tests\inp_snapshot.py --update` 重建）。

### Fixed

- `kernel_cmd` 提交作业前会恢复工作目录，导致 Abaqus 在仓库根目录而不是输出目录找 inp：
  现在提交在输出目录内完成（`mdb.jobs[name].submit()`），作业文件落在 `<输出目录>`。
- 同一 CAE 会话内重复"生成模型"不再因旧作业引用模型或作业重名而失败：建模前先删除同名作业
  再重建模型（`tests/rebuild_noGUI.py` 连续构建两次，模型/作业各一份）。

## [0.6.0] - 2026-12-09

### Added

- **M4 示例与手册**：`examples/` 五份可直接用的 spec（PLA/TPU × 拉伸/压缩 + 三点弯曲），
  由 `tools/make_examples.py` 从 catalog 生成，全部通过 schema 校验并在 CAE 里建模成功。
- `docs/使用手册.md`：安装、完整流程、输出四件套、字段约定、近似项对照、能力边界、FAQ、扩展指南。
- README 增加"三分钟上手"，状态更新到 M4。
- 作业提交勾选：`submit_on_ok` → `kernel_cmd.run(..., submit=True)` → `job.submit()`。

### Fixed

- **超弹性关键字写错导致 deck 不可用**：`*Hyperelastic` 缺 `type` 会写成 `unknown`，缺 `testData=OFF`
  会写成 "test data input"。现统一为
  `material.Hyperelastic(materialType=ISOTROPIC, type=MOONEY_RIVLIN, testData=OFF, table=((c10,c01,d1),))`。
- **不可压缩超弹性与位移单元冲突**（`INCOMPRESSIBLE HYPERELASTIC MATERIALS CAN ONLY BE USED WITH HYBRID ...`）：
  D1=0 时自动改用混合单元 `C3D8RH/C3D8H/C3D10H`，并写入 `APPROX_HYBRID_ELEMENTS` 近似项。
- schema 的 material 段新增可选字段 `d1`（0 = 完全不可压缩），三份 schema 同步。

### Changed

- `simspec_meta.VERSION` → `0.6.0`。
- 端到端实测：TPU 拉伸（混合单元，48 增量）与 TPU 压缩均 `ANALYSIS COMPLETED SUCCESSFULLY`。

### Packaging（M5 开头）

- `tools/install.ps1`：自动识别仓库/发布包两种目录布局；升级前备份为 `simspec.bak-<timestamp>`；打印版本号。
- `tools/uninstall.ps1`：只为删除 `<Target>\simspec`，不碰 Abaqus 与其他插件。
- `tools/package.ps1`：生成 `dist/simspec-<version>.zip`（插件 + 安装脚本 + 文档 + 示例）。
- `README.en.md`（GitHub 英文主 README）、`docs/COMPAT.md`（版本矩阵）、`docs/市场描述.md`。

## [0.5.0] - 2026-12-09

### Added

- **M3 收尾（GUI → 内核建模通路）**：对话框新增"生成 CAE 模型并写出 inp"勾选，OK 后内核命令可带 `build=True` 完成建模与 inp 导出，GUI 与 headless 走同一条 `simspec_kernel_cmd.run` 路径。
- `simspec_kernel_cmd.run(spec_path, build=False, submit=False)` — 文档四件套 + 可选建模 + 可选作业提交，返回 `build/inp/submitted` 状态。
- `tests/test_kernel_cmd.py`（纯 Python：四件套、未知 schema 回退、非法 spec 跳过建模）；`tests/build_via_kernel_noGUI.py`（CAE 内核内跑 `build=True`，结果写 JSON）。
- `tests/run_cae_build.ps1` 增加第 4 个用例（kernel 通路），并检查 CAE 控制台无 `Unicode object to locale` / `Abaqus Error`。
- 注册测试覆盖"生成模型"开关：默认 `build=False`，勾选后 `build=True` 进入内核命令。

### Fixed

- **CAE 控制台中文 `print` 会让整个 CAE 会话报错**（`Failed to encode Unicode object to locale` → `cae exited with an error`）：内核诊断输出改为 ASCII，中文只落在生成文件里。
- `ValidationReport.ok` 是方法而非属性，`build_inp_noGUI.py` 误当属性用导致结果 JSON 序列化失败。
- `run_cae_build.ps1` 在 Windows PowerShell 5.1 下因 Abaqus 许可证横幅写到 stderr 而被 `Stop` 中断 → 改用 `Continue` 并显式检查结果。

### Changed

- `simspec_meta.VERSION` → `0.5.0`。

## [0.4.0] - 2026-12-09

### Added

- **M3 执行器（headless 通路打通）**：spec 直接生成 CAE 模型与可提交 inp，三场景全部验证。
- `simspec_model.py` — 与 CAE 无关的 `ModelPlan`：`model/part/partition/part_set/material/section/assembly/step/bc/mesh/output/job` op 词表；近似项（台阶式哑铃、压盘摩擦、压头条带、支撑底边）以 `warnings` 明示。
- `simspec_executor.py` — CAE 侧翻译层：草图挤出、基准面切分、按包围盒选面/边、材料三类、截面指派、显式/历史输出、作业创建、`write_inp`。
- `tests/test_model_ops.py`（19 项，纯 Python）；`tests/build_inp_noGUI.py`（CAE 内跑 spec→inp，结果写 JSON）；`tests/run_cae_build.ps1`（三场景回归脚本）；`tests/fixtures.py` 增加压缩 / 三点弯样例。
- 端到端冒烟：三点弯 inp 提交 Abaqus/Standard 求解成功（17k 节点，约 11 s）。

### Fixed

- `ElemType` 不在 `abaqusConstants`，而在 CAE 内核的 `mesh` 模块；`import step` 才注册 `model.fieldOutputRequests`。
- 输出请求挂在 **Model** 上（不是 Step）；切分基准面要传 `part.datums[feature.id]`。
- 网格需显式 `generateMesh()`，否则 inp 只有空 Part、没有节点/单元。
- `abaqus cae "noGUI=..."` 下 `__file__` 未定义、`print` 不可靠：测试脚本改用环境变量输入、JSON 文件输出。

### Changed

- `simspec_meta.VERSION` → `0.4.0`；`.gitignore` 忽略 `abaqus.rpy*`。

## [0.3.0] - 2026-12-09

### Added

- **M2 首批业务**：场景从 1 个扩到 3 个，加入材料/模型目录。
- `catalog/materials/pla.json`、`tpu.json`，`catalog/models/von_mises_plastic.json`、`mooney_rivlin.json`、`ogden.json` — 条目含中英文名、别名、tier、dotted `document` 回填与来源。
- `simspec_catalog.py` — 目录加载、按 id/别名/名称查找、`apply_document`（深拷贝合并）。
- `generated/schemas/compression_uniaxial.json`、`three_point_bending.json`；`tensile_uniaxial` 增加 Mooney-Rivlin 与 `c10/c01`。
- `tools/build_schemas.py` — 生成三份 schema 的作者工具（运行时不需要）。
- 菜单注册改为"每场景一项"：`SimSpec — 单轴拉伸 / 单轴压缩 / 三点弯曲` + 设置。
- `SPEC_W_CATALOG` 警告；prompt 新增"目录候选"段。
- 测试：`test_catalog.py`（19 项）；`test_registration_stub.py` 覆盖三场景。

### Changed

- `simspec_meta.VERSION` → `0.3.0`；`SimSpecForm(owner, schema_id)` 支持多场景。
- 对话框标题与说明随场景切换，中英双语。
- 渲染器读回数字控件时容忍空值（可选字段不再崩溃）。

## [0.2.0] - 2026-12-09

### Added

- **M1 骨架核心**：schema 驱动的参数表单与确定性校验/文档生成。
- `simspec_fieldtypes.py` — text/int/float/bool/enum/table 字段类型，硬边界与量级软边界。
- `simspec_schema.py` — schema 加载、结构校验（段内字段唯一）。
- `simspec_spec.py` — 严格 spec 校验（未知段/字段即报错）、`requiredIf`、跨字段检查、双语问题描述、`default_spec`。
- `simspec_prompt.py` — `prompt.md` / `plan.md` / `report.json` 生成，含检查清单与验收判据。
- `simspec_form_renderer.py` — schema → AFX 控件；新增字段无需改 GUI 代码。
- `simspec_gui_dialog.py` — 两列参数布局；OK 时写出 `spec.json`。
- `simspec_gui_settings.py` — 语言 / 单位制 / 日志级别 / 输出目录 / Schema 目录。
- `simspec_kernel_cmd.py` — 内核侧命令：读 spec.json，生成 prompt/plan/report 并打印摘要。
- `simspec_config.py` / `simspec_output.py` — 设置持久化与产物落盘。
- `generated/schemas/tensile_uniaxial.json` — 首个场景（7 段 / 33 参数）。
- 第二个菜单入口 **Plug-ins → SimSpec 设置**。
- 测试：`test_spec_engine.py` (34)、`test_prompt_engine.py` (25)、`test_form_renderer.py` (21)、`test_config.py` (8)、`test_output.py` (11)，以及扩展后的 `smoke_test.py` (24) 与 `test_registration_stub.py`。

### Changed

- `simspec_meta.VERSION` → `0.2.0`。
- 主对话框不再是占位符，改为按 schema 渲染全部参数组。

## [0.0.1] - 2026-12-09

### Added

- Repository scaffold: `docs/`, `src/`, `tests/`, `tools/`, `team/`.
- Documentation set: `docs/PROJECT.md`, `docs/ARCH.md`, `docs/ROADMAP.md`, `docs/PROGRESS.md`,
  `docs/adr/0001-architecture.md`.
- Abaqus/CAE 2024 plug-in skeleton (`src/abaqus_plugins/simspec/`):
  - `simspec_plugin.py` — menu registration under **Plug-ins → SimSpec**.
  - `simspec_gui_form.py` / `simspec_gui_dialog.py` — stub `AFXForm` / `AFXDataDialog`.
  - `simspec_i18n.py` — minimal zh/en translation layer.
  - `simspec_meta.py` — name/version/author metadata.
- `tools/install.ps1` — copy the plug-in into `%USERPROFILE%\abaqus_plugins`.
- `tests/smoke_test.py` — headless self-check runnable with `abaqus python`.
