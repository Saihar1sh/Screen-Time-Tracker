"""HUD Studio: reusable widgets."""
import time
import tkinter as tk

from ...themes import UI
from ...util import lerp_color
from ...widgets import SlimSlider


class StudioWidgetsMixin:
    # ── HUD Studio: reusable widgets ────────────────────────────────────────

    TABS = [("clock", "🕒 Clock"), ("colors", "🎨 Color"), ("layout", "📐 Layout"),
            ("fx", "✨ FX"), ("goal", "🎯 Goal"), ("days", "📅 Days"), ("stats", "📊 Stats"),
            ("logs", "📋 Log"), ("app", "⚙ App")]

    def _btn(self, parent, text, cmd, selected=False, fg=None, font=None, pady=3, padx=6):
        bg  = UI["accent"] if selected else UI["btn"]
        fgc = "#06121f" if selected else (fg or UI["text"])
        def _go(cmd=cmd):
            self._snd("click")
            cmd()
        b = tk.Button(parent, text=text, command=_go, bg=bg, fg=fgc, bd=0, relief="flat",
                      activebackground=UI["btn_hi"], activeforeground=fgc, cursor="hand2",
                      font=font or ("Segoe UI", 8), pady=pady, padx=padx)
        if not selected:
            b.bind("<Enter>", lambda e, b=b: b.config(bg=UI["btn_hi"]))
            b.bind("<Leave>", lambda e, b=b: b.config(bg=UI["btn"]))
        return b

    def _card(self, parent, title=None):
        f = tk.Frame(parent, bg=UI["card"], padx=10, pady=7)
        f.pack(fill="x", pady=(0, 7))
        if title:
            tk.Label(f, text=title, fg=UI["muted"], bg=UI["card"],
                     font=("Segoe UI", 7, "bold")).pack(anchor="w", pady=(0, 4))
        return f

    def _btn_grid(self, parent, makers, cols):
        grid = tk.Frame(parent, bg=UI["card"])
        grid.pack(fill="x")
        for i in range(cols):
            grid.columnconfigure(i, weight=1, uniform="g")
        for idx, mk in enumerate(makers):
            r, col = divmod(idx, cols)
            mk(grid).grid(row=r, column=col, sticky="nsew", padx=1, pady=1)
        return grid

    def _seg(self, parent, options, current, cmd):
        row = tk.Frame(parent, bg=UI["card"])
        row.pack(fill="x", pady=(0, 3))
        for i, (label, val) in enumerate(options):
            self._btn(row, label, lambda v=val: cmd(v), selected=(val == current),
                      font=("Segoe UI", 7, "bold")).pack(side="left", expand=True, fill="x",
                                                         padx=(0 if i == 0 else 2, 0))

    def _toggle(self, parent, text, key, default=True, geo=False, layout=False):
        on = bool(self.prefs.get(key, default))
        return self._btn(parent, ("●  " if on else "○  ") + text,
                         lambda: self._pref(key, not on, geo=geo, layout=layout),
                         selected=on, font=("Segoe UI", 7, "bold"))

    def _toggle_cb(self, parent, text, on, cmd):
        """Like _toggle, but calls cmd(new_value) instead of storing a pref directly."""
        on = bool(on)
        return self._btn(parent, ("●  " if on else "○  ") + text, lambda: cmd(not on),
                         selected=on, font=("Segoe UI", 7, "bold"))

    def _slider(self, parent, label, lo, hi, res, value, cmd, fmt):
        row = tk.Frame(parent, bg=UI["card"])
        row.pack(fill="x")
        tk.Label(row, text=label, fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(side="left")
        val = tk.Label(row, text=fmt(value), fg=UI["accent"], bg=UI["card"], font=("Segoe UI", 7, "bold"))
        val.pack(side="right")
        sc = SlimSlider(parent, lo, hi, res, value,
                        lambda v: (cmd(float(v)), val.config(text=fmt(float(v)))),
                        bg=UI["card"], track=UI["panel"], fill=UI["accent"])
        sc.pack(fill="x", pady=(0, 3))
        return sc

    def _swatch(self, parent, c1, c2, selected, cmd, hover=None, w=38, h=22):
        cv = tk.Canvas(parent, width=w, height=h, bg=UI["card"], highlightthickness=0, bd=0, cursor="hand2")
        n = 8
        for i in range(n):
            cv.create_rectangle(i * w / n, 0, (i + 1) * w / n + 1, h,
                                fill=lerp_color(c1, c2, i / (n - 1)), outline="")
        if selected:
            cv.create_rectangle(1, 1, w - 1, h - 1, outline="#ffffff", width=2)
        cv.bind("<Button-1>", lambda e: cmd())
        if hover:
            cv.bind("<Enter>", lambda e: hover(True))
            cv.bind("<Leave>", lambda e: hover(False))
        return cv

    def _theme_palette(self):
        """Palette in its 'running' state, used by the Stats charts."""
        return self._palette({"active": True, "waiting": False, "met": False, "now": time.time()})
