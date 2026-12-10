# SimSpec v0.11.1

`SimSpec` 是 Abaqus/CAE 的仿真规格插件：把一次分析的输入写成可审查、可复现的 JSON 规格，
再由同一份规格生成提示词、建模计划、`inp` 和报告。本版修复了场景对话框在 CAE 中打开即崩溃的问题。

## 修复（Fixed）

- **场景对话框打开即崩溃**：控制台循环打印
  `Expected 'processUpdates' to return None` / `Exception in dispatched Python method 2`，
  随后 `ABQcaeK ... received the ABORT signal`。原因是 `SimSpecDialog.processUpdates`
  返回了 `True`——AFX 要求该回调返回 `None`；异常还会抛回 C++ 事件派发。
  现在回调不返回值，异常写入消息区并记录在 `form.last_error`，`getCommandString`
  在出错时返回 `pass`，不会用坏规格继续执行。
- **场景切换不再依赖关键字派发**：对话框从“未绑定关键字的 `AFXComboBox` + `FXSwitcher`”
  改为原生 `FXTabBook` / `FXTabItem` 分页，点标签即可换场景；点 OK 时以当前页写 `spec.json`。

## 安装（Install，Abaqus 2024 / Windows）

```powershell
git clone https://github.com/Nheverivata/simspec.git
cd simspec
powershell -ExecutionPolicy Bypass -File tools\install.ps1
```

或直接解压 `simspec-0.11.1.zip`，把 `abaqus_plugins\simspec` 复制到
`%USERPROFILE%\abaqus_plugins\`，重启 CAE，在 `Plug-ins` 菜单下使用。

数据默认在 `E:\Abaqus\simspec`（可用 `SIMSPEC_HOME` 或 `home.txt` 指针迁移）；
无界面自检：`abaqus python tests\test_spec_engine.py`。

## 已知问题（Known issues）

- 中文 GUI 文案要求 Windows 区域设置能编码中文；否则插件自动回退为英文界面文本
  （内容语言仍由设置决定）。
- 表格编辑后行数变化需要重新打开对话框；当前版本不自动重建表格控件。
- 下拉切换已改为分页标签，若旧版有菜单项残留，重启 CAE 即可刷新。

## English

SimSpec turns one Abaqus analysis input into a reviewable JSON spec, then renders the
prompt, the modelling plan, the input deck and a report from that same spec.
v0.11.1 fixes the scenario dialog crash (AFX `processUpdates` must return `None`) and
replaces the keyword-driven dropdown with native `FXTabBook` pages.

Full docs: [README.en.md](https://github.com/Nheverivata/simspec/blob/master/README.en.md)
| 中文说明: [README.md](https://github.com/Nheverivata/simspec/blob/master/README.md)
