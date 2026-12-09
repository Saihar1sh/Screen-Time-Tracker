"""The Window Hopper button: top-right corner of the HUD, shown while the pointer is over it."""
import tkinter as tk
import traceback

from ..hopper import launcher
from ..storage import log_error
from ..system import spawn_self


class HopperMixin:

    def _hopper_init(self):
        self._hop_btn = tk.Label(self._timer_row, text="🎮", cursor="hand2", bd=0, padx=3, pady=0,
                                 font=("Segoe UI Emoji", 8))
        self._hop_btn.bind("<ButtonPress-1>", lambda e: "break")
        self._hop_btn.bind("<ButtonRelease-1>", lambda e: (self.toggle_hopper(), "break")[1])
        self._hop_shown, self._hop_on, self._hop_checked = False, False, 0.0

    def toggle_hopper(self):
        """Open the Window Hopper game and its menu, or close it again."""
        try:
            if launcher.toggle(spawn_self):
                self.toast("Window Hopper: arrow keys to play, F10 autopilot", None, 2.6, sfx=None)
            self._hop_checked = 0.0
        except Exception:
            log_error("hopper: " + traceback.format_exc())

    def _hopper_sync(self, P, now):
        """Per frame: show the button while the pointer is over the HUD; light it while the game runs."""
        try:
            x, y = self.root.winfo_pointerxy()
            over = self.root.winfo_containing(x, y)
            want = over is not None and over.winfo_toplevel() is self.root
        except Exception:
            want = False
        if now - self._hop_checked > 1.0:
            self._hop_checked = now
            self._hop_on = launcher.is_running()
        if want:
            bg = self._timer_row.cget("bg")
            self._hop_btn.configure(bg=P["accent"] if self._hop_on else bg, fg=P["fg"])
            if not self._hop_shown:
                self._hop_btn.place(relx=1.0, x=-2, y=1, anchor="ne")
                self._hop_btn.lift()
                self._hop_shown = True
        elif self._hop_shown:
            self._hop_btn.place_forget()
            self._hop_shown = False
