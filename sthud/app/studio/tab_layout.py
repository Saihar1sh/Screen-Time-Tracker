"""Studio tab: Layout."""
import tkinter as tk

from ...optional import HAS_TRAY
from ...shapes import SHAPE_GROUPS, SHAPE_ICONS, SHAPE_KEYS, SHAPE_NAMES
from ...storage import save_prefs
from ...themes import TEXTURES, UI


class LayoutTabMixin:
    # ── Tab: Layout ─────────────────────────────────────────────────────────

    def _tab_layout(self, body):
        cur_shape = self.prefs.get("shape", "rect")
        card = self._card(body, f"WINDOW SHAPE  ·  {len(SHAPE_KEYS)} silhouettes")
        tk.Label(card, text=SHAPE_NAMES.get(cur_shape, "Classic"), fg=UI["accent"], bg=UI["card"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 2))
        for gname, keys in SHAPE_GROUPS:
            tk.Label(card, text={"BASIC": "BASIC", "TECH": "COOL  /  TECH", "CUTE": "CUTE", "ANIME": "ANIME"}.get(gname, gname),
                     fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 6, "bold")).pack(anchor="w", pady=(4, 1))
            self._btn_grid(card, [(lambda par, k=k: self._btn(
                par, f"{SHAPE_ICONS[k]} {SHAPE_NAMES[k]}", lambda: self.set_shape(k), selected=(k == cur_shape),
                font=("Segoe UI", 7, "bold"), pady=3, padx=1)) for k in keys], 3)

        card = self._card(body, "SIZE  ·  mouse-wheel on the HUD works too")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 3))
        sc_holder = {}
        for i, (lbl, v) in enumerate((("75%", 0.75), ("100%", 1.0), ("125%", 1.25), ("150%", 1.5), ("200%", 2.0))):
            self._btn(row, lbl, lambda v=v: [self.set_scale(v), sc_holder["sc"].set(v)],
                      font=("Segoe UI", 7), pady=2, padx=1).pack(side="left", expand=True, fill="x",
                                                                 padx=(0 if i == 0 else 2, 0))
        sc_holder["sc"] = self._slider(card, "HUD size", 0.6, 2.0, 0.05, self.prefs["scale"],
                                       self.set_scale, lambda v: f"{int(v * 100)}%")
        self._slider(card, "Transparency", 0.2, 1.0, 0.05, self.prefs["opacity"],
                     self.set_opacity, lambda v: f"{int(v * 100)}%")

        card = self._card(body, "POSITION")
        cur = self.prefs.get("position")
        spots = [("↖ Top-L", "top-left"), ("⬆ Top-C", "top-center"), ("↗ Top-R", "top-right"),
                 ("↙ Bot-L", "bottom-left"), ("⬇ Bot-C", "bottom-center"), ("↘ Bot-R", "bottom-right")]
        self._btn_grid(card, [(lambda par, k=k, l=l: self._btn(par, l, lambda: self._pos_click(k),
                                                               selected=(cur == k), font=("Segoe UI", 7, "bold")))
                              for l, k in spots], 3)

        mons = self._monitors(refresh=True)
        if len(mons) > 1:
            card = self._card(body, f"MONITOR  ·  {len(mons)} screens  ·  drag the HUD across them too")
            curm = self._hud_monitor()
            labels = []
            for i, m in enumerate(mons):
                nm = "Primary" if m.get("primary") else f"Screen {i + 1}"
                labels.append((f"🖥 {nm}  {m['r'] - m['l']}×{m['b'] - m['t']}", i, m is curm))
            self._btn_grid(card, [(lambda par, i=i, l=l, sel=sel: self._btn(
                par, l, lambda: self.set_monitor(i), selected=sel, font=("Segoe UI", 7, "bold"), pady=3, padx=1))
                for l, i, sel in labels], 2)

        card = self._card(body, "SHOW / HIDE")
        toggles = [("Progress bar", "show_slider", True, True), ("Time left", "show_remaining", True, True),
                   ("Percent", "show_percent", True, True), ("Status dot", "show_dot", True, True),
                   ("Hour ticks", "hour_ticks", True, False), ("Pulsing border", "border_pulse", True, False)]
        self._btn_grid(card, [(lambda par, t=t: self._toggle(par, t[0], t[1], t[2], layout=t[3])) for t in toggles], 3)
        if HAS_TRAY and self.tray is not None:
            self._btn(card, "🙈  Hide overlay  (bring it back from the tray icon)", lambda: self.toggle_overlay(False),
                      fg="#fbbf24", font=("Segoe UI", 7, "bold"), pady=3).pack(fill="x", pady=(5, 0))

        card = self._card(body, "BORDER  &  TEXTURE")
        self._seg(card, [(f"{n}px", n) for n in (0, 1, 2, 3, 4)], int(self.prefs.get("border_width", 1)),
                  lambda v: self._pref("border_width", v, geo=True))
        self._seg(card, [(t.title(), t) for t in TEXTURES], self.prefs.get("texture", "none"),
                  lambda v: self._pref("texture", v))

    def _pos_click(self, key):
        self.prefs["position"] = key
        save_prefs(self.prefs)
        self.apply_geometry()
        self._render_tab()
