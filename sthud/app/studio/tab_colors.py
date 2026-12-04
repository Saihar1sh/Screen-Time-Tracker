"""Studio tab: Colors."""
import tkinter as tk

from ...settings import DEFAULT_PREFS
from ...storage import save_prefs
from ...themes import BAR_COLORS, THEMES, UI


class ColorsTabMixin:
    # ── Tab: Colors ─────────────────────────────────────────────────────────

    def _tab_colors(self, body):
        cur = self.prefs.get("theme", "green")
        card = self._card(body, "RESET")
        self._btn(card, "↺  Reset ALL colours to default", self.reset_all_colors, fg="#fb923c",
                  font=("Segoe UI", 8, "bold"), pady=4).pack(fill="x")

        card = self._card(body, "THEMES  ·  gradient pairs")
        name = tk.Label(card, text=THEMES.get(cur, THEMES["green"])["name"], fg=UI["accent"],
                        bg=UI["card"], font=("Segoe UI", 8, "bold"))
        name.pack(anchor="w", pady=(0, 3))
        grid = tk.Frame(card, bg=UI["card"])
        grid.pack(fill="x")
        for idx, (key, t) in enumerate(THEMES.items()):
            r, col = divmod(idx, 6)
            sw = self._swatch(grid, t["fg"], t["fg2"], key == cur, lambda k=key: self.set_theme(k),
                              hover=lambda on, n=t["name"]: name.config(
                                  text=n if on else THEMES.get(self.prefs.get("theme", "green"),
                                                               THEMES["green"])["name"]),
                              w=44, h=22)
            sw.grid(row=r, column=col, padx=2, pady=2)

        card = self._card(body, "EFFECTS")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 4))
        for i, (txt, key, d) in enumerate((("🌈 Rainbow", "rainbow", False), ("Glow", "glow", True),
                                           ("Gradient bar", "gradient_bar", True))):
            self._toggle(row, txt, key, d).pack(side="left", expand=True, fill="x", padx=(0 if i == 0 else 2, 0))
        self._slider(card, "Rainbow speed", 0.01, 0.40, 0.01, float(self.prefs.get("rainbow_speed", 0.08)),
                     lambda v: self._set_quiet("rainbow_speed", round(v, 2)), lambda v: f"{v:.2f}")

        card = self._card(body, "PROGRESS BAR COLOR")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x")
        curbar = self.prefs.get("slider_color")
        for col in BAR_COLORS:
            self._swatch(row, col, col, col == curbar, lambda c=col: self.set_slider_color(c),
                         w=20, h=20).pack(side="left", padx=1)

        card = self._card(body, "CUSTOM COLORS")
        P = self._theme_palette()
        pickers = [("Timer", "custom_fg", P["fg"]), ("Accent", "custom_accent", P["fg2"]),
                   ("Backdrop", "custom_bg", P["bg"]), ("Border", "custom_border", P["border"])]
        makers = []
        for label, key, shown in pickers:
            def mk(par, label=label, key=key, shown=shown):
                f = tk.Frame(par, bg=UI["btn"])
                tk.Frame(f, bg=self.prefs.get(key) or shown, width=14, height=14).pack(side="left", padx=(6, 4), pady=4)
                b = tk.Button(f, text=label, command=lambda: self._pick_color(key, f"{label} color"),
                              bg=UI["btn"], fg=UI["text"], bd=0, activebackground=UI["btn_hi"],
                              font=("Segoe UI", 7, "bold"), cursor="hand2", pady=3, anchor="w")
                b.pack(side="left", fill="x", expand=True)
                if self.prefs.get(key):
                    tk.Button(f, text="↺", command=lambda: self._pref(key, None), bg=UI["btn"], fg="#fb923c", bd=0,
                              activebackground=UI["btn_hi"], font=("Segoe UI", 8, "bold"), cursor="hand2",
                              padx=5).pack(side="right")
                return f
            makers.append(mk)
        self._btn_grid(card, makers, 2)
        self._btn(card, "↺  Reset to theme colours", self._reset_custom_colors, fg="#fb923c",
                  font=("Segoe UI", 7, "bold")).pack(fill="x", pady=(5, 0))

    def _set_quiet(self, key, val):
        """Set + save a pref without rebuilding the popup tab (used by sliders)."""
        self.prefs[key] = val
        save_prefs(self.prefs)

    def reset_all_colors(self):
        """Back to factory colours: default theme, no custom background/timer/accent/border/bar, no rainbow."""
        self._snd("theme")
        self.prefs["theme"] = DEFAULT_PREFS["theme"]
        self.prefs["glow"] = DEFAULT_PREFS["glow"]
        self.prefs["gradient_bar"] = DEFAULT_PREFS["gradient_bar"]
        self._reset_custom_colors()

    def _reset_custom_colors(self):
        for k in ("slider_color", "custom_fg", "custom_accent", "custom_bg", "custom_border"):
            self.prefs[k] = None
        self.prefs["rainbow"] = False
        save_prefs(self.prefs)
        self.apply_theme()
        self._render_tab()
