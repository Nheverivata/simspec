# Changelog

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/), versioning is [SemVer](https://semver.org/).

## [0.0.1] - 2026-12-09

### Added

- Repository scaffold: `docs/`, `src/`, `tests/`, `tools/`, `team/`.
- Documentation set: `docs/PROJECT.md`, `docs/ARCH.md`, `docs/ROADMAP.md`, `docs/PROGRESS.md`,
  `docs/adr/0001-architecture.md`.
- Abaqus/CAE 2024 plug-in skeleton (`src/abaqus_plugins/simspec/`):
  - `simspec_plugin.py` — menu registration under **Plug-ins → SimSpec**.
  - `simspec_gui_form.py` / `simspec_gui_dialog.py` — stub `AFXForm` / `AFXDataDialog`.
  - `simspec_i18n.py` — minimal zh/en translation layer.
  - `simspec_meta.py` — name/version/author metadata.
- `tools/install.ps1` — copy the plug-in into `%USERPROFILE%\abaqus_plugins`.
- `tests/smoke_test.py` — headless self-check runnable with `abaqus python`.
