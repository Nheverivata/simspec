# v0.11.6 — 主对话框崩溃已修复（并自动化验证）

这一版修掉 **0.10.0 起“点开 SimSpec 主入口，GUI 进程直接消失”** 的问题；它和 0.11.5 的启动崩溃是同一类：**未翻译的中文 msgid 被送进 AFX 控件，ANSI 代码页转换失败，GUI 进程退出**。

## 根因

`simspec_gui_dialog.py` 在构建主对话框时，把两条中文 msgid 交给 `gui_tr`：

- “场景决定字段集合：每个场景由一份 JSON schema 生成，下拉切换即可换页。”
- “场景”

二者的英文翻译缺失，`gui_tr` 回退成中文，`AFXNote` / `FXLabel` 在 ANSI 转换时终止 GUI。崩溃发生在对话框构建阶段，所以用户看到的是“点一下就没了”，控制台只留下 `ABQcaeG ... unhandled exception` + `ipc_CONNECTION_BROKEN`。

另外，本机插槽对话框里 `FXTabBook` 的原生构造返回 NULL（`SystemError: ... returned NULL`），场景页因此改用 `FXSwitcher`。

## 修复

- 补齐上述两条翻译；
- `gui_tr` 缺翻译时**不再返回中文**，而是降级为 ASCII 余量（一般 `...`）——任何一条漏翻的字符串都不可能再带走 CAE；
- 主对话框与诊断对话框改用 `FXSwitcher`；
- `test_gui_strings` 改为扫描**所有模块**的 `gui_tr`/`gui_trf` 调用点，断言每条 msgid 都有 ASCII 英文翻译；
- `install.ps1` 改为“暂存目录 → 校验 → 备份 → 替换”，备份名冲突自动加序号；修复“同一秒内连续安装导致插件目录消失”。

## 验证

- 全套测试 14 个文件全绿（spec 34、prompt 25、schema/catalog 67、模型步骤、执行器快照、注册烟测等）；
- **自动化 GUI 探针**（`tools/gui_probe/probegui5_plugin.py`）在真实 CAE GUI 进程里构造 `SimSpecForm`、打开 `getFirstDialog()`、逐页切换 5 个场景，日志 `ALL OK`，进程存活；
- 菜单加载、启动无编码错误。

## 已知问题

- 界面文字固定为英文：Abaqus 按系统 ANSI 代码页转换控件文本。中文界面需要把 Windows 系统区域设置为中文；spec / prompt / 报告的内容语言不受影响（设置里可切换）。
- 2021–2023 版本兼容按计划暂缓。

## 安装

1. 解压 `simspec-0.11.6.zip`；
2. `powershell -ExecutionPolicy Bypass -File .\tools\install.ps1`；
3. 重启 Abaqus/CAE，`Plug-ins → SimSpec`。
