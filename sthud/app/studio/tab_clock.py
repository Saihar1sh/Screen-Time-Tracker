"""Studio tab: Clock."""
import tkinter as tk
import traceback
from bisect import bisect_right as _bisect_right

from ...clocks.hqdata import HQ_TEAMS
from ...clocks.registry import ANIME_KEYS, CLASSIC_KEYS, CLOCK_STYLES, STYLE_CAT, STYLE_CATS, STYLE_DESC
from ...storage import log_error
from ...themes import FONTS, FONT_LABELS, POP_W, UI
from ...voyage import ROUTE, valid_voyage


class ClockTabMixin:
    # ── Tab: Clock ──────────────────────────────────────────────────────────

    def _tab_clock(self, body):
        cur = self.prefs.get("clock_style", "digital")
        if cur not in CLOCK_STYLES:
            cur = "digital"
        favs = self._favs()
        cat = self.prefs.get("style_cat", "all")
        if cat not in dict(STYLE_CATS):
            cat = "all"
        cat_names = dict(STYLE_CATS)

        # ── now showing ──
        m = CLOCK_STYLES[cur]
        card = self._card(body, "NOW SHOWING")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x")
        self._btn(row, "◀", lambda: self.next_clock_style(-1), font=("Segoe UI", 10, "bold"),
                  pady=8, padx=11).pack(side="left")
        self._btn(row, "▶", lambda: self.next_clock_style(1), font=("Segoe UI", 10, "bold"),
                  pady=8, padx=11).pack(side="right")
        mid = tk.Frame(row, bg=UI["card"])
        mid.pack(side="left", expand=True, fill="x", padx=6)
        tk.Label(mid, text=f"{m['icon']}  {m['name']}" + ("   ★" if cur in favs else ""), fg=UI["text"], bg=UI["card"],
                 font=("Segoe UI", 11, "bold")).pack()
        tk.Label(mid, text=STYLE_DESC.get(cur, ""), fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7),
                 wraplength=POP_W - 150, justify="center").pack()
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(6, 0))
        self._btn(row, ("★ Remove favourite" if cur in favs else "☆ Add to favourites"), lambda: self._toggle_fav(cur),
                  fg="#fde047", font=("Segoe UI", 7, "bold"), pady=3).pack(side="left", expand=True, fill="x", padx=(0, 2))
        self._btn(row, "🎲 Random style", self.random_clock_style, fg="#f0abfc",
                  font=("Segoe UI", 7, "bold"), pady=3).pack(side="right", expand=True, fill="x", padx=(2, 0))
        if cur == "voyage":
            self._voyage_card(body)
        if cur == "hqmatch":
            self._hqmatch_card(body)

        # ── the catalogue ──
        card = self._card(body, f"STYLES  ·  {len(CLOCK_STYLES)}")
        chips = []
        for k, label in STYLE_CATS:
            n = (len(CLOCK_STYLES) if k == "all" else len(favs) if k == "fav"
                 else sum(1 for sk in CLOCK_STYLES if STYLE_CAT.get(sk) == k))
            chips.append(lambda par, k=k, label=label, n=n: self._btn(
                par, f"{label} {n}", lambda: self._pref("style_cat", k), selected=(k == cat),
                font=("Segoe UI", 7, "bold"), pady=3, padx=1))
        self._btn_grid(card, chips, 4)
        if cat == "all":
            keys = ANIME_KEYS + CLASSIC_KEYS
        elif cat == "fav":
            keys = favs
        else:
            keys = [k for k in ANIME_KEYS + CLASSIC_KEYS if STYLE_CAT.get(k) == cat]
        if cat == "fav" and not favs:
            tk.Label(card, text="No favourites yet.  Press ☆ above, or right-click any style.", fg=UI["muted"],
                     bg=UI["card"], font=("Segoe UI", 7)).pack(pady=8)
        else:
            tk.Frame(card, bg=UI["card"], height=3).pack()

            def style_btn(k):
                mm = CLOCK_STYLES[k]

                def mk(par):
                    b = self._btn(par, f"{mm['icon']} {mm['name']}" + (" ★" if k in favs else ""),
                                  lambda: self.set_clock_style(k), selected=(k == cur),
                                  font=("Segoe UI", 7, "bold"), pady=4, padx=1)
                    b.bind("<Button-3>", lambda e, k=k: (self._toggle_fav(k), "break")[1])
                    return b
                return mk
            self._btn_grid(card, [style_btn(k) for k in keys], 3)
            tk.Label(card, text="Right-click a style to add / remove it from your favourites.", fg=UI["muted"],
                     bg=UI["card"], font=("Segoe UI", 6)).pack(anchor="w", pady=(4, 0))

        # ── automatic changes ──
        card = self._card(body, "AUTO-CHANGE")
        tk.Label(card, text="Rotate the clock style every…", fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(anchor="w")
        self._seg(card, [("Off", 0), ("5m", 5), ("10m", 10), ("30m", 30), ("60m", 60)],
                  int(self.prefs.get("auto_cycle_min", 0)), lambda v: self._pref("auto_cycle_min", v))
        self._toggle(card, "Only rotate through my ★ favourites (needs 2+)", "cycle_favs_only", False).pack(fill="x", pady=(0, 4))
        tk.Label(card, text="A new style each day (picked at your first login)…", fg=UI["muted"], bg=UI["card"],
                 font=("Segoe UI", 7)).pack(anchor="w")
        self._seg(card, [("Off", "off"), ("🎲 Random", "random"), ("★ From favourites", "favs")],
                  self.prefs.get("daily_style", "off"), lambda v: self._pref("daily_style", v))

        # ── look of the text ──
        card = self._card(body, "FONT")
        curf = self.prefs.get("font", "Consolas")
        makers = [
            (lambda par, f=fam: self._btn(par, FONT_LABELS.get(f, f),
                                          lambda: self._pref("font", f), selected=(f == curf),
                                          font=(f, 8, "bold"), pady=2, padx=1))
            for fam in FONTS
        ]
        self._btn_grid(card, makers, 4)

        card = self._card(body, "TIME DISPLAY")
        self._seg(card, [("⬆ Count up", "elapsed"), ("⬇ Count down", "remaining")],
                  self.prefs.get("display_mode", "elapsed"), lambda v: self._pref("display_mode", v))
        self._seg(card, [("HH:MM:SS", "hms"), ("HH:MM", "hm"), ("4h 55m", "label")],
                  self.prefs.get("time_format", "hms"), lambda v: self._pref("time_format", v))
        tk.Label(card, text="Line under the time (styles with a caption)", fg=UI["muted"], bg=UI["card"],
                 font=("Segoe UI", 7)).pack(anchor="w")
        self._seg(card, [("Done ~18:12", "eta"), ("55% of goal", "of"), ("3h 49m left", "left")],
                  self.prefs.get("caption_mode", "eta"), lambda v: self._pref("caption_mode", v))

        # ── motion ──
        card = self._card(body, "ANIMATION")
        self._seg(card, [("Smooth · 15 fps", 15), ("Balanced · 10", 10), ("Eco · 5", 5)],
                  int(self.prefs.get("anim_fps", 15)), lambda v: self._pref("anim_fps", v))
        tk.Label(card, text="Lower = less CPU / battery. The clock keeps exact time either way.", fg=UI["muted"],
                 bg=UI["card"], font=("Segoe UI", 6)).pack(anchor="w")

    def _voyage_card(self, body):
        card = self._card(body, "TODAY'S VOYAGE  ·  One Piece canon route")
        v = self._day.get("voyage")
        if valid_voyage(v):
            stops = [ROUTE[i][0] for i in range(v["start"], v["dest"] + 1)]
            tk.Label(card, text="  →  ".join(stops), fg=UI["accent"], bg=UI["card"],
                     font=("Segoe UI", 8, "bold"), wraplength=POP_W - 70, justify="left").pack(anchor="w")
            tk.Label(card, text="Picked at your first login; the ship docks when the day target is reached.",
                     fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), wraplength=POP_W - 70,
                     justify="left").pack(anchor="w", pady=(2, 4))
        self._btn(card, "🎲  Re-roll today's voyage", self.reroll_voyage, fg="#fde047",
                  font=("Segoe UI", 7, "bold")).pack(fill="x")

    def _hqmatch_card(self, body):
        card = self._card(body, "TODAY'S MATCH  ·  Haikyuu")
        try:
            M, scr = self._hq_data()
            S = self._state()
            tgt = scr["total"] if S["met"] else _bisect_right(scr["thr"], max(0.0, min(1.0, S["pct"])) + 1e-9)
            sa, sb, pa, pb, _, _ = scr["states"][tgt]
            A, B = HQ_TEAMS[M["a"]], HQ_TEAMS[M["b"]]
            tk.Label(card, text=f"{A['name']}  vs  {B['name']}", fg=UI["accent"], bg=UI["card"],
                     font=("Segoe UI", 9, "bold")).pack(anchor="w")
            tk.Label(card, text=f"{M['tour']} · {M['round']}", fg=UI["text"], bg=UI["card"],
                     font=("Segoe UI", 8)).pack(anchor="w")
            res = (f"Final: {(A, B)[M['winner']]['name']} win {max(sa, sb)}-{min(sa, sb)}" if tgt >= scr["total"]
                   else f"Now: sets {sa}-{sb}  ·  points {pa}-{pb}   ({tgt} of {scr['total']} points)")
            tk.Label(card, text=res, fg=UI["text"], bg=UI["card"], font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(3, 0))
            tk.Label(card, text="A new pair of teams, tournament and winner is drawn every day. The last point is "
                     "scored when your day target is reached - who wins stays a surprise until then.",
                     fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), wraplength=POP_W - 70,
                     justify="left").pack(anchor="w", pady=(2, 4))
        except Exception:
            log_error("hqmatch_card:\n" + traceback.format_exc())
        self._btn(card, "🎲  Re-draw today's match", self.reroll_hq_match, fg="#fde047",
                  font=("Segoe UI", 7, "bold")).pack(fill="x")

    def reroll_voyage(self):
        with self._lock:
            self._ensure_voyage(force=True)
            self._anim_state.pop("logpose", None)
            self._log_event("voyage_reroll")
            self._persist()
        self._render_tab()
