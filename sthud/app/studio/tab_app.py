"""Studio tab: App."""
import os
import tkinter as tk
import traceback

from ... import config
from ... import version
from ...config import SCRIPT_DIR
from ...storage import log_error
from ...system import autostart_value, set_autostart
from ...themes import POP_W, UI
from ...updater import update_repo
from ...version import APP_AUTHOR, APP_CREDITS


class AppTabMixin:
    def _tab_app(self, body):
        up = self.updater
        repo = update_repo()
        card = self._card(body, "ABOUT")
        tk.Label(card, text=f"Screen Time HUD   v{version.APP_VERSION}", fg=UI["text"], bg=UI["card"],
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(card, text=f"by {APP_AUTHOR}", fg="#38bdf8", bg=UI["card"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(card, text="Credits:  " + "  ·  ".join(APP_CREDITS), fg="#fbbf24", bg=UI["card"],
                 font=("Segoe UI", 8), justify="left", wraplength=POP_W - 70).pack(anchor="w")
        tk.Label(card, text=("Packaged app" if config.FROZEN else "Running from source") + f"  ·  data folder:\n{SCRIPT_DIR}",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), justify="left",
                 wraplength=POP_W - 70).pack(anchor="w", pady=(2, 4))
        self._btn(card, "📁  Open data folder", lambda: os.startfile(str(SCRIPT_DIR)), fg=UI["text"],
                  font=("Segoe UI", 7, "bold")).pack(fill="x")

        card = self._card(body, "UPDATES")
        col = {"ready": "#34d399", "available": "#fbbf24", "error": "#ff6b6b", "downloading": "#38bdf8",
               "checking": "#38bdf8"}.get(up.status, UI["muted"])
        msg = up.message or ("Updates are checked automatically." if repo else "No update repository is configured in this build.")
        tk.Label(card, text=msg, fg=col, bg=UI["card"], font=("Segoe UI", 8, "bold"), justify="left",
                 wraplength=POP_W - 70).pack(anchor="w")
        if up.latest and up.latest.get("notes"):
            notes = "\n".join(up.latest["notes"].splitlines()[:7])[:600]
            tk.Label(card, text=notes, fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), justify="left",
                     wraplength=POP_W - 70).pack(anchor="w", pady=(3, 3))
        if up.pending():
            self._btn(card, f"⬇  Restart and install v{self._pending_version()}", self.install_update, selected=True,
                      font=("Segoe UI", 8, "bold"), pady=4).pack(fill="x", pady=(4, 2))
        elif up.status == "available" and config.FROZEN:
            self._btn(card, f"⬇  Download v{(up.latest or {}).get('version', '')}", lambda: self.check_updates(True),
                      selected=True, font=("Segoe UI", 8, "bold"), pady=4).pack(fill="x", pady=(4, 2))
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(2, 3))
        self._btn(row, "🔄  Check now" if not up.busy else "…  checking", lambda: None if up.busy else self.check_updates(True),
                  font=("Segoe UI", 7, "bold")).pack(side="left", expand=True, fill="x", padx=(0, 2))
        url = (up.latest or {}).get("url") or (f"https://github.com/{repo}/releases" if repo else "")
        if url.startswith("https://github.com/"):
            self._btn(row, "📝  Release page", lambda: __import__("webbrowser").open(url),
                      font=("Segoe UI", 7, "bold")).pack(side="left", expand=True, fill="x", padx=(2, 0))
        self._toggle_cb(card, "Check automatically and download updates", self.prefs.get("auto_update", True),
                        lambda v: self._pref("auto_update", v, tab=True)).pack(fill="x", pady=(3, 0))
        self._toggle_cb(card, "Restart automatically to install updates", self.prefs.get("auto_restart", True),
                        self._set_auto_restart).pack(fill="x", pady=(3, 0))
        if repo:
            tk.Label(card, text=f"Source: github.com/{repo}", fg=UI["muted"], bg=UI["card"],
                     font=("Segoe UI", 6)).pack(anchor="w", pady=(3, 0))

        card = self._card(body, "STARTUP & DATA")
        self._toggle_cb(card, "Start with Windows", bool(autostart_value()), self._set_autostart_pref).pack(fill="x")
        self._btn(card, "📥  Import data from an older folder…", self.import_data, fg=UI["text"],
                  font=("Segoe UI", 7, "bold")).pack(fill="x", pady=(4, 0))

    def _set_autostart_pref(self, on):
        try:
            set_autostart(on)
        except Exception:
            log_error("autostart:\n" + traceback.format_exc())
        self._render_tab_if("app")
