"""Days off and Reset Today."""
import calendar
import json
import tkinter as tk
import traceback
from datetime import datetime
from tkinter import messagebox

from .. import config
from ..config import LOG_DIR
from ..storage import (
    DAY_TYPES, _DAYS_OFF, day_type, export_month_folder, ist_now, log_error, month_name, save_data,
    save_days_off, save_prefs, set_auto_weekend, set_day_type, today_key,
)
from ..themes import UI


class DaysOffMixin:
    # ── Days off ────────────────────────────────────────────────────────────

    def _is_off_today(self):
        return day_type(today_key()) is not None

    def _may_autostart(self):
        """True when the timer may start by itself: past 09:00, not paused, and today is NOT a day off."""
        return (ist_now().hour >= config.IST_START_HOUR and not self._man_pause
                and not self._is_off_today())

    def _mark_day(self, key, t):
        """Mark a day as leave / holiday / weekend (t = None -> normal working day)."""
        set_day_type(key, t)
        save_days_off()
        self._snd("tab")
        self._refresh_day_state(today=(key == today_key()))
        self._export_month_for(key)

    def _refresh_day_state(self, today=True):
        """Apply a change in day marks: stop/start today's timer, keep files + UI in sync."""
        if today:
            if self._is_off_today():
                if self._active():
                    self._stop_seg("day_off")
            elif self._may_autostart() and not self._active():
                self._start_seg()
            self._celebrated = self._elapsed() >= config.TARGET_SECONDS      # no surprise confetti
        with self._lock:
            save_data(self._data)             # also refreshes this month's export folder
        self.apply_theme()
        self._render_tab()

    def _export_month_for(self, key):
        """Refresh the export folder of an already-archived past month after its marks changed."""
        try:
            y, m = int(key[0:4]), int(key[5:7])
            now = ist_now()
            path = LOG_DIR / f"{month_name(y, m)}.json"
            if (y, m) < (now.year, now.month) and path.exists():
                export_month_folder(y, m, json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            log_error("export_month_for:\n" + traceback.format_exc())

    def _set_auto_weekend(self, on):
        self.prefs["auto_weekend"] = bool(on)
        save_prefs(self.prefs)
        set_auto_weekend(on)
        self._refresh_day_state()

    def _set_brush(self, v):
        self._day_brush = v
        self._render_tab()

    def _cal_nav(self, delta):
        now = ist_now()
        y, m = self._cal_ym or (now.year, now.month)
        m += delta
        if m < 1:
            y, m = y - 1, 12
        elif m > 12:
            y, m = y + 1, 1
        self._cal_ym = (y, m)
        self._render_tab()

    def _cal_menu(self, event, key):
        """Right-click on a calendar day: pick its type from a small menu."""
        cur = day_type(key)
        try:
            title = datetime.strptime(key, "%Y-%m-%d").strftime("%a  %d %b %Y")
        except ValueError:
            title = key
        menu = tk.Menu(self.popup or self.root, tearoff=0, bd=0, bg=UI["card"], fg=UI["text"],
                       activebackground=UI["accent"], activeforeground="#06121f", font=("Segoe UI", 9))
        menu.add_command(label=title, state="disabled")
        menu.add_separator()
        for t, (lab, _short, col) in DAY_TYPES.items():
            menu.add_command(label=("✓  " if cur == t else "     ") + lab, foreground=col,
                             command=lambda t=t: self._mark_day(key, t))
        menu.add_separator()
        menu.add_command(label=("✓  " if cur is None else "     ") + "Working day",
                         command=lambda: self._mark_day(key, None))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()
            menu.after(1500, menu.destroy)

    def _cal_click(self, key):
        brush = self._day_brush
        t = brush if brush in DAY_TYPES else None
        if t is not None and _DAYS_OFF.get(key) == t:
            t = None                                   # tap the same mark again to remove it
        self._mark_day(key, t)

    def _month_off_counts(self, year, month):
        counts = {t: 0 for t in DAY_TYPES}
        for d in range(1, calendar.monthrange(year, month)[1] + 1):
            t = day_type(f"{year}-{month:02d}-{d:02d}")
            if t:
                counts[t] += 1
        return counts

    # ── Reset Today ─────────────────────────────────────────────────────────

    def _reset_today(self):
        if messagebox.askyesno("Reset Today", "Reset today's tracked floor time to 00:00:00?"):
            self._stop_seg("reset")
            with self._lock:
                self._day["elapsed"] = 0.0
                self._day["segments"] = []
                self._day.pop("carried_elapsed", None)
                self._log_event("reset_today")
                self._persist()
            self._resume_if_allowed()
            self.apply_theme()
