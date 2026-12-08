# PROGRESS — 会话接力棒

> **每次收工必须更新**：完成 / 未完成 / 下一步 / 坑。新会话从这里开始读。
> 详细历史见 `git log`；文档变更见 `CHANGELOG.md`。

## 当前状态（2026-12-09）

阶段：**M1 骨架核心完成（headless 全绿），等一次真实 CAE 实测**。

### 已完成

**M0 基建**

- 仓库初始化（git 2.56.1），目录 `docs/ src/ tests/ tools/ team/`。
- 文档四件套 + ADR-0001。
- 插件骨架（扁平模块 + `simspec_` 前缀），`tools/install.ps1` 已装到 `C:\Users\37685\abaqus_plugins\simspec`。

**M1 骨架核心（本轮）**

- 数据模型与校验（纯 Python，不依赖 CAE）：
  - `src/abaqus_plugins/simspec/simspec_fieldtypes.py`：text/int/float/bool/enum/table 六种字段类型，硬边界 `min/max`、软边界 `warnOutside`（`SPEC_W_MAGNITUDE`），绝不隐式转换。
  - `src/abaqus_plugins/simspec/simspec_schema.py`：schema 加载与结构校验；字段在**段内**唯一，路径统一为 `section.field`。
  - `src/abaqus_plugins/simspec/simspec_spec.py`：`validate_spec` 严格模式（未知段/字段即报错）、`requiredIf` 条件必填、跨字段 `checks`（less/greater）、双语 issue、`default_spec`。
- 场景描述：`generated/schemas/tensile_uniaxial.json`（7 段 / 33 个参数 / 4 条跨字段检查 / 塑性表默认两行）。
- 文档生成：
  - `simspec_prompt.py`：`render_prompt`（spec→prompt.md）、`render_plan`（8 步确定性建模顺序）、`render_package`、`review_hints`、验收判据。
- 界面：
  - `simspec_form_renderer.py`：schema → AFX 控件（`AFXTextField`/`AFXComboBox`/`FXCheckButton`），关键字绑定在 form 上，读回即 spec 值。
  - `simspec_gui_dialog.py`：两列参数布局，全部由 schema 生成；OK 时 `processUpdates` 写 `spec.json`。
  - `simspec_gui_settings.py`：语言 / 单位制 / 日志级别 / 输出目录 / Schema 目录；保存后立即 `i18n.set_language`。
  - `simspec_kernel_cmd.py`：内核命令，读 spec.json → 生成 prompt.md / plan.md / report.json 并打印摘要。
- 配置与产物：`simspec_config.py`（`%USERPROFILE%\.simspec\settings.json`，损坏文件自动回退默认值）、`simspec_output.py`（四件套落盘）。
- 菜单：**Plug-ins → SimSpec** 与 **Plug-ins → SimSpec 设置** 两个入口。

### 测试现状（`D:\SIMULIA\Commands\abaqus.bat python tests\<file>`）

| 测试 | 结果 |
| --- | --- |
| `smoke_test.py` | 24/24 |
| `test_spec_engine.py` | 34/34 |
| `test_prompt_engine.py` | 25/25 |
| `test_form_renderer.py` | 21/21 |
| `test_config.py` | 8/8 |
| `test_output.py` | 11/11 |
| `test_installed_copy.py`（已安装副本自检） | 5/5 |
| `test_registration_stub.py` | 通过 |

### 未完成 / 已知问题

- [ ] **CAE 2024 实测加载仍未做**（会占 license）：确认两个菜单入口、对话框可开、OK 后 `%USERPROFILE%\.simspec\out` 出现四件套。
- [ ] 表格字段（塑性表）目前只读预览，可编辑表格排到 M2。
- [ ] 图标未制作；工具栏按钮未加。
- [ ] 歧义词 lint（M1 提到的"歧义 lint"）随 M2 catalog 一起做。
- [ ] `report.json` 里错误文案已双语，但 `prompt.md` 的验收判据仍是固定文本，M2 起随场景模板化。

### 下一步（按顺序）

1. 真实 CAE 打开一次，验证 `Plug-ins → SimSpec`（本机已装 `C:\Users\37685\abaqus_plugins\simspec`）。
2. M2：`catalog/` 材料与模型条目（PLA/TPU）、`compression_uniaxial` 与 `three_point_bending` 两个 schema、可编辑表格控件。
3. M2 起把"选场景 → 下拉切换 schema"接进主对话框（当前 schema 硬编码为 `tensile_uniaxial`）。

### 坑 / 教训

- 2024 官方插件示例以 .pyc 为主，但 `examples/` 下有 7 个 `.py` 源文件；写 GUI 代码前先读它们，比凭记忆可靠。
- 官方插件按 `abaqus_plugins/<PluginDir>/<x>_plugin.py` 布局，同目录模块可直接 import，因此本项目不用 Python 包、不用相对导入。
- AFX 控件关键字：`AFXTextField` 读 `kw.getValue()`，枚举读 `AFXComboBox.getCurrentItem()`，不要依赖隐式的类型转换。
- `AFXTEXTFIELD_FLOAT/INTEGER` 在 `abaqusConstants` 里，不在 `abaqusGui`（headless 桩要单独提供 `abaqusConstants.py`）。
- 字段 id 只需**段内**唯一，跨段同名（`material.name` / `job.name`）是正常的，校验不要按全局唯一写。
- 单位制必须写进 spec，因为 Abaqus 本身无单位制；M1 只支持 `mm-N-MPa`。
- 测试里改 `config` 目录用 `simspec_config.set_app_dir(tmp)`，不要动真实 `%USERPROFILE%`。

## 接力协议

1. 读本文件 → `docs/ROADMAP.md` → `git log --oneline -10` → 最近一条 ADR。
2. 只做「下一步」里的第一条，做完更新本文件再继续。
3. 每个里程碑：更新 CHANGELOG、打 tag、跑全部 `tests/*.py`。
