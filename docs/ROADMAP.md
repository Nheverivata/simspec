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

## M2 首批业务（完成，GUI 增强项顺延）

- [x] catalog：PLA / TPU 材料条目（塑性 + Mooney 超弹性）
- [x] catalog：L1 模型条目 `von_mises_plastic` / `mooney_rivlin` / `ogden`
- [x] scenarios：`tensile_uniaxial`、`compression_uniaxial`、`three_point_bending`（`tools/build_schemas.py` 生成）
- [x] 每个 scenario 一个菜单项、对话框标题/描述随场景双语
- [x] 材料名不在目录中 → `SPEC_W_CATALOG` 警告；prompt 输出"目录候选"
- [x] 生成 spec 的端到端演示（不含建模）
- [ ] 对话框内场景下拉切换（顺延到 M3 后，GUI 增强）
- [ ] 材料目录"一键套用"按钮（`apply_document` 已就绪，待 AFX 事件实测）
- [ ] 表格字段可编辑控件

验收：选场景 → 填表 → 出 spec/prompt，中英文各跑一次。

## M3 执行器（完成；GUI 实测与进度条顺延）

- [x] `simspec_model.py`：spec → 与 CAE 无关的 `ModelPlan`（op 词表 + 近似项说明）
- [x] `simspec_executor.py`：part / material / section / assembly / step / bc / mesh / output / job → 真实 CAE 模型
- [x] `write_inp`：生成可提交 inp；三场景在 `abaqus cae "noGUI=..."` 下验证通过
- [x] `tests/test_model_ops.py`（19 项）、`tests/build_inp_noGUI.py`、`tests/run_cae_build.ps1`
- [x] 端到端冒烟：三点弯 inp 提交 Abaqus/Standard **求解成功**（17k 节点，~11 s）
- [x] GUI → 内核 `build=True` 通路（对话框勾选"生成模型"），`tests/build_via_kernel_noGUI.py` 在 CAE 内验证
- [ ] 真实 CAE GUI 点一次勾选（需用户配合开 CAE）
- [x] job 提交（`submit=True`）与状态查询（`simspec_job.read_status/render_status` + 「查看作业状态…」菜单）
- [ ] GUI 进度条 / 自动刷新 / 完成后弹窗提示 ODB；失败回滚与错误报告
- [x] `tests/inp_snapshot.py`：三场景 `build_plan` 快照回归（`tests/snapshots/`，`--update` 重建）

验收：一条命令从 spec 生成可提交的 inp。→ **已达到**（headless 与 kernel 两条路径均通过）；GUI 内一键生成已接线，待在真实 CAE 里点一次。

## M4 样板（完成）

- [x] PLA / TPU × 三工况 端到端跑通（TPU 拉伸/压缩已实测 `ANALYSIS COMPLETED SUCCESSFULLY`）
- [x] 提示词样例集（`examples/`，由 `tools/make_examples.py` 生成）
- [x] 用户手册（中文 `docs/使用手册.md`）；英文快速上手并入 M5 的英文 README
- [ ] 视频/GIF 演示（可选，需 GUI 实测后录）

## M5 打包（完成）

- [x] 安装脚本加固（检测版本、备份旧版、卸载）
- [x] 英文 README（GitHub 主 README）
- [x] 中文市场描述
- [x] 版本矩阵 `docs/COMPAT.md`
- [x] License 决策：Apache-2.0 + NOTICE（2026-12-10）
- [x] GitHub 仓库与 tags 推送（Nheverivata/simspec，2026-12-10）

## M6 迭代

> 用户 2026-12-10 指示：四项按此优先级依次做完（2021–2023 版本验证暂时跳过，留待后续）。

1. [x] 场景 catalog 扩充到 10+（可执行的进 L1 建模，其余只出提示词 + 检查清单）——2026-12-10，v0.9.0，12 条场景（5 个可执行）
2. [x] GUI：新建对话框加场景下拉切换；表格字段可编辑——2026-12-10，v0.10.0（2026-12-15 自查：下拉在 0.11.6 崩溃修复时被移除，v0.12.0 改为每个可执行场景一条菜单入口；表格编辑仍待 AFX 事件实测）
3. [x] L2/L3 材料脚手架（超弹性补 Ogden/Yeoh，损伤补 Hashin/CDP 占位，UMAT 骨架）——2026-12-10，v0.11.0
4. [x] GitHub Release 页 + 插件市场文案——2026-12-10，`v0.11.1` Release 发布（资产 `simspec-0.11.1.zip`），文案见 `docs/市场文案.md`

- [ ] 2021–2023 兼容逐条点亮
- [ ] L1 catalog 扩充到 20+
- [ ] L2 条目带人工确认流程
- [ ] L3 条目生成规格 + 检查清单
- [ ] 2025+ 预留分支

- [x] 作业数据按作业名分目录（`out\<job>\`，2026-12-10）
- [x] 建模后自动显示模型并 fitView（2026-12-10）
- [x] 安装脚本支持 `-DataRoot` 自定义数据根（2026-12-10）

## M6 后续（2026-12-15）

- [x] 所有 SimSpec 菜单项折叠到单个 `Plug-ins → SimSpec` 子菜单（`SimSpec|...` 前缀），v0.12.0
- [x] catalog 检索：`Plug-ins → SimSpec → 搜索…`（场景/材料/模型，关键词 AND + 范围过滤 + 六列表格），v0.12.0

## M7 几何来源重构（2026-12-16，v0.13.0）

> 用户 2026-12-15 指示：所有插件改为采用外部几何或 Abaqus 当前已建好的几何，不再生成试样几何。

- [x] 5 个 L1 schema 移除 `specimen`，新增 `geometry` 段（existing/file、sourceModel/partName/instanceName、
  geometryFile、scale、selectionMode、命名集合或 auto 包围盒；弯曲 span/punchRadius）
- [x] `simspec_model.py`（plan v2）：geometry/region op；`APPROX_AUTO_REGIONS`；删除 `APPROX_DOGBONE_STEPPED`
- [x] `simspec_executor.py`：复制已有部件 / 导入外部几何文件；named 集合解析；auto 区域按 cells 包围盒；分区
- [x] prompt / catalog（12 场景）/ examples（5 份，geometry/*.step）/ 文档 / 测试全面适配
- [x] 验证：noGUI 现有部件建模（run_cae_build 四用例通过）、existing+auto 三场景、GUI 脚本 STEP 导入
- [x] `tools/build_spec_gui.py`（GUI 脚本会话构建入口，支持 file 几何）
- [x] 版本 0.13.0、CHANGELOG、RELEASE_NOTES、安装打包，已推送并发布 GitHub Release v0.13.0

## 自查修复（2026-12-16，v0.13.1）

- [x] 生成物一致性：补 `tensile_strip.json` / `compression_block.json` 的 `material.d1`
- [x] 文档纠错：report.json、能力表真实覆盖、界面语言说明、使用手册命令/路径
- [x] 发布包补全完整 docs 与 tools 下安装脚本；清理过时脚本与运行时残留
