"""Updates, auto restart, first-run tasks and data import."""
import os
import shutil
import time
import traceback
from pathlib import Path
from tkinter import messagebox

from .. import config
from ..config import LOG_DIR, PREFS_FILE, SCRIPT_DIR
from ..optional import HAS_TRAY
from ..storage import ist_now, log_error, save_prefs
from ..system import _autostart_cmd, autostart_target_missing, autostart_value, set_autostart, spawn_self
from ..updater import AUTO_RESTART_DELAY_S, RESUME_STATE_MAX_AGE_S, UPDATE_CHECK_EVERY_S, upd_log, update_repo


class UpdatesMixin:
    # ── Updates, start-up, data import ──────────────────────────────────────

    def _pending_version(self):
        info = self.updater.pending()
        return info["version"] if info else ""

    def _upd_tick(self):
        try:
            if self.prefs.get("auto_update", True) and update_repo() and not self.updater.busy:
                if time.time() - float(self.prefs.get("update_last_check", 0) or 0) > UPDATE_CHECK_EVERY_S:
                    self.prefs["update_last_check"] = time.time()
                    save_prefs(self.prefs)
                    self.updater.check(download=True)
        except Exception:
            log_error("upd_tick:\n" + traceback.format_exc())
        if self._running:
            self.root.after(30 * 60 * 1000, self._upd_tick)

    def check_updates(self, download=True):
        self.prefs["update_last_check"] = time.time()
        save_prefs(self.prefs)
        self.updater.check(download=download)
        self._render_tab_if("app")

    def _render_tab_if(self, tab):
        if self.popup is not None and self._popup_tab == tab:
            self._render_tab()

    # -- automatic restart to install an update ---------------------------------
    def _auto_restart_on(self):
        return bool(config.FROZEN and self.prefs.get("auto_restart", True))

    def _arm_auto_restart(self):
        """Start the countdown to the automatic restart (does nothing if it is already running)."""
        v = self._pending_version()
        if not v or v == self._auto_failed or not self._auto_restart_on() or self._auto_job is not None:
            return False
        self._auto_deadline = time.time() + AUTO_RESTART_DELAY_S
        self._auto_job = self.root.after(1000, self._auto_restart_tick)
        upd_log(f"auto restart for v{v} in {AUTO_RESTART_DELAY_S}s")
        return True

    def _auto_restart_blocked(self):
        """Never restart under the user's hands, or while locked / asleep (a fresh start cannot tell it is locked)."""
        return self.popup is not None or self._locked or self._asleep

    def _auto_restart_tick(self):
        self._auto_job = None
        try:
            v = self._pending_version()
            if not self._running or not v or v == self._auto_failed or not self._auto_restart_on():
                return
            if self._auto_restart_blocked():
                self._auto_deadline = max(self._auto_deadline, time.time() + 10)      # short notice once free again
            elif time.time() >= self._auto_deadline:
                if not self.install_update():
                    self._auto_failed = v                      # do not loop; the manual button still works
                    upd_log(f"auto restart for v{v} failed; waiting for a manual install")
                return
            self._auto_job = self.root.after(1000, self._auto_restart_tick)
        except Exception:
            log_error("auto_restart:\n" + traceback.format_exc())

    def _save_resume_state(self):
        self.prefs["resume_state"] = {"paused": bool(self._man_pause), "hidden": bool(self._overlay_hidden),
                                      "at": time.time()}
        save_prefs(self.prefs)

    def _consume_resume_state(self):
        """At start: re-apply the pause set before an update restart.  Returns True if the overlay was hidden."""
        st = self.prefs.get("resume_state")
        if not st:
            return False
        self.prefs["resume_state"] = None
        save_prefs(self.prefs)
        try:
            if not 0 <= time.time() - float(st.get("at", 0)) <= RESUME_STATE_MAX_AGE_S:
                return False
            self._man_pause = bool(st.get("paused"))
            return bool(st.get("hidden"))
        except Exception:
            return False

    def _restore_hidden(self, tries=20):
        if self.tray is not None:
            self.toggle_overlay(False)
        elif tries > 0 and HAS_TRAY and self._running:
            self.root.after(500, lambda: self._restore_hidden(tries - 1))

    def _set_auto_restart(self, on):
        self._pref("auto_restart", on, tab=True)
        if on:
            self._arm_auto_restart()

    def _on_update_event(self, kind):
        """Runs on the Tk thread whenever the updater changes state."""
        up = self.updater
        if kind == "ready":
            v = self._pending_version() or (up.latest or {}).get("version", "")
            self._tray_refresh()
            auto = self._arm_auto_restart()
            how = (f"Restarting in {AUTO_RESTART_DELAY_S} seconds to install it." if auto
                   else "Tray menu > Install update and restart.")
            self._tray_notify("Screen Time HUD update", f"Version {v} is downloaded. {how}")
            if not self._overlay_hidden:
                self.toast(f"Update v{v}  ·  restarting in {AUTO_RESTART_DELAY_S}s" if auto
                           else f"Update v{v} downloaded  ·  Studio > App to install", "#34d399", 4.0, sfx="notify")
        elif kind == "error":
            self.prefs["update_last_check"] = time.time() - UPDATE_CHECK_EVERY_S + 3600       # retry in about an hour
            save_prefs(self.prefs)
        self._render_tab_if("app")

    def install_update(self):
        """Swap in the downloaded version and restart (the app saves its state first).  False = it did not happen."""
        if not self.updater.pending():
            self.toast("No update is downloaded yet", "#ff9d00", 2.0, sfx="warn")
            return False
        try:
            self.toast("Installing update...", "#34d399", 2.0, sfx="notify")
            self.root.update_idletasks()
            self._save_resume_state()                 # before apply(): it starts the new copy, which reads this
            if self.updater.apply():
                self._quit()
                return True
            self.toast("Update could not be installed", "#ff4d4d", 2.5, sfx="warn")
        except Exception:
            log_error("install_update:\n" + traceback.format_exc())
            self.toast("Update failed - see logs/error.log", "#ff4d4d", 2.5, sfx="warn")
        self.prefs["resume_state"] = None
        save_prefs(self.prefs)
        return False

    def _first_run_tasks(self):
        """Packaged app: replace the old Startup-folder shortcut by a registry entry; keep the entry's path fresh."""
        try:
            changed = False
            private = bool(os.environ.get("STHUD_HOME"))          # test / portable copies never touch the Startup folder
            if config.FROZEN and not private and not self.prefs.get("legacy_startup_migrated"):
                self.prefs["legacy_startup_migrated"] = True
                changed = True
                lnk = (Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
                       / "Startup" / "ScreenTimeHUD.lnk")
                if lnk.exists():
                    set_autostart(True)
                    lnk.unlink()
                    self._log_event("autostart_migrated")
            val = autostart_value()
            # Repair the entry only if the packaged app was moved.  An entry that still works belongs to
            # another copy (the installed one, say) and a second copy or a source run must not take it over.
            if config.FROZEN and val and val != _autostart_cmd() and autostart_target_missing(val):
                set_autostart(True)
            if changed:
                save_prefs(self.prefs)
        except Exception:
            log_error("first_run_tasks:\n" + traceback.format_exc())

    def import_data(self):
        """Replace the current data with the logs / prefs of another folder (a backup of the current data is kept)."""
        from tkinter import filedialog
        d = filedialog.askdirectory(parent=self.popup, title="Pick the folder that contains 'logs' (and prefs.json)")
        if not d:
            return
        src = Path(d)
        logs = src / "logs" if (src / "logs").is_dir() else src
        if not (logs / "session_data.json").exists():
            messagebox.showwarning("Import data", "That folder has no logs/session_data.json, so it is not an old data folder.",
                                   parent=self.popup)
            return
        if not messagebox.askyesno("Import data",
                                   f"Replace your current data with the data from:\n{src}\n\n"
                                   f"Your current data is backed up first. The app restarts afterwards.",
                                   parent=self.popup):
            return
        prefs_src = src / "prefs.json" if (src / "prefs.json").exists() else (src.parent / "prefs.json")

        def do_import():
            stamp = ist_now().strftime("%Y%m%d_%H%M%S")
            bak = SCRIPT_DIR / f"backup_before_import_{stamp}"
            shutil.copytree(LOG_DIR, bak / "logs", dirs_exist_ok=True)
            if PREFS_FILE.exists():
                shutil.copy2(PREFS_FILE, bak / "prefs.json")
            shutil.copytree(logs, LOG_DIR, dirs_exist_ok=True)
            if prefs_src.exists():
                shutil.copy2(prefs_src, PREFS_FILE)
            upd_log(f"imported data from {src}; backup in {bak}")
            spawn_self()

        self._quit(then=do_import)
