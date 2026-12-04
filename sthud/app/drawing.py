"""Drawing toolkit and the clock rendering engine."""
import time
import tkinter as tk
import tkinter.font as tkfont
import traceback
from datetime import timedelta

from .. import config
from ..storage import DAY_TYPES, ist_now, log_error
from ..util import hm_label, lerp_color, polar


class DrawingMixin:
    # ── Drawing toolkit ─────────────────────────────────────────────────────

    def _f(self, px, bold=True):
        return (self.prefs.get("font", "Consolas"), -max(6, int(px)), "bold" if bold else "normal")

    def _font_obj(self, px, bold=True):
        key = (self.prefs.get("font", "Consolas"), int(px), bold)
        f = self._font_cache.get(key)
        if f is None:
            f = tkfont.Font(family=key[0], size=-key[1], weight="bold" if bold else "normal")
            self._font_cache[key] = f
        return f

    def _fit(self, text, max_w, max_px, bold=True):
        """Largest pixel font size (<= max_px) whose rendering of text fits max_w."""
        key = (self.prefs.get("font", "Consolas"), len(text), int(max_w), int(max_px), bold)
        px = self._fit_cache.get(key)
        if px is None:
            px = max(7, int(max_px))
            while px > 7 and self._font_obj(px, bold).measure(text) > max_w:
                px -= 1
            self._fit_cache[key] = px
        return px

    def _text(self, c, x, y, text, px, fill, P, anchor="center", bold=True, halo=1):
        """Text with a soft glow (layered offsets) when the HUD is running."""
        font = self._f(px, bold)
        if P["running"] and self.prefs.get("glitch", True) and (time.time() % 11.0) < 0.12:
            for gx, gc in ((-2, "#ff2a6d"), (2, "#05d9e8")):          # chromatic-aberration flicker
                c.create_text(x + gx, y, text=text, fill=lerp_color(P["bg"], gc, 0.75), font=font, anchor=anchor)
        if P["glowing"]:
            g1 = lerp_color(P["bg"], fill, 0.30)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                c.create_text(x + dx, y + dy, text=text, fill=g1, font=font, anchor=anchor)
            if halo > 1:
                g2 = lerp_color(P["bg"], fill, 0.14)
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1.5, -1.5), (1.5, 1.5), (-1.5, 1.5), (1.5, -1.5)):
                    c.create_text(x + dx, y + dy, text=text, fill=g2, font=font, anchor=anchor)
        else:
            c.create_text(x + 1, y + 1, text=text, fill=P["bg"], font=font, anchor=anchor)
        c.create_text(x, y, text=text, fill=fill, font=font, anchor=anchor)

    def _side_text(self, c, x0, w, h, S, P):
        """Time + caption block used by the 'icon on the left' styles."""
        avail = max(20, w - x0 - 4)
        px = self._fit(S["text"], avail, h * 0.30)
        two_lines = h >= 48
        self._text(c, x0, h / 2 - (px * 0.55 if two_lines else 0), S["text"], px, P["fg"], P, anchor="w")
        if two_lines:
            cap = self._caption_text(S)
            cpx = self._fit(cap, avail, max(8, px * 0.62), bold=False)
            c.create_text(x0, h / 2 + px * 0.75, text=cap, fill=P["bar"] if P["running"] else P["muted"],
                          font=self._f(cpx, False), anchor="w")

    def _caption_text(self, S):
        """The small line under the time: '55% · done ~18:12' / '55% of 8h 30m' / '3h 49m left'."""
        if S.get("off") and S["waiting"]:
            return f"enjoy your {DAY_TYPES[S['off']][0].lower()}"
        if S["waiting"]:
            return "waiting for 9 AM"
        if S["met"]:
            return "TARGET MET!"
        pc = int(S["pct"] * 100)
        mode = self.prefs.get("caption_mode", "eta")
        if mode == "of":
            return f"{pc}% of {hm_label(config.TARGET_SECONDS // 60)}"
        left = max(0.0, config.TARGET_SECONDS - S["el"])
        if mode == "left":
            return f"{hm_label(int(left // 60))} left"
        if not S["active"]:
            return f"{pc}% · paused"
        return f"{pc}% · done ~{(ist_now() + timedelta(seconds=left)):%H:%M}"

    def _arc_progress(self, c, cx, cy, r, pct, P, width, segs=48):
        """Gradient progress ring (clockwise from 12 o'clock) with a glowing head."""
        bbox = (cx - r, cy - r, cx + r, cy + r)
        c.create_oval(*bbox, outline=P["track"], width=width)
        total = 359.9 * pct
        if total <= 0.4:
            return
        step, done = 360.0 / segs, 0.0
        while done < total - 0.01:
            span = min(step, total - done)
            c.create_arc(*bbox, start=90 - done, extent=-(span + 0.9), style="arc",
                         outline=lerp_color(P["bar"], P["bar2"], done / 360.0), width=width)
            done += span
        hx, hy = polar(cx, cy, r, total)
        hr = max(1.5, width * 0.62)
        c.create_oval(hx - hr, hy - hr, hx + hr, hy + hr,
                      fill=lerp_color(P["bar2"], P["white"], 0.65), outline="")

    def _draw_texture(self, c, w, h, P):
        t = self.prefs.get("texture", "none")
        if t == "grid":
            col = lerp_color(P["bg"], P["fg"], 0.07)
            step = max(6, int(8 * self.prefs["scale"]))
            for x in range(0, w, step):
                c.create_line(x, 0, x, h, fill=col)
            for y in range(0, h, step):
                c.create_line(0, y, w, y, fill=col)
        elif t == "scan":
            col = lerp_color(P["bg"], "#000000", 0.35)
            for y in range(0, h, 3):
                c.create_line(0, y, w, y, fill=col)
        elif t == "dots":
            col = lerp_color(P["bg"], P["fg"], 0.16)
            step = max(6, int(8 * self.prefs["scale"]))
            for x in range(step // 2, w, step):
                for y in range(step // 2, h, step):
                    c.create_rectangle(x, y, x + 1, y + 1, fill=col, outline="")

    # ── Clock-style rendering engine ────────────────────────────────────────

    def _render_style(self):
        c = self.style_canvas
        try:
            if not c.winfo_exists():
                return
        except tk.TclError:
            return
        w, h = c.winfo_width(), c.winfo_height()
        if w < 4 or h < 4:
            return
        S = self._state()
        P = self._palette(S)
        now = S["now"]
        dt = max(0.0, min(0.25, now - self._frame_t))
        self._frame_t = now
        if P["running"]:
            self._aclock += dt
        S["t"], S["dt"] = self._aclock, dt                     # t only advances while running
        if self._last.get("cbg") != P["bg"]:
            c.configure(bg=P["bg"])
            self._last["cbg"] = P["bg"]
        c.delete("all")
        self._draw_texture(c, w, h, P)

        style = self.prefs.get("clock_style", "digital")
        fn = self._draw_digital if S["waiting"] else getattr(self, "_draw_" + style, self._draw_digital)
        try:
            fn(c, w, h, S, P)
        except tk.TclError:
            raise
        except Exception:
            log_error(f"draw_{style}:\n" + traceback.format_exc())
        self._draw_ambient(c, w, h, S, P)
        self._draw_toast(c, w, h, S, P)          # banner sits under the particles so fireworks stay visible
        self._draw_fx(c, w, h, P, S)
        self._draw_glitch(c, w, h, P)
