# PROGRESS — 会话接力棒

> **每次收工必须更新**：完成 / 未完成 / 下一步 / 坑。新会话从这里开始读。
> 详细历史见 `git log`；文档变更见 `CHANGELOG.md`。

## 当前状态（2026-12-09）

阶段：**M3 主干完成**。spec 已在 `abaqus cae "noGUI=..."` 下生成真实模型与 inp，三场景全部通过，
三点弯 inp 提交 Abaqus/Standard 求解成功；GUI 勾选"生成模型"已接到同一内核通路。缺真实 GUI 点验与作业监控。

### 已完成

**M0 基建**

- 仓库初始化（git 2.56.1），目录 `docs/ src/ tests/ tools/ team/`。
- 文档四件套 + ADR-0001。
- 插件骨架（扁平模块 + `simspec_` 前缀），`tools/install.ps1` 已装到 `C:\Users\37685\abaqus_plugins\simspec`。

**M1 骨架核心**

- 数据模型与校验（纯 Python，不依赖 CAE）：
  - `simspec_fieldtypes.py`：text/int/float/bool/enum/table，硬边界 `min/max`、软边界 `warnOutside`（`SPEC_W_MAGNITUDE`），绝不隐式转换。
  - `simspec_schema.py`：schema 加载与结构校验；字段在**段内**唯一，路径统一 `section.field`。
  - `simspec_spec.py`：`validate_spec` 严格模式（未知段/字段即报错）、`requiredIf`、跨字段 `checks`、双语 issue、`default_spec`。
- 场景描述：`generated/schemas/tensile_uniaxial.json`。
- 文档生成：`simspec_prompt.py` 的 `render_prompt` / `render_plan` / `render_package` / `review_hints`。
- 界面：`simspec_form_renderer.py`（schema→AFX）、`simspec_gui_dialog.py`、`simspec_gui_settings.py`、`simspec_kernel_cmd.py`。
- 配置与产物：`simspec_config.py`（`%USERPROFILE%\.simspec\settings.json`）、`simspec_output.py`（四件套）。
- 菜单：**Plug-ins → SimSpec** 与 **Plug-ins → SimSpec 设置**。

**M2 首批业务**

- catalog：`catalog/materials/pla.json`、`tpu.json`；`catalog/models/von_mises_plastic.json`、`mooney_rivlin.json`、`ogden.json`。
  - 条目格式：`id/kind/tier/name{zh,en}/aliases/document/notes{zh,en}/source`；`document` 用 dotted 路径批量回填 spec。
  - `simspec_catalog.py`：加载、按 id/别名/中英文名查找、`apply_document`（深拷贝，不改目录）。
- 场景扩展：三份 schema 由 `tools/build_schemas.py` 生成（作者工具，运行时不需要）。
- 提示词：`render_prompt` 增加"目录候选"段；材料名不在目录中 → `SPEC_W_CATALOG` 警告。
- 菜单：**每个场景一个菜单项**，设置项固定最后。

**M3 执行器（本轮）**

- `simspec_model.py`（纯 Python）：`MODEL_PLAN_VERSION=1`、`ModelPlan`、`build_plan`。
  - op 词表：`model / part / partition / part_set / material / section / assembly / step / bc / mesh / output / job`。
  - 几何：`box`（拉伸/压缩/弯曲）、`cylinder`（压缩）、`dogbone`（台阶肩，无圆角）。
  - 三点弯：先按 x=±span/2、±punchRadius 切分，支撑取底边、压头取顶面条带。
  - 近似项显式记录：`APPROX_DOGBONE_STEPPED` / `APPROX_PLATEN_FRICTION` / `APPROX_PUNCH_STRIP` / `APPROX_SUPPORT_EDGE`。
- `simspec_executor.py`（CAE 内运行）：op → 真实 CAE 命令；`execute_plan(plan)`、`write_inp(model, job)`。
- 验证脚本：`tests/build_inp_noGUI.py`（env `SIMSPEC_PLUGIN_DIR`/`SIMSPEC_BUILD_SPEC`/`SIMSPEC_BUILD_OUT`，结果写 JSON）、`tests/run_cae_build.ps1`（三场景 + inp 关键字断言）、`tests/dump_specs.py`。
- 端到端冒烟：三点弯 `SimSpec-3.inp`（17k 节点）提交 Standard 求解 **COMPLETED**（约 11 s，4 cpus）。
- **GUI → 内核建模通路**：对话框"生成 CAE 模型并写出 inp"勾选 → `simspec_kernel_cmd.run(spec, build=True)`；
  内核用同一套 `build_plan` + `execute_plan` + `write_inp`，失败不回滚（保持 CAE 里现有模型便于排查）。
  `tests/build_via_kernel_noGUI.py` 已在内核里跑通，`run_cae_build.ps1` 第 4 用例守护。

### 测试现状（`D:\SIMULIA\Commands\abaqus.bat python tests\<file>`）

| 测试 | 结果 |
| --- | --- |
| `smoke_test.py` | 24/24 |
| `test_spec_engine.py` | 34/34 |
| `test_prompt_engine.py` | 25/25 |
| `test_form_renderer.py` | 21/21 |
| `test_catalog.py` | 19/19 |
| `test_model_ops.py` | 19/19 |
| `test_kernel_cmd.py` | 通过 |
| `test_config.py` | 8/8 |
| `test_output.py` | 11/11 |
| `test_installed_copy.py`（已安装副本自检） | 7/7 |
| `test_registration_stub.py` | 通过（含 build 开关断言） |
| `tests/run_cae_build.ps1`（CAE 内三场景 + kernel 通路） | 4/4 通过 |

### 未完成 / 已知问题

- [ ] **CAE 2024 GUI 实测仍未做**（会占 license）：确认四个菜单入口、对话框可开、勾选"生成模型"后
      在 `%USERPROFILE%\.simspec\out` 得到四件套 + `SimSpec-<n>.inp`。
- [x] GUI"生成模型"已接线（勾选 → 内核 `build=True`）。
- [ ] 作业提交/监控（进度条、`job.submit()` 后轮询状态）未做；`submit=True` 参数已预留。
- [ ] 对话框中场景下拉切换、材料目录"一键套用"按钮、可编辑表格控件（AFX 事件需实测）。
- [ ] 图标未制作；工具栏按钮未加。
- [ ] `team/` 目录仍为空。

### 下一步（按顺序）

1. 真实 CAE 打开一次，验证四个菜单项与对话框（本机已装 `C:\Users\37685\abaqus_plugins\simspec`）。
2. 作业提交：`submit` 动作接 GUI 勾选 + 状态轮询（`job.status`），M3 收尾。
3. M4：PLA/TPU × 三工况端到端跑通，样例集与用户手册。

### 坑 / 教训

- 2024 官方插件示例以 .pyc 为主，但 `examples/` 下有 7 个 `.py` 源文件；写 GUI 代码前先读它们。
- 官方插件按 `abaqus_plugins/<PluginDir>/<x>_plugin.py` 布局，同目录模块可直接 import，因此本项目不用 Python 包、不用相对导入。
- `abaqus cae "noGUI=<script>"` 可用；但脚本里 **`__file__` 未定义**（execfile），`print` 也不可靠 → 用环境变量传参、写 JSON 出结果。
- `import abaqus` 只能在 CAE 内核进程里；普通 `abaqus python` 里报 "may only be imported in the Abaqus kernel process"。
- `ElemType` 不在 `abaqusConstants`，而在 CAE 的 `mesh` 模块（`mesh.ElemType`）。
- `model.fieldOutputRequests` 需要 `import step` 后才注册；输出请求挂 **Model**，不是 Step。
- `PartitionCellByDatumPlane` 要传 `part.datums[feature.id]`，不能直接传 `DatumPlaneByPrincipalPlane` 的返回值。
- 只 `setElementType` 不 `generateMesh()`，写出的 inp 是空 Part（无节点/单元、无 Set/Section）。
- `SetElementType` 需在 `PartitionCellByDatumPlane` 之后；网格种子在切分后统一撒。
- AFX 控件关键字：`AFXTextField` 读 `kw.getValue()`，枚举读 `AFXComboBox.getCurrentItem()`。
- `AFXTEXTFIELD_FLOAT/INTEGER` 在 `abaqusConstants` 里，不在 `abaqusGui`（headless 桩要单独提供 `abaqusConstants.py`）。
- 字段 id 只需**段内**唯一；校验不要按全局唯一写。
- 测试里改 config 目录用 `simspec_config.set_app_dir(tmp)`，不要动真实 `%USERPROFILE%`。
- 渲染器读回数字控件先判 `None/""`，否则可选字段会 `float(None)` 崩。
- `ValidationIssue` 的路径在 `issue.path`，`render()` 只给说明文字。
- 压缩试样必须 `height > diameter`（schema 检查会拦）；位移类字段填**正数幅值**（方向由执行器决定）。
- Windows 控制台代码页会把 UTF-8 中文显示成乱码，读文件请以 UTF-8 打开；不影响落盘内容。
- **CAE 控制台禁止中文 `print`**：会抛 `Failed to encode Unicode object to locale`，并把整个 CAE 会话标记为
  `cae exited with an error`（即便脚本本身成功）。内核诊断一律 ASCII，中文只写进生成文件。
- `ValidationReport.ok` 是**方法**（`report.ok()`），不是属性；当属性用会得到 bound method，
  写 JSON 时报 `Object of type method is not JSON serializable`。
- `run_cae_build.ps1` 在 Windows PowerShell 5.1 下必须 `$ErrorActionPreference = "Continue"`：
  Abaqus 把许可证横幅写到 stderr，`Stop` 会让脚本在第一次调用就中断。

## 接力协议

1. 读本文件 → `docs/ROADMAP.md` → `git log --oneline -10` → 最近一条 ADR。
2. 只做「下一步」里的第一条，做完更新本文件再继续。
3. 每个里程碑：更新 CHANGELOG、打 tag、跑全部 `tests/*.py`。
