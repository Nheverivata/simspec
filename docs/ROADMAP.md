# ROADMAP

> 状态：`[ ]` 未开始 · `[~]` 进行中 · `[x]` 完成。里程碑完成时打 git tag 并更新 CHANGELOG。

## M0 基建（完成，仅差实测）

目标：仓库能跑、插件能加载、文档四件套就位。

- [x] git 仓库、`.gitignore`
- [x] `docs/PROJECT.md`、`docs/ARCH.md`、`docs/ROADMAP.md`、`docs/PROGRESS.md`、`docs/adr/0001`
- [x] 插件骨架：`simspec_plugin.py` 注册菜单、占位对话框
- [x] `simspec_meta.py` / `simspec_i18n.py`
- [x] `tools/install.ps1`
- [x] `tests/smoke_test.py`（无界面自检）
- [ ] 在 CAE 2024 里实测加载（截图/日志留档）

验收：`Plug-ins` 菜单出现 **SimSpec**，点击弹出占位对话框；`abaqus python tests/smoke_test.py` 通过。

## M1 骨架核心（完成，待 CAE 实测）

目标：换一份 JSON 就能生成一套新表单。

- [x] `simspec_spec.py`：spec 数据模型（`specVersion`/`unitSystem`/`meta`）、严格校验、`default_spec`
- [x] `simspec_schema.py`：schema 加载、字段遍历、结构校验
- [x] `simspec_fieldtypes.py`：text / int / float / bool / enum / table（+ 量级软边界警告）
- [x] `simspec_form_renderer.py`：schema → AFX 控件，双向绑定
- [x] 校验器：必填、范围、单位制、未知段/字段、`requiredIf`、跨字段比较
- [x] `simspec_prompt.py`：spec → `prompt.md` + `plan.md` + `report.json`
- [x] 设置对话框：语言、单位制、日志级别、输出目录、catalog 目录
- [x] 测试：`test_spec_engine.py`、`test_prompt_engine.py`、`test_form_renderer.py`、`test_config.py`、`test_output.py`
- [ ] 表格字段可编辑控件（M2）
- [ ] 歧义词 lint（M2，随 catalog 词表）

验收：给出一个示例 scenario JSON，表单自动出现且能存出合法 spec；非法输入被拒绝并说明原因。

> 现状：`tensile_uniaxial.json` → 对话框自动渲染 7 个参数组；OK 生成四件套；非法 spec 在 `prompt.md`/`report.json` 中列出错误码与中文说明。

## M2 首批业务

- [ ] catalog：PLA / TPU 材料条目（超弹性 + 塑性）
- [ ] scenarios：`tensile_uniaxial`、`compression_uniaxial`、`three_point_bending`
- [ ] 每个 scenario 的 prompt 模板与验收判据
- [ ] 选 3–5 个 L1 模型（HP 硬化、Johnson-Cook、Mooney-Rivlin、Ogden、Prony）做样板
- [ ] 生成 spec 的端到端演示（不含建模）

验收：选场景 → 填表 → 出 spec/prompt，中英文各跑一次。

## M3 执行器

- [ ] `simspec_kernel.run(action, payload)` 协议落地
- [ ] executor：part / material / section / assembly / step / interaction / load / mesh
- [ ] job 提交与状态轮询（GUI 进度条）
- [ ] 失败回滚与错误报告
- [ ] `tests/inp_snapshot/`：spec → inp 快照回归

验收：一条命令从 spec 生成可提交的 inp。

## M4 样板

- [ ] PLA / TPU × 三工况 端到端跑通
- [ ] 提示词样例集（`examples/`）
- [ ] 用户手册（中文）+ 快速上手（英文）
- [ ] 视频/GIF 演示（可选）

## M5 打包

- [ ] 安装脚本加固（检测版本、备份旧版、卸载）
- [ ] 英文 README（GitHub 主 README）
- [ ] 中文市场描述
- [ ] 版本矩阵 `docs/COMPAT.md`
- [ ] License 决策

## M6 迭代

- [ ] 2021–2023 兼容逐条点亮
- [ ] L1 catalog 扩充到 20+
- [ ] L2 条目带人工确认流程
- [ ] L3 条目生成规格 + 检查清单
- [ ] 2025+ 预留分支
