"""Studio tab: Stats."""
import json
import os
import tkinter as tk
import traceback
from datetime import datetime, timedelta

from ... import config
from ...config import LOG_DIR
from ...storage import DAY_TYPES, _DAYS_OFF, day_type, ist_now, log_error, month_name, today_key
from ...themes import TARGET_MET_FG, UI
from ...util import hm_label, hms, lerp_color, power_level, rank_for


class StatsTabMixin:
    # ── Tab: Stats ──────────────────────────────────────────────────────────

    def _day_seconds(self, d):
        key = d.strftime("%Y-%m-%d")
        if key == self._key:
            return self._elapsed()
        ent = self._data.get(key)
        if ent is None:
            ym = (d.year, d.month)
            arch = self._arch_cache.get(ym)
            if arch is None:
                path = LOG_DIR / f"{month_name(*ym)}.json"
                try:
                    arch = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
                except Exception:
                    arch = {}
                self._arch_cache[ym] = arch
            ent = arch.get(key)
        return float(ent.get("elapsed", 0)) if isinstance(ent, dict) else 0.0

    def _all_days(self):
        """{date_key: elapsed_seconds} across live data + every monthly archive."""
        out = {}
        for f in LOG_DIR.glob("*.json"):
            if f.name in ("session_data.json", "days_off.json"):
                continue
            try:
                for k, v in json.loads(f.read_text(encoding="utf-8")).items():
                    if isinstance(v, dict):
                        out[k] = max(out.get(k, 0.0), float(v.get("elapsed", 0)))
            except Exception:
                pass
        for k, v in self._data.items():
            if isinstance(v, dict):
                out[k] = max(out.get(k, 0.0), float(v.get("elapsed", 0)))
        out[self._key] = self._elapsed()
        return out

    def _streak(self, days):
        today, n = ist_now().date(), 0
        for i in range(0, 400):
            d = today - timedelta(days=i)
            v = days.get(d.strftime("%Y-%m-%d"), 0.0)
            if v >= config.TARGET_SECONDS:
                n += 1
            elif i == 0:
                continue                                    # today not finished yet: don't break
            elif day_type(d.strftime("%Y-%m-%d")) is not None:
                continue                                    # leave / holiday / weekend never break it
            elif d.weekday() >= 5 and v < 60:
                continue                                    # weekends off don't break it
            else:
                break
        return n

    def _export_csv(self):
        try:
            days = self._all_days()
            out = LOG_DIR / f"export_{ist_now().strftime('%Y%m%d_%H%M')}.csv"
            lines = ["date,weekday,day_type,elapsed_seconds,elapsed_hms,target_hit"]
            marked = {k for k, t in _DAYS_OFF.items() if t in DAY_TYPES}
            for k in sorted(set(days) | marked):
                v = days.get(k, 0.0)
                try:
                    wd = datetime.strptime(k, "%Y-%m-%d").strftime("%a")
                except ValueError:
                    wd = ""
                dt = day_type(k)
                hit = "yes" if (dt is None and v >= config.TARGET_SECONDS) else ("off" if dt else "no")
                lines.append(f"{k},{wd},{DAY_TYPES[dt][0].lower() if dt else 'working'},{int(v)},{hms(v)},{hit}")
            out.write_text("\n".join(lines) + "\n", encoding="utf-8")
            self.toast("CSV exported!", "#22c55e", 2.2, sfx="notify")
            try:
                os.startfile(str(LOG_DIR))
            except Exception:
                pass
        except Exception:
            log_error("export_csv:\n" + traceback.format_exc())
            self._snd("error")

    def _tab_stats(self, body):
        self._arch_cache.clear()
        el  = self._elapsed()
        rem = max(config.TARGET_SECONDS - el, 0)
        pct = int(min(el / config.TARGET_SECONDS, 1.0) * 100)
        day_on = max(0, (ist_now() - self._day_start).total_seconds())
        try:
            _ts = self._today_summary()
            lock_s, lock_n = _ts["locked_s"], _ts["lock_count"]
            logon_txt = _ts["first_login"].strftime("%H:%M") if _ts["first_login"] else "--:--"
        except Exception:
            log_error("stats summary:\n" + traceback.format_exc())
            lock_s, lock_n, logon_txt = 0, 0, "--:--"

        card = self._card(body, "TODAY")
        grid = tk.Frame(card, bg=UI["card"])
        grid.pack(fill="x")
        items = [("Floor time", hms(el), f"({pct}%)", UI["good"]),
                 ("Remaining", hms(rem), "left", UI["warn"]),
                 ("PC on", hms(day_on), f"since {logon_txt}", UI["muted"]),
                 ("Locked / away", hms(lock_s),
                  f"({lock_n}x · counted)" if self.prefs.get("count_lock_time") else f"({lock_n}x)", UI["muted"])]
        for i in range(2):
            grid.columnconfigure(i, weight=1, uniform="s")
        for idx, (label, val, sub, col) in enumerate(items):
            r, c = divmod(idx, 2)
            cell = tk.Frame(grid, bg=UI["card"])
            cell.grid(row=r, column=c, sticky="w", pady=2)
            tk.Label(cell, text=label, fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(anchor="w")
            vf = tk.Frame(cell, bg=UI["card"])
            vf.pack(anchor="w")
            tk.Label(vf, text=val, fg=col, bg=UI["card"], font=("Consolas", 10, "bold")).pack(side="left")
            tk.Label(vf, text=f" {sub}", fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 6)).pack(side="left")

        tdt = day_type(today_key())
        if tdt:
            tk.Label(card, text=f"●  Today is marked as {DAY_TYPES[tdt][0].lower()} (day off)", fg=DAY_TYPES[tdt][2],
                     bg=UI["card"], font=("Segoe UI", 7, "bold")).pack(anchor="w", pady=(4, 0))

        # rank / streak / power
        days_all = self._all_days()
        pctf = min(el / config.TARGET_SECONDS, 1.0)
        card = self._card(body, "ANIME RANK  ·  gamified")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x")
        P0 = self._theme_palette()
        rk = rank_for(pctf)
        rcv = tk.Canvas(row, width=54, height=54, bg=UI["card"], highlightthickness=0, bd=0)
        rcv.pack(side="left", padx=(0, 8))
        rcol = TARGET_MET_FG if rk in ("S", "SS") else P0["fg"]
        rcv.create_oval(3, 3, 51, 51, outline=lerp_color(UI["card"], rcol, 0.35), width=5)
        rcv.create_arc(3, 3, 51, 51, start=90, extent=-359.9 * pctf, style="arc", outline=rcol, width=5)
        rcv.create_text(27, 28, text=rk, fill=rcol, font=("Segoe UI", 15 if len(rk) == 1 else 12, "bold"))
        col2 = tk.Frame(row, bg=UI["card"])
        col2.pack(side="left", fill="x", expand=True)
        pl = power_level(el, config.TARGET_SECONDS)
        tk.Label(col2, text="POWER OVER 9000!" if pl > 9000 else f"Power level  {pl:,}",
                 fg=TARGET_MET_FG if pl >= 9000 else UI["text"], bg=UI["card"], font=("Segoe UI", 9, "bold")).pack(anchor="w")
        st = self._streak(days_all)
        tk.Label(col2, text=f"🔥 Streak: {st} day{'s' if st != 1 else ''}   ·   ⏱ Lifetime: {sum(days_all.values()) / 3600:.0f}h",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(anchor="w")

        # 7-day chart
        card = self._card(body, "LAST 7 DAYS")
        today = ist_now().date()
        days = [today - timedelta(days=i) for i in range(6, -1, -1)]
        vals = [self._day_seconds(d) for d in days]
        W, H, base, top = 302, 104, 84, 20
        cv = tk.Canvas(card, width=W, height=H, bg=UI["card"], highlightthickness=0, bd=0)
        cv.pack()
        P = self._theme_palette()
        maxv = max(max(vals), config.TARGET_SECONDS) * 1.06
        slot = W / 7
        for i, (d, v) in enumerate(zip(days, vals)):
            x0, x1 = i * slot + 9, (i + 1) * slot - 9
            hgt = (v / maxv) * (base - top)
            met = v >= config.TARGET_SECONDS
            col = TARGET_MET_FG if met else lerp_color(P["fg"], P["fg2"], i / 6)
            cv.create_rectangle(x0, base - (base - top), x1, base, fill=UI["panel"], outline="")
            if hgt > 0.5:
                cv.create_rectangle(x0, base - hgt, x1, base, fill=col, outline="")
                cv.create_rectangle(x0, base - hgt, x1, base - hgt + 2, fill=lerp_color(col, "#ffffff", 0.55), outline="")
            if i == 6:
                cv.create_rectangle(x0 - 1, base - (base - top) - 1, x1 + 1, base + 1, outline="#ffffff")
            dtp = day_type(d.strftime("%Y-%m-%d"))
            if dtp and v < 60:
                cv.create_text((x0 + x1) / 2, base - (base - top) / 2, text=DAY_TYPES[dtp][1],
                               fill=DAY_TYPES[dtp][2], font=("Segoe UI", 11, "bold"))
            cv.create_text((x0 + x1) / 2, max(8, base - hgt - 7), text=f"{v / 3600:.1f}",
                           fill=UI["text"] if v else UI["muted"], font=("Segoe UI", 7))
            cv.create_text((x0 + x1) / 2, base + 11, text=d.strftime("%a")[:2],
                           fill=UI["accent"] if i == 6 else UI["muted"], font=("Segoe UI", 7, "bold"))
        yt = base - (config.TARGET_SECONDS / maxv) * (base - top)
        cv.create_line(0, yt, W, yt, fill=TARGET_MET_FG, dash=(3, 3))
        cv.create_text(W - 2, yt - 6, text="goal", fill=TARGET_MET_FG, anchor="e", font=("Segoe UI", 6))

        # month summary
        card = self._card(body, "THIS MONTH")
        now = ist_now()
        month_vals = {}
        for k in list(self._data.keys()):
            if k.startswith(now.strftime("%Y-%m-")) and isinstance(self._data[k], dict):
                month_vals[k] = float(self._data[k].get("elapsed", 0))
        month_vals[self._key] = el
        worked = [v for v in month_vals.values() if v > 60]
        hit = sum(1 for v in month_vals.values() if v >= config.TARGET_SECONDS)
        avg = sum(worked) / len(worked) if worked else 0
        best = max(worked) if worked else 0
        wk = sum(vals)
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x")
        for i, (lbl, v, col) in enumerate((("Target hit", f"{hit} day{'s' if hit != 1 else ''}", TARGET_MET_FG),
                                           ("Daily avg", hm_label(int(avg // 60)) if worked else "—", UI["text"]),
                                           ("Best day", hm_label(int(best // 60)) if worked else "—", UI["good"]),
                                           ("7-day total", hm_label(int(wk // 60)), UI["accent"]))):
            cell = tk.Frame(row, bg=UI["card"])
            cell.pack(side="left", expand=True, fill="x")
            tk.Label(cell, text=lbl, fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 6)).pack()
            tk.Label(cell, text=v, fg=col, bg=UI["card"], font=("Segoe UI", 9, "bold")).pack()

        offs = self._month_off_counts(now.year, now.month)
        if any(offs.values()):
            tk.Label(card, text="Days off:  " + "   ·   ".join(f"{DAY_TYPES[t][0]} {n}" for t, n in offs.items() if n),
                     fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(anchor="w", pady=(4, 0))

        # 5-week heatmap
        card = self._card(body, "LAST 5 WEEKS  ·  heatmap")
        cs, gp = 14, 4
        hcv = tk.Canvas(card, width=7 * (cs + gp) + 22, height=5 * (cs + gp) + 4, bg=UI["card"], highlightthickness=0, bd=0)
        hcv.pack(anchor="w")
        start = today - timedelta(days=today.weekday() + 28)
        for i, lab in enumerate("MTWTFSS"):
            hcv.create_text(18 + i * (cs + gp) + cs / 2, 6, text=lab, fill=UI["muted"], font=("Segoe UI", 6))
        P1 = self._theme_palette()
        for n in range(35):
            d = start + timedelta(days=n)
            r, cidx = divmod(n, 7)
            x, y = 14 + cidx * (cs + gp), 14 + r * (cs + gp) - 4
            if d > today:
                hcv.create_rectangle(x + 4, y, x + 4 + cs, y + cs, outline=UI["line"])
                continue
            v = days_all.get(d.strftime("%Y-%m-%d"), 0.0)
            f = min(1.0, v / config.TARGET_SECONDS)
            colr = TARGET_MET_FG if f >= 1 else (UI["panel"] if v < 60 else lerp_color(lerp_color(UI["panel"], P1["fg"], 0.25), P1["fg"], f))
            dtp = day_type(d.strftime("%Y-%m-%d"))
            if dtp and v < 60:
                colr = DAY_TYPES[dtp][2]                    # day off: coloured by its type
            hcv.create_rectangle(x + 4, y, x + 4 + cs, y + cs, fill=colr, outline="#ffffff" if d == today else "")
        lg = tk.Frame(card, bg=UI["card"])
        lg.pack(anchor="w", pady=(4, 0))
        for t, (lab, _short, col) in DAY_TYPES.items():
            tk.Label(lg, text="■", fg=col, bg=UI["card"], font=("Segoe UI", 7)).pack(side="left")
            tk.Label(lg, text=f"{lab}   ", fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(side="left")
        self._btn(card, "📤  Export all days to CSV", self._export_csv, fg=UI["accent"],
                  font=("Segoe UI", 7, "bold")).pack(fill="x", pady=(6, 0))
