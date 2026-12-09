"""Minimal translation layer for the SimSpec plug-in.

Convention
----------
* The **msgid is the Chinese source text** (the product default language).
* English translations live in :data:`_EN` and are looked up by that msgid.
* A missing translation falls back to the msgid, never to an error.

Language resolution order
-------------------------
1. ``SIMS PEC_LANG``-style environment variable ``SIMSPEC_LANG`` (``zh`` / ``en``).
2. M1 will read ``%USERPROFILE%\\.simspec\\settings.json``.
3. Default: ``zh``.
"""

import os
import sys

_DEFAULT_LANG = "zh"
_SUPPORTED = ("zh", "en")

_state = {"lang": None}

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
    "单位制": "Unit system",
    "日志级别": "Log level",
    "输出目录": "Output folder",
    "Schema 目录": "Schema folder",
    "当前语言：%s": "Current language: %s",
    "输出目录留空表示 %USERPROFILE%\\.simspec\\out。语言修改重启 CAE 后完全生效。":
        "Leave the output folder empty to use %USERPROFILE%\\.simspec\\out. "
        "A language change takes full effect after restarting CAE.",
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
    "SimSpec 作业状态": "SimSpec Job Status",
    "还没有最近建模的作业：先在任一场景对话框点 OK 建模。":
        "No job has been built yet: click OK in a scenario dialog first.",
    "作业目录：%s": "Job folder: %s",
    "重新打开本菜单可刷新状态。": "Reopen this menu entry to refresh the status.",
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
        return stored
    return _DEFAULT_LANG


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
