"""Lock, sleep and shutdown events, background threads, manual entry."""
import time
from datetime import datetime, timezone
from tkinter import messagebox, simpledialog

from .. import config
from ..config import IST
from ..daylog import TS_FMT
from ..storage import ist_now, ist_str
from ..util import hms, hms_label


class EventsMixin:
    # ── Event handlers (called from the Windows watcher thread) ─────────────

    def _on_lock(self, reason="lock"):
        counted = False
        if reason == "lock":
            if self._lock_dt is None:
                self._lock_dt = datetime.now(timezone.utc)        # Win+L lock started
            self._lock_counted = counted = bool(self.prefs.get("count_lock_time", False))
        self._locked = True
        if not counted:                    # "count lock time" on: the running segment just keeps going
            self._stop_seg(reason)
        with self._lock:
            self._away_begin("logoff" if reason == "logoff" else "lock", counted=counted)
            self._log_event(reason, "counted as floor time" if counted else "")
        self._persist()
        self._export_daily_log()
        self.root.after(0, self.apply_theme)

    def _on_unlock(self):
        now = ist_now()
        with self._lock:
            if self._lock_dt is not None:          # keep the older lock_events record too
                unlock_utc = datetime.now(timezone.utc)
                duration   = (unlock_utc - self._lock_dt).total_seconds()
                self._day.setdefault("lock_events", []).append({
                    "lock_start":   self._lock_dt.astimezone(IST).strftime(TS_FMT),
                    "lock_end":     unlock_utc.astimezone(IST).strftime(TS_FMT),
                    "counted":      self._lock_counted,
                    "duration_s":   round(duration, 1),
                    "duration_hms": hms_label(duration),
                })
                self._lock_dt = None
            self._locked = False
            self._lock_counted = False
            self._asleep = False                  # being unlocked implies the PC is awake
            self._away_end("unlock", now)
            self._log_event("unlock", when=now)
            self._mark_active(now, "unlock")
        self._resume_if_allowed()
        self._persist()
        self._export_daily_log()
        self.root.after(0, self.apply_theme)

    def _on_sleep(self):
        self._sleep_dt = datetime.now(timezone.utc)
        self._asleep = True
        self._stop_seg("sleep")
        with self._lock:
            self._away_begin("sleep")
            self._log_event("sleep")
        self._persist()
        self._export_daily_log()
        self.root.after(0, self.apply_theme)

    def _on_wake(self):
        now = ist_now()
        self._asleep = False
        with self._lock:
            if self._sleep_dt is not None:        # keep the older sleep_events record too
                wake_utc  = datetime.now(timezone.utc)
                duration  = (wake_utc - self._sleep_dt).total_seconds()
                self._day.setdefault("sleep_events", []).append({
                    "sleep_start": self._sleep_dt.astimezone(IST).strftime(TS_FMT),
                    "sleep_end":   wake_utc.astimezone(IST).strftime(TS_FMT),
                    "duration_s":  round(duration, 1),
                    "duration_hms": hms_label(duration),
                })
                self._sleep_dt = None
            self._log_event("wake", when=now)
            if not self._locked:                  # lock screen still up -> the away period continues
                self._away_end("wake", now)
                self._mark_active(now, "wake")
        self._resume_if_allowed()
        self._persist()
        self._export_daily_log()
        self.root.after(0, self.apply_theme)

    _shutdown_called = False

    def _shutdown(self, why="shutdown"):
        """
        why = 'shutdown' | 'logoff'  Windows is ending the session (PC goes off)
              'quit' | 'exit'        the HUD itself is closing (PC stays on)
        """
        if self._shutdown_called:
            return
        self._shutdown_called = True
        self._running = False
        now = ist_now()
        os_end = why in ("shutdown", "logoff")
        self._stop_seg(why if os_end else "app_quit")
        with self._lock:
            self._away_end(why, now)              # closes a lock that was still open
            if os_end:
                self._day["last_off_ist"] = ist_str(now)
                self._day["off_since_ist"] = ist_str(now)
                self._day.pop("ended_by", None)
                if why == "shutdown":             # the EOD rule looks at these two
                    self._day["last_stop_why"] = "shutdown"
                    self._day["last_shutdown_ist"] = ist_str(now)
            self._log_event(why, when=now)
            self._clean_exit = True
            self._persist()
        self._export_daily_log(wait=True)

    # ── Background threads ──────────────────────────────────────────────────

    def _hour_loop(self):
        """Wakes exactly at 09:00 IST to begin counting."""
        while self._running:
            n = ist_now()
            if n.hour < config.IST_START_HOUR:
                wake  = n.replace(hour=config.IST_START_HOUR, minute=0, second=5, microsecond=0)
                secs  = (wake - n).total_seconds()
                time.sleep(max(1, secs))
                if self._can_run():
                    self._start_seg()
                    self.root.after(0, self.apply_theme)
            time.sleep(30)

    # ── Manual office entry time ────────────────────────────────────────────

    def _set_manual_entry_time(self):
        self._close_popup()

        answer = simpledialog.askstring(
            "Office Entry Time",
            "Enter the time you arrived at the office\n(24h format, e.g. 09:15):",
            parent=self.root)
        if not answer:
            return
        try:
            now_i = ist_now()
            parts = answer.strip().split(":")
            entered_dt = now_i.replace(
                hour=int(parts[0]), minute=int(parts[1]),
                second=0, microsecond=0)
        except Exception:
            messagebox.showerror("Invalid Time", f"Could not parse '{answer}'. Use HH:MM (24h).")
            return

        if entered_dt > ist_now():
            messagebox.showerror("Invalid Time", "Entry time cannot be in the future.")
            return

        # 1. Stop any current segment
        self._stop_seg("manual_entry_adjustment")

        # 2. Calculate exact time elapsed since entered time
        duration = (ist_now() - entered_dt).total_seconds()

        with self._lock:
            # Set today's elapsed to the backfilled duration
            self._day["elapsed"] = duration

            # Record the backfilled block in segments
            self._day["segments"].append({
                "from": entered_dt.strftime("%Y-%m-%d %H:%M:%S IST"),
                "to":   ist_now().strftime("%Y-%m-%d %H:%M:%S IST"),
                "why":  "manual_entry_backfill",
            })

            # Update day start for daytime stats + the logbook's "logged on" time
            if entered_dt < self._day_start:
                self._day_start = entered_dt
            self._day["first_login_ist"] = entered_dt.strftime(TS_FMT)
            self._day["first_login_src"] = "set manually"
            self._log_event("arrival_set_manually", entered_dt.strftime("%H:%M"))

            # 3. Start a fresh segment from right now so the timer continues ticking forward
            self._seg_start = datetime.now(timezone.utc)
            self._persist()

        self.apply_theme()
        messagebox.showinfo(
            "Entry Time Set",
            f"Office entry time set to: {answer.strip()}\n"
            f"Elapsed floor time now: {hms(self._elapsed())}")
