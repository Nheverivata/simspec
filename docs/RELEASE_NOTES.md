# v0.11.5 — CAE 启动即退出已修复

这一版修的是 **0.11.3 引入的启动崩溃**：CAE 还没显示菜单就报
`Failed to encode Unicode object to locale` 并退出。

## 根因

诊断菜单项用了 `gui_tr("SimSpec 诊断…")`，该 msgid 漏了英文翻译，返回的中文标签
在 CAE 构建菜单时被 Windows ANSI 代码页（本机为 cp1252）转换失败，GUI 进程终止。
trace 显示插件注册全部完成（`plugin: register end`）后才死，不是控件栈问题。

## 修复

- `simspec_i18n.menu_safe()`：注册文本强制 ASCII，编不进去就回退到英文兜底；
- `_register_button` 对所有 `buttonText` / `description` 调用该守卫，漏翻译或
  catalog 中的中文名不会再带崩 CAE；
- 补上诊断项的英文翻译；恢复被写成乱码的 `simspec_meta.TITLE_KEY`；
- `test_registration_stub` 新增断言：**所有注册菜单文本必须为 ASCII**。

本机实测：插件加载 → 全部菜单注册 → GUI 存活；日志无编码错误。

## 已知问题

- 0.10.0 起单入口对话框的“场景切换 / 页签”路径在真机上仍有一次未定位的
  `ABQcaeG` 异常退出（与本次启动崩溃无关）。0.11.5 起 `trace.log` 会记录到崩溃前
  最后一个控件；请复现后把该文件发回。
- 界面文字因 ANSI 限制固定为英文；spec、prompt、报告的内容语言仍可在“设置”里切换。

## 安装

1. 解压 `simspec-0.11.5.zip`；
2. `powershell -ExecutionPolicy Bypass -File .\tools\install.ps1`；
3. 重启 Abaqus/CAE，`Plug-ins → SimSpec`。
