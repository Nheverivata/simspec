# PROGRESS — 会话接力桩

> **每次收工必须更新**：完成 / 未完成 / 下一步 / 坑。新会话从这里开始读。
> 详细历史见 `git log`；文档变更见 `CHANGELOG.md`。

## 当前状态（2026-12-16 04:05）

阶段：**v0.13.1 自查修复完成**（用户 2026-12-16 要求「自查一下目前所有的内容确保没有问题」）。

- 自查发现并修复：
  - 生成漂移：`tools/build_schemas.py` 重生成后 `tensile_strip.json`、`compression_block.json` 补上 `material.d1`。
  - 文档：`report.md` → `report.json`（README.md / README.zh-CN.md / 使用手册 / 市场文案）；README/中文 README 能力表改为实际 5 场景 × 3 材料模型、L2/L3 仅目录/脚手架；中文 README「界面可切中文」更正为「界面固定英文，内容语言可切」；使用手册五场景、扩展路径 `catalog/models/*.json`、`dump_specs.py` 与内核命令用法、GUI 作业目录相对路径说明。
  - 打包：`tools/package.ps1` 现复制完整 `docs/`，并在 `tools/` 下同时放 install/uninstall/set_data_root；发布包可同时满足 `.\install.ps1` 与 `.\tools\install.ps1` 两种文档写法。
  - 清理：删除 `tools/patch_schema_d1.py`、`tools/make_release_payload.py`；`.gitignore` 加 `tmp_release.json`；清理仓库根 21 个 CAE 运行时残留；修正 `simspec_spec.py`/`simspec_executor.py` docstring；`simspec_meta.VERSION=0.13.1`。
- 验证：纯 Python 16 个测试文件 + `smoke_test.py` 全绿（spec 34/34、prompt 25/25、output 14/14、smoke 24/24，其余均 pass）；已重装 0.13.1（旧版备份 `simspec.bak-20261216-035647`）并跑 `test_installed_copy.py` 7/7；`dist\simspec-0.13.1.zip` 193874 B、84 条目（docs 10 条、tools 下四个脚本）核对通过。
- 文档/版本：CHANGELOG 0.13.1、RELEASE_NOTES 0.13.1、使用手册 v0.13.1、ROADMAP 追加；另修正市场描述「三种场景/双语界面」旧文案。
- 已提交 `4d5ff7c v0.13.1: self-check fixes (schema drift, docs accuracy, release package)` 并推送；tag `v0.13.1` 已推送；GitHub Release 已发布：https://github.com/Nheverivata/simspec/releases/tag/v0.13.1（资产 `simspec-0.13.1.zip`，193874 B，state=uploaded）。
- 下一步：向用户汇报自查结论与修复清单。

## 历史状态（2026-12-16 02:35）

阶段：**v0.13.0 几何来源重构完成（全部 L1 场景改用外部几何/已有部件）**。

- 用户指示（2026-12-15）：所有插件改为采用外部几何或 Abaqus 当前已建好的几何，不再生成试样几何。
- schema（`tools/build_schemas.py` 生成 5 个 L1 schema）：移除 `specimen` 段，新增 `geometry`（几何与区域）段：
  `source`（existing/file）、`sourceModel`、`partName`、`instanceName`、`geometryFile`、`scale`（0.001–100）、
  `selectionMode`（named/auto）、拉伸/压缩 `bottomSet`/`topSet`、弯曲 `supportLeftSet`/`supportRightSet`/`punchSet`、
  弯曲 `span` 与 `punchRadius`（auto 时必填）。边界条件字段保持在 `boundary` 段；`material.d1` 回补。
- `simspec_model.py`（MODEL_PLAN_VERSION=2）：op 词表改为 geometry/region/partition 等；existing 生成
  `{"op":"geometry","source":"existing","model":...,"part":...}`（可带 scale），file 生成
  `{"op":"geometry","source":"file","part":...,"scale":...}`；区域命名集合或包围盒自动选择
  （face_extreme / face_band_x / edge_at_x）。近似项新增 `APPROX_AUTO_REGIONS`，删除 `APPROX_DOGBONE_STEPPED`。
- `simspec_executor.py`：新增 `_create_geometry`（existing 复制源模型部件，file 用 `mdb.openStep/openIges/openSat/...`）、
  `_partition`（按相对包围盒中心的 x 平面分区）、`_create_region`（named 解析 instance/rootAssembly/part.sets；auto 按
  cells 包围盒 getByBoundingBox 建 `SimSpec_*` 集合）、`_part_bounds` 用 `part.cells.getBoundingBox()`；
  file 导入在 noGUI 会话会报明确错误（`mdb.openStep` 只在 CAE GUI 存在）。
- `simspec_prompt.py`：part/geometry 描述改为几何来源、区域选择与近似提示；review_hints 去掉标距逻辑，
  增加 auto 区域提醒与网格/材料提示；`render_plan` 仍按 geometry/material/region/step/bc/mesh/job 生成步骤。
- `tools/build_schemas.py`、`tools/make_catalog_scenarios.py` 更新并重生成 5 个 schema + 12 条场景 catalog
  （条状拉伸/块体压缩为同名场景的几何变体，不再包含 specimen 字段）；`tools/make_examples.py` 生成 5 份示例，
  `geometry.source="file"`、`geometryFile` 指向 `geometry/*.step`；示例几何文件由
  `tools/make_sample_geometry_noGUI.py` 生成到 `examples/geometry/`：
  `tensile_plate.step`、`compression_cylinder.step`、`bending_beam.step`。
- 新增 `tools/build_spec_gui.py`：环境变量 SIMSPEC_SPEC 指定 spec，在 CAE GUI 脚本会话中运行
  `simspec_kernel_cmd.run(spec, build=True)`（外部几何文件必须此路径），结果写 `<spec>.build_result.json`。
- 测试：`tests/cae_source_geometry.py` 辅助在 CAE 内创建源部件/命名集合/分区；`tests/build_inp_noGUI.py`、
  `tests/build_via_kernel_noGUI.py`、`tests/rebuild_noGUI.py`、`tests/status_roundtrip_noGUI.py`、
  `tests/run_cae_build.ps1` 已适配几何来源；新增 `tests/auto_geometry_noGUI.py`（existing + auto 三场景，
  ops 13/13/16，inp 均生成）与 `tests/gui_file_import.py`（GUI 脚本模式，STEP 导入 + auto 区域，ok=true）。
- 已通过：纯 Python 16 个测试文件全部通过（含 smoke、spec、prompt、model_ops、catalog、form_renderer、
  kernel_cmd、search、search_gui、gui_strings、i18n_console、config、output、job、scaffold、registration_stub），
  `inp_snapshot.py --update` 已更新 3 个快照；`run_cae_build.ps1` 四用例通过（noGUI）；`auto_geometry_noGUI.py`
  三场景通过；`gui_file_import.py` 通过（结果 ok=true, errors=0）。
- 文档：README.md / README.zh-CN.md / docs/使用手册.md 已改几何来源与 v0.13.0；CHANGELOG 0.13.0；
  ROADMAP 新增 M7 几何来源重构为完成；PROGRESS 本段；RELEASE_NOTES 待更新；市场描述/市场文案待补几何说明。
- 临时探针已清理：`probe_geom_tmp.*`、`probe_gui.*`、`temp-conrod-new.sat`、`tools/probe_h.*`、
  `tests/auto_geometry_result.json`、`tests/gui_file_import_result.json`。
- 已完成：版本 0.13.0 写入 `simspec_meta.py`；RELEASE_NOTES/市场文案/市场描述已更新；全量纯 Python 测试 16 文件
  通过；`tests\test_installed_copy.py` 7/7；`tools\install.ps1` 已安装 0.13.0（旧版备份
  `simspec_backups\simspec.bak-20261216-022807`）；`tools\package.ps1` 已生成 `dist\simspec-0.13.0.zip`
  （159701 B，含 `examples\geometry\*.step`、`tools\build_spec_gui.py`；package.ps1 已补拷这两个目录）；
  `tools\build_spec_gui.py` 在 GUI 脚本会话实测 `ok=true`（tests\build\gui_tool 临时目录，已清）；
  已提交 `v0.13.0: geometry from existing model part or external geometry file`（hash 见 git log），tag `v0.13.0`。
- 2026-12-16 03:52 用户挂上代理后推送成功：`master -> c47a017`，tag `v0.13.0` 已推送。
- GitHub Release `v0.13.0` 已发布：https://github.com/Nheverivata/simspec/releases/tag/v0.13.0
  （release id 483796348；资产 `simspec-0.13.0.zip` id 886856743，大小 159701 B，state=uploaded）。
- 已删除误提交的临时文件 `tmp_release.json`（本次提交一并清理）。
- 下一步：向用户汇报（几何来源二选一、示例 STEP、外部文件需 CAE GUI、auto 区域为近似项）；用户验收。

## 历史状态（2026-12-15 17:05）

阶段：**v0.12.1 用户真机验收通过**。

- README 语言调整（2026-12-15 17:20）：GitHub 主 `README.md` 改为英文（原
  `README.en.md`）；中文参考版保留为仓库根目录 `README.zh-CN.md`。
- 桌面参考副本 `D:\Desktop\SimSpec-README-中文版.md` 由 `tools\sync_desktop_readme.ps1`
  生成；本仓库已装 `.git/hooks/post-commit` 钩子，每次提交后自动重新同步桌面副本。
  后续改中文 README 只改 `README.zh-CN.md`，英文版同步维护。
- 2026-12-15 16:55 用户验收：菜单折叠、`New simulation spec: 单轴拉伸` 对话框、
  Scaffold 条目、`Search catalog…` 均正常，不再崩溃。
- GitHub 仓库 About 描述已改为英文版（323 字符，取自 `docs/市场文案.md` 的 English blurb）。

- 自查修正（v0.12.1）：
  - 主对话框删除残留的死“场景”标签行与“下拉切换”文案；说明改为“从对应菜单条目进入”；
    docstring 与单页切换行为一致。
  - 移除 `simspec_gui_form` 中死代码 `_scenario_label` / `_scenario_note`。
  - 检索 `_where` 提示对齐真实菜单：可执行场景 `New simulation spec: <name>`，
    非可执行场景 `Scenario catalog (checklist only)`，L2/L3 模型 `Scaffold: <name>`。
  - 文档同步：README/README.en/ARCH/ROADMAP/使用手册/RELEASE_NOTES；版本 0.12.1；
    删除未跟踪临时文件 `trace_view.txt`。
  - 全量 17 个测试文件 + smoke 全部通过（含 test_search / test_search_gui /
    test_registration_stub / test_gui_strings / test_installed_copy）。

## 历史状态（2026-12-15 16:40）

阶段：**v0.12.0：菜单折叠 + catalog 检索完成并已真机探针验证**。

- 所有入口收进 `Plug-ins → SimSpec → …`（`simspec_plugin._MENU_PREFIX = "SimSpec|"`），
  包括主对话框、搜索、设置、作业状态、诊断与 5 个材料脚手架。
- 新增 `simspec_search.py`（纯 Python 检索：场景 12 / 材料 2 / 模型 7，关键词 AND，
  范围过滤，按精确度排序并给出菜单入口提示）与 `simspec_gui_search.py`（搜索对话框：
  关键词输入、范围选择、六列表格、匹配计数）。
- 测试：`tests/test_search.py`、`tests/test_search_gui.py`；
  `test_gui_strings.py` 扫描新增模块并通过；
  `test_registration_stub.py` 更新为 15 个菜单项（5 个可执行场景各一条 + 检索 + 设置 +
  状态 + 2 个诊断 + 5 个脚手架）且全部 `SimSpec|` 前缀。
- 真机 GUI 探针 `tools/gui_probe/probegui6_plugin.py`：搜索表单构造 → 对话框显示 →
  `ogden` 匹配 1 条 → 搜索处理函数执行 → 进程存活（`ALL OK`）。

## 历史状态（2026-12-10 20:50）

阶段：**M6 四项完成；主对话框崩溃已修复并用自动化 GUI 探针闭环**。

**主对话框崩溃根因（0.11.6 已修）**：`simspec_gui_dialog.py` 第 41、46 行把
“场景决定字段集合……”“场景”两条 msgid 交给 `gui_tr`，二者漏了英文翻译，返回中文
→ AFXNote/FXLabel 在 ANSI 编码时让 GUI 进程退出。修法：补齐翻译；`gui_tr` 缺翻译时
不再回退中文，而是降级为 ASCII 余量（一般 `...`），一条漏翻的字符串不可能再带走 CAE。
`test_gui_strings` 改为扫描**所有模块**的 `gui_tr`/`gui_trf` 调用点。

**第二处坑（0.11.6 已修）**：`FXTabBook` 在本机插槽对话框里 `new_FXTabBook` 返回 NULL
（`SystemError`），场景页改用 `FXSwitcher`；诊断对话框同样改掉。

**自动化 GUI 验证（不再依赖用户点验）**：探针 `probegui5_plugin.py` 在真实 CAE GUI
进程里构造 `SimSpecForm` → `getFirstDialog()` → `show()` → 逐页 `show_scenario()`，
日志 `ALL OK`、5 个场景页全部切换成功、进程存活；脚本留档在
`tools/gui_probe/probegui5_plugin.py`（装到 `%USERPROFILE%\abaqus_plugins\probegui5\` 使用）。

**安装器修复（0.11.6）**：`install.ps1` 改为“暂存目录 → 校验 → 备份 → 替换”，备份名冲突
自动加序号；此前同一秒内连续安装会留下“备份成功、复制失败、插件目录消失”的状态。

**仍未闭环**：0.11.5 启动崩溃与 0.11.6 对话框崩溃都是 ANSI 编码类问题；中文界面需要
系统区域设置为中文（否则 `SIMSPEC_GUI_LANG=zh` 仍会被 `menu_safe`/`gui_tr` 压成 ASCII）。
2021–2023 兼容仍按用户指示暂缓。

## 历史状态（2026-12-10 20:40）

阶段：**M6 四项完成**；0.11.5 修掉了“CAE 启动即退出”，主对话框的真机点验仍待用户。

**启动崩溃根因（0.11.5 已修）**：0.11.3 新增的诊断菜单项用了
`gui_tr("SimSpec 诊断…")`，该 msgid 没有英文翻译，返回的中文标签在 CAE 构建菜单时
被 ANSI 代码页转换 → `Failed to encode Unicode object to locale` → GUI 退出
（trace 到 `plugin: register end` 即止）。修法：`simspec_i18n.menu_safe()` 强制
注册文本 ASCII，`_register_button` 对所有 `buttonText`/`description` 调用它；
补上诊断项的英文；恢复 `simspec_meta.TITLE_KEY`（曾被写成乱码）。本地实测：
插件加载到 `register end`、无报错、GUI 存活。0.11.5 已安装、提交 `15d42ed`、tag 推送。
`test_registration_stub` 新增“所有注册菜单文本必须 ASCII”断言。

**仍未闭环**：20:21 那次“点开主对话框后 ABQcaeG unhandled exception + ipc_CONNECTION_BROKEN”
是另一类崩溃（页签/控件栈），与启动编码问题无关；0.11.4 的启动崩溃挡住了它。需要用户
用 0.11.5 再点一次主入口，trace 会记录到崩溃前最后一个控件。

## 历史状态（2026-12-10 20:33）

阶段：**M5 完成、M6 四项完成（v0.11.1 已发布 Release）**，唯一未闭环项是 M6 第 2 项
（单入口场景对话框）的真机点验：用户在 CAE 里点主入口仍会让 GUI 进程崩溃（无 Python
栈，控制台只有 `ABQcaeG.exe / rank 0 / thread 0 encountered an unhandled exception` +
`ipc_CONNECTION_BROKEN`）。2021–2023 兼容按用户指示暂缓。

**重要更正（v0.11.4）**：0.11.2 起 `test_registration_stub` 导入插件时会触发
`simspec_diag.enable()`，桩对话框的构建/`processUpdates`/脚手架对话框被写进真实数据根的
`trace.log`，曾误判为“真机对话框已跑通”。0.11.4 让测试在导入前把 `SIMSPEC_HOME` 指向临时
目录；真实 trace 已归档为 `trace.testnoise-20261210-2030.log`，等待一次真正的 CAE 启动。
因此**真实证据仍是 pid 41004 的两行**（`trace enabled` + `diag form: AFXForm ok`），崩溃点
仍在“注册收尾 / AFX 激活进 Python 之前”之间。

v0.11.3 追加取证：`plugin: import begin/end`、toolset、逐个菜单注册、每个表单
`activate()` 标记，以及最小对话框 `SimSpec diag - minimal dialog...`（仅 AFXNote + OK）。
v0.11.4 已提交推送（`d064e3d` + tag），GitHub Release `v0.11.4` 已发布（资产
`simspec-0.11.4.zip`，134518 bytes）。

AFX 探测结论（2026-12-10，真实 GUI 进程）：`FXSwitcher`、`AFXTable`（5 参构造与
`setTableSize/setItemText/getItemText/setColumnText/setColumnWidth`）、`FXButton` 可用；
`AFXComboBox` 未绑定关键字可建但 `setSelector` 会被复位，绑定关键字时 selector 恒为 13，
合成事件无法验证 `FXMAPFUNC` 分派。0.11.1 起主对话框改用 `FXTabBook`/`FXTabItem`
原生分页，无 Python 派发。若最小对话框正常而完整诊断崩溃，优先怀疑 tab book 或
关键字控件栈，备选退回「每场景一个菜单按钮」（v0.6.5 真机验证过的形态）。

三个经典场景 × 两类材料（弹塑性 PLA、超弹性 TPU）全部端到端跑通：
spec → CAE 建模 → inp → Abaqus/Standard 求解成功。用户手册与 5 份示例已就位；
作业状态可从菜单或脚本查询（v0.6.1）；CAE 启动崩溃已修复（v0.6.2）；
场景对话框崩溃已修复（v0.6.3：AFX 关键字挂 `AFXGuiCommand`、控件文本 ASCII）。

v0.6.4 修复用户实测反馈的两处对话框问题：① 点 OK 抛
`AttributeError: 'SimSpecDialog' object has no attribute 'form'`——AFXDataDialog
不暴露原生 form，改为对话框自己保存 `simspec_form`；② 对话框打开后字段全空白——
关键字值才是控件显示值，改为在创建控件**之前**把 spec 默认值写回 keyword
（文本/数字/布尔/枚举）。真实安装副本待用户再点一次 OK 验证全链路。
2026-12-10 用户实测：对话框已正常显示默认值，OK 不再报错，内核命令成功写出
prompt/plan/report（**未勾选建模**，所以没有生成模型，符合设计）。v0.7.0 起数据根可迁移：
本机已迁到 `E:\Abaqus\simspec`，`C:\Users\37685\.simspec` 仅剩 19 字节 `home.txt` 指针。

2026-12-10：开源发布（GitHub `Nheverivata/simspec`，Apache-2.0），新增 `LICENSE`、`NOTICE`，
版本 v0.6.5；M5 仅剩「用户点 OK 验证」与「License/GitHub 决策」两件人工事项（License 已定）。

已实测求解通过的作业：三点弯 PLA（17k 节点，11 s）、TPU 拉伸（C3D8RH 混合单元，
48 增量，182 s，**COMPLETED SUCCESSFULLY**）、TPU 压缩（49 s，COMPLETED）。

## 里程碑

**M0 基建**（完成）
- git 仓库、`docs/ src/ tests/ tools/ team/` 骨架、文档四件套 + ADR-0001。
- 可加载插件骨架（扁平模块 + `simspec_` 前缀），`tools/install.ps1` 安装到 `%USERPROFILE%\abaqus_plugins\simspec`。

**M1 骨架核心**（完成）
- 纯 Python 数据层：`simspec_fieldtypes.py`（text/int/float/bool/enum/table，硬边界 min/max、软边界 `warnOutside`→`SPEC_W_MAGNITUDE`，不隐式转换）、`simspec_schema.py`（加载与结构校验；字段**段内**唯一，路径统一 `section.field`）、`simspec_spec.py`（严格模式：未知段/字段即报错、`requiredIf`、跨字段 `checks`、双语 issue、`default_spec`）。
- `simspec_prompt.py`：`render_prompt` / `render_plan` / `render_package` / `review_hints`。
- GUI：`simspec_form_renderer.py`（schema→AFX）、`simspec_gui_dialog.py`、`simspec_gui_form.py`、`simspec_gui_settings.py`、`simspec_kernel_cmd.py`。
- `simspec_config.py`（`%USERPROFILE%\.simspec\settings.json`）、`simspec_output.py`（四件套）。
- 菜单 **Plug-ins → SimSpec** 与 **Plug-ins → SimSpec 设置**。

**M2 首批业务**（完成）
- catalog：`catalog/materials/pla.json`、`tpu.json`；`catalog/models/von_mises_plastic.json`、`mooney_rivlin.json`、`ogden.json`；`simspec_catalog.py`（id/别名/中英文名查找、`apply_document`）。
- 三份 schema（`tools/build_schemas.py` 生成）：单轴拉伸、单轴压缩、三点弯曲；每个场景一个菜单项。
- prompt 增加"目录候选"段；材料名不在目录 → `SPEC_W_CATALOG` 警告。

**M3 执行器**（完成）
- `simspec_model.py`（纯 Python，`MODEL_PLAN_VERSION=1`）：`ModelPlan` / `build_plan`，op 词表
  `model / part / partition / part_set / material / section / assembly / step / bc / mesh / output / job`；
  几何 `box` / `cylinder` / `dogbone`；近似项 `APPROX_DOGBONE_STEPPED` / `APPROX_PLATEN_FRICTION` /
  `APPROX_PUNCH_STRIP` / `APPROX_SUPPORT_EDGE` / `APPROX_HYBRID_ELEMENTS`。
- `simspec_executor.py`（CAE 内）：`execute_plan(plan)`、`write_inp(model, job)`。
- GUI→内核建模通路：对话框勾选 → `simspec_kernel_cmd.run(spec, build=True)`（同一套 build_plan + execute_plan）。
- 作业状态：`simspec_job.read_status/render_status`（纯 Python，读 `.sta/.dat/.msg/.odb/.lck`），
  内核命令记录 `lastJobDir/lastJobName` 并回传 `paths["status"]`；菜单「查看作业状态…」只读展示。
- 回归脚本：`tests/build_inp_noGUI.py`、`tests/run_cae_build.ps1`（四用例，含 kernel 通路）、`tests/dump_specs.py`、
  `tests/status_roundtrip_noGUI.py`（建模→提交→轮询到 COMPLETED）。

**M4 示例与手册**（完成）
- `examples/`：`pla_tensile`、`tpu_tensile`、`pla_compression`、`tpu_compression`、`pla_bending`（由 `tools/make_examples.py` 从 catalog 生成，schema 校验 0 issue）。
- 超弹性修通：`*Hyperelastic` 必须写 `type=MOONEY_RIVLIN`、`testData=OFF`；D1=0 完全不可压缩 → 自动换混合单元 `C3D8RH/C3D8H/C3D10H` 并记近似项。
- 作业提交勾选：`submit_on_ok` → `kernel_cmd.run(..., submit=True)` → `job.submit()`。
- `docs/使用手册.md`（安装、流程、字段、近似、边界、FAQ、扩展）；README 增加"三分钟上手"。

**v0.6.2 CAE 启动崩溃修复**（完成，真机验证）
- 现象：启动 CAE 即 `Failed to encode Unicode object to locale` → `Abaqus/CAE GUI exited with an error`。
- 根因（GUI 进程内 dump）：`stdout.encoding="1252"`、`stderr.encoding=null`、`locale=('English_United States','1252')`；
  Abaqus 把插件注册文本（菜单名/工具提示）经 cp1252 stdout 回显，中文编码失败终止进程。
- 修复：`simspec_i18n.make_console_unicode_safe()` 在注册前把 stdout/stderr `reconfigure(utf-8, errors="replace")`；
  新增 `console_safe(text, fallback)` 按流编码选择中文或英文，保证任何机器都能启动。
- 验证：清空插件目录后 CAE 正常；装回插件（中文菜单）后 CAE 正常弹出（2026-12-09 13:57 真机）。
- 顺带修正：英文界面菜单描述曾固定中文；`install.ps1` 备份移出插件搜索路径（避免备份被当插件重复加载）。
- 新增 `tests/test_i18n_console.py`（5 项）。

## 测试矩阵（v0.6.2）

完整结果见下方“测试现状”表；v0.6.2 新增 `test_i18n_console.py`（5/5）。

**M5 打包**（进行中）
- `tools/install.ps1`：两种目录布局自适应、升级前备份 `simspec.bak-<timestamp>`、打印版本。
- `tools/uninstall.ps1`、`tools/package.ps1`（`dist/simspec-0.6.1.zip` 已构建，含插件/安装脚本/文档/示例；0.6.2 待重打包）。
- `README.en.md`（英文主 README）、`docs/COMPAT.md`（版本矩阵）、`docs/市场描述.md`。
- 安装脚本已实测备份路径；安装副本自检 7/7。

## 测试现状（v0.6.4，`D:\SIMULIA\Commands\abaqus.bat python tests\<file>`）

| 测试 | 结果 |
| --- | --- |
| `smoke_test.py` | 24/24 |
| `test_spec_engine.py` | 34/34 |
| `test_prompt_engine.py` | 25/25 |
| `test_form_renderer.py` | 23/23（枚举按索引读写；控件显示默认值） |
| `test_catalog.py` | 19/19 |
| `test_model_ops.py` | 通过（含混合单元 2 例） |
| `test_kernel_cmd.py` | 通过 |
| `test_job.py` | 11/11（五状态、进度、失败首行、中英渲染） |
| `test_i18n_console.py` | 7/7（cp1252 回退 + GUI msgid 覆盖） |
| `test_gui_strings.py` | 5/5（GUI 译文与 schema 英文标签全 ASCII，v0.6.3） |
| `inp_snapshot.py` | 三场景 plan 快照一致 |
| `test_config.py` | 8/8 |
| `test_output.py` | 11/11 |
| `test_installed_copy.py`（已安装副本自检） | 7/7 |
| `test_registration_stub.py` | 通过（英文 GUI 断言，v0.6.3） |
| `tests/run_cae_build.ps1`（CAE 内三场景 + kernel 通路） | 4/4 通过 |
| `tests/status_roundtrip_noGUI.py`（CAE 内提交+轮询） | 通过（21 增量，COMPLETED，odb 存在） |
| `tests/rebuild_noGUI.py`（CAE 内同会话构建两次） | 通过（模型重建、作业各一份） |
| CAE 内探针（安装副本，v0.6.3） | 场景/设置对话框 `show()` 成功，CAE 存活 |

## 未完成 / 已知问题

- [ ] **CAE 2024 GUI 点验（剩最后一步）**：探针已证明对话框能开、CAE 不崩；仍待用户
      亲手点一次菜单 + OK，确认 `processUpdates` 写出 spec、内核命令真的执行、
      `%USERPROFILE%\.simspec\out` 得到四件套 + `.inp`。**AFX 是否调用重写的
      `getCommandString()` 尚未在真机点验**（探针只验证到 `show()`）。
- [ ] 若用户希望中文界面，需要把 Windows「非 Unicode 程序的语言」改成中文后重启，
      再设 `SIMSPEC_GUI_LANG=zh`；默认界面英文是刻意选择（见手册 FAQ）。
- [ ] **作业监控只做到"状态查询"**：没有进度条/自动刷新/完成后弹窗提示 ODB；GUI 里仍是手动重开菜单。
- [ ] 对话框内场景下拉切换、材料目录一键套用、可编辑表格控件（AFX 事件需实测）。
- [ ] 程序化图标未制作；工具栏按钮未加。
- [x] License：Apache-2.0 + NOTICE（2026-12-10，用户选定）。
- [x] GitHub 仓库与 Release `v0.11.1`（资产 `simspec-0.11.1.zip`）。
- [ ] 2021–2023 兼容未实测（M6，用户指示暂缓）。

## 下一步（按顺序）

1. **需用户在电脑前**：重启 CAE 2024，点验单入口对话框（分页切换、OK 落盘、勾选建模），清单见下"待人工操作"。
2. 用户确认后收尾第 2 项；若控制台仍报错，按原文继续定位。
3. 作业监控增强（进度条、自动刷新、完成后提示 ODB）与失败回滚提示。
4. L1 catalog 扩充到 20+；L2 人工确认流程闭环；L3 规格 + 清单生成。
5. 2021–2023 兼容逐条点亮（用户指示暂缓，排在后面）。

## 待人工操作（用户回到电脑前）

- [ ] 重启 Abaqus/CAE 2024（旧 CAE 进程先关掉），**Plug-ins → SimSpec - New simulation spec...**，
      确认对话框能开（英文界面属正常），顶部标签可在 5 个场景间切换。
- [ ] 直接点 **OK**（不勾建模也行）：确认 `E:\Abaqus\simspec\out\` 出现 spec.json / prompt.md / build_plan.json / report.json；
      若想连模型一起，勾上 "Also build the CAE model..." 再点 OK，确认 `SimSpec-<n>.inp`。
- [ ] 万一还是崩：把弹出的控制台窗口原文（尤其最后 20 行）截图发我，我按同路径继续查。
- [ ] 截图（菜单、对话框、结果报告）供 README/市场页使用。
- [ ] 提供 GitHub 账号/仓库地址（若发布）并选定 License；想不想要中文界面也请说一声。

## 坑 / 教训

- `abaqus cae "noGUI=<script>"` 可用，但脚本里 **`__file__` 未定义**（execfile）、`print` 不可靠 → 用环境变量传参、写 JSON 出结果。
- **CAE 控制台禁止中文 `print`**：会抛 `Failed to encode Unicode object to locale`，并把会话标成 `cae exited with an error`（即使脚本成功）。内核诊断一律 ASCII，中文只写文件。
- `ValidationReport.ok` 是**方法**（`report.ok()`），不是属性。
- `ElemType` 不在 `abaqusConstants`，在 CAE 的 `mesh` 模块；`model.fieldOutputRequests` 需 `import step` 后才注册；输出请求挂在 **Model** 上。
- `PartitionCellByDatumPlane` 要传 `part.datums[feature.id]`；`setElementType` + `generateMesh()` 都要显式调用，否则 inp 是空 Part。
- 超弹性：`material.Hyperelastic(materialType=ISOTROPIC, type=MOONEY_RIVLIN, testData=OFF, table=((c10,c01,d1),))`；
  缺 `type` → `*Hyperelastic, unknown`；缺 `testData=OFF` → deck 写成 "test data input"；D1=0 必须配混合单元，否则
  `INCOMPRESSIBLE HYPERELASTIC MATERIALS CAN ONLY BE USED WITH HYBRID ...`。
- `run_cae_build.ps1` 在 Windows PowerShell 5.1 必须 `$ErrorActionPreference = "Continue"`（Abaqus 把许可横幅写 stderr，`Stop` 会误杀）。
- 字段 id 只需**段内**唯一；`requiredIf`/`checks` 的字段路径是 `section.field`。
- 测试里改 config 目录用 `simspec_config.set_app_dir(tmp)`，不要动真实 `%USERPROFILE%`。
- 渲染器读回数字控件前先判 `None/""`，否则可选字段会 `float(None)` 崩。
- 开发路径是 `src\abaqus_plugins\simspec\`（插件目录本身名叫 simspec）；noGUI 脚本的 `sys.path`
  必须指到这一层，指成 `src\abaqus_plugins` 会因"空目录"报 `ModuleNotFoundError`（症状具有误导性）。
- Windows 控制台代码页会把 UTF-8 中文显示成乱码；文件本身是 UTF-8，不影响落盘内容。
- **AFX 控件关键字的父对象必须是 `AFXGuiCommand`，且 `isRequired=True`**；用
  `AFXStringKeyword(form, name)` 会返回 NULL 并抛
  `SystemError: new_AFXStringKeyword returned NULL`，发生在插件 import 期就杀 CAE。
  官方 `plate_plugin.py` 是唯一可信写法模板。
- **AFX 控件文本必须 ASCII**：Abaqus 按 Windows 非 Unicode 代码页转换，非 ASCII 直接
  `Failed to encode Unicode object to locale` 并终止 GUI（即使 Python locale 报 cp936）。
  所以 GUI 用 `i18n.gui_tr/gui_safe`，内容语言（spec/prompt）才用 `i18n.tr`
- `AFXComboBox.setCurrentItem` 只收整数索引；`getCurrentItem()` 返回 int，取文本用
  `getItemText(index)`——传字符串会 `TypeError`。
- **不要用 PowerShell 5.1 的 `Get-Content -Raw` + `Set-Content` 改含中文的 UTF-8 文件**：
  会按 ANSI 解码再写 UTF-8，中文被永久损坏（本会话曾损坏 3 个 GUI 文件，用
  `git checkout` 恢复后改用 `[System.IO.File]::ReadAllText/WriteAllText` + UTF8）。
  批量替换优先用 `edit` 工具或 Python。
- 探针插件必须写成 `probe*_plugin.py` 并在**模块级**执行（Abaqus 只 import 该文件，
  不调用自定义 `register()`）；探针里 `getPluginToolset()` 才是 `AFXForm` 的合法 owner
  （主窗口不行，返回 NULL）。
- **GitHub Release 别用 PowerShell `ConvertTo-Json` 拼 body 直接 `Invoke-RestMethod`**：容易 422
  （`For 'properties/body', {...} is not a string`）。正确做法：Python 生成 UTF-8 的
  `tmp_release.json`（`ensure_ascii=False`），再 `curl.exe --data-binary "@文件"`；上传资产用
  POST `upload_url?name=...` + `--data-binary "@zip"`。若返回 422 `already_exists`，说明前一次
  其实已经传上去了，用 GET `releases/tags/<tag>` 核对 assets 即可。

## 接力协议

1. 读本文件 → `docs/ROADMAP.md` → `git log --oneline -10` → 最近一条 ADR。
2. 只做「下一步」里的第一条，做完更新本文件再继续。
3. 每个里程碑：更新 CHANGELOG、打 tag、跑全部 `tests/*.py`。

2026-12-10 18:55：用户反馈"两个复选框都勾了还是没东西出现"。检查消息区：`model built
(13 ops)`、`job submitted`、`Analysis Input File Processor completed successfully`，模型树
已出现 `SimSpec-1` —— 模型确实建好了，只是视口没切过去。v0.8.0 修复：`_show_model()`
在建模后 `displayedObject = rootAssembly` + `fitView`（noGUI 下静默跳过）。
同时按用户要求改为按作业名分目录：`out\<作业名>\` 收敛 spec/prompt/plan/report、inp 与
odb/dat/stt 等求解文件；同名作业重跑覆盖；`install.ps1 -DataRoot` 允许安装时选数据根。
已将 `E:\Abaqus\simspec\out` 根部散落的 `SimSpec-1.*` 与四个生成物迁入 `out\SimSpec-1\`。

2026-12-10 19:43：用户实拍确认——重启 CAE 后勾选建模，模型树出现 SimSpec-1，视口直接显示
狗骨试样（13 ops），inp 落在 `E:\Abaqus\simspec\out\SimSpec-1\SimSpec-1.inp`，作业已提交且
Input File Processor 成功。**M5 人工验证通过**：安装→对话框→建模→inp→作业全链路在真实
Windows CAE GUI 上走通；v0.8.0 已推送 GitHub（master f0e6021 + tag v0.8.0）。

2026-12-10 20:40：M6 第 4 项完成——GitHub Release `v0.11.1` 已发布
（https://github.com/Nheverivata/simspec/releases/tag/v0.11.1），资产 `simspec-0.11.1.zip`
（128090 B）；`docs/RELEASE_NOTES.md`、`docs/市场文案.md`、`tools/make_release_payload.py`
入库。M6 四项全部完成；唯一未闭环是第 2 项的真机点验（待用户重启 CAE 点一次菜单）。
全套 14 个测试文件通过。

2026-12-10 20:21：v0.11.1 在真机点菜单仍崩溃，控制台只有
`ABQcaeG.exe ... unhandled exception` + `ipc_CONNECTION_BROKEN`，没有 Python 栈。
v0.11.2 加入取证：`simspec_diag.py`（插件加载即启用 `faulthandler`，持续写
`<数据根>\trace.log`）、菜单 `SimSpec 诊断…`（用同一控件栈构建全部 5 个场景页）、
对话框/渲染器逐阶段标记。已安装 0.11.2，待用户点一次诊断后取 trace.log。
