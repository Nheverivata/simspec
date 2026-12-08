"""Settings dialog: language, unit system, log level, output/catalog folders.

Saving settings is pure Python, so it happens directly in ``processUpdates``;
the form itself never sends a command to the kernel (``getCommandString`` stays
a no-op).
"""

from abaqusGui import *

import simspec_config as config
import simspec_i18n as i18n

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")


class SimSpecSettingsForm(AFXForm):
    def __init__(self, owner):
        AFXForm.__init__(self, owner)

    def getFirstDialog(self):
        return SimSpecSettingsDialog(self)

    def getCommandString(self):
        return "pass"


class SimSpecSettingsDialog(AFXDataDialog):
    def __init__(self, form):
        AFXDataDialog.__init__(self, form, i18n.tr("SimSpec 设置"),
                               self.OK | self.CANCEL)
        settings = config.load()
        body = FXVerticalFrame(self, LAYOUT_FILL_X)

        self.lang_kw = AFXStringKeyword(form, "simspec_lang")
        combo = AFXComboBox(body, 14, 2, i18n.tr("语言"), self.lang_kw, 0)
        combo.appendItem("中文")
        combo.appendItem("English")
        combo.setCurrentItem("English" if settings.get("language") == "en" else "中文")
        self.lang_combo = combo

        self.unit_kw = AFXStringKeyword(form, "simspec_unit")
        unit = AFXComboBox(body, 14, 2, i18n.tr("单位制"), self.unit_kw, 0)
        unit.appendItem("mm-N-MPa")
        unit.setCurrentItem("mm-N-MPa")
        self.unit_combo = unit

        self.level_kw = AFXStringKeyword(form, "simspec_level")
        level = AFXComboBox(body, 14, 4, i18n.tr("日志级别"), self.level_kw, 0)
        for name in LOG_LEVELS:
            level.appendItem(name)
        level.setCurrentItem(settings.get("logLevel") or "INFO")
        self.level_combo = level

        self.out_kw = AFXStringKeyword(form, "simspec_outdir")
        out = AFXTextField(body, 40, i18n.tr("输出目录"), self.out_kw, 0)
        out.setText(settings.get("outputDir") or "")
        self.out_field = out

        self.cat_kw = AFXStringKeyword(form, "simspec_catdir")
        cat = AFXTextField(body, 40, i18n.tr("Schema 目录"), self.cat_kw, 0)
        cat.setText(settings.get("catalogDir") or "")
        self.cat_field = cat

        AFXNote(body, i18n.tr("输出目录留空表示 %USERPROFILE%\\.simspec\\out。"
                              "语言修改重启 CAE 后完全生效。"))
        AFXNote(body, i18n.trf("当前语言：%s", "English" if i18n.get_language() == "en"
                               else "中文"))

    def selected_language(self):
        return "en" if self.lang_combo.getCurrentItem() == "English" else "zh"

    def processUpdates(self):
        settings = config.load()
        settings["language"] = self.selected_language()
        settings["unitSystem"] = self.unit_combo.getCurrentItem() or "mm-N-MPa"
        settings["logLevel"] = self.level_combo.getCurrentItem() or "INFO"
        settings["outputDir"] = self.out_field.getText().strip()
        settings["catalogDir"] = self.cat_field.getText().strip()
        config.save(settings)
        i18n.set_language(settings["language"])
        return True
