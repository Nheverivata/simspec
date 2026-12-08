# ARCH — SimSpec 架构

> 冻结接口变更必须新增 ADR。本文件描述「现在长什么样」与「为什么这样分层」。

## 1. 事实基线（2026-12-09 实测）

- Abaqus 版本：2024，安装根 `D:\SIMULIA`，启动器 `D:\SIMULIA\Commands\abq2024.bat`。
- 内置 Python：`3.10.5`（MSC v.1934 64 bit）。
- 官方示例（**API 的唯一可信来源**）：
  `D:\SIMULIA\EstProducts\2024\win_b64\code\python3.10\lib\abaqus_plugins\examples\`
  - `plate_plugin.py` / `plateDB.py` / `gettingStarted_plugin.py` / `triad_plugin.py`
  - 已确认的注册 API：
    ```python
    toolset = getAFXApp().getAFXMainWindow().getPluginToolset()
    toolset.registerGuiMenuButton(object=Form(toolset), buttonText='...', version='1.0',
        author='...', applicableModules=[...], description='...', helpUrl='...')
    # 工具栏按钮：toolset.registerGuiToolButton('Group', object=..., buttonText=..., icon=FXXPMIcon(app, data))
    ```
  - 已确认的对话框 API：`AFXDataDialog.__init__(self, form, title, self.OK|self.CANCEL)`；
    `AFXNote(self, text)`；`FXHorizontalFrame(self, LAYOUT_FILL_X)`；`FXGroupBox(hf, title, LAYOUT_FILL_Y|FRAME_GROOVE)`；
    `AFXVerticalAligner(gb)`；`AFXTextField(va, 12, label, keyword, 0)`；`FXLabel(...)`。
- 插件搜索目录：`%USERPROFILE%\abaqus_plugins`（用户级，**当前不存在**）、`D:\SIMULIA\CAE\plugins\2024`（站点级，空）、
  当前工作目录下的 `abaqus_plugins`、以及 `ABAQUS_PLUGIN_PATH`。
- 安装自带的插件是**每个插件一个子目录**（如 `planeRemainsPlane/planeRemainsPlane_plugin.pyc`、
  `stlImport/stl_Import_plugin.pyc`），证明子目录内的 `*_plugin.py` 会被加载，且同目录模块可直接 `import`。
  → **本插件采用同样布局**（见 §4），不依赖包语法。

## 2. 分层

```
┌──────────────────────────────────────────────────────────────┐
│ GUI 进程（CAE 前端）                                          │
│   simspec_plugin.py   菜单/工具栏注册                          │
│   simspec_gui_form.py AFXForm：校验、发命令                     │
│   simspec_gui_dialog.py AFXDataDialog：表单容器                  │
│   simspec_form_renderer.py  由 schema 动态生成控件（M1）         │
└───────────────────────────┬──────────────────────────────────┘
                            │ sendCommand('import simspec_kernel; simspec_kernel.run(...)')
┌───────────────────────────▼──────────────────────────────────┐
│ Kernel 进程（Abaqus/CAE 内核，mdb 所在）                        │
│   simspec_kernel.py     口子：接收 action + spec 路径            │
│   executor/             确定性建模（M3）                         │
└──────────────────────────────────────────────────────────────┘

共享（GUI 与 Kernel 都 import，纯 Python、无 abaqusGui 依赖）：
   simspec_meta.py     名称/版本
   simspec_i18n.py     翻译
   simspec_spec.py     spec 数据模型 + 校验（M1）
   simspec_schema.py   schema 加载与遍历（M1）
   simspec_fieldtypes.py 字段类型注册表（M1）
   simspec_prompt.py   渲染 prompt.md / plan.md（M1）
   simspec_catalog/    数据条目：materials/ scenarios/ validators/（M2+）
```

**单向依赖**：GUI → 共享模块；Kernel → 共享模块 + executor。共享模块**绝不 import abaqusGui**，因此可以在无界面下自检。

## 3. 数据流

```
用户输入（场景下拉 + 表单 + 备注）
   → dict（原始输入）
   → 校验（类型/范围/单位/量级/歧义/缺参）
   → spec.json（唯一权威，带 schemaVersion）
   → prompt.md（人读）+ plan.md（可审计）
   → executor（确定性）
   → mdb 模型 / inp / 作业
```

## 4. 目录与模块

```
src/abaqus_plugins/simspec/
  simspec_plugin.py        entry：注册菜单（模块级执行）
  simspec_meta.py          NAME / VERSION / AUTHOR / PLUGIN_ID
  simspec_i18n.py          tr()，zh/en 词表
  simspec_gui_form.py      SimSpecForm(AFXForm)
  simspec_gui_dialog.py    SimSpecDialog(AFXDataDialog)  —— M0 为占位对话框
  simspec_spec.py          spec 模型与校验                        （M1）
  simspec_schema.py        schema 加载/遍历/版本迁移               （M1）
  simspec_fieldtypes.py    字段类型注册表                          （M1）
  simspec_form_renderer.py schema → GUI 控件                     （M1）
  simspec_prompt.py        spec → prompt.md / plan.md             （M1）
  simspec_kernel.py        kernel 入口                            （M3）
  executor/                建模器                                 （M3）
  catalog/                 数据条目                                （M2+）
    scenarios/*.json
    materials/*.json
    validators/*.json
  icons/
tests/
  smoke_test.py            无界面自检（abaqus python 可跑）
tools/
  install.ps1              安装到 %USERPROFILE%\abaqus_plugins
  verify_install.ps1       检查安装结果（M1）
```

## 5. 冻结接口（改动需 ADR + schemaVersion 迁移 + 回归）

| 接口 | 内容 | 引入版本 |
|---|---|---|
| spec schema v1 | 顶层字段、`units`、`scenario`、`material`、`loads`、`mesh`、`outputs`、`prohibited`、`acceptance` | M1 |
| field type 契约 | `FieldType.validate(value, meta) -> [Issue]`；`FieldType.render(parent, label, keyword)`；`FieldType.serialize()` | M1 |
| executor 契约 | `build(spec, mdb) -> model`，必须幂等、可重入、失败回滚 | M3 |
| GUI↔Kernel 协议 | `simspec_kernel.run(action: str, payload: dict) -> dict`，只允许 JSON 可序列化数据 | M3 |
| i18n 约定 | msgid = 中文原文；`tr(msgid)`；新 key 必须同时给中英 | M0 |
| catalog 条目格式 | `id / kind / title / schema / prompt_fragment / verified / since` | M2 |

## 6. 运行时约束

- 只用 Abaqus 自带 Python（3.10.5），**不允许**引入第三方包；JSON 用标准库。
- GUI 与 Kernel 是两个进程：任何跨进程数据必须 JSON 可序列化（路径、dict、str）。
- Kernel 端模块需在 `sys.path` 上；M3 用 `kernelInitString` 注入 `sys.path.append(r'<plugin dir>')`。
- 日志写 `%USERPROFILE%\.simspec\logs\simspec.log`（轮转，默认 DEBUG，可在设置改）。

## 7. 版本兼容策略

- `simspec_compat.py` 暴露 `abaqus_version()`、`supports(feature)`、`require(version)`。
- 不硬编码 "2024"；用 `major.minor` 比较。
- 每个兼容性声明必须有一条 `tests/compat/*.py` 用例，并在 `docs/COMPAT.md` 标记实测状态（M6）。
