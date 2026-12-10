"""User settings for SimSpec (pure Python; safe to import from GUI or kernel).

Settings live in ``%USERPROFILE%\\.simspec\\settings.json``.  The file is
optional: missing or unreadable settings silently fall back to :data:`DEFAULTS`
so a broken config never prevents CAE from starting.
"""

import json
import os

DEFAULTS = {
    "language": "zh",
    "unitSystem": "mm-N-MPa",
    "logLevel": "INFO",
    "catalogDir": "",
    "outputDir": "",
    # Last built job, used by "View job status" so the menu knows what to read.
    "lastJobDir": "",
    "lastJobName": "",
}

_APP_DIR_OVERRIDE = None
HOME_ENV = "SIMSPEC_HOME"
POINTER_NAME = "home.txt"


def set_app_dir(path):
    """Point the settings directory somewhere else (tests / portable mode)."""
    global _APP_DIR_OVERRIDE
    _APP_DIR_OVERRIDE = path or None
    return app_dir()


def default_app_dir():
    """Location used when neither the env var nor the pointer file is set."""
    return os.path.join(os.path.expanduser("~"), ".simspec")


def pointer_path():
    return os.path.join(default_app_dir(), POINTER_NAME)


def read_pointer(path=None):
    """Return the relocated data root from ``home.txt``, or ``None``."""
    path = path or pointer_path()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            value = handle.read().strip()
    except (IOError, OSError):
        return None
    if not value:
        return None
    return os.path.abspath(os.path.expanduser(value))


def app_dir():
    if _APP_DIR_OVERRIDE:
        return _APP_DIR_OVERRIDE
    env = os.environ.get(HOME_ENV, "").strip()
    if env:
        return os.path.abspath(os.path.expanduser(env))
    pointer = read_pointer()
    if pointer:
        return pointer
    return default_app_dir()


def settings_path():
    return os.path.join(app_dir(), "settings.json")


def load():
    """Return settings merged over :data:`DEFAULTS` (never raises)."""
    merged = dict(DEFAULTS)
    try:
        with open(settings_path(), "r", encoding="utf-8") as handle:
            stored = json.load(handle)
    except (IOError, OSError, ValueError):
        return merged
    if isinstance(stored, dict):
        merged.update(stored)
    return merged


def save(settings):
    directory = app_dir()
    if not os.path.isdir(directory):
        os.makedirs(directory)
    with open(settings_path(), "w", encoding="utf-8") as handle:
        json.dump(settings, handle, ensure_ascii=False, indent=2, sort_keys=True)
    return settings_path()


def get(key):
    return load().get(key, DEFAULTS.get(key))


def set_value(key, value):
    settings = load()
    settings[key] = value
    save(settings)
    return settings


def output_dir(settings=None):
    settings = settings or load()
    directory = settings.get("outputDir") or os.path.join(app_dir(), "out")
    directory = os.path.expanduser(directory)
    if not os.path.isdir(directory):
        os.makedirs(directory)
    return directory
