"""Settings dialog: content language, unit system, log level, folders.

Saving settings is pure Python, so it happens directly in ``processUpdates``;
the form itself never sends a command to the kernel (``getCommandString`` stays
a no-op).  All widget text is ASCII for the reason documented in
``simspec_gui_dialog``.
"""

from abaqusGui import *

import simspec_config as config
import simspec_i18n as i18n

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")


class SimSpecSettingsForm(AFXForm):
    def __init__(self, owner):
        AFXForm.__init__(self, owner)
        # AFX *content* keywords must hang off an AFXGuiCommand; a keyword whose
        # parent is the form returns NULL and raises SystemError (see the note
        # in simspec_gui_form).  The command itself is never sent anywhere:
        # getCommandString() stays a no-op.
        self.cmd = AFXGuiCommand(self, "run", "simspec_kernel_cmd")
        self.keywords = {}

    def _keyword(self, name):
        if name not in self.keywords:
            keyword = AFXStringKeyword(self.cmd, name, TRUE)
            keyword.setValue("")
            self.keywords[name] = keyword
        return self.keywords[name]

    def getFirstDialog(self):
        return SimSpecSettingsDialog(self)

    def getCommandString(self):
        return "pass"


class SimSpecSettingsDialog(AFXDataDialog):
    def __init__(self, form):
        AFXDataDialog.__init__(self, form, i18n.gui_tr("SimSpec 设置"),
                               self.OK | self.CANCEL)
        settings = config.load()
        body = FXVerticalFrame(self, LAYOUT_FILL_X)

        self.lang_kw = form._keyword("simspec_lang")
        combo = AFXComboBox(body, 14, 2, i18n.gui_tr("语言"), self.lang_kw, 0)
        combo.appendItem(i18n.gui_tr("中文"))
        combo.appendItem("English")
        combo.setCurrentItem(0 if settings.get("language") == "zh" else 1)
        self.lang_combo = combo

        self.unit_kw = form._keyword("simspec_unit")
        unit = AFXComboBox(body, 14, 2, i18n.gui_tr("单位制"), self.unit_kw, 0)
        unit.appendItem("mm-N-MPa")
        unit.setCurrentItem(0)
        self.unit_combo = unit

        self.level_kw = form._keyword("simspec_level")
        level = AFXComboBox(body, 14, 4, i18n.gui_tr("日志级别"), self.level_kw, 0)
        for name in LOG_LEVELS:
            level.appendItem(name)
        level.setCurrentItem(LOG_LEVELS.index(settings.get("logLevel"))
                             if settings.get("logLevel") in LOG_LEVELS else 0)
        self.level_combo = level

        self.out_kw = form._keyword("simspec_outdir")
        out = AFXTextField(body, 40, i18n.gui_tr("输出目录"), self.out_kw, 0)
        out.setText(settings.get("outputDir") or "")
        self.out_field = out

        self.cat_kw = form._keyword("simspec_catdir")
        cat = AFXTextField(body, 40, i18n.gui_tr("Schema 目录"), self.cat_kw, 0)
        cat.setText(settings.get("catalogDir") or "")
        self.cat_field = cat

        AFXNote(body, i18n.gui_tr(
            "输出目录留空表示 %USERPROFILE%\\.simspec\\out。语言修改重启 CAE 后完全生效。"))
        AFXNote(body, i18n.gui_trf("当前语言：%s", "English"
                                   if i18n.get_language() == "en"
                                   else i18n.gui_tr("中文")))
        AFXNote(body, i18n.gui_tr(
            "界面文字固定为 English：Abaqus 按系统 ANSI 代码页转换控件文本，"
            "非 ASCII 会终止 CAE。上面的语言只影响 spec、prompt 与报告内容。"))

    def selected_language(self):
        return "zh" if self.lang_combo.getCurrentItem() == 0 else "en"

    def selected_level(self):
        index = self.level_combo.getCurrentItem()
        if isinstance(index, int) and 0 <= index < len(LOG_LEVELS):
            return LOG_LEVELS[index]
        return "INFO"

    def processUpdates(self):
        settings = config.load()
        settings["language"] = self.selected_language()
        settings["unitSystem"] = "mm-N-MPa"
        settings["logLevel"] = self.selected_level()
        settings["outputDir"] = self.out_field.getText().strip()
        settings["catalogDir"] = self.cat_field.getText().strip()
        config.save(settings)
        i18n.set_language(settings["language"])
        return True
