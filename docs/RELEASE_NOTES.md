# v0.12.1 — 菜单折叠 + catalog 检索（自查版）

这一版把 `Plug-ins` 下原先散落的 11 个 SimSpec 条目收进唯一的 **SimSpec** 子菜单，
并新增场景/材料/模型的检索对话框；并修正 0.12.0 文档/界面里残留的“下拉切换”表述。

## 变更

- **单一子菜单**：所有入口注册为 `SimSpec|<label>`，在 Abaqus 里折叠为
  `Plug-ins → SimSpec → …`：新建仿真规格、搜索、设置、作业状态、诊断与 5 个材料脚手架。
- **按场景直达**：5 个可执行 L1 场景各有入口
  `New simulation spec: <scenario>`；主对话框默认场景改为 `tensile_uniaxial`。
- **检索**：`Plug-ins → SimSpec → 搜索…` 打开搜索对话框，范围可选全部/场景/材料/模型，
  关键词按 AND 匹配编号、中英文名、别名、摘要与参数，结果表六列显示
  （类别/编号/名称/层级/对应菜单入口/摘要）并显示匹配数。
  检索本身是纯 Python 模块 `simspec_search`，不依赖 CAE。

## 验证

- 全套测试 17 个文件全绿（`test_search.py`、`test_search_gui.py` 新增；
  `test_registration_stub.py` 更新为 15 个菜单项且全部 `SimSpec|` 前缀）。
- 真机 GUI 探针 `tools/gui_probe/probegui6_plugin.py`：搜索表单构造、对话框显示、
  `ogden` 检索返回 1 条、搜索处理函数执行、CAE 进程存活（`ALL OK`）。

## 已知问题

- 界面文字固定为英文：Abaqus 按系统 ANSI 代码页转换控件文本。中文界面需要把 Windows
  系统区域设置为中文；spec / prompt / 报告的内容语言不受影响（设置里可切换）。
- 2021–2023 版本兼容按计划暂缓。

## 自查修正

- 主对话框去掉无效的“场景”标签行，说明文字改为“从对应菜单条目进入”；
- 检索结果的“入口”列改为真实菜单名：可执行场景 `New simulation spec: <name>`，
  非可执行场景 `Scenario catalog (checklist only)`；
- 删除 `simspec_gui_form` 中不再使用的两个辅助函数；
- README / 架构图 / ROADMAP / 使用手册版本与菜单描述同步。

## 安装

1. 解压 `simspec-0.12.1.zip`；
2. `powershell -ExecutionPolicy Bypass -File .\tools\install.ps1`；
3. 重启 Abaqus/CAE，`Plug-ins → SimSpec`。
