"""Studio tab: FX and sound."""
import tkinter as tk

from ...finales.registry import finale_spec
from ...fx import AMBIENT_MODES, CELEBRATIONS
from ...sound import PACKS
from ...storage import save_prefs
from ...themes import UI


class FxTabMixin:
    # ── Tab: FX & Sound ─────────────────────────────────────────────────────

    def _tab_fx(self, body):
        card = self._card(body, "AMBIENT PARTICLES  ·  drifting over the clock")
        cur = self.prefs.get("ambient", "sparkles")
        self._btn_grid(card, [(lambda par, k=k, n=n, i=i: self._btn(
            par, f"{i} {n}", lambda: self._pref("ambient", k), selected=(k == cur),
            font=("Segoe UI", 7, "bold"), pady=3, padx=1)) for k, n, i in AMBIENT_MODES], 3)

        card = self._card(body, "SCREEN EFFECTS")
        tg = [("Glitch flicker", "glitch", True), ("Click ripple", "ripple", True),
              ("Window shake", "shake", True), ("Banner toasts", "toasts", True)]
        self._btn_grid(card, [(lambda par, t=t: self._toggle(par, t[0], t[1], t[2])) for t in tg], 2)

        card = self._card(body, "TARGET CELEBRATION")
        self._seg(card, [(n, k) for k, n in CELEBRATIONS], self.prefs.get("celebrate_style", "random"),
                  lambda v: self._pref("celebrate_style", v))
        self._toggle(card, "Big themed finale that matches the clock", "finale", True).pack(fill="x", pady=(3, 0))
        self._toggle(card, "Shenron swears: “Go home, bitch!”", "shenron_rude", False).pack(fill="x", pady=(3, 0))
        title = finale_spec(self.finale_scene()).title
        tk.Label(card, text=f"This clock’s finale:  {title}", fg=UI["muted"], bg=UI["card"],
                 font=("Segoe UI", 7)).pack(anchor="w")
        self._btn(card, "🎆  Preview celebration", lambda: self._celebrate(test=True), fg="#fde047",
                  font=("Segoe UI", 7, "bold")).pack(fill="x", pady=(2, 0))

        card = self._card(body, "MILESTONES  ·  25%, 50% and 75% of the target")
        self._toggle(card, "Milestone moments that match the clock", "milestones", True).pack(fill="x")
        self._btn(card, "✨  Preview milestone", lambda: self._play_milestone(2), fg="#fde047",
                  font=("Segoe UI", 7, "bold")).pack(fill="x", pady=(2, 0))

        card = self._card(body, "SOUND FX  ·  synthesised, no files needed")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 4))
        for i, (txt, key, d) in enumerate((("🔊 Sound", "sfx", True), ("UI clicks", "sfx_ui", True),
                                           ("Hour chime", "hour_chime", True))):
            self._toggle(row, txt, key, d).pack(side="left", expand=True, fill="x", padx=(0 if i == 0 else 2, 0))
        self._seg(card, [(n, k) for k, n in PACKS.items()], self.prefs.get("sfx_pack", "anime"), self._set_pack)
        self._slider(card, "Volume", 0.1, 1.0, 0.1, float(self.prefs.get("sfx_volume", 0.6)),
                     self._set_volume, lambda v: f"{int(v * 100)}%")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(3, 0))
        for i, (lbl, nm) in enumerate((("▶ Fanfare", "win"), ("▶ Chime", "hour"), ("▶ Alert", "warn"), ("▶ Sparkle", "theme"))):
            self._btn(row, lbl, lambda n=nm: self._snd(n), font=("Segoe UI", 7, "bold"),
                      pady=2, padx=1).pack(side="left", expand=True, fill="x", padx=(0 if i == 0 else 2, 0))

        card = self._card(body, "REMINDERS  &  AUTOMATION")
        self._toggle(card, "“Almost there!” alert at 90%", "almost_alert", True).pack(fill="x", pady=(0, 3))
        tk.Label(card, text="Eye-rest reminder every…", fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(anchor="w")
        self._seg(card, [("Off", 0), ("20m", 20), ("30m", 30), ("45m", 45), ("60m", 60)],
                  int(self.prefs.get("break_minutes", 0)), self._set_break)
        tk.Label(card, text="Clock style rotation lives in the Clock tab  (AUTO-CHANGE).", fg=UI["muted"], bg=UI["card"],
                 font=("Segoe UI", 6)).pack(anchor="w")

    def _set_pack(self, key):
        self._pref("sfx_pack", key)
        self.snd.pregen()
        self.root.after(250, lambda: self._snd("theme"))

    def _set_volume(self, v):
        self._set_quiet("sfx_volume", round(v, 1))
        job = getattr(self, "_vol_job", None)
        if job:
            try:
                self.root.after_cancel(job)
            except Exception:
                pass
        self._vol_job = self.root.after(350, lambda: (self.snd.pregen(), self.root.after(200, lambda: self._snd("notify"))))

    def _set_break(self, v):
        self.prefs["break_minutes"] = int(v)
        bm = int(v) * 60
        self._last_break = int(self._elapsed() // bm) if bm else 0
        save_prefs(self.prefs)
        self._render_tab()
