"""Studio tab: Log, summaries and export."""
import copy
import os
import tkinter as tk
from tkinter import messagebox

from ... import config
from ...config import LOG_DIR
from ...daylog import daily_log
from ...storage import ist_now
from ...themes import POP_W, TARGET_MET_FG, UI
from ...util import hms


class LogsTabMixin:
    # ── Daily log: summaries, export, viewer ─────────────────────────────

    def _today_summary(self):
        """Today's live summary (running segment + open lock included)."""
        with self._lock:
            snap = copy.deepcopy(self._snapshot())
        return daily_log.summarize_day(self._key, snap[self._key], config.TARGET_SECONDS, live=True,
                                       now=ist_now().replace(tzinfo=None),
                                       live_elapsed=snap[self._key]["elapsed"])

    def _all_summaries(self):
        """Every recorded day (archives + live), newest first."""
        with self._lock:
            snap = copy.deepcopy(self._snapshot())
        days = daily_log.load_all_days(LOG_DIR, snap)
        return daily_log.build_summaries(days, config.TARGET_SECONDS, self._key,
                                         ist_now().replace(tzinfo=None), snap[self._key]["elapsed"])

    def _export_log_csv(self):
        """Export the daily log as a CSV timesheet (works with any spreadsheet)."""
        from tkinter import filedialog
        default_name = f"timesheet_{ist_now().strftime('%Y-%m')}.csv"
        path = filedialog.asksaveasfilename(
            parent=self.popup or self.root,
            title="Export Timesheet CSV",
            initialdir=str(LOG_DIR),
            initialfile=default_name,
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        if not path:
            return
        try:
            daily_log.write_csv(path, self._all_summaries())
            messagebox.showinfo("Export Successful", f"Daily log exported to:\n{path}")
        except Exception as e:
            messagebox.showerror("Export Failed", f"Could not export CSV:\n{e}")

    def _open_log_file(self, name):
        """Open logs/<name> (rebuilding the daily log first if it doesn't exist yet)."""
        path = LOG_DIR / name
        try:
            if not path.exists():
                self._export_daily_log(wait=True)
            os.startfile(str(path))
        except Exception as e:
            messagebox.showerror("Open failed", f"Could not open {name}:\n{e}")

    def _select_log_day(self, key, detail, by_key):
        self._log_sel = key
        s = by_key.get(key)
        if s:
            detail.config(text=daily_log.format_day_text(s))

    def _tab_logs(self, body):
        """Daily log: logon time, lock periods, day end and work screen time per day."""
        summaries = self._all_summaries()

        card = self._card(body, "DAILY LOG FILES")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 3))
        self._btn(row, "📊 Open Excel log", lambda: self._open_log_file("daily_log.xlsx"), fg=UI["accent"],
                  font=("Segoe UI", 8, "bold"), pady=4).pack(side="left", expand=True, fill="x", padx=(0, 2))
        self._btn(row, "📄 Open text log", lambda: self._open_log_file("daily_log.txt"), fg=UI["text"],
                  font=("Segoe UI", 8), pady=4).pack(side="right", expand=True, fill="x", padx=(2, 0))
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x")
        self._btn(row, "⬇ Export CSV…", self._export_log_csv, fg=UI["text"],
                  font=("Segoe UI", 8), pady=4).pack(side="left", expand=True, fill="x", padx=(0, 2))
        self._btn(row, "📁 Logs folder", lambda: os.startfile(str(LOG_DIR)), fg=UI["text"],
                  font=("Segoe UI", 8), pady=4).pack(side="right", expand=True, fill="x", padx=(2, 0))
        tk.Label(card, text="Rebuilt automatically on every lock / unlock / shutdown and every 5 min.",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 6)).pack(anchor="w", pady=(3, 0))

        if not summaries:
            tk.Label(body, text="No days recorded yet.", fg=UI["muted"], bg=UI["panel"],
                     font=("Segoe UI", 8)).pack(pady=8)
            return

        by_key = {s["key"]: s for s in summaries}
        sel = getattr(self, "_log_sel", None)
        if sel not in by_key:
            sel = summaries[0]["key"]
        card = self._card(body, "SELECTED DAY  ·  click a day below")
        detail = tk.Label(card, text=daily_log.format_day_text(by_key[sel]), justify="left", anchor="w",
                          fg=UI["text"], bg=UI["card"], font=("Consolas", 7), wraplength=POP_W - 62)
        detail.pack(anchor="w", fill="x")

        card = self._card(body, f"RECENT DAYS · {len(summaries)} recorded   (on → end · Nx = locks · work time)")
        for s in summaries[:45]:
            r = tk.Frame(card, bg=UI["card"], cursor="hand2", pady=1)
            r.pack(fill="x")
            logon = s["first_login"].strftime("%H:%M") if s["first_login"] else "--:--"
            if s["live"]:
                end = "now"
            else:
                end = s["day_end"].strftime("%H:%M") + ("+1" if s["day_end"] and s["day_end"].date() > s["date"] else "") \
                    if s["day_end"] else "--:--"
            met = s["met"]
            widgets = [
                tk.Label(r, text=f"{s['date'].strftime('%a %d %b')}" + (" ●" if s["live"] else ""),
                         fg=UI["accent"] if s["live"] else UI["text"], bg=UI["card"],
                         font=("Segoe UI", 8, "bold" if s["live"] else "normal"), width=9, anchor="w"),
                tk.Label(r, text=f"{logon} → {end}", fg=UI["muted"], bg=UI["card"], font=("Consolas", 8),
                         width=16, anchor="w"),
                tk.Label(r, text=("%dx" % s["lock_count"]) if s["lock_count"] else "", fg=UI["muted"],
                         bg=UI["card"], font=("Segoe UI", 7), width=3, anchor="w"),
                tk.Label(r, text=hms(s["work_s"]) + (" ✓" if met else "  "),
                         fg=TARGET_MET_FG if met else UI["text"], bg=UI["card"], font=("Consolas", 8, "bold"),
                         anchor="e"),
            ]
            for w_ in widgets[:3]:
                w_.pack(side="left")
            widgets[3].pack(side="right")
            for w_ in [r] + widgets:
                w_.bind("<Button-1>", lambda e, k=s["key"]: self._select_log_day(k, detail, by_key))
