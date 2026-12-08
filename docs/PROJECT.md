# PROJECT — SimSpec

> 本文件定义「做什么、不做什么」。变更需在此留痕；超过 3 行的改动要同步 `CHANGELOG.md`。

## 1. 一句话定位

**SimSpec 是一个 Abaqus/CAE 插件：把工程师的自然语言仿真需求，转成严格可校验的仿真规格（spec），再由确定性执行器建成 Abaqus 模型。**

## 2. 用户与场景

- 主要用户：要做材料/结构仿真的工程师、学生、科研人员，熟悉 Abaqus 但不熟悉命令流。
- 典型输入：一句话需求 + 少量材料参数 + 结果要求。
- 典型输出：一份可存档的 `spec.json` + 一份人读的 `prompt.md` + 一个可提交的 Abaqus 模型/inp。

## 3. 目标（v1.0 范围）

1. **规格生成**：场景选择 + 结构化表单 → `spec.json`（唯一权威）+ `prompt.md`（人读）+ `plan.md`（可审计）。
2. **严格校验**：受控词表、单位制、必填项、取值范围、量级合理性、歧义词检查；**缺参拒绝生成**，绝不猜。
3. **模型构建**：把合法 spec 确定性建成 Abaqus 模型（零件/材料/截面/装配/分析步/载荷/网格/作业），可导出 inp。
4. **可验证**：每条 catalog 条目至少一个冒烟用例；spec → model 可重复。
5. **双语**：中文默认，英文可切换；代码/日志英文。
6. **可扩展**：新增材料模型/分析类型 = 新增 catalog 数据文件，不改核心。
7. **可迁移**：模板与 spec 带 `schemaVersion`，旧版本可自动升级。

## 4. 非目标（明确不做）

- 不做求解器开发，不重写 Abaqus。
- 不做 UMAT/VUMAT 等子程序的**自动编写与编译**；只生成规格、检查清单和占位输入（L3）。
- 不替代 CAE 的通用建模能力（不做完整的几何建模器）。
- v1 不覆盖 2020 及更早版本；不做 Linux 打包；不做云端服务。
- 不保证「一句话就能跑对」——缺信息时必须向用户要，而不是编。

## 5. 设计原则（防歧义）

1. `spec.json` 是唯一权威；`prompt.md` 与 `plan.md` 都是从它派生的视图。
2. 受控词表：用 `hyperelastic.mooney_rivlin.order2` 这类标识符，不用「超弹性」这种模糊词。
3. 单位强制：spec 必须声明 `units`（默认 `mm-N-MPa-t-s`）；对 E、密度等做量级校验。
4. 缺参拒绝：必填项缺失时 `generate` 失败并列出缺失清单，不允许默认值静默填充。
5. 自由文本隔离：用户补充文本进 `notes`，标记 `non_normative: true`，不参与建模，只用于提示冲突。
6. 歧义词 lint：`大概 / 左右 / 适当 / 若干 / 一些 / 合适 / 差不多` 等词出现即告警。
7. `prohibited`（禁止项）与 `acceptance`（验收判据）必须写进 spec。

## 6. 覆盖范围（验收清单来源）

| 类别 | 必须覆盖的内容 |
|---|---|
| 金属 | 各向同性/随动/混合硬化、Johnson-Cook、Gurson、蠕变、铸铁；韧性/剪切/FLD 损伤、VCCT、内聚力、Paris 疲劳 |
| 复合材料 | Hashin、Tsai-Hill/Tsai-Wu、渐进损伤与单元删除、内聚力分层、UMAT 精细准则 |
| 聚合物/弹性体 | 超弹性（Arruda-Boyce、Marlow、Mooney-Rivlin、Neo-Hookean、Ogden、Yeoh、多项式、VdW、各向异性）、Prony 粘弹性、平行流变、Mullins、滞后、弹性体泡沫、生热耦合 |
| 岩土 | Drucker-Prager/修正 DP-Cap、Mohr-Coulomb、Cam-clay、节理/粘土塑性、孔压-位移固耦合 |
| 混凝土/陶瓷 | CDP、脆性开裂；陶瓷脆性/损伤 |
| 泡沫 | 可压碎泡沫塑性、Hyperfoam、低密度/弹性体泡沫 |
| 功能材料 | SMA 超弹性、压电耦合、增材制造各向异性/路径/疲劳 |
| 多物理场 | 热-力、热-电、孔压-应力、压电-机械、电化学-热、声-结构/多孔声学 |
| 用户扩展 | UMAT、VUMAT、UMATHT/VUMATHT、UEL、USDFLD（L3：规格 + 清单） |

> 覆盖策略：先做 **PLA / TPU 的拉伸、压缩、三点弯** 端到端样板（M2），其余按 L1 → L2 → L3 逐条点亮，
> 每条进入 `catalog/` 时标记 `verified: false`，实测通过后再改 `true`。

## 7. 版本策略

- v1：Abaqus 2024（已验证基线）。
- v1.x：2021 / 2022 / 2023 兼容（逐条实测；`compat.py` 做版本分支）。
- 永不支持：2020 及更早。
- 预留：2025+（`compat.py` 里按 `major.minor` 分支，不硬编码）。

## 8. 术语表

| 术语 | 含义 |
|---|---|
| spec | 仿真规格，JSON，唯一权威 |
| catalog | 可复用的数据条目（材料模型、分析类型、校验规则） |
| scenario | 分析场景（如 `tensile_uniaxial`、`compression_uniaxial`、`three_point_bending`） |
| executor | 把合法 spec 变成 Abaqus 模型的确定性代码 |
| L1/L2/L3 | 能力分级，见 README |
| frozen interface | 冻结接口，改动需 ADR + 版本迁移 |

## 9. 验收标准（v1.0）

- [ ] PLA/TPU 的拉伸、压缩、三点弯 端到端跑通（spec → 模型 → inp → 可提交）。
- [ ] 缺参场景被拒绝，并给出明确的缺失清单。
- [ ] 单位量级错误被拦截（E=206 MPa 这类）。
- [ ] 中英文界面均可正常使用。
- [ ] 至少 20 条 L1 catalog 条目 `verified: true`。
- [ ] 全新机器按 README 可在 10 分钟内装好并跑通冒烟。
