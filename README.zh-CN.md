# SimSpec — Abaqus Simulation Spec Assistant

> Status: **v0.13.1**。插件可在 Abaqus/CAE 2024 里加载，全部入口收在 **Plug-ins → SimSpec** 子菜单里：填表 → 生成规格/提示词/计划/报告 → 一键建模、写 inp、提交求解、查看作业状态；**搜索…** 可按关键词检索场景、材料与模型。
> 场景目录（`catalog/scenarios/`）收录 12 类实验场景：5 个 L1 可自动建模（单轴拉伸、条状拉伸、单轴压缩、块体压缩、三点弯曲），7 个 L2/L3 只生成规格与检查清单。新增 L1 场景 = 一份 schema + 一个建模分派。
> **几何来源**：插件不再生成试样几何，每个可执行场景都使用「Abaqus 当前模型中已有的部件」或「外部几何文件（STEP/IGES/SAT/Parasolid 等）」；边界/载荷区域可用已命名集合，或按部件包围盒自动选择（会记为近似项）。
> 完整用户手册见 [`docs/使用手册.md`](docs/使用手册.md)；本文件为中文参考版，GitHub 主 README（英文）见 [`README.md`](README.md)。

SimSpec is an Abaqus/CAE plug-in that turns a natural-language simulation request into a
**strict, machine-checkable simulation spec**, then into a complete Abaqus model — without
letting the language model invent parameters.

## 设计目标（Design goals）

1. **先规格、后建模**：任何建模动作之前，先产出一份 JSON 规格（`spec`），它才是唯一权威。
2. **可复现**：同样的输入必然得到同样的模型；不用 LLM 自由文本/自由代码直接进 kernel。
3. **防歧义**：受控词表 + 单位强制 + 缺参拒绝 + 量级校验 + 自由文本隔离 + 歧义词 lint。
4. **双语**：内容（spec/prompt/report）默认中文，可在设置里切英文；Abaqus 界面文字固定英文（Abaqus 使用系统 ANSI 代码页，非 ASCII 控件文本会使 CAE 退出）；代码、日志、注释用英文。
5. **数据驱动**：新增分析类型/材料模型是新增 catalog 数据，而不是改核心代码。

## 能力分级（Capability tiers）

| 级别 | 含义 | 例子 |
|---|---|---|
| L1 | 可自动生成、可回归验证 | 5 个可执行场景（单轴拉伸、条状拉伸、单轴压缩、块体压缩、三点弯曲）× 3 种材料模型（线弹性、各向同性硬化塑性、Mooney-Rivlin 超弹）；几何来自已有部件或外部文件 |
| L2 | 目录级：参数契约 + 检查清单 | Ogden、Yeoh 超弹性（`catalog/models/`） |
| L3 | 规格 + 检查清单 + 占位输入 | CDP、Hashin 损伤、UMAT（附 Fortran 骨架，需编译器） |

场景目录收录 12 类：5 个 L1 可执行场景 + 7 个 L2/L3 仅规格与检查清单的场景。
除上述 3 种材料模型外的模型都会在构建时被**明确拒绝**，不会静默降级。

## 材料模型脚手架（L2/L3）

高阶超弹性、损伤（Hashin/CDP）与 UMAT 对参数标定和验证流程要求高，插件**不自动建模**，而是在 `Plug-ins → SimSpec → Scaffold: <模型>` 下为每个模型提供一条脚手架入口（当前：Ogden、Yeoh、Hashin、CDP、UMAT）：

- 对话框显示能力级别、参数个数（其中必填数）与人工确认步骤数；
- 点 OK 在 `out\scaffold\` 写出 `material_<id>.md`：参数契约表（含义/单位/必填）、建模前检查清单、人工确认与签字流程、参考依据；
- UMAT 额外生成 `umat_stub.for`：Abaqus/Standard 固定格式骨架（`SUBROUTINE UMAT` 签名、`ABA_PARAM.INC`、PROPS 约定注释）。

清单未全部签认前不要进入建模；L2 系数必须由试验拟合，插件只把契约、检查点与签字流程摆到台面上。

## 三分钟上手

1. 安装插件（见下），启动 `abq2024.bat`。
2. **Plug-ins → SimSpec → New simulation spec: <场景>**（5 个可执行场景各一条），填参数：在「几何与区域」里选择已有模型部件或外部几何文件，并指定命名集合或自动区域。
3. 勾选"生成 CAE 模型并写出 inp"，点 **OK**。
4. 打开 `%USERPROFILE%\.simspec\out\<作业名>\report.json` 看结果；`spec.json` 即唯一权威输入。
5. 求解中或求解后，用 **Plug-ins → SimSpec → 查看作业状态…** 看状态与增量进度（只读，不阻塞求解）。
6. 需要找某个场景、材料或模型时，用 **Plug-ins → SimSpec → 搜索…**（关键词可组合，范围可选全部/场景/材料/模型）。

示例 spec 在 `examples/`：`pla_tensile`、`tpu_tensile`、`pla_compression`、`tpu_compression`、`pla_bending`，几何文件在 `examples/geometry/`（`tensile_plate.step`、`compression_cylinder.step`、`bending_beam.step`）。`geometryFile` 相对 spec 文件所在目录解析；外部几何文件导入需要 CAE GUI 会话（noGUI 无法调用 `mdb.openStep`），已有模型部件两种模式都可用。三种经典场景（单轴拉/压、三点弯）× 两类材料（弹塑性 PLA、超弹性 TPU）均已端到端求解验证；另有条状拉伸与块体压缩两个几何变体（只做无界面建模验证）。

命令行复现见 [`docs/使用手册.md`](docs/使用手册.md) 第 3 节。

## 快速开始（开发者）

要求：Abaqus 2024（自带 Python 3.10），Windows。

```powershell
# 1) 安装到用户级插件目录（%USERPROFILE%\abaqus_plugins\simspec）
powershell -ExecutionPolicy Bypass -File .\tools\install.ps1

# 2) 启动 CAE，插件出现在 Plug-ins 菜单
& 'D:\SIMULIA\Commands\abq2024.bat'

# 3) 无界面自检（无需打开 CAE）
$env:ABAQUS_BAT = 'D:\SIMULIA\Commands\abq2024.bat'
& $env:ABAQUS_BAT python .\tests\smoke_test.py
```

## 仓库结构

```
docs/          项目文档（PROJECT / ARCH / ROADMAP / PROGRESS / adr）
src/abaqus_plugins/simspec/   插件源码（安装到 abaqus_plugins 目录）
tests/         无界面自检与回归
tools/         安装、校验脚本
team/          常驻团队工件（任务板、规格、评审、测试证据）
```

## 数据目录（可迁移出系统盘）

SimSpec 产生的所有数据都放在同一个「数据根」下：

```
<root>\settings.json   语言/输出目录/最近作业等设置
<root>\out\<作业名>\   spec.json、prompt.md、plan.md、report.json、*.inp、*.odb 等
```

查找顺序（先到先得）：

1. 环境变量 SIMSPEC_HOME（指向新根目录）；
2. %USERPROFILE%\.simspec\home.txt 一行文本，内容是新的绝对路径；
3. 都没有时用默认 %USERPROFILE%\.simspec。

迁移到其他盘（立即生效，不需要注销或重启资源管理器）：

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\set_data_root.ps1 -Path 'E:\Abaqus\simspec'
```

脚本会把已有的 settings.json、out\ 一起搬过去，原目录只留一个 19 字节的
home.txt 指针；之后重启 CAE，新生成的文件就都在新根目录下。

安装时也可以直接指定数据根（适合新机器 / 多人共用一台机器）：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -DataRoot 'D:\Abaqus\simspec'
```

每次运行按作业名建子目录，同名作业重跑会覆盖该目录；一次运行的所有文件（含求解
结果 .odb/.dat）都在一起。建模完成后插件会自动把新模型显示到视口。

## License

Apache License 2.0 —— 见 [LICENSE](LICENSE)，版权与署名声明见 [NOTICE](NOTICE)。
允许商用、修改、私有再发布，需保留声明并附带许可证副本；附带专利授权与专利反击条款。

Copyright 2026 Nheverivata.
