"""Minimal translation layer for the SimSpec plug-in.

Convention
----------
* The **msgid is the Chinese source text** (the product default language).
* English translations live in :data:`_EN` and are looked up by that msgid.
* A missing translation falls back to the msgid, never to an error.

Language resolution order
-------------------------
1. Environment variable ``SIMSPEC_LANG`` (``zh`` / ``en``): explicit override.
2. ``%USERPROFILE%\\.simspec\\settings.json`` when it carries a valid value.
3. Default: ``zh``, unless the ANSI code page of the process cannot encode
   Chinese UI text; then the GUI falls back to ``en`` (see
   :func:`locale_supports_chinese`).
"""

import locale
import os
import sys

_DEFAULT_LANG = "zh"
_SUPPORTED = ("zh", "en")

_state = {"lang": None}


def locale_supports_chinese():
    """Return True when the ANSI code page of this process can carry Chinese.

    Abaqus/CAE hands plug-in UI strings to the GUI toolkit through the ANSI
    code page (``locale.getpreferredencoding``); on an English-locale Windows
    (cp1252) a Chinese dialog title aborts the GUI process (v0.6.2).  Dialog
    code therefore only uses Chinese widget text when this returns True.
    """
    try:
        encoding = locale.getpreferredencoding(False) or "ascii"
        u"仿真".encode(encoding)
        return True
    except Exception:
        return False

#: msgid (Chinese) -> English text.
_EN = {
    "SimSpec": "SimSpec",
    "SimSpec — 仿真规格助手": "SimSpec — Simulation Spec Assistant",
    "版本 %s（骨架版 M0）": "Version %s (skeleton M0)",
    "当前状态": "Current status",
    "骨架阶段：M0（仅验证加载与中英切换）": "Skeleton stage: M0 (loads and switches language only)",
    "下一步：M1 schema 驱动的表单与校验": "Next: M1 schema-driven forms and validation",
    "参数与结果将在此对话框中呈现。": "Parameters and results will appear in this dialog.",
    "本插件路径：%s": "Plug-in path: %s",
    "SimSpec 仿真规格助手：把自然语言仿真需求转成可校验的仿真规格（spec），"
    "再确定性构建 Abaqus 模型。\n\n当前为 M0 骨架版本。":
        "SimSpec assistant: turns a natural-language simulation request into a "
        "machine-checkable simulation spec, then deterministically builds the Abaqus model."
        "\n\nThis is the M0 skeleton.",
    "SimSpec 设置": "SimSpec Settings",
    "设置语言、输出目录与 Schema 目录。":
        "Change the language, output folder and schema folder.",
    "语言": "Language",
    "中文": "Chinese",
    "单位制": "Unit system",
    "日志级别": "Log level",
    "输出目录": "Output folder",
    "Schema 目录": "Schema folder",
    "当前语言：%s": "Current language: %s",
    "输出目录留空表示 %USERPROFILE%\\.simspec\\out。语言修改重启 CAE 后完全生效。":
        "Leave the output folder empty to use %USERPROFILE%\\.simspec\\out. "
        "A language change takes full effect after restarting CAE.",
    "当前 Windows 非 Unicode 代码页不支持中文界面：界面自动使用 English，spec、prompt 与报告内容不受影响。":
        "The non-Unicode code page of this Windows cannot carry a Chinese UI: the "
        "interface uses English automatically; spec, prompt and reports stay unaffected.",
    "界面文字固定为 English：Abaqus 按系统 ANSI 代码页转换控件文本，"
    "非 ASCII 会终止 CAE。上面的语言只影响 spec、prompt 与报告内容。":
        "Widget text stays English: Abaqus encodes it with the Windows ANSI code "
        "page and non-ASCII text aborts CAE. The language above controls spec, "
        "prompt and report content only.",
    "场景": "Scenario",
    "每个场景由一份 JSON schema 生成；从 Plug-ins → SimSpec 的对应条目进入。":
        "Each scenario is generated from one JSON schema; open its own entry "
        "under Plug-ins > SimSpec.",
    "参数由 schema 驱动（%s）：共 %d 个参数组、%d 个参数；改 JSON 即可增删字段。":
        "Parameters come from the schema (%s): %d groups, %d fields; "
        "edit the JSON to add or remove fields.",
    "点 OK：写出 spec.json，并在内核生成 prompt.md、建模步骤与校验报告。":
        "OK writes spec.json and, in the kernel, generates prompt.md, "
        "the build plan and the validation report.",
    "输出目录：%USERPROFILE%\\.simspec\\out（可在 SimSpec 设置中修改）。":
        "Output folder: %USERPROFILE%\\.simspec\\out (change it in SimSpec Settings).",
    "SimSpec：校验通过，可以按建模步骤执行。":
        "SimSpec: validation passed; the build plan can be executed.",
    "SimSpec：校验未通过（%d 个错误，%d 个警告），请先修正 report.json 中的问题。":
        "SimSpec: validation failed (%d errors, %d warnings); "
        "fix the issues in report.json first.",
    "生成 CAE 模型并写出 inp（校验通过后才执行，耗时数秒）":
        "Also build the CAE model and write the input deck "
        "(only when validation passes; a few seconds).",
    "建模后立即提交作业（后台运行，不阻塞界面）":
        "Submit the job right after building "
        "(it runs in the background, the dialog does not block).",
    "SimSpec：校验未通过，已跳过模型生成。":
        "SimSpec: validation failed; model build skipped.",
    "SimSpec：模型已生成，inp -> %s": "SimSpec: model built, inp -> %s",
    "SimSpec：作业已提交（%s）。": "SimSpec: job submitted (%s).",
    "查看作业状态…": "View job status...",
    "读取最近一次建模的作业状态与进度。":
        "Shows the state and progress of the last built job.",
    "SimSpec 诊断…": "SimSpec Diagnostics...",
    "逐步构建对话框控件栈并把过程写入 trace.log；主对话框让 CAE 退出时用它取证。":
        "Builds the dialog widget stack step by step and logs the progress to "
        "trace.log; use it when the main dialog aborts CAE.",
    "SimSpec 作业状态": "SimSpec Job Status",
    "还没有最近建模的作业：先在任一场景对话框点 OK 建模。":
        "No job has been built yet: click OK in a scenario dialog first.",
    "作业目录：%s": "Job folder: %s",
    "重新打开本菜单可刷新状态。": "Reopen this menu entry to refresh the status.",
    "SimSpec 检索": "SimSpec Search",
    "检索场景、材料与模型：关键词匹配名称、别名、摘要与参数。":
        "Search scenarios, materials and models: keywords match names, "
        "aliases, summaries and parameters.",
    "关键词": "Keyword",
    "范围": "Scope",
    "全部": "All",
    "材料": "Material",
    "模型": "Model",
    "搜索": "Search",
    "类别": "Kind",
    "编号": "ID",
    "名称": "Name",
    "层级": "Tier",
    "入口": "Menu entry",
    "摘要": "Summary",
    "%d 个匹配": "%d match(es)",
    "无匹配结果": "No matches",
}


def supported_languages():
    return _SUPPORTED


def get_language():
    if _state["lang"] is None:
        _state["lang"] = _detect_language()
    return _state["lang"]


def set_language(lang):
    """Set the active language. Unknown values fall back to the default."""
    lang = (lang or "").strip().lower()
    _state["lang"] = lang if lang in _SUPPORTED else _DEFAULT_LANG
    return _state["lang"]


def _detect_language():
    env = os.environ.get("SIMSPEC_LANG", "").strip().lower()
    if env in _SUPPORTED:
        return env
    try:
        import simspec_config
        stored = simspec_config.get("language")
    except Exception:  # settings are optional; never block start-up
        stored = None
    if stored in _SUPPORTED:
        lang = stored
    else:
        lang = _DEFAULT_LANG
    if lang == "zh" and not locale_supports_chinese():
        return "en"  # ANSI code page cannot carry Chinese widget text
    return lang


def tr(msgid):
    """Translate a Chinese msgid into the active language."""
    if get_language() == "en":
        return _EN.get(msgid, msgid)
    return msgid


def trf(msgid, *args):
    """Translate then ``%``-format, tolerating a missing translation."""
    text = tr(msgid)
    if not args:
        return text
    try:
        return text % args
    except (TypeError, ValueError):
        return text


GUI_LANG_ENV = "SIMSPEC_GUI_LANG"


def get_gui_language():
    """Language used for AFX widget text.

    The Abaqus GUI toolkit converts widget strings through the Windows ANSI
    code page.  On a machine whose non-Unicode locale is not Chinese (this one
    is English / cp1252) any non-ASCII widget text aborts CAE, even when
    Python's own locale says ``cp936``.  GUI text therefore defaults to
    English; content (spec, prompt, report) is not affected.

    Set ``SIMSPEC_GUI_LANG=zh`` on a Chinese-locale machine to get a Chinese
    interface.
    """
    value = os.environ.get(GUI_LANG_ENV, "").strip().lower()
    if value in _SUPPORTED:
        return value
    return "en"


def gui_tr(msgid):
    """Translate a msgid for use in a GUI widget (ASCII-safe by default).

    A msgid without an English translation must never reach a widget: AFX
    converts every label through the ANSI code page, and the Chinese msgid
    would abort CAE with ``Failed to encode Unicode object to locale``.  The
    missing translation degrades to its ASCII remainder (normally "...") and
    the string stays visible in the validation report and prompt.
    """
    if get_gui_language() == "en":
        text = _EN.get(msgid)
        if text is not None:
            return text
        return _ascii_remainder(msgid)
    return msgid


def _ascii_remainder(text):
    """Keep the ASCII parts of ``text`` so a widget never gets non-ASCII."""
    cleaned = "".join(ch if ord(ch) < 128 else " " for ch in text or "")
    return " ".join(cleaned.split()) or "..."


def gui_trf(msgid, *args):
    """``gui_tr`` plus ``%``-formatting."""
    text = gui_tr(msgid)
    if not args:
        return text
    try:
        return text % args
    except (TypeError, ValueError):
        return text


def gui_safe(text, fallback):
    """Return ``text`` only when the ANSI widget encoder can carry it.

    Widget text that the Windows ANSI code page cannot encode aborts CAE, so
    any label coming from data (schemas, user catalogs) is funnelled through
    here; ``fallback`` (an id or a code) is shown instead of killing the GUI.
    """
    try:
        (text or "").encode("ascii")
        return text or fallback
    except UnicodeEncodeError:
        pass
    try:
        (fallback or "").encode("ascii")
        return fallback
    except UnicodeEncodeError:
        return "?"


def menu_safe(text, fallback="SimSpec"):
    """Return ``text`` only when the ANSI menu encoder can carry it.

    Menu and tooltip text is converted by the Windows ANSI code page when CAE
    builds the plug-in menu; a single non-ASCII char there aborts the whole
    GUI with ``Failed to encode Unicode object to locale``.  Every registered
    string goes through this guard so a missing translation or a Chinese label
    from data can never take the session down.
    """
    text = text or ""
    try:
        text.encode("ascii")
        return text
    except UnicodeEncodeError:
        pass
    try:
        (fallback or "").encode("ascii")
        return fallback
    except UnicodeEncodeError:
        return "SimSpec"


_CONSOLE = {"fixed": False}


def make_console_unicode_safe():
    """Make the CAE console able to carry non-ASCII plug-in text.

    Abaqus/CAE points ``sys.stdout`` at the Windows ANSI code page (``cp1252``
    on an English install).  Printing a Chinese menu label to that stream
    aborts GUI start-up with ``Failed to encode Unicode object to locale``.
    Reconfiguring the stream to UTF-8 with replacement errors keeps the
    session alive; the console may show mojibake afterwards, the GUI and the
    kernel are unaffected.

    Returns ``True`` when at least one stream was reconfigured.
    """
    if _CONSOLE["fixed"]:
        return True
    fixed = False
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
            fixed = True
        except Exception:  # not a TextIOWrapper (or already detached)
            pass
    _CONSOLE["fixed"] = fixed
    return fixed


def console_safe(text, fallback):
    """Return ``text`` when the console can encode it, else ``fallback``.

    Used for strings handed to the plug-in registrar (menu text, tooltips),
    which Abaqus echoes through the console stream.
    """
    for stream in (getattr(sys, "stdout", None), getattr(sys, "stderr", None)):
        encoding = getattr(stream, "encoding", None) or "ascii"
        try:
            text.encode(encoding)
        except (UnicodeEncodeError, LookupError):
            return fallback
    return text
