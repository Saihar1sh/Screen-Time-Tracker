"""Anime clock skins: sakura to kanji, plus helpers shared by every skin."""
import math
import random
import tkinter.font as tkfont

from .registry import ClockSpec
from ..util import (
    clamp, ease_out, gear_points, kanji_num, lerp_color, petal_points, polar, power_level, rank_for,
    rrect_points, star4,
)


CLOCKS = (
    ClockSpec('sakura', 'Sakura Bloom', '🌸', (172, 66), 'cute',
              'Petals bloom open as you work', finale='festival', order=14),
    ClockSpec('magic', 'Magic Circle', '🔮', (172, 66), 'magic',
              'A magic circle that completes at your goal', finale='summon', order=15),
    ClockSpec('tomoe', 'Tomoe Eye', '👁', (172, 66), 'adv',
              'Sharingan tomoe awaken with progress', finale='summon', order=16),
    ClockSpec('gears', 'Clockwork', '⚙', (172, 66), 'tech',
              'Interlocking clockwork gears', finale='sync', order=17),
    ClockSpec('moon', 'Moonlit Night', '🌙', (172, 60), 'magic',
              'Moon phases from new moon to full', finale='festival', order=18),
    ClockSpec('aura', 'Power Aura', '🔥', (170, 46), 'adv',
              'A power aura that rises with your level', finale='powerup', order=19),
    ClockSpec('mecha', 'Mecha Sync', '🤖', (172, 60), 'tech',
              'Mecha sync-rate display', finale='sync', order=20),
    ClockSpec('kawaii', 'Neko Blob', '🐱', (172, 66), 'cute',
              'A neko blob that fills up and cheers', finale='party', order=21),
    ClockSpec('torii', 'Torii Dawn', '⛩', (172, 66), 'cute',
              'The sun rises behind a torii gate', finale='festival', order=22),
    ClockSpec('lantern', 'Lantern Fest', '🏮', (170, 52), 'cute',
              'Festival lanterns light up one by one', finale='festival', order=23),
    ClockSpec('slash', 'Blade Slash', '⚔', (170, 38), 'adv',
              'A blade slash cuts across the strip', finale='slash', order=24),
    ClockSpec('kanji', 'Kanji Hanko', '印', (172, 52), 'magic',
              'A hanko stamp with the time in kanji', finale='festival', order=25),
)


_STAR_RNG = random.Random(7)


STARS = [(_STAR_RNG.random(), _STAR_RNG.random(), _STAR_RNG.random() * 6.3) for _ in range(18)]


class AnimeClocksMixin:

    # ── shared helpers ──────────────────────────────────────────────────────
    def _icon_geom(self, w, h):
        d = min(h - 4, w * 0.5)
        R = d / 2
        return d, R, R + 4, h / 2

    def _outlined(self, c, x, y, text, px, fill, outline, anchor="center", bold=True):
        font = self._f(px, bold)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            c.create_text(x + dx, y + dy, text=text, fill=outline, font=font, anchor=anchor)
        c.create_text(x, y, text=text, fill=fill, font=font, anchor=anchor)

    def _cjk_family(self):
        fam = getattr(self, "_cjk_fam", None)
        if fam is None:
            have = set(tkfont.families())
            fam = next((f for f in ("Yu Mincho", "Yu Gothic UI", "Yu Gothic", "Meiryo UI", "Meiryo",
                                    "MS Mincho", "MS Gothic", "Noto Sans CJK JP") if f in have),
                       self.prefs.get("font", "Consolas"))
            self._cjk_fam = fam
        return fam

    # ── 1. Sakura Bloom ─────────────────────────────────────────────────────
    def _draw_sakura(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        d, R, cx, cy = self._icon_geom(w, h)
        pink = lerp_color(P["fg"], "#ffffff", 0.35)
        pink2 = lerp_color(P["fg2"], "#ffffff", 0.45)
        for i in range(6):                                           # drifting petals behind everything
            sp = 8 + (i * 5) % 7
            x = ((i * 53.7 + t * sp) % (w + 24)) - 12 + math.sin(t * 1.7 + i) * 4
            y = ((i * 31.1 + t * (7 + i % 3 * 3)) % (h + 14)) - 7
            c.create_polygon(petal_points(x, y, t * 40 + i * 50, 5, 3.4), smooth=True,
                             fill=lerp_color(P["bg"], pink, 0.35), outline="")
        spin = t * 6
        for i in range(5):                                           # 5 petals fill as the day fills
            f = clamp(pct * 5 - i)
            ang = -90 + i * 72 + spin
            L, W = R * 0.95, R * 0.66
            c.create_polygon(petal_points(cx, cy, ang, L, W), smooth=True, fill=P["ghost"], outline=P["dim"])
            if f > 0.02:
                c.create_polygon(petal_points(cx, cy, ang, L * (0.35 + 0.65 * f), W * (0.35 + 0.65 * f)), smooth=True,
                                 fill=lerp_color(pink2, pink, i / 4), outline=lerp_color(pink, "#ffffff", 0.5))
        gold = "#ffd700" if S["met"] else lerp_color(P["fg2"], "#ffe27a", 0.6)
        for i in range(6):
            x, y = polar(cx, cy, R * 0.2, i * 60 + spin * 2)
            c.create_line(cx, cy, x, y, fill=gold)
            c.create_oval(x - 1.3, y - 1.3, x + 1.3, y + 1.3, fill=gold, outline="")
        c.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=gold, outline="")
        self._side_text(c, d + 14, w, h, S, P)

    # ── 2. Magic Circle ─────────────────────────────────────────────────────
    def _rune(self, c, cx, cy, ra, rb, a, i, col):
        x0, y0 = polar(cx, cy, ra, a); x1, y1 = polar(cx, cy, rb, a)
        c.create_line(x0, y0, x1, y1, fill=col)
        v = (i * 5 + 2) % 4
        rm = ra + (rb - ra) * (0.35 + 0.15 * (i % 3))
        mx, my = polar(cx, cy, rm, a)
        if v in (0, 2):
            bx, by = polar(cx, cy, rb, a + 9); c.create_line(mx, my, bx, by, fill=col)
        if v in (1, 2):
            bx, by = polar(cx, cy, rb, a - 9); c.create_line(mx, my, bx, by, fill=col)
        if v == 3:
            c.create_oval(mx - 1.2, my - 1.2, mx + 1.2, my + 1.2, fill=col, outline="")

    def _draw_magic(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        d, R, cx, cy = self._icon_geom(w, h)
        col, col2 = P["fg"], P["fg2"]
        pulse = 0.5 + 0.5 * math.sin(t * 2.2)
        c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=lerp_color(P["bg"], col, 0.05 + 0.05 * pulse), outline="")
        self._arc_progress(c, cx, cy, R - 1.5, pct, P, max(2, R * 0.07))
        r2 = R * 0.82
        c.create_oval(cx - r2, cy - r2, cx + r2, cy + r2, outline=P["dim"])
        r2b = R * 0.60
        c.create_oval(cx - r2b, cy - r2b, cx + r2b, cy + r2b, outline=P["dim"])
        n = 14
        for i in range(n):
            self._rune(c, cx, cy, R * 0.63, R * 0.78, t * 9 + i * 360 / n, i, lerp_color(col, col2, i / n))
        for rot, colr, rad in ((-t * 16, col, R * 0.74), (-t * 16 + 60, col2, R * 0.74), (t * 22, col, R * 0.40)):
            pts = []
            for j in range(3):
                pts += list(polar(cx, cy, rad, rot + j * 120))
            c.create_polygon(pts, fill="", outline=colr, width=1.3)
        r3 = R * 0.30
        c.create_oval(cx - r3, cy - r3, cx + r3, cy + r3, outline=col2)
        mx, my = polar(cx, cy, r3, (S["shown"] % 60) * 6)
        c.create_oval(mx - 2, my - 2, mx + 2, my + 2, fill="#ffffff", outline="")
        sr = R * 0.10 * (1 + 0.3 * pulse)
        c.create_oval(cx - sr, cy - sr, cx + sr, cy + sr, fill=lerp_color(col2, "#ffffff", 0.6), outline="")
        if S["met"]:
            for k in range(8):
                x0, y0 = polar(cx, cy, R * 0.9, k * 45 + t * 40); x1, y1 = polar(cx, cy, R * 1.1, k * 45 + t * 40)
                c.create_line(x0, y0, x1, y1, fill="#ffd700", width=2)
        self._side_text(c, d + 14, w, h, S, P)

    # ── 3. Tomoe Eye ────────────────────────────────────────────────────────
    def _tomoe_shape(self, c, cx, cy, rr, rh, ang, col):
        hx, hy = polar(cx, cy, rr, ang)
        c.create_oval(hx - rh, hy - rh, hx + rh, hy + rh, fill=col, outline="")
        outer, inner = [], []
        for k in range(11):
            s = k / 10
            th = rh * 0.92 * (1 - s) ** 0.9
            a = ang - s * 80
            outer += list(polar(cx, cy, rr + th, a)); inner = list(polar(cx, cy, rr - th, a)) + inner
        c.create_polygon(outer + inner, fill=col, outline="", smooth=True)

    def _draw_tomoe(self, c, w, h, S, P):
        t, pct, now = S["t"], S["pct"], S["now"]
        d, R, cx, cy = self._icon_geom(w, h)
        iris = lerp_color(P["fg"], P["bg"], 0.30)
        ink = lerp_color(P["bg"], "#000000", 0.85)
        c.create_oval(cx - R - 1, cy - R - 1, cx + R + 1, cy + R + 1, fill=lerp_color(P["bg"], P["fg"], 0.10), outline="")
        c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=iris, outline=P["accent"], width=2)
        rr = R * 0.56
        c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=ink)
        pr = R * 0.17
        spin = t * 55
        if S["met"]:                                                 # pattern evolves at 100%
            for k in range(3):
                a = spin * 1.4 + k * 120
                pts = [polar(cx, cy, R * 0.82, a + s * 70) for s in (0, .25, .5, .75, 1)]
                pts += [polar(cx, cy, R * 0.26, a + 55 - s * 60) for s in (0, .33, .66, 1)]
                c.create_polygon([v for p in pts for v in p], smooth=True, fill=ink, outline="")
        else:
            n = 1 if pct < 0.34 else (2 if pct < 0.67 else 3)
            for k in range(n):
                self._tomoe_shape(c, cx, cy, rr, R * 0.15, spin + k * 360 / n, ink)
        c.create_oval(cx - pr, cy - pr, cx + pr, cy + pr, fill=ink, outline="")
        c.create_oval(cx - R * 0.42, cy - R * 0.62, cx - R * 0.2, cy - R * 0.4, fill=lerp_color(iris, "#ffffff", 0.75), outline="")
        ph = now % 6.5                                               # blink
        if ph < 0.22:
            cl = math.sin(math.pi * ph / 0.22)
            y = cy - R - 2 + cl * (R + 2)
            c.create_rectangle(cx - R - 3, cy - R - 3, cx + R + 3, y, fill=P["bg"], outline="")
            c.create_rectangle(cx - R - 3, 2 * cy - y, cx + R + 3, cy + R + 3, fill=P["bg"], outline="")
            c.create_line(cx - R, y, cx + R, y, fill=P["fg"], width=2)
            c.create_line(cx - R, 2 * cy - y, cx + R, 2 * cy - y, fill=P["fg"], width=2)
        self._side_text(c, d + 14, w, h, S, P)

    # ── 4. Clockwork gears ──────────────────────────────────────────────────
    def _draw_gears(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        d, R, cx, cy = self._icon_geom(w, h)
        u = R * 0.80
        m = u * 2 * 0.72 / 14                                        # tooth module
        specs = [(14, 0.0), (9, 0.0), (7, 0.0)]
        r1p = 14 * m / 2; r2p = 9 * m / 2; r3p = 7 * m / 2
        th12 = -35.0
        g1 = (cx, cy)
        g2 = (cx + math.cos(math.radians(th12)) * (r1p + r2p), cy + math.sin(math.radians(th12)) * (r1p + r2p))
        th23 = 60.0
        g3 = (g2[0] + math.cos(math.radians(th23)) * (r2p + r3p), g2[1] + math.sin(math.radians(th23)) * (r2p + r3p))
        rot1 = t * 38
        s1, s2, s3 = 360 / 14, 360 / 9, 360 / 7
        u1 = ((th12 - rot1) / s1) % 1.0
        rot2 = th12 + 180 - s2 * ((u1 + 0.5) % 1.0)
        u2 = ((th23 - rot2) / s2) % 1.0
        rot3 = th23 + 180 - s3 * ((u2 + 0.5) % 1.0)
        body = lerp_color(P["bg"], P["fg"], 0.22)
        for (gx, gy), teeth, rp, rot, col, lit in ((g1, 14, r1p, rot1, P["fg"], True), (g2, 9, r2p, rot2, P["fg2"], False),
                                                    (g3, 7, r3p, rot3, P["bar"], False)):
            c.create_polygon(gear_points(gx, gy, rp + m * 0.55, rp - m * 0.55, teeth, rot),
                             fill=body if lit else lerp_color(P["bg"], col, 0.2), outline=col)
            hub = rp * 0.55
            c.create_oval(gx - hub, gy - hub, gx + hub, gy + hub, fill=P["bg"], outline=col)
            for k in range(4):
                a = math.radians(rot + k * 90)
                c.create_line(gx, gy, gx + math.cos(a) * hub, gy + math.sin(a) * hub, fill=col)
        self._arc_progress(c, g1[0], g1[1], r1p * 0.42, pct, P, max(2, R * 0.08))
        if P["running"] and int(t * 3) % 2 == 0:                     # steam puff
            c.create_oval(g3[0] + 3, g3[1] - r3p - 4, g3[0] + 6, g3[1] - r3p - 1, fill=lerp_color(P["bg"], "#ffffff", 0.2), outline="")
        x_text = max(g2[0] + r2p + m, g3[0] + r3p + m) + 10
        self._side_text(c, x_text, w, h, S, P)

    # ── 5. Moonlit Night ────────────────────────────────────────────────────
    def _draw_moon(self, c, w, h, S, P):
        t, pct, now = S["t"], S["pct"], S["now"]
        d, R, cx, cy = self._icon_geom(w, h)
        for sx, sy, ph in STARS:
            x, y = sx * w, sy * h
            if x < d + 6 and (x - cx) ** 2 + (y - cy) ** 2 < (R * 1.1) ** 2:
                continue
            b = 0.25 + 0.55 * (0.5 + 0.5 * math.sin(now * 1.6 + ph))
            c.create_polygon(star4(x, y, 1.6 + b), fill=lerp_color(P["bg"], "#ffffff", b * 0.8), outline="")
        mr = R * 0.82
        for k, a in ((1.6, 0.05), (1.3, 0.10)):
            if pct > 0.2:
                c.create_oval(cx - mr * k, cy - mr * k, cx + mr * k, cy + mr * k, fill=lerp_color(P["bg"], P["fg"], a * pct), outline="")
        c.create_oval(cx - mr, cy - mr, cx + mr, cy + mr, fill=lerp_color(P["bg"], P["fg"], 0.12), outline=P["dim"])
        lit = lerp_color(P["fg"], "#ffffff", 0.72)
        if pct >= 0.985:
            c.create_oval(cx - mr, cy - mr, cx + mr, cy + mr, fill=lit, outline="")
        elif pct > 0.03:
            kf = math.cos(math.pi * pct)
            pts = []
            for i in range(0, 25):
                th = math.pi * i / 24
                pts += [cx + mr * math.sin(th), cy - mr * math.cos(th)]
            for i in range(24, -1, -1):
                th = math.pi * i / 24
                pts += [cx + kf * mr * math.sin(th), cy - mr * math.cos(th)]
            c.create_polygon(pts, fill=lit, outline="")
        if pct > 0.6:
            for dx, dy, r in ((0.25, -0.2, 0.16), (-0.1, 0.3, 0.11), (0.42, 0.25, 0.08)):
                x, y = cx + dx * mr, cy + dy * mr
                c.create_oval(x - mr * r, y - mr * r, x + mr * r, y + mr * r, fill=lerp_color(lit, P["bg"], 0.22), outline="")
        s = (now % 11.0) / 0.9                                       # shooting star
        if s < 1:
            hx, hy = w * 0.97 - s * w * 0.55, 3 + s * h * 0.55
            for k in range(6):
                tx, ty = hx + k * 7, hy - k * 3.8
                c.create_line(tx, ty, tx + 7, ty - 3.8, fill=lerp_color(P["bg"], "#ffffff", 0.9 - k * 0.14), width=max(1, 3 - k * 0.4))
        self._side_text(c, d + 14, w, h, S, P)

    # ── 6. Power Aura ───────────────────────────────────────────────────────
    def _draw_aura(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        yb = h * 0.80
        n = 34
        x0, x1 = w * 0.06, w * 0.94
        cols = (lerp_color(P["bg"], P["fg"], 0.30), lerp_color(P["bg"], P["fg2"], 0.52), lerp_color(P["bg"], lerp_color(P["fg"], "#ffffff", 0.5), 0.45))
        for layer in range(3):
            amp = h * 0.86 * (0.30 + 0.70 * pct) * (1 - 0.26 * layer)
            pts = [x0, yb]
            for i in range(n + 1):
                u = i / n
                win = math.sin(math.pi * u) ** 0.7
                tip = 0.35 + 0.65 * abs(math.sin(i * 0.95 + t * (7 + layer * 2) + layer * 2.1))
                pts += [x0 + (x1 - x0) * u, yb - amp * win * tip]
            pts += [x1, yb]
            c.create_polygon(pts, fill=cols[layer], outline="")
        if P["running"]:
            rng = random.Random(int(S["now"] * 14))
            for _ in range(5):
                y = rng.uniform(4, h * 0.7); ln = rng.uniform(6, 18)
                for sx, dr in ((x0 - 4, -1), (x1 + 4, 1)):
                    c.create_line(sx, y, sx + dr * ln, y, fill=lerp_color(P["bg"], P["fg"], rng.uniform(0.2, 0.5)))
        px = self._fit(S["text"], w * 0.66, h * 0.46)
        self._outlined(c, w / 2, h * 0.47, S["text"], px, "#ffffff" if not S["met"] else "#fff3b0", lerp_color(P["bg"], "#000000", 0.55))
        pl = power_level(S["el"], self._target())
        cap = "POWER OVER 9000!" if pl > 9000 else f"POWER {pl:,}"
        cpx = self._fit(cap, w * 0.8, 9, bold=True)
        if S["met"] and int(S["now"] * 8) % 2 == 0:
            c.create_text(w / 2, h - 7, text=cap, fill="#ffffff", font=self._f(cpx))
        else:
            c.create_text(w / 2, h - 7, text=cap, fill=P["bar"] if P["running"] else P["muted"], font=self._f(cpx))
        if S["met"] and int(S["now"] * 6) % 2 == 0:                  # lightning
            rng = random.Random(int(S["now"] * 6))
            for side in (0.08, 0.92):
                x, y = w * side, 2
                for _ in range(5):
                    nx, ny = x + rng.uniform(-8, 8), y + h / 5
                    c.create_line(x, y, nx, ny, fill="#ffe94d", width=2); x, y = nx, ny

    # ── 7. Mecha Sync ───────────────────────────────────────────────────────
    def _draw_mecha(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        d, R, cx, cy = self._icon_geom(w, h)
        hexr = R - 2
        verts = [polar(cx, cy, hexr, k * 60) for k in range(6)]
        for k in range(6):
            (xa, ya), (xb, yb) = verts[k], verts[(k + 1) % 6]
            c.create_line(xa, ya, xb, yb, fill=P["track"], width=4)
        total = pct * 6
        for k in range(6):
            f = clamp(total - k)
            if f <= 0:
                continue
            (xa, ya), (xb, yb) = verts[k], verts[(k + 1) % 6]
            col = lerp_color(P["bar"], P["bar2"], k / 5)
            c.create_line(xa, ya, xa + (xb - xa) * f, ya + (yb - ya) * f, fill=col, width=4)
        inner = [v for p in (polar(cx, cy, hexr * 0.68, k * 60 + t * 12) for k in range(6)) for v in p]
        c.create_polygon(inner, fill="", outline=P["dim"])
        px = self._fit(f"{int(pct * 100)}%", hexr * 1.1, R * 0.5)
        self._text(c, cx, cy + 3, f"{int(pct * 100)}%", px, P["fg"], P)
        c.create_text(cx, cy - R * 0.42, text="SYNC", fill=P["fg2"], font=self._f(max(7, R * 0.22)))
        x0 = d + 16
        avail = w - x0 - 4
        tpx = self._fit(S["text"], avail, h * 0.34)
        self._text(c, x0, h * 0.36, S["text"], tpx, P["fg"], P, anchor="w")
        blink = (int(S["now"] * 1.5) % 2 == 0) or not P["running"]
        state = "STANDBY" if not P["running"] else ("DONE" if S["met"] else "ACTIVE")
        c.create_oval(x0, h * 0.62 - 2.5, x0 + 5, h * 0.62 + 2.5, fill=(P["accent"] if blink else P["ghost"]), outline="")
        cap = f"RANK {rank_for(pct)} · {state}"
        cpx = self._fit(cap, avail - 12, max(7, h * 0.15), bold=False)
        c.create_text(x0 + 9, h * 0.62, text=cap, fill=P["bar"] if P["running"] else P["muted"],
                      font=self._f(cpx, False), anchor="w")
        sy0, sy1 = h - 6, h - 2                                      # scrolling hazard stripes
        off = (t * 14) % 10
        c.create_rectangle(x0, sy0, w - 4, sy1, fill=P["ghost"], outline="")
        xx = x0 - 10 + off
        while xx < w - 4:
            a, b = max(x0, xx), min(w - 4, xx + 5)
            if b > a:
                c.create_polygon(a, sy1, b, sy1, min(w - 4, b + 3), sy0, min(w - 4, a + 3), sy0, fill=P["accent"], outline="")
            xx += 10
        for (bx, by, sx, sy) in ((2, 2, 1, 1), (w - 2, 2, -1, 1), (2, h - 2, 1, -1), (w - 2, h - 2, -1, -1)):
            c.create_line(bx, by, bx + 7 * sx, by, fill=P["accent"]); c.create_line(bx, by, bx, by + 7 * sy, fill=P["accent"])

    # ── 8. Neko Blob ────────────────────────────────────────────────────────
    def _heart(self, c, x, y, s, col):
        c.create_oval(x - s, y - s * 0.9, x, y + s * 0.2, fill=col, outline="")
        c.create_oval(x, y - s * 0.9, x + s, y + s * 0.2, fill=col, outline="")
        c.create_polygon(x - s * 0.95, y - s * 0.15, x + s * 0.95, y - s * 0.15, x, y + s * 1.05, fill=col, outline="")

    def _draw_kawaii(self, c, w, h, S, P):
        t, pct, now = S["t"], S["pct"], S["now"]
        d, R, cx, cy0 = self._icon_geom(w, h)
        running = P["running"]
        ph = abs(math.sin(t * 3.2)) if running else 0.0
        cy = cy0 + R * 0.05 - ph * R * 0.22
        sx, sy = 1 + 0.10 * (1 - ph), 1 - 0.10 * (1 - ph)
        rx, ry = R * 0.86 * sx, R * 0.74 * sy
        gy = cy0 + R * 0.86
        c.create_oval(cx - rx * (0.7 + 0.3 * (1 - ph)), gy - 2, cx + rx * (0.7 + 0.3 * (1 - ph)), gy + 2,
                      fill=lerp_color(P["bg"], "#000000", 0.5), outline="")
        body = lerp_color(P["fg"], "#ffffff", 0.45) if running else lerp_color(P["fg"], P["bg"], 0.35)
        edge = lerp_color(body, "#000000", 0.35)
        for sgn in (-1, 1):                                          # cat ears
            ex = cx + sgn * rx * 0.62
            c.create_polygon(ex - sgn * rx * 0.34, cy - ry * 0.62, ex + sgn * rx * 0.16, cy - ry * 1.28,
                             ex + sgn * rx * 0.30, cy - ry * 0.55, fill=body, outline=edge)
            c.create_polygon(ex - sgn * rx * 0.20, cy - ry * 0.68, ex + sgn * rx * 0.12, cy - ry * 1.08,
                             ex + sgn * rx * 0.22, cy - ry * 0.62, fill=lerp_color(body, "#ff8fc0", 0.6), outline="")
        c.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, fill=body, outline=edge, width=1.5)
        c.create_oval(cx - rx * 0.62, cy - ry * 0.82, cx - rx * 0.2, cy - ry * 0.5, fill=lerp_color(body, "#ffffff", 0.7), outline="")
        ex_off, ey = rx * 0.42, cy - ry * 0.08
        ink = lerp_color(P["bg"], "#000000", 0.7)
        asleep = (not running)
        blink = (now % 4.3) < 0.14
        for sgn in (-1, 1):
            ex = cx + sgn * ex_off
            if asleep or blink:
                c.create_line(ex - 3.2, ey, ex + 3.2, ey, fill=ink, width=2, capstyle="round")
            elif S["met"]:                                           # ^ ^
                c.create_line(ex - 3.4, ey + 2, ex, ey - 2.4, ex + 3.4, ey + 2, fill=ink, width=2, capstyle="round")
            else:
                c.create_oval(ex - 2.8, ey - 3.6, ex + 2.8, ey + 3.6, fill=ink, outline="")
                c.create_oval(ex - 1.8, ey - 2.6, ex - 0.2, ey - 1.0, fill="#ffffff", outline="")
            bl = clamp(pct * 1.6)
            c.create_oval(ex - 4 + sgn * 1.5, ey + 4.2, ex + 4 + sgn * 1.5, ey + 7.2,
                          fill=lerp_color(body, "#ff6fa8", 0.25 + 0.55 * bl), outline="")
        my = cy + ry * 0.36
        if asleep:
            c.create_oval(cx - 1.5, my - 1, cx + 1.5, my + 2, fill=ink, outline="")
            for i, (dx, dy, s) in enumerate(((12, -8, 8), (20, -17, 10))):
                c.create_text(cx + rx * 0.4 + dx * 0.6, cy - ry * 0.5 + dy * 0.6 - (now * 6 + i * 4) % 6, text="z", fill=P["muted"],
                              font=self._f(s))
        elif S["met"] or pct >= 0.9:
            c.create_arc(cx - 4.5, my - 4, cx + 4.5, my + 5, start=180, extent=180, fill=ink, outline=ink, style="chord")
        elif pct >= 0.4:
            c.create_arc(cx - 3.5, my - 3.5, cx + 3.5, my + 3, start=200, extent=140, style="arc", outline=ink, width=2)
        else:
            c.create_arc(cx - 3, my - 2, cx, my + 2, start=180, extent=180, style="arc", outline=ink, width=1.5)
            c.create_arc(cx, my - 2, cx + 3, my + 2, start=180, extent=180, style="arc", outline=ink, width=1.5)
        if S["met"]:
            for i in range(3):
                u = ((t * 0.6 + i / 3) % 1.0)
                self._heart(c, cx - rx + i * rx, cy - ry * 1.2 - u * 14, 2.6 + i % 2, lerp_color("#ff5d8f", P["bg"], u ** 2))
        self._side_text(c, d + 14, w, h, S, P)

    # ── 9. Torii Dawn ───────────────────────────────────────────────────────
    def _draw_torii(self, c, w, h, S, P):
        t, pct, now = S["t"], S["pct"], S["now"]
        d, R, cx0, cy = self._icon_geom(w, h)
        aw = d * 1.12
        x0, y0, x1, y1 = 4, 3, 4 + aw, h - 3
        hor = y0 + (y1 - y0) * 0.66
        night_top = lerp_color(P["bg"], "#000000", 0.4)
        night_hor = lerp_color(P["bg"], P["fg2"], 0.30)
        day_top = lerp_color(P["bg"], P["fg2"], 0.55)
        day_hor = lerp_color(P["fg"], "#ffd9a0", 0.35)
        top_c, hor_c = lerp_color(night_top, day_top, pct), lerp_color(night_hor, day_hor, pct)
        bands = 10
        for i in range(bands):
            ya, yb = y0 + (hor - y0) * i / bands, y0 + (hor - y0) * (i + 1) / bands
            c.create_rectangle(x0, ya, x1, yb + 1, fill=lerp_color(top_c, hor_c, i / (bands - 1)), outline="")
        for sx, sy, ph in STARS[:10]:
            a = (1 - pct) * (0.4 + 0.5 * math.sin(now * 1.7 + ph))
            if a > 0.05:
                x, y = x0 + sx * aw, y0 + sy * (hor - y0) * 0.8
                c.create_oval(x - 0.8, y - 0.8, x + 0.8, y + 0.8, fill=lerp_color(top_c, "#ffffff", a), outline="")
        sun_r = R * 0.34
        sun_cx = x0 + aw * 0.5
        sun_y = (hor + sun_r * 0.9) + ((y0 + sun_r + 5) - (hor + sun_r * 0.9)) * ease_out(pct)
        sun = lerp_color(P["fg"], "#ffffff", 0.35 if not S["met"] else 0.1)
        for k, a in ((2.2, 0.10), (1.6, 0.20)):
            c.create_oval(sun_cx - sun_r * k, sun_y - sun_r * k, sun_cx + sun_r * k, sun_y + sun_r * k,
                          fill=lerp_color(hor_c, sun, a), outline="")
        c.create_oval(sun_cx - sun_r, sun_y - sun_r, sun_cx + sun_r, sun_y + sun_r, fill=sun, outline="")
        water = lerp_color(P["bg"], "#000000", 0.3)
        c.create_rectangle(x0, hor, x1, y1, fill=lerp_color(water, hor_c, 0.18), outline="")
        for i in range(5):                                           # shimmering reflection
            yy = hor + 3 + i * (y1 - hor - 4) / 5
            wd = (sun_r * (1.6 - i * 0.2)) * (0.6 + 0.4 * math.sin(t * 2.5 + i * 1.3))
            c.create_line(sun_cx - wd, yy, sun_cx + wd, yy, fill=lerp_color(water, sun, 0.5 - i * 0.08))
        sil = lerp_color(P["bg"], "#000000", 0.6)
        px1, px2 = x0 + aw * 0.34, x0 + aw * 0.66
        ty = y0 + (hor - y0) * 0.28
        pw = max(2.5, aw * 0.045)
        c.create_polygon(x0 + aw * 0.12, ty - 3, x1 - aw * 0.12, ty - 3, x1 - aw * 0.06, ty - 7, x0 + aw * 0.06, ty - 7,
                         x0 + aw * 0.12, ty - 3, fill=sil, outline="")                       # kasagi
        c.create_polygon(x0 + aw * 0.06, ty - 7, x1 - aw * 0.06, ty - 7, x1 - aw * 0.12, ty - 1, x0 + aw * 0.12, ty - 1, fill=sil, outline="")
        c.create_rectangle(x0 + aw * 0.20, ty + 5, x1 - aw * 0.20, ty + 5 + pw * 0.9, fill=sil, outline="")  # nuki
        for px in (px1, px2):
            c.create_polygon(px - pw / 2, ty, px + pw / 2, ty, px + pw / 2 + 1, hor + 2, px - pw / 2 - 1, hor + 2, fill=sil, outline="")
            c.create_line(px, hor + 2, px, y1 - 3, fill=lerp_color(water, sil, 0.5))
        c.create_rectangle(x0, y0, x1, y1, outline=P["dim"])
        self._side_text(c, x1 + 12, w, h, S, P)

    # ── 10. Lantern Festival ────────────────────────────────────────────────
    def _draw_lantern(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        n = max(1, min(10, int(math.ceil(self._target() / 3600.0))))
        px = self._fit(S["text"], w * 0.60, h * 0.40)
        self._text(c, w / 2, h * 0.27, S["text"], px, P["fg"], P)
        slot = (w - 12) / n
        bw = min(slot * 0.72, h * 0.30)
        bh = bw * 1.22
        base_y = h * 0.74
        warm = lerp_color(P["fg2"], "#ffb347", 0.35)
        for i in range(n):
            f = clamp(pct * n - i)
            x = 6 + slot * (i + 0.5)
            y = base_y + (math.sin(t * 1.4 + i * 0.8) * 2.2 if P["running"] else 0)
            flick = 0.85 + 0.15 * math.sin(t * 7 + i * 1.9)
            c.create_line(x, y - bh / 2 - 6, x, y - bh / 2, fill=P["dim"])
            if f > 0.02:
                g = f * flick
                c.create_oval(x - bw * 1.1, y - bh * 0.9, x + bw * 1.1, y + bh * 0.9, fill=lerp_color(P["bg"], warm, 0.12 * g), outline="")
                body = lerp_color(P["bg"], lerp_color(warm, P["fg"], i / max(1, n - 1)), 0.25 + 0.7 * g)
                oc = lerp_color(body, "#ffffff", 0.3)
            else:
                body, oc = P["ghost"], P["dim"]
            c.create_oval(x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2, fill=body, outline=oc)
            c.create_oval(x - bw * 0.18, y - bh / 2, x + bw * 0.18, y + bh / 2, outline=lerp_color(body, "#000000", 0.35))
            cap = lerp_color(P["bg"], "#000000", 0.5)
            c.create_rectangle(x - bw * 0.3, y - bh / 2 - 1.5, x + bw * 0.3, y - bh / 2 + 1, fill=cap, outline="")
            c.create_rectangle(x - bw * 0.3, y + bh / 2 - 1, x + bw * 0.3, y + bh / 2 + 1.5, fill=cap, outline="")
            c.create_line(x, y + bh / 2 + 1.5, x, y + bh / 2 + 5, fill=oc)
            if f > 0.3 and P["running"]:
                u = (t * 0.5 + i * 0.37) % 1.0
                ex = x + math.sin(t * 2 + i) * 3
                c.create_oval(ex - 0.9, y - bh / 2 - u * 12 - 2, ex + 0.9, y - bh / 2 - u * 12, fill=lerp_color(warm, P["bg"], u), outline="")

    # ── 11. Blade Slash ─────────────────────────────────────────────────────
    def _draw_slash(self, c, w, h, S, P):
        t, pct, now = S["t"], S["pct"], S["now"]
        xa, ya, xb, yb = 8, h - 5, w - 8, 5
        c.create_line(xa, ya, xb, yb, fill=P["track"], width=2)
        dx, dy = xb - xa, yb - ya
        ln = math.hypot(dx, dy)
        nx, ny = -dy / ln, dx / ln

        def blade(p0, p1, wid, col, steps=14):
            up, dn = [], []
            for i in range(steps + 1):
                s = i / steps
                x, y = xa + dx * (p0 + (p1 - p0) * s), ya + dy * (p0 + (p1 - p0) * s)
                wd = wid * (math.sin(math.pi * (0.1 + 0.9 * s)) ** 0.8)
                up.append((x + nx * wd, y + ny * wd)); dn.append((x - nx * wd, y - ny * wd))
            c.create_polygon([v for p in up + dn[::-1] for v in p], fill=col, outline="")

        if pct > 0.01:
            blade(0, pct, h * 0.30, lerp_color(P["bg"], P["fg"], 0.22))
            blade(0, pct, h * 0.17, lerp_color(P["fg"], P["fg2"], 0.4))
            blade(0, pct, h * 0.06, "#ffffff")
            if P["running"]:
                g = (t * 0.7) % 1.3 * pct
                if g < pct:
                    gx, gy = xa + dx * g, ya + dy * g
                    c.create_polygon(star4(gx, gy, 5), fill="#ffffff", outline="")
            tipx, tipy = xa + dx * pct, ya + dy * pct
            if P["running"]:
                for _ in range(6):
                    a = random.uniform(0, math.tau); ln2 = random.uniform(3, 10)
                    c.create_line(tipx, tipy, tipx + math.cos(a) * ln2, tipy + math.sin(a) * ln2,
                                  fill=random.choice(["#ffffff", P["fg"], P["fg2"]]))
        if S["met"] and int(now * 7) % 2 == 0:
            c.create_line(xa, yb, xb, ya, fill="#ffd700", width=3)
            c.create_line(xa, yb, xb, ya, fill="#ffffff", width=1)
        px = self._fit(S["text"], w * 0.62, h * 0.66)
        self._outlined(c, w / 2, h / 2, S["text"], px, "#ffffff" if P["running"] else P["fg"], lerp_color(P["bg"], "#000000", 0.6))

    # ── 12. Kanji Hanko ─────────────────────────────────────────────────────
    def _draw_kanji(self, c, w, h, S, P):
        t, now = S["t"], S["now"]
        st = self._anim_state.setdefault("kanji", {"m": -1, "t0": -9.0})
        if st["m"] != S["m"]:
            st["m"], st["t0"] = S["m"], now
        bounce = clamp((now - st["t0"]) / 0.35)
        sc = 1 + 0.25 * math.sin(math.pi * bounce) if bounce < 1 else 1.0
        d = min(h * 0.80, w * 0.27)
        sx, sy = d / 2 + 6, h / 2
        half = d / 2 * sc
        red = "#d62839" if P["running"] else lerp_color(P["muted"], P["bg"], 0.3)
        c.create_polygon(rrect_points(sx - half, sy - half, sx + half, sy + half, 4), smooth=True, fill=red, outline=lerp_color(red, "#ffffff", 0.35))
        c.create_polygon(rrect_points(sx - half + 3, sy - half + 3, sx + half - 3, sy + half - 3, 3), smooth=True, fill="", outline=lerp_color(red, "#ffffff", 0.55))
        fam = self._cjk_family()
        gl = "終" if S["met"] else "時"
        c.create_text(sx, sy, text=gl, fill="#fff5f5", font=(fam, -int(d * 0.62 * sc), "bold"), angle=-6)
        x0 = d + 22
        avail = w - x0 - 4
        if S["waiting"]:
            txt = "休み" if S.get("off") else "待機"
        else:
            hh, mm = S["h"], S["m"]
            txt = (("+" if S["over"] else "") + (f"{kanji_num(hh)}時" if hh else "") + f"{kanji_num(mm)}分")
        px = self._fit_exact(txt, avail, h * 0.46, family=fam)
        font = (fam, -px, "bold")
        if P["glowing"]:
            for ddx, ddy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                c.create_text(x0 + ddx, h * 0.38 + ddy, text=txt, fill=lerp_color(P["bg"], P["fg"], 0.30), font=font, anchor="w")
        c.create_text(x0, h * 0.38, text=txt, fill=P["fg"], font=font, anchor="w")
        sub = S["clock"]
        full = sub + f" · {int(S['pct'] * 100)}%"
        spx = self._fit(full, avail, h * 0.24, bold=False)
        c.create_text(x0, h * 0.74, text=full, fill=P["bar"] if P["running"] else P["muted"],
                      font=self._f(spx, False), anchor="w")
        c.create_line(x0, h * 0.60, w - 6, h * 0.60, fill=P["dim"])
