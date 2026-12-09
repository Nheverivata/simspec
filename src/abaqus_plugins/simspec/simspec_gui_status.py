"""Read-only "job status" dialog.

The menu entry remembers the last built job (written by the kernel command
into ``settings.json``), reads its Abaqus working files and shows a short
human-readable summary.  Nothing here talks to the solver, so it is safe to
open while a job is running.

Settings are read when the dialog opens (not when the plug-in registers), so
the entry always reflects the newest build.
"""

from abaqusGui import *

import simspec_config as config
import simspec_i18n as i18n
import simspec_job


class SimSpecStatusForm(AFXForm):
    def __init__(self, owner):
        AFXForm.__init__(self, owner)

    def getFirstDialog(self):
        return SimSpecStatusDialog(self)

    def getCommandString(self):
        return "pass"


class SimSpecStatusDialog(AFXDataDialog):
    def __init__(self, form):
        AFXDataDialog.__init__(self, form, i18n.gui_tr("SimSpec 作业状态"), self.OK)
        settings = config.load()
        job_dir = settings.get("lastJobDir") or ""
        job_name = settings.get("lastJobName") or ""
        if job_dir and job_name:
            status = simspec_job.read_status(job_dir, job_name)
            text = simspec_job.render_status(status, i18n.get_gui_language())
        else:
            text = i18n.gui_tr("还没有最近建模的作业：先在任一场景对话框点 OK 建模。")
        self.status_text = text
        AFXNote(self, text)
        if job_dir and job_name:
            folder_line = i18n.gui_trf("作业目录：%s", job_dir)
            self.status_text += "\n" + folder_line
            AFXNote(self, folder_line)
        AFXNote(self, i18n.gui_tr("重新打开本菜单可刷新状态。"))
