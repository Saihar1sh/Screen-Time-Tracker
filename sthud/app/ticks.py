"""Pause, main ticks and quitting."""
import math
import os
import random
import time
import tkinter as tk
import traceback

from .. import config
from ..config import HEARTBEAT_S, LOG_EXPORT_S
from ..milestones import milestone_stage
from ..storage import DAY_TYPES, log_error
from ..system import RESTART_SIGNAL
from ..themes import PAUSED_FG
from ..util import hm_label, hms_label, lerp_color


class TicksMixin:
    # ── Pause toggle (also keeps the popup button in sync) ──────────────────

    def _toggle_pause(self, popup=None):
        if self._active():
            self._man_pause = True
            self._log_event("manual_pause")
            self._stop_seg("manual_pause")
            self._snd("pause")
        else:
            self._snd("resume")
            self._man_pause = False
            self._log_event("manual_resume")
            self._resume_if_allowed()
        self.apply_theme()
        if popup and popup.winfo_exists() and hasattr(self, "_btn_pause") and self._btn_pause.winfo_exists():
            self._btn_pause.config(
                text="⏸ Pause Timer" if self._active() else "▶ Resume Timer",
                bg="#0284c7" if not self._active() else "#334155")

    # ── Main UI ticks ───────────────────────────────────────────────────────

    def _check_target(self):
        S = self._state()
        if S["met"] and not self._celebrated:
            self._celebrated = True
            if self.prefs.get("celebrate", True):
                self._celebrate()
            if self._overlay_hidden:
                self._tray_notify("Daily target reached", f"You have logged {hm_label(config.TARGET_SECONDS // 60)} today. Well done!")
            self.apply_theme()
        elif not S["met"]:
            self._celebrated = False
            self._finale_pending = False
        self._play_pending_finale()
        if S["waiting"] or not S["active"]:
            return
        el, p = S["el"], self.prefs
        stage, played = milestone_stage(el / config.TARGET_SECONDS), False
        if stage < self._milestone:
            self._milestone = stage
        elif stage > self._milestone and not self._locked:      # locked but counting: wait until someone is back
            self._milestone = stage
            if p.get("milestones", True) and not S["off"] and not S["met"] and not self._overlay_hidden:
                self._play_milestone(stage)
                played = True
        hr = int(el // 3600)
        if hr > self._last_hour:
            self._last_hour = hr
            if p.get("hour_chime", True) and not played:        # one banner at a time
                self._mini_burst()
                self._snd("hour")
                self.toast(f"{hr}h logged!  Ganbatte!", None, 1.9, sfx=None)
        elif hr < self._last_hour:
            self._last_hour = hr
        if p.get("almost_alert", True) and not self._warned and not S["off"] and 0.9 <= el / config.TARGET_SECONDS < 1.0:
            self._warned = True
            self.toast(f"Almost there!  {hms_label(config.TARGET_SECONDS - el)} left", "#ff9d00", 2.6, sfx="warn")
        elif el / config.TARGET_SECONDS < 0.9:
            self._warned = False
        bm = int(p.get("break_minutes", 0)) * 60
        if bm:
            idx = int(el // bm)
            if idx > self._last_break:
                self._last_break = idx
                if not (hr > 0 and el % 3600 < 60):             # don't stack with the hour banner
                    self.toast("Rest your eyes  ·  look away 20s", "#5cc8ff", 3.0, sfx="notify")
            elif idx < self._last_break:
                self._last_break = idx

    def _tick(self):
        if not self._running:
            return
        try:
            if RESTART_SIGNAL.exists():      # a newer launch asked us to save and exit
                try:
                    RESTART_SIGNAL.unlink()
                except Exception:
                    pass
                self._quit()
                return
            self._roll_day_if_needed()
            now_t = time.time()
            if now_t - self._last_ckpt >= HEARTBEAT_S:
                self._last_ckpt = now_t
                self._persist(export=False)           # cheap crash-safe heartbeat
            if now_t - self._last_export_t >= LOG_EXPORT_S:
                self._persist()                       # also refreshes the month folder
                self._export_daily_log()
            self._check_target()
            ac = int(self.prefs.get("auto_cycle_min", 0))
            if ac and time.time() - self._last_cycle > ac * 60 and self.popup is None:
                self.next_clock_style(random.randint(1, max(1, len(self._cycle_pool()) - 1)), quiet=False)
        except Exception:
            log_error("tick:\n" + traceback.format_exc())
        self.root.after(1000, self._tick)

    def _update_chrome(self):
        """Per-frame touch-ups: pulsing border, status dot, idle fade."""
        S = self._state()
        P = self._palette(S)
        bcol = self._border_color(P, S)
        if self._last.get("border") != bcol:
            self.root.configure(bg=bcol)
            self._last["border"] = bcol

        if S["waiting"]:
            dot = DAY_TYPES[S["off"]][2] if S.get("off") else "#f59e0b"
        elif S["active"]:
            dot = lerp_color(P["bg"], P["accent"], 0.55 + 0.45 * (0.5 + 0.5 * math.sin(S["now"] * 3)))
        else:
            dot = PAUSED_FG
        if self._last.get("dot") != dot:
            self.status_dot.config(fg=dot)
            self._last["dot"] = dot

        target = float(self.prefs.get("opacity", 0.92))
        if self.prefs.get("idle_fade") and self.popup is None:
            px, py = self.root.winfo_pointerxy()
            x0, y0 = self.root.winfo_rootx(), self.root.winfo_rooty()
            inside = x0 <= px <= x0 + self.root.winfo_width() and y0 <= py <= y0 + self.root.winfo_height()
            if not inside:
                target = min(target, float(self.prefs.get("idle_opacity", 0.30)))
        if abs(self._alpha_cur - target) > 0.004:
            self._alpha_cur += (target - self._alpha_cur) * 0.25
            if abs(self._alpha_cur - target) < 0.01:
                self._alpha_cur = target
            try:
                self.root.attributes("-alpha", self._alpha_cur)
            except tk.TclError:
                pass

    def _anim_tick(self):
        """Fast loop: redraws the clock artwork, bar shimmer and chrome (~15 fps)."""
        if not self._running:
            return
        if self._overlay_hidden:                       # nothing is visible: idle at 2 fps
            self.root.after(500, self._anim_tick)
            return
        try:
            self._apply_shake()
            self._render_style()
            now = time.time()
            if now - self._last_bar_t > 0.10:
                self._last_bar_t = now
                self._draw_progress_bar()
            self._update_chrome()
            if now - getattr(self, "_last_top", 0) > 0.4:
                self._last_top = now
                self._keep_on_top()
        except tk.TclError:
            pass
        except Exception:
            log_error("anim_tick:\n" + traceback.format_exc())
        self.root.after(int(1000 / max(3, int(self.prefs.get("anim_fps", 15) or 15))), self._anim_tick)

    # ── Misc ────────────────────────────────────────────────────────────────

    def _on_tk_error(self, exc, val, tb):
        log_error("".join(traceback.format_exception(exc, val, tb)))

    def _quit(self, then=None):
        self._shutdown("quit")        # a manual quit / restart: next launch resumes, never resets
        if then is not None:          # e.g. import data / start the new version, after the state is saved
            try:
                then()
            except Exception:
                log_error("quit hook:\n" + traceback.format_exc())
        try:
            if self.tray:
                self.tray.stop()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)

    def run(self):
        self.root.mainloop()
