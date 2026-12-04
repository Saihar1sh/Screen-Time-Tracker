"""Progress bar."""
from .. import config
from ..storage import DAY_TYPES
from ..themes import TARGET_MET_FG
from ..util import hms, lerp_color


class ProgressMixin:
    # ── Progress bar ────────────────────────────────────────────────────────

    def _draw_progress_bar(self):
        c = self.progress_canvas
        if not self.prefs.get("show_slider", True) and not (
                self.prefs.get("show_remaining", True) or self.prefs.get("show_percent", True)):
            return
        S = self._state()
        P = self._palette(S)
        pct = S["pct"]

        # labels (updated only when they change, to avoid flicker)
        if S.get("off") and S["waiting"]:
            rem_txt = f"Day off · {DAY_TYPES[S['off']][0]}"
        elif S["waiting"]:
            rem_txt = f"Starts 0{config.IST_START_HOUR}:00"
        elif S["met"]:
            rem_txt = f"✓ Done  +{hms(S['el'] - config.TARGET_SECONDS)}"
        else:
            rem_txt = f"Left: {hms(config.TARGET_SECONDS - S['el'])}"
        rem_col = TARGET_MET_FG if S["met"] else P["muted"]
        pct_txt = f"{int(pct * 100)}%"
        if self._last.get("rem") != (rem_txt, rem_col):
            self.rem_lbl.config(text=rem_txt, fg=rem_col)
            self._last["rem"] = (rem_txt, rem_col)
        if self._last.get("pct") != (pct_txt, P["bar"]):
            self.pct_lbl.config(text=pct_txt, fg=P["bar"])
            self._last["pct"] = (pct_txt, P["bar"])

        if not self.prefs.get("show_slider", True):
            return
        w, h = c.winfo_width(), c.winfo_height()
        if w < 4:
            return
        if self._last.get("track") != P["track"]:
            c.configure(bg=P["track"])
            self._last["track"] = P["track"]
        c.delete("all")
        c.create_rectangle(0, 0, w, h, fill=P["track"], outline="")

        fw = int(w * pct)
        if fw > 0:
            if self.prefs.get("gradient_bar", True):
                n = max(1, min(fw, 40))
                for i in range(n):
                    x0, x1 = fw * i / n, fw * (i + 1) / n
                    col = lerp_color(P["bar"], P["bar2"], ((x0 + x1) / 2) / max(w, 1))
                    c.create_rectangle(x0, 0, x1 + 1, h, fill=col, outline="")
            else:
                c.create_rectangle(0, 0, fw, h, fill=P["bar"], outline="")
            if P["running"] and fw > 10:               # moving shimmer highlight
                pos = ((S["now"] * 0.55) % 1.35 - 0.15) * fw
                x0, x1 = max(0, pos - 9), min(fw, pos + 9)
                if x1 > x0:
                    c.create_rectangle(x0, 0, x1, max(1, h // 2),
                                       fill=lerp_color(P["bar"], P["white"], 0.55), outline="")
            c.create_rectangle(max(0, fw - 2), 0, fw, h, fill=lerp_color(P["bar"], P["white"], 0.7), outline="")

        if self.prefs.get("hour_ticks", True):
            for k in range(1, int(config.TARGET_SECONDS // 3600) + 1):
                x = w * k * 3600 / config.TARGET_SECONDS
                if 1 < x < w - 1:
                    c.create_line(x, 0, x, h, fill=P["bg"])
