"""Studio tab: Days off."""
import calendar
import tkinter as tk

from ...storage import DAY_TYPES, day_type, ist_now, today_key
from ...themes import POP_W, UI


class DaysTabMixin:
    # ── Tab: Days off ───────────────────────────────────────────────────────

    def _tab_days(self, body):
        now  = ist_now()
        tkey = today_key()

        y, m = self._cal_ym or (now.year, now.month)
        card = self._card(body, "CALENDAR  ·  pick a mark, then tap days")
        self._seg(card, [("Leave", "leave"), ("Holiday", "holiday"), ("Weekend", "weekend"), ("Clear", "clear")],
                  self._day_brush, self._set_brush)

        nav = tk.Frame(card, bg=UI["card"])
        nav.pack(fill="x", pady=(2, 3))
        self._btn(nav, "◀", lambda: self._cal_nav(-1), font=("Segoe UI", 8, "bold"), padx=10).pack(side="left")
        tk.Label(nav, text=f"{calendar.month_name[m]} {y}", fg=UI["text"], bg=UI["card"],
                 font=("Segoe UI", 9, "bold")).pack(side="left", expand=True)
        self._btn(nav, "▶", lambda: self._cal_nav(1), font=("Segoe UI", 8, "bold"), padx=10).pack(side="right")

        grid = tk.Frame(card, bg=UI["card"])
        grid.pack(fill="x")
        for c in range(7):
            grid.columnconfigure(c, weight=1, uniform="cal")
        for c, lab in enumerate("MTWTFSS"):
            tk.Label(grid, text=lab, fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7, "bold")).grid(row=0, column=c)
        for r, week in enumerate(calendar.monthcalendar(y, m), start=1):
            for c, d in enumerate(week):
                if not d:
                    continue
                key = f"{y}-{m:02d}-{d:02d}"
                t   = day_type(key)
                btn = tk.Button(grid, text=str(d), command=lambda k=key: self._cal_click(k),
                                bg=DAY_TYPES[t][2] if t else UI["btn"], fg="#0b1120" if t else UI["text"],
                                activebackground=UI["btn_hi"], bd=0, relief="flat", cursor="hand2",
                                font=("Segoe UI", 8, "bold"), pady=3,
                                highlightthickness=2 if key == tkey else 0,
                                highlightbackground="#ffffff", highlightcolor="#ffffff")
                btn.grid(row=r, column=c, sticky="nsew", padx=1, pady=1)
                btn.bind("<Button-3>", lambda e, k=key: self._cal_menu(e, k))      # right-click menu

        counts = self._month_off_counts(y, m)
        lg = tk.Frame(card, bg=UI["card"])
        lg.pack(fill="x", pady=(5, 0))
        for t, (lab, _short, col) in DAY_TYPES.items():
            tk.Label(lg, text="■", fg=col, bg=UI["card"], font=("Segoe UI", 8)).pack(side="left")
            tk.Label(lg, text=f"{lab} {counts[t]}   ", fg=UI["muted"], bg=UI["card"],
                     font=("Segoe UI", 7)).pack(side="left")
        tk.Label(card, text="Right-click a day for a quick menu  ·  tap a marked day again to un-mark it",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), wraplength=POP_W - 70,
                 justify="left").pack(anchor="w", pady=(4, 0))

        card = self._card(body)
        self._toggle_cb(card, "Treat every Saturday & Sunday as a weekend", self.prefs.get("auto_weekend", False),
                        self._set_auto_weekend).pack(fill="x")
