# 兼容性矩阵（COMPAT）

SimSpec 只依赖 Abaqus 自带 Python 与 FOX/AFX 工具包，不引入任何第三方包。
下表记录**实际测试过的组合**与**理论可用但未测**的组合，发布前如实更新。

## 版本矩阵

| Abaqus 版本 | 内部 Python | 状态 | 说明 |
|---|---|---|---|
| 2024 | 3.10 | ✅ 已实测 | 开发基准：Abaqus/CAE 2024（SMALauncher 2024），`C3D8R/C3D8RH/C3D10` 全链路验证 |
| 2023 | 3.10 | ⚪ 未测（目标） | 插件 API 与 2024 基本一致，预计只差菜单常量；M6 逐条点亮 |
| 2022 | 3.9 | ⚪ 未测（目标） | 需确认 `abaqusConstants` 常量名与 AFX 控件签名 |
| 2021 | 3.9 | ⚪ 未测（目标） | 同上，`FXCheckButton` 等控件可能有差异 |
| 2020 及更早 | 2.7 | ❌ 不支持 | Python 2 时代，本插件全部代码为 Python 3 |

## 已实测的环境

| 项目 | 值 |
|---|---|
| 操作系统 | Windows（本机验证） |
| Abaqus 启动器 | `D:\SIMULIA\Commands\abq2024.bat` |
| Abaqus 安装根 | `D:\SIMULIA` |
| Python（插件运行环境） | 3.10.5（MSC v.1934 64 bit） |
| 求解器 | Abaqus/Standard，许可证 9998（本机） |
| 插件安装位置 | `%USERPROFILE%\abaqus_plugins\simspec`（用户级，无需管理员） |

## 单位制与范围

| 项目 | 约定 |
|---|---|
| 单位制 | 只接受 `mm-N-MPa`（`t/mm³` 密度）；界面不提供切换 |
| 分析类型 | 单轴拉伸、条状拉伸、单轴压缩、块体压缩、三点弯曲（Static, General）；几何来自已有部件或外部几何文件 |
| 材料模型 | `linear_elastic`、`isotropic_plastic`、`hyperelastic_mooney` |
| 单元 | `C3D8R` / `C3D8` / `C3D10`；D1=0 超弹性自动换 `C3D8RH` / `C3D8H` / `C3D10H` |
| 网格 | 全局尺寸 + 六面体/四面体，不做局部细化与扫掠控制 |
| 边界 | 位移/固定边界；压缩压板摩擦不参与建模（`APPROX_PLATEN_FRICTION`）；无预定义场、无温度 |
| 求解 | 单步、可提作业；无重启动、无多步、无后处理自动出图 |

## 兼容性维护规则

1. 新增/修改任何 `abaqusConstants` 常量或 AFX 控件签名，必须在矩阵里登记"目标版本"。
2. 每次发版跑 `tests/run_cae_build.ps1`（需要 CAE 许可）与全部 `tests/*.py`，结果写入 `docs/PROGRESS.md`。
3. 未实测的版本一律标 ⚪，**不要**因为"看起来一样"就标 ✅。
