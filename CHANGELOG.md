# Changelog

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/), versioning is [SemVer](https://semver.org/).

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
