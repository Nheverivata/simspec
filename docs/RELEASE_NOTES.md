# v0.11.4 — 测试不再污染崩溃取证

这是一次诊断版收尾：修掉了一个会让现场取证失真的问题，并补齐 0.11.2 起的崩溃追踪。

## 修复

- **测试不再写入真实 `trace.log`**：`test_registration_stub` 导入插件会触发崩溃追踪的初始化，桩对话框的构建过程此前被记进 `<数据根>\trace.log`，看起来和真机 CAE 会话一模一样。现在测试在导入前把 `SIMSPEC_HOME` 指到临时目录，真实数据根只在 CAE 真正启动时写入。

## 诊断能力（0.11.2 → 0.11.3 累积）

- 插件导入分阶段、取 toolset、逐个菜单注册前后均有标记；
- 每个表单覆写 `activate()`，记录“点击是否到达 Python”；
- 对话框逐 section、逐控件记录构建进度；
- 新增最小对话框 `SimSpec diag - minimal dialog...`（仅两条说明 + OK），用于把问题二分到 `AFXDataDialog` 基础路径或页签/渲染器路径；
- 崩溃时 `faulthandler` 会把完整 Python 栈写进 `trace.log`。

## 安装

1. 解压 `simspec-0.11.4.zip`；
2. `powershell -ExecutionPolicy Bypass -File .\tools\install.ps1`（默认装到 `%USERPROFILE%\abaqus_plugins\simspec`）；
3. 重启 Abaqus/CAE，看 `Plug-ins → SimSpec`。

数据目录默认在 `%USERPROFILE%\.simspec`，可用 `-DataRoot` 迁移到其他盘（本机已迁到 `E:\Abaqus\simspec`，`C:` 下只留一个指针文件）。

## 已知问题

- 主对话框在部分机器上仍会让 GUI 进程退出（无 Python 栈）。请先点 `SimSpec diag - minimal dialog...`，再把 `trace.log` 发回；这一步能把范围缩到基础对话框路径或页签/控件栈路径。
- 单入口对话框的场景切换与表格编辑是 0.10.0 起的新路径，尚未在真机完成一次完整点验；v0.6.5 验证过的形态是“每个场景一个菜单入口”。
