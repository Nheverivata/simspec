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
