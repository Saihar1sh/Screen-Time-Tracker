"""Classic clock skins."""
import math

from .. import config
from .registry import ClockSpec
from ..themes import FLIP_ANIM_SECS
from ..util import lerp_color, polar, rrect_points


CLOCKS = (
    ClockSpec('digital', 'Digital LCD', '⏱', (120, 22), 'classic',
              'Clean LCD digits with a soft glow', order=0),
    ClockSpec('flip', 'Flip Clock', '🔁', (150, 32), 'classic',
              'Split-flap cards that flip every second', order=1),
    ClockSpec('hourglass', 'Sand Timer', '⏳', (168, 46), 'classic',
              'Sand drains as the day fills', order=2),
    ClockSpec('ring', 'Progress Ring', '◔', (140, 64), 'classic',
              'Progress ring with minutes and seconds', order=3),
    ClockSpec('analog', 'Analog Dial', '🕰', (172, 66), 'classic',
              'Analog dial wrapped in the progress arc', order=4),
    ClockSpec('neon', 'Neon Sign', '💡', (150, 30), 'classic',
              'Glowing neon-tube sign', order=5),
    ClockSpec('segment', '7-Segment', '🔢', (150, 34), 'classic',
              'True 7-segment display, blinking colon', order=6),
    ClockSpec('binary', 'Binary LEDs', '🔲', (150, 58), 'classic',
              'Binary LEDs, with H · M · S digits underneath', order=7),
    ClockSpec('orbit', 'Orbit', '🪐', (172, 66), 'classic',
              'Planets orbit a sun: day · minute · second', order=8),
    ClockSpec('gauge', 'Speedo Gauge', '🏎', (150, 68), 'classic',
              'Speedometer needle swings to your progress', order=9),
    ClockSpec('liquid', 'Liquid Orb', '💧', (172, 66), 'classic',
              'A glass orb filling up with waves', order=10),
    ClockSpec('radar', 'Radar Sweep', '📡', (172, 66), 'classic',
              'Radar sweep, one blip per 30 minutes worked', order=11),
    ClockSpec('battery', 'Battery', '🔋', (150, 34), 'classic',
              'A battery charging up to your goal', order=12),
    ClockSpec('pixels', 'Pixel Blocks', '🟩', (150, 42), 'classic',
              'Pixel blocks light up one by one', order=13),
)


class ClassicClocks:
    def _draw_digital(self, c, w, h, S, P):
        """Classic LCD-style digits with soft glow."""
        px = self._fit(S["text"], w * 0.94, h * 0.84)
        self._text(c, w / 2, h / 2, S["text"], px, P["fg"], P)

    def _draw_neon(self, c, w, h, S, P):
        """Glowing neon-tube sign with a hot white core and flicker."""
        text = S["text"]
        px = self._fit(text, w * 0.90, h * 0.74)
        y = h / 2 - 2
        core = lerp_color(P["fg"], P["white"], 0.62)
        if P["running"] and int(S["now"] * 9) % 41 == 0:          # rare flicker
            core = lerp_color(P["bg"], core, 0.55)
        font = self._f(px)
        if P["running"] and self.prefs.get("glow", True):
            rings = [(3.0, 0.07), (2.2, 0.13), (1.4, 0.26)]
            for rad, a in rings:
                col = lerp_color(P["bg"], P["fg"], a)
                for k in range(10):
                    ang = k * math.tau / 10
                    c.create_text(w / 2 + math.cos(ang) * rad, y + math.sin(ang) * rad,
                                  text=text, fill=col, font=font)
        c.create_text(w / 2, y, text=text, fill=P["fg"] if not P["running"] else lerp_color(P["fg"], core, 0.55), font=font)
        if P["running"]:
            c.create_text(w / 2, y, text=text, fill=core, font=font)
        # glowing underline tube
        n, x0, x1 = 24, w * 0.10, w * 0.90
        for i in range(n):
            xa = x0 + (x1 - x0) * i / n
            xb = x0 + (x1 - x0) * (i + 1) / n
            c.create_line(xa, h - 3, xb + 1, h - 3, width=2, fill=lerp_color(P["fg"], P["fg2"], i / n))

    def _draw_flip(self, c, w, h, S, P):
        """Split-flap flip-clock cards with an animated flip."""
        text = S["clock"]
        st = self._anim_state.setdefault("flip", {"prev": "", "changed": {}})
        now = S["now"]
        if st["prev"] != text and len(st["prev"]) == len(text):
            for i, (a, b) in enumerate(zip(st["prev"], text)):
                if a != b:
                    st["changed"][i] = {"old": a, "new": b, "start": now}
        st["prev"] = text

        n = max(len(text), 1)
        card_w = w / n
        px = max(8, h * 0.62)
        card_top = lerp_color(P["bg"], P["fg"], 0.17)
        card_bot = lerp_color(P["bg"], P["fg"], 0.09)
        for i, ch in enumerate(text):
            cx = card_w * i + card_w / 2
            if ch == ":":
                for dy in (-h * 0.16, h * 0.16):
                    c.create_oval(cx - 1.8, h / 2 + dy - 1.8, cx + 1.8, h / 2 + dy + 1.8, fill=P["fg"], outline="")
                continue
            anim = st["changed"].get(i)
            scale, shown = 1.0, ch
            if anim:
                p = (now - anim["start"]) / FLIP_ANIM_SECS
                if p >= 1.0:
                    del st["changed"][i]
                else:
                    scale = abs(math.cos(min(p, 1.0) * math.pi))
                    shown = anim["old"] if p < 0.5 else anim["new"]
            half = max(1.0, h * 0.43 * scale)
            pad = card_w * 0.07
            x0, x1 = cx - card_w / 2 + pad, cx + card_w / 2 - pad
            c.create_polygon(rrect_points(x0, h / 2 - half, x1, h / 2, 3), smooth=True,
                             fill=card_top, outline=P["accent"])
            c.create_polygon(rrect_points(x0, h / 2, x1, h / 2 + half, 3), smooth=True,
                             fill=card_bot, outline=P["accent"])
            if scale > 0.2:
                c.create_text(cx, h / 2, text=shown, fill=P["fg"], font=self._f(px * scale))
            c.create_line(x0, h / 2, x1, h / 2, fill=P["bg"], width=2)

    def _draw_hourglass(self, c, w, h, S, P):
        """Animated sand timer: sand drains into the bottom bulb."""
        pct, active = S["pct"], S["active"]
        icon_w = min(h * 0.9, w * 0.30)
        icon_h = h * 0.86
        cx = icon_w / 2 + 4
        top_y = (h - icon_h) / 2
        bot_y = top_y + icon_h
        neck_y = h / 2
        half_w = icon_w / 2
        c.create_polygon(cx - half_w, top_y, cx + half_w, top_y, cx, neck_y,
                         outline=P["accent"], fill="", width=1.5)
        c.create_polygon(cx - half_w, bot_y, cx + half_w, bot_y, cx, neck_y,
                         outline=P["accent"], fill="", width=1.5)
        c.create_line(cx - half_w - 2, top_y, cx + half_w + 2, top_y, fill=P["accent"], width=2)
        c.create_line(cx - half_w - 2, bot_y, cx + half_w + 2, bot_y, fill=P["accent"], width=2)
        remaining = max(0.0, 1.0 - pct)
        sand = P["bar"]
        if remaining > 0.01:
            rh = (neck_y - top_y) * math.sqrt(remaining)
            rw = half_w * math.sqrt(remaining)
            c.create_polygon(cx - rw, neck_y - rh, cx + rw, neck_y - rh, cx, neck_y,
                             fill=lerp_color(sand, P["bg"], 0.25), outline="")
        if pct > 0.01:
            ph = (bot_y - neck_y) * math.sqrt(pct)
            pw = half_w * math.sqrt(pct)
            c.create_polygon(cx - pw, bot_y, cx + pw, bot_y, cx, bot_y - ph, fill=sand, outline="")
        if active and 0.01 < pct < 0.999:
            t = S["now"]
            for i in range(4):
                phase = (t * 2.4 + i * 0.7) % 1.0
                gy = neck_y - 2 + phase * (bot_y - neck_y) * 0.7
                gx = cx + math.sin(t * 6 + i) * 1.1
                c.create_oval(gx - 1, gy - 1, gx + 1, gy + 1, fill=sand, outline="")
        self._side_text(c, icon_w + 16, w, h, S, P)

    def _draw_ring(self, c, w, h, S, P):
        """Circular gradient ring that sweeps clockwise as the day fills up."""
        d = min(w, h) - 6
        cx, cy = w / 2, h / 2
        r = d / 2 - 2
        width = max(3, d * 0.10)
        self._arc_progress(c, cx, cy, r, S["pct"], P, width)
        text = S["text"]
        parts = text.split(":")
        inner = d * 0.62
        if len(parts) == 3:
            px = self._fit(f"{parts[0]}:{parts[1]}", inner, d * 0.24)
            self._text(c, cx, cy - px * 0.42, f"{parts[0]}:{parts[1]}", px, P["fg"], P)
            c.create_text(cx, cy + px * 0.78, text=parts[2], fill=P["fg2"],
                          font=self._f(max(7, px * 0.62)))
        else:
            px = self._fit(text, inner, d * 0.22)
            self._text(c, cx, cy, text, px, P["fg"], P)

    def _draw_analog(self, c, w, h, S, P):
        """Analog dial of elapsed time, gradient progress rim, sweeping second hand."""
        d = min(h - 4, w * 0.5)
        r = d / 2
        cx, cy = r + 4, h / 2
        width = max(2.5, r * 0.11)
        self._arc_progress(c, cx, cy, r - 1.5, S["pct"], P, width)
        face = r - 1.5 - width * 0.9
        c.create_oval(cx - face, cy - face, cx + face, cy + face, fill=P["card"], outline="")
        for i in range(12):
            ang = i * 30
            major = i % 3 == 0
            x0, y0 = polar(cx, cy, face - 1, ang)
            x1, y1 = polar(cx, cy, face - (5 if major else 3), ang)
            c.create_line(x0, y0, x1, y1, fill=P["fg"] if major else P["dim"], width=2 if major else 1)
        sh = S["shown"]
        a_h = ((sh / 3600.0) % 12) * 30
        a_m = ((sh / 60.0) % 60) * 6
        a_s = (sh % 60) * 6
        hx, hy = polar(cx, cy, face * 0.50, a_h)
        mx, my = polar(cx, cy, face * 0.74, a_m)
        sx, sy = polar(cx, cy, face * 0.84, a_s)
        tx, ty = polar(cx, cy, -face * 0.18, a_s)
        c.create_line(cx, cy, hx, hy, fill=P["fg"], width=3, capstyle="round")
        c.create_line(cx, cy, mx, my, fill=lerp_color(P["fg"], P["white"], 0.35), width=2, capstyle="round")
        c.create_line(tx, ty, sx, sy, fill=P["fg2"], width=1)
        c.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=P["fg2"], outline=P["bg"])
        self._side_text(c, d + 14, w, h, S, P)

    def _draw_segment(self, c, w, h, S, P):
        """True seven-segment display with ghost segments and a blinking colon."""
        text = S["clock"] if not S["over"] else "+" + S["clock"]
        SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
               "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
        dh = h * 0.82
        dw = dh * 0.55
        gap = dw * 0.20
        colon_w = dw * 0.40
        widths = [dw if ch.isdigit() else colon_w for ch in text]
        total = sum(widths) + gap * (len(text) - 1)
        k = min(1.0, (w - 8) / total) if total else 1.0
        dh, dw, gap, colon_w = dh * k, dw * k, gap * k, colon_w * k
        widths = [wd * k for wd in widths]
        total = sum(widths) + gap * (len(text) - 1)
        t = max(2.0, dh * 0.13)
        slant = 0.10
        x = (w - total) / 2
        y0 = (h - dh) / 2
        ghost = lerp_color(P["bg"], P["fg"], 0.08)
        blink_on = (int(S["now"] * 2) % 2 == 0) or not P["running"]

        def sk(px, py):                       # italic slant → (x, y)
            return px + (y0 + dh - py) * slant, py

        def hs(xa, xb, yy):
            pts = [(xa, yy), (xa + t / 2, yy - t / 2), (xb - t / 2, yy - t / 2),
                   (xb, yy), (xb - t / 2, yy + t / 2), (xa + t / 2, yy + t / 2)]
            return [v for p in pts for v in sk(*p)]

        def vs(xx, ya, yb):
            pts = [(xx, ya), (xx + t / 2, ya + t / 2), (xx + t / 2, yb - t / 2),
                   (xx, yb), (xx - t / 2, yb - t / 2), (xx - t / 2, ya + t / 2)]
            return [v for p in pts for v in sk(*p)]

        for ch, wd in zip(text, widths):
            if ch.isdigit():
                xl, xr = x + t / 2, x + wd - t / 2
                yt, ym, yb = y0 + t / 2, y0 + dh / 2, y0 + dh - t / 2
                m = t * 0.62
                polys = {
                    "a": hs(xl + m, xr - m, yt), "g": hs(xl + m, xr - m, ym), "d": hs(xl + m, xr - m, yb),
                    "f": vs(xl, yt + m, ym - m), "b": vs(xr, yt + m, ym - m),
                    "e": vs(xl, ym + m, yb - m), "c": vs(xr, ym + m, yb - m),
                }
                for name, pts in polys.items():                  # unlit ghosts first ...
                    if name not in SEG[ch]:
                        c.create_polygon(pts, fill=ghost, outline="")
                for name, pts in polys.items():                  # ... then glow + lit segments on top
                    if name in SEG[ch]:
                        if P["glowing"]:
                            c.create_polygon(pts, fill="", outline=lerp_color(P["bg"], P["fg"], 0.22), width=3)
                        c.create_polygon(pts, fill=P["fg"], outline="")
            elif ch == ":":
                col = P["fg2"] if blink_on else ghost
                for fy in (0.32, 0.68):
                    px_, py_ = sk(x + wd / 2, y0 + dh * fy)
                    c.create_rectangle(px_ - t / 2, py_ - t / 2, px_ + t / 2, py_ + t / 2, fill=col, outline="")
            elif ch == "+":
                px_, py_ = sk(x + wd / 2, y0 + dh / 2)
                c.create_line(px_ - t, py_, px_ + t, py_, fill=P["fg"], width=2)
                c.create_line(px_, py_ - t, px_, py_ + t, fill=P["fg"], width=2)
            x += wd + gap

    def _draw_binary(self, c, w, h, S, P):
        """BCD binary clock: each column is one decimal digit."""
        digits = [S["h"] // 10, S["h"] % 10, S["m"] // 10, S["m"] % 10, S["s"] // 10, S["s"] % 10]
        bits_needed = [2, 4, 3, 4, 3, 4]
        cols_col = [P["fg"], P["fg"], P["fg2"], P["fg2"], P["bar"], P["bar"]]
        if self.prefs.get("time_format") == "hm":
            digits, bits_needed, cols_col = digits[:4], bits_needed[:4], cols_col[:4]
        n = len(digits)
        rows = 4
        lab = max(9.0, h * 0.20)                                    # label row under the dots
        r = max(2.5, min((h - 8 - lab) / (rows * 2.5), (w - 8) / (n * 2.9 + 0.8)))
        pitch = r * 2.5
        pair_gap = r * 1.0 if n > 2 else 0
        total_w = n * pitch + pair_gap * (n // 2 - 1)
        x0 = (w - total_w) / 2 + pitch / 2
        y_bottom = 4 + r + (rows - 1) * pitch
        lpx = max(7, int(lab * 0.85))
        for i, dgt in enumerate(digits):
            cx = x0 + i * pitch + (i // 2) * pair_gap
            for b in range(bits_needed[i]):
                weight = 1 << b                                    # 1,2,4,8 from the bottom up
                cy = y_bottom - b * pitch
                lit = bool(dgt & weight)
                if lit and P["glowing"]:
                    c.create_oval(cx - r * 1.5, cy - r * 1.5, cx + r * 1.5, cy + r * 1.5,
                                  fill=lerp_color(P["bg"], cols_col[i], 0.28), outline="")
                c.create_oval(cx - r, cy - r, cx + r, cy + r,
                              fill=cols_col[i] if lit else P["ghost"], outline="")
                if lit:
                    c.create_oval(cx - r * 0.45, cy - r * 0.55, cx - r * 0.05, cy - r * 0.15,
                                  fill=lerp_color(cols_col[i], P["white"], 0.6), outline="")
            c.create_text(cx, y_bottom + r + lab * 0.55, text=str(dgt), fill=cols_col[i], font=self._f(lpx))
        tags = (("H", 0), ("M", 2), ("S", 4))
        for tg, i0 in tags:                                         # H / M / S tags on the side
            if i0 < n:
                xa = x0 + i0 * pitch + (i0 // 2) * pair_gap - pitch * 0.5
                c.create_text(xa - 2, 6, text=tg, fill=P["muted"], font=self._f(max(6, int(lpx * 0.8)), False), anchor="e")

    def _draw_orbit(self, c, w, h, S, P):
        """Planets orbit a pulsing sun: outer = day progress, middle = minutes, inner = seconds."""
        d = min(h - 4, w * 0.5)
        R = d / 2
        cx, cy = R + 4, h / 2
        sh, pct, now = S["shown"], S["pct"], S["now"]
        rings = [(R - 2, S["pct"] * 360, P["fg"], max(2.4, R * 0.09)),
                 (R * 0.66, (sh / 60.0 % 60) * 6, P["fg2"], max(2.0, R * 0.075)),
                 (R * 0.37, (sh % 60) * 6, P["bar"], max(1.8, R * 0.065))]
        for i, (rr, ang, col, pr) in enumerate(rings):
            if i == 0:
                self._arc_progress(c, cx, cy, rr, pct, P, max(1.5, R * 0.05))
            else:
                c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=P["track"], width=1)
            for k in range(5, 0, -1):                                        # comet trail
                tx, ty = polar(cx, cy, rr, ang - k * (4 + i * 2))
                tr = pr * (1 - k * 0.15)
                c.create_oval(tx - tr, ty - tr, tx + tr, ty + tr,
                              fill=lerp_color(P["bg"], col, 0.5 - k * 0.08), outline="")
            px_, py_ = polar(cx, cy, rr, ang)
            c.create_oval(px_ - pr, py_ - pr, px_ + pr, py_ + pr, fill=col, outline=P["bg"])
        pulse = 1 + 0.12 * math.sin(now * 3) if P["running"] else 1
        sr = R * 0.17 * pulse
        for k, a in ((2.4, 0.10), (1.7, 0.22), (1.25, 0.45)):
            c.create_oval(cx - sr * k, cy - sr * k, cx + sr * k, cy + sr * k,
                          fill=lerp_color(P["bg"], P["fg2"], a), outline="")
        c.create_oval(cx - sr, cy - sr, cx + sr, cy + sr, fill=lerp_color(P["fg2"], P["white"], 0.4), outline="")
        self._side_text(c, d + 14, w, h, S, P)

    def _draw_gauge(self, c, w, h, S, P):
        """Speedometer: gradient arc, tick marks and a springy needle."""
        st = self._anim_state.setdefault("gauge", {"needle": 0.0})
        st["needle"] += (S["pct"] - st["needle"]) * 0.12
        if abs(st["needle"] - S["pct"]) < 0.0004:
            st["needle"] = S["pct"]
        px = self._fit(S["text"], w * 0.80, h * 0.21)
        cy = h - px * 1.18 - 2
        r = max(8.0, min(w / 2 - 8, cy - 5))
        cx = w / 2
        width = max(3, r * 0.17)
        bbox = (cx - r, cy - r, cx + r, cy + r)
        c.create_arc(*bbox, start=180, extent=-180, style="arc", outline=P["track"], width=width)
        segs, total = 40, 180 * S["pct"]
        step, done = 180.0 / segs, 0.0
        while done < total - 0.01:
            span = min(step, total - done)
            c.create_arc(*bbox, start=180 - done, extent=-(span + 0.8), style="arc",
                         outline=lerp_color(P["bar"], P["bar2"], done / 180.0), width=width)
            done += span
        for k in range(11):
            ang = 180 - 18 * k
            ra, rb = r - width * 0.75, r - width * (1.6 if k % 5 == 0 else 1.2)
            x0, y0 = cx + ra * math.cos(math.radians(ang)), cy - ra * math.sin(math.radians(ang))
            x1, y1 = cx + rb * math.cos(math.radians(ang)), cy - rb * math.sin(math.radians(ang))
            c.create_line(x0, y0, x1, y1, fill=P["fg"] if k % 5 == 0 else P["dim"], width=1)
        na = math.radians(180 - 180 * st["needle"])
        nl = r - width * 0.9
        nx, ny = cx + nl * math.cos(na), cy - nl * math.sin(na)
        c.create_line(cx, cy, nx, ny, fill=P["white"] if P["running"] else P["fg"], width=2, capstyle="round")
        c.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=P["fg2"], outline=P["bg"], width=2)
        self._text(c, cx, h - px * 0.60 - 1, S["text"], px, P["fg"], P)

    def _draw_liquid(self, c, w, h, S, P):
        """A glass orb filling with a double wave as the day progresses."""
        d = min(h - 4, w * 0.5)
        R = d / 2
        cx, cy = R + 4, h / 2
        pct, now = S["pct"], S["now"]
        c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=P["card"], outline="")
        level = cy + R - 2 * R * pct
        amp = R * 0.07 * min(1.0, 5 * pct, 5 * (1 - pct) + 0.15)
        speed = 2.2 if P["running"] else 0.0
        for layer, (col, ph, mult) in enumerate((
                (lerp_color(P["bg"], P["fg2"], 0.65), 0.0, 1.0),
                (P["fg"], 1.7, 0.8))):
            x = cx - R + 1
            while x <= cx + R - 1:
                dx = x - cx
                chord = math.sqrt(max(R * R - dx * dx, 0))
                y = level + amp * mult * math.sin(dx * 0.17 + now * speed * (1 + layer * 0.3) + ph)
                y = max(cy - chord, min(y, cy + chord))
                if pct > 0.005:
                    c.create_line(x, y, x, cy + chord - 1, fill=col, width=2)
                x += 2
        if pct > 0.02 and P["running"]:                                      # bubbles
            for i in range(5):
                ph = (now * 0.30 + i * 0.21) % 1.0
                by = cy + R - 3 - ph * max(4.0, (cy + R - level) - 4)
                bx = cx + math.sin(i * 7.3 + now * 1.3) * R * 0.45
                br = 1 + (i % 2)
                c.create_oval(bx - br, by - br, bx + br, by + br, outline=lerp_color(P["fg2"], P["white"], 0.5))
        c.create_oval(cx - R, cy - R, cx + R, cy + R, outline=P["accent"], width=2)
        c.create_arc(cx - R * 0.78, cy - R * 0.78, cx + R * 0.78, cy + R * 0.78, start=110, extent=48,
                     style="arc", outline=lerp_color(P["accent"], P["white"], 0.7), width=2)
        ptxt = f"{int(pct * 100)}%"
        ppx = self._fit(ptxt, R * 1.2, R * 0.55)
        c.create_text(cx + 1, cy + 1, text=ptxt, fill=P["bg"], font=self._f(ppx))
        c.create_text(cx, cy, text=ptxt, fill=P["white"], font=self._f(ppx))
        self._side_text(c, d + 14, w, h, S, P)

    def _draw_radar(self, c, w, h, S, P):
        """Radar sweep; every completed 30-min block leaves a blip on the scope."""
        d = min(h - 4, w * 0.5)
        R = d / 2
        cx, cy = R + 4, h / 2
        now = S["now"]
        c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=lerp_color(P["bg"], P["fg"], 0.05),
                      outline=P["accent"], width=2)
        for f in (0.33, 0.66):
            c.create_oval(cx - R * f, cy - R * f, cx + R * f, cy + R * f, outline=P["dim"])
        c.create_line(cx - R, cy, cx + R, cy, fill=P["dim"])
        c.create_line(cx, cy - R, cx, cy + R, fill=P["dim"])
        sweep = (now * 80) % 360 if P["running"] else 35
        for k in range(16):
            a = sweep - k * 4.5
            c.create_arc(cx - R + 2, cy - R + 2, cx + R - 2, cy + R - 2, start=90 - sweep + k * 4.5,
                         extent=4.8, style="pieslice", outline="",
                         fill=lerp_color(P["fg"], P["bg"], 0.12 + k / 16 * 0.88))
        sx, sy = polar(cx, cy, R - 2, sweep)
        c.create_line(cx, cy, sx, sy, fill=P["fg"], width=2)
        blocks = min(int(S["el"] // 1800), 24)
        for i in range(blocks):
            ang = (i * 137.5 + 25) % 360
            rad = R * (0.22 + 0.68 * ((i * 0.618) % 1.0))
            bright = 1.0 - ((sweep - ang) % 360) / 360.0
            col = lerp_color(P["bg"], P["fg2"], 0.30 + 0.70 * bright ** 2) if P["running"] else P["dim"]
            bx, by = polar(cx, cy, rad, ang)
            br = 2.2 + 1.4 * bright
            c.create_oval(bx - br, by - br, bx + br, by + br, fill=col, outline="")
        c.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, fill=P["fg"], outline="")
        self._side_text(c, d + 14, w, h, S, P)

    def _draw_battery(self, c, w, h, S, P):
        """A battery that charges up cell by cell as you approach the target."""
        pct, now = S["pct"], S["now"]
        x0, y0, x1, y1 = 3, 3, w - 9, h - 3
        c.create_polygon(rrect_points(x1 + 1, h * 0.32, w - 3, h * 0.68, 2), smooth=True,
                         fill=P["accent"], outline="")
        c.create_polygon(rrect_points(x0, y0, x1, y1, 6), smooth=True,
                         fill=P["card"], outline=P["accent"], width=2)
        n = 10
        inner0, inner1 = x0 + 4, x1 - 4
        gap = 2
        cw = (inner1 - inner0 - gap * (n - 1)) / n
        for i in range(n):
            xa = inner0 + i * (cw + gap)
            col = lerp_color(P["bar"], P["bar2"], i / (n - 1))
            fill = pct * n - i
            if fill >= 1:
                fc = lerp_color(P["bg"], col, 0.58)
            elif fill > 0:
                pulse = 0.5 + 0.5 * math.sin(now * 5) if P["running"] else 0.6
                fc = lerp_color(P["bg"], col, 0.25 + 0.5 * fill * (0.6 + 0.4 * pulse))
            else:
                fc = P["ghost"]
            c.create_polygon(rrect_points(xa, y0 + 5, xa + cw, y1 - 5, 2), smooth=True, fill=fc, outline="")
        px = self._fit(S["text"], (inner1 - inner0) * 0.85, (y1 - y0) * 0.62)
        mid = (y0 + y1) / 2
        edge = lerp_color(P["bg"], "#000000", 0.55)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            c.create_text(w / 2 - 3 + dx, mid + dy, text=S["text"], fill=edge, font=self._f(px))
        c.create_text(w / 2 - 3, mid, text=S["text"], fill=P["white"], font=self._f(px))

    def _draw_pixels(self, c, w, h, S, P):
        """Text on top and one glowing block per 30 minutes of the daily goal underneath."""
        pct, now = S["pct"], S["now"]
        px = self._fit(S["text"], w * 0.92, h * 0.50)
        self._text(c, w / 2, h * 0.36, S["text"], px, P["fg"], P)
        n = max(1, int(math.ceil(config.TARGET_SECONDS / 1800.0)))
        gap = 2
        cw = (w - 8 - gap * (n - 1)) / n
        y0, y1 = h - 12, h - 4
        blocks = S["el"] / 1800.0
        for i in range(n):
            xa = 4 + i * (cw + gap)
            col = lerp_color(P["bar"], P["bar2"], i / max(1, n - 1))
            fill = blocks - i
            if fill >= 1:
                c.create_polygon(rrect_points(xa, y0, xa + cw, y1, 2), smooth=True, fill=col, outline="")
            elif fill > 0:
                pulse = 0.5 + 0.5 * math.sin(now * 5) if P["running"] else 0.7
                c.create_polygon(rrect_points(xa, y0, xa + cw, y1, 2), smooth=True,
                                 fill=lerp_color(P["track"], col, 0.35 + 0.65 * fill * (0.6 + 0.4 * pulse)), outline="")
            else:
                c.create_polygon(rrect_points(xa, y0, xa + cw, y1, 2), smooth=True, fill=P["track"], outline="")
