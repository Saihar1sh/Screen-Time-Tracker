"""Studio tab: Goal."""
import tkinter as tk
from tkinter import messagebox, simpledialog

from ...themes import POP_W, UI
from ...util import hm_label


class GoalTabMixin:
    # ── Tab: Goal ───────────────────────────────────────────────────────────

    def _tab_goal(self, body):
        tm = int(self.prefs.get("target_minutes", 510))
        card = self._card(body, "DAILY TARGET")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 5))
        self._btn(row, "−15m", lambda: self.set_target_minutes(tm - 15), font=("Segoe UI", 8, "bold"),
                  padx=10).pack(side="left")
        tk.Label(row, text=hm_label(tm), fg=UI["accent"], bg=UI["card"],
                 font=("Segoe UI", 15, "bold")).pack(side="left", expand=True)
        self._btn(row, "+15m", lambda: self.set_target_minutes(tm + 15), font=("Segoe UI", 8, "bold"),
                  padx=10).pack(side="right")
        presets = [("4h", 240), ("6h", 360), ("7h", 420), ("8h", 480), ("8.5h", 510), ("9h", 540), ("10h", 600)]
        self._seg(card, [(l, v) for l, v in presets], tm, self.set_target_minutes)
        self._btn(card, "✎  Custom target…", self._ask_target, fg=UI["accent"],
                  font=("Segoe UI", 7, "bold")).pack(fill="x", pady=(2, 0))

        card = self._card(body, "CELEBRATION")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 4))
        self._toggle(row, "Celebrate at target", "celebrate", True).pack(side="left", expand=True, fill="x")
        self._btn(card, "🎉  Preview celebration  (style: FX tab)", lambda: self._celebrate(test=True), fg="#fde047",
                  font=("Segoe UI", 7, "bold")).pack(fill="x")

        card = self._card(body, "LOCK SCREEN  ·  Win+L")
        self._toggle(card, "Count lock-screen time as floor time", "count_lock_time", False).pack(fill="x", pady=(0, 3))
        tk.Label(card, text="Off: the timer pauses while the PC is locked.\n"
                            "On: it keeps counting through the lock (every lock is still logged).\n"
                            "A day marked as leave / holiday / weekend always takes priority.",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), justify="left",
                 wraplength=POP_W - 70).pack(anchor="w")

        card = self._card(body, "IDLE FADE")
        self._toggle(card, "Dim the HUD until I hover it", "idle_fade", False).pack(fill="x", pady=(0, 3))
        self._slider(card, "Idle transparency", 0.05, 0.9, 0.05, float(self.prefs.get("idle_opacity", 0.30)),
                     lambda v: self._set_quiet("idle_opacity", round(v, 2)), lambda v: f"{int(v * 100)}%")

        card = self._card(body, "TIPS")
        tk.Label(card, text="Drag to move (snaps to edges)  ·  Wheel to resize\n"
                            "Middle-click / Ctrl+wheel to cycle clock styles  ·  Double-click to cheer\n"
                            "Right-click for this panel",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), justify="left",
                 wraplength=POP_W - 70).pack(anchor="w")

    def _ask_target(self):
        pops = [w for w in (self.popup, self.root) if w is not None]
        self._no_top = True
        try:
            for w in pops:
                w.attributes("-topmost", False)
            ans = simpledialog.askstring("Daily target", "Target as H:MM (e.g. 8:30) or decimal hours (e.g. 7.5):",
                                         parent=self.popup or self.root)
        finally:
            self._no_top = False
            for w in pops:
                try:
                    w.attributes("-topmost", True)
                except tk.TclError:
                    pass
        if not ans:
            return
        try:
            ans = ans.strip()
            if ":" in ans:
                hh, mm = ans.split(":")[:2]
                minutes = int(hh) * 60 + int(mm)
            else:
                v = float(ans)
                minutes = int(round(v * 60)) if v <= 24 else int(round(v))
            self.set_target_minutes(minutes)
        except Exception:
            messagebox.showerror("Invalid target", f"Could not parse '{ans}'. Try 8:30 or 7.5.")
