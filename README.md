# SimSpec — Abaqus Simulation Spec Assistant

> Status: **skeleton (v0.0.1, M0)**. The plug-in loads in Abaqus/CAE 2024 and shows a stub dialog.
> The full English README is planned for M5; until then this file is the source of truth.

SimSpec is an Abaqus/CAE plug-in that turns a natural-language simulation request into a
**strict, machine-checkable simulation spec**, then into a complete Abaqus model — without
letting the language model invent parameters.

## 设计目标（Design goals）

1. **先规格、后建模**：任何建模动作之前，先产出一份 JSON 规格（`spec`），它才是唯一权威。
2. **可复现**：同样的输入必然得到同样的模型；不用 LLM 自由文本/自由代码直接进 kernel。
3. **防歧义**：受控词表 + 单位强制 + 缺参拒绝 + 量级校验 + 自由文本隔离 + 歧义词 lint。
4. **双语**：界面默认中文，可在设置里切英文；代码、日志、注释用英文。
5. **数据驱动**：新增分析类型/材料模型是新增 catalog 数据，而不是改核心代码。

## 能力分级（Capability tiers）

| 级别 | 含义 | 例子 |
|---|---|---|
| L1 | 可自动生成、可回归验证 | 各向同性/随动硬化、Johnson-Cook、8 种超弹性、Prony、DP/MC、Cam-clay、CDP、可压碎泡沫、Hyperfoam、SMA、压电、Hashin/Tsai-Wu、热-力/热-电/孔压-应力 |
| L2 | 可生成，但需人工确认关键项 | VCCT、内聚力分层、渐进损伤、Mullins/滞后、生热耦合、增材路径、声-结构 |
| L3 | 只生成规格 + 检查清单 + 占位输入 | UMAT/VUMAT/UMATHT/VUMATHT/UEL/USDFLD（需 Fortran 子程序，Abaqus 分析运行需要编译器） |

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

## License

TBD（M5 决定）。
