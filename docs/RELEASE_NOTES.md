# v0.13.0 — 几何来源重构：外部几何 / 已有模型部件

这一版把所有可执行 L1 场景从「插件生成试样几何」改为「使用已有模型部件或外部几何文件」，
几何、网格与区域选择全部由用户的模型决定。

## 变更

- **不再生成试样几何**：5 个 L1 schema 删除 `specimen` 段，新增 `geometry`（几何与区域）段：
  - `source`：`existing`（复制 Abaqus 当前模型中已有的部件）或 `file`（导入外部几何文件）；
  - `existing`：`sourceModel` / `partName` / `instanceName`；
  - `file`：`geometryFile`（相对 spec 文件或绝对路径）、`scale`；
  - `selectionMode`：`named`（用你建好的命名集合/面/边）或 `auto`（按部件包围盒自动选，会记 `APPROX_AUTO_REGIONS`）；
  - 拉伸/压缩：`bottomSet` / `topSet`；三点弯曲：`supportLeftSet` / `supportRightSet` / `punchSet`，以及 `span` / `punchRadius`。
- 模型计划升级为 v2（`geometry` / `region` / `partition` op）；删除 `APPROX_DOGBONE_STEPPED`，
  新增 `APPROX_AUTO_REGIONS`，`APPROX_PLATEN_FRICTION` 文案改为「压板摩擦不参与建模」。
- 执行器支持复制已有部件、导入外部几何文件（STEP/IGES/SAT/Parasolid 等）、解析命名集合、
  按 cells 包围盒自动建立区域集合、按 x 平面分区分割。
- 提示词 / catalog / 使用手册 / README 同步更新；`tools/make_examples.py` 生成的 5 份示例改为
  `geometry.source = "file"`，几何文件位于 `examples/geometry/`。
- 新增 `tools/build_spec_gui.py`（在 CAE GUI 脚本会话里构建指定 spec，适合外部几何文件）。
- 新增测试：`tests/auto_geometry_noGUI.py`（已有部件 + 自动区域，三场景）、
  `tests/gui_file_import.py`（GUI 脚本模式 STEP 导入），以及公共辅助 `tests/cae_source_geometry.py`。

## 验证

- 纯 Python 测试 16 个文件全绿；`inp_snapshot.py --update` 更新三场景快照。
- `tests/run_cae_build.ps1`：拉伸 / 压缩 / 弯曲 + kernel 通路四项通过。
- `tests/auto_geometry_noGUI.py`：三场景 existing + auto 全部生成 inp（ops 13/13/16）。
- `tests/gui_file_import.py`：GUI 会话导入 `examples/geometry/tensile_plate.step` 并自动选区域建模，
  结果 `ok=true, errors=0, warnings=0`。

## 已知限制

- 外部几何文件导入只在 CAE GUI 会话可用；noGUI 会话没有 `mdb.openStep/openIges/...`。
  `geometry.source = "existing"` 在两种模式都可用，但源模型/部件需已在当前会话中。
- 自动区域选择基于部件 cells 包围盒，可能误选（尤其非规则几何）；报告会写 `APPROX_AUTO_REGIONS`，
  建议优先使用命名集合。`geometryFile` 相对路径以 spec.json 所在目录为基准。
- 界面文字固定英文（Windows ANSI 代码页限制）；spec / prompt / 报告语言可在设置里切换。
- 2021–2023 版本兼容按计划暂缓。

## 安装

1. 解压 `simspec-0.13.0.zip`；
2. `powershell -ExecutionPolicy Bypass -File .\tools\install.ps1`；
3. 重启 Abaqus/CAE，`Plug-ins → SimSpec`。
