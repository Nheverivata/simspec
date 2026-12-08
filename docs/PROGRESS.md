# PROGRESS — 会话接力棒

> **每次收工必须更新**：完成 / 未完成 / 下一步 / 坑。新会话从这里开始读。
> 详细历史见 `git log`；文档变更见 `CHANGELOG.md`。

## 当前状态（2026-12-09）

阶段：**M0 基建完成，待真实 CAE 实测**。

### 已完成

- 仓库初始化（git 2.56.1），目录 `docs/ src/ tests/ tools/ team/`。
- 文档四件套 + ADR-0001。
- 插件骨架（扁平模块 + `simspec_` 前缀）：
  - `src/abaqus_plugins/simspec/simspec_plugin.py`：菜单注册（Plug-ins 下）。
  - `src/abaqus_plugins/simspec/simspec_gui_form.py` + `simspec_gui_dialog.py`：占位对话框（OK|Cancel）。
  - `src/abaqus_plugins/simspec/simspec_i18n.py`：中英词表，`SIMSPEC_LANG` 环境变量切换。
  - `src/abaqus_plugins/simspec/simspec_meta.py`：版本、作者、插件目录。
- `tools/install.ps1`：已实跑，安装到 `C:\Users\37685\abaqus_plugins\simspec`。
- 测试：
  - `tests/smoke_test.py`：`abq2024 python` 下 **12/12 通过**。
  - `tests/test_registration_stub.py`：用 `tests/stubs/abaqusGui.py` 桩验证注册参数与对话框构造，**7/7 通过**。

### 未完成 / 已知问题

- [ ] **CAE 2024 实测加载尚未做**——需打开 CAE（会占用 license），确认 Plug-ins → SimSpec 出现、对话框能开能关。
- [ ] 图标未制作（M0 只用菜单项，不加工具栏按钮）。
- [ ] `applicableModules` 的显式列表需在实测中确认各模块均可见。

### 下一步（按顺序）

1. 打开 Abaqus/CAE 2024 确认 **Plug-ins → SimSpec**；若不可见，优先查插件目录搜索路径与文件名规则。
2. 进入 M1：`simspec_spec.py`（Spec 数据模型 + 校验）、`simspec_schema.py`（schema 加载）、`simspec_fieldtypes.py`（字段类型注册表）。
3. M1 需要 `generated/schemas/*.json` 初版（`tensile_specimen`、`compression_specimen`、`three_point_bending`）。

### 坑 / 教训

- 2024 官方插件示例以 .pyc 为主，但 `examples/` 下有 7 个 `.py` 源文件；写 GUI 代码前先读它们，比凭记忆可靠。
- 官方插件按 `abaqus_plugins/<PluginDir>/<x>_plugin.py` 布局，同目录模块可直接 import，因此本项目不用 Python 包、不用相对导入。
- `D:\SIMULIA\EstProducts\2024\win_b64\typings` 里没有 abaqusGui 的类型存根，别去那里找 API。
- 单位制必须写进 spec，因为 Abaqus 本身无单位制。

## 接力协议

1. 读本文件 → `docs/ROADMAP.md` → `git log --oneline -10` → 最近一条 ADR。
2. 只做「下一步」里的第一条，做完更新本文件再继续。
3. 每个里程碑：更新 CHANGELOG、打 tag、跑 `tests/smoke_test.py` 与 `tests/test_registration_stub.py`。
