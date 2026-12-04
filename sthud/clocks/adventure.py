"""Anime clock skins: powers, One Piece voyage and friends."""
import math
import random
import wave

from .registry import ClockSpec
from ..sound import N
from ..util import clamp, ease_out, lerp_color, polar, rrect_points, star4
from ..voyage import (
    ROUTE, _ISLAND_TINT, _SKY_BOT, _SKY_TOP, _SUN_COL, mix_multi, new_voyage, valid_voyage, voyage_progress,
)


CLOCKS = (
    ClockSpec('beam', 'Energy Beam', '☄', (172, 62), 'adv',
              'Charge the orb, fire the beam across', finale='beam', order=26),
    ClockSpec('vortex', 'Spiral Orb', '🌀', (172, 66), 'adv',
              'A spiral energy sphere', finale='powerup', order=27),
    ClockSpec('wave', 'Wave Slash', '🌊', (172, 54), 'adv',
              'A crashing wave slash fills the strip', finale='slash', order=28),
    ClockSpec('seals', 'Seal Chain', '🔗', (172, 52), 'adv',
              'A chain of hand seals lights up', finale='summon', order=29),
    ClockSpec('dome', 'Barrier Dome', '🌐', (172, 62), 'magic',
              'A barrier dome closes around the time', finale='summon', order=30),
    ClockSpec('voyage', 'One Piece Voyage', '⛵', (212, 80), 'adv',
              "A ship sails today's canon One Piece route", finale='voyage', order=31),
    ClockSpec('ninja', 'Ninja Scroll', '📜', (172, 52), 'adv',
              'A scroll unrolls as the day goes', finale='slash', order=32),
    ClockSpec('hexshield', 'Hex Shield', '⬢', (172, 60), 'tech',
              'A hex force-field charging up', finale='sync', order=33),
    ClockSpec('court', 'Court Shot', '🏀', (172, 62), 'sport',
              'A basketball arcs towards the hoop', finale='dunk', order=34),
    ClockSpec('idol', 'Idol Stage', '🎤', (172, 58), 'tech',
              'Idol-stage equalizer lights up', finale='concert', order=35),
    ClockSpec('wand', 'Star Wand', '🪄', (172, 66), 'magic',
              'A star wand, magic burst at the goal', finale='summon', order=36),
    ClockSpec('slime', 'Slime Hop', '🟢', (172, 58), 'cute',
              'A slime hops towards the treasure', finale='party', order=37),
    ClockSpec('train', 'Sky Train', '🚂', (172, 56), 'cute',
              'A night train through the stars', finale='train', order=38),
)


SEAL_GLYPHS = "子丑寅卯辰巳午未申酉戌亥"


class AnimeMoreMixin:

    # ── shared helpers ──────────────────────────────────────────────────────
    def _halo(self, c, cx, cy, r, col, P, steps=4, strength=0.40):
        """Soft glow made of stacked translucent-looking discs (colour blended towards the backdrop)."""
        for k in range(steps, 0, -1):
            rr = r * (1 + 0.55 * k)
            a = strength * (1 - k / (steps + 1)) ** 1.3
            c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill=lerp_color(P["bg"], col, a), outline="")

    def _spark_burst(self, c, x, y, rmin, rmax, n, seed, cols, width=1):
        rng = random.Random(seed)
        for _ in range(n):
            a = rng.uniform(0, math.tau)
            r0, r1 = rng.uniform(rmin, rmax * 0.5), rng.uniform(rmax * 0.6, rmax)
            c.create_line(x + math.cos(a) * r0, y + math.sin(a) * r0, x + math.cos(a) * r1, y + math.sin(a) * r1,
                          fill=rng.choice(cols), width=width)

    def _hour_ticks_line(self, c, x0, x1, y, hh, P):
        n = int(self._target() // 3600)
        for k in range(1, n + 1):
            x = x0 + (x1 - x0) * k * 3600 / self._target()
            if x0 < x < x1 - 1:
                c.create_line(x, y - hh, x, y + hh, fill=P["dim"])

    # ═════════════════════════════════════════════════════════════════
    # 1. Energy Beam - a charge orb fires a beam that creeps to the far end
    # ═════════════════════════════════════════════════════════════════
    def _draw_beam(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        u = max(0.8, h / 60)
        col, col2 = P["fg"], P["fg2"]
        px = self._fit(S["text"], w * 0.62, h * 0.36)
        self._text(c, w / 2, h * 0.24, S["text"], px, col, P)
        by, x0, x1 = h * 0.73, w * 0.085, w - 9
        c.create_line(x0, by, x1, by, fill=P["track"], width=max(2, 3 * u), dash=(3, 4))
        self._hour_ticks_line(c, x0, x1, by, 3 * u, P)
        L = (x1 - x0) * pct
        tip = x0 + L
        th = h * (0.095 + 0.045 * pct)
        orr = h * 0.15 * (1 + 0.14 * math.sin(t * 7.5))           # charge orb at the emitter
        hr = th * 1.45 * (1 + 0.15 * math.sin(t * 18))
        self._halo(c, x0, by, orr, col2, P, 3, 0.45)              # halos first so they never hide the beam
        if pct > 0.004:
            self._halo(c, tip, by, hr, col, P, 2, 0.40)
            N = max(6, int(L / 5))
            layers = ((1.0, lerp_color(P["bg"], col, 0.40)), (0.66, lerp_color(col, col2, 0.45)), (0.30, "#ffffff"))
            for li, (k, colr) in enumerate(layers):
                top, bot = [], []
                for i in range(N + 1):
                    s = i / N
                    wob = 1 + (0.14 * math.sin(t * 22 - i * 0.9 + li) if run else 0)
                    hh = th * k * wob * (0.45 + 0.55 * min(1.0, s * 5))
                    top.append((x0 + L * s, by - hh))
                    bot.append((x0 + L * s, by + hh))
                c.create_polygon([v for p in top + bot[::-1] for v in p], fill=colr, outline="")
            if run:                                              # energy pulses racing to the tip
                for j in range(3):
                    xx = x0 + L * ((t * 0.9 + j / 3) % 1.0)
                    c.create_oval(xx - 3 * u, by - th * 0.45, xx + 3 * u, by + th * 0.45,
                                  fill=lerp_color(col, "#ffffff", 0.7), outline="")
            c.create_oval(tip - hr, by - hr, tip + hr, by + hr, fill=lerp_color(col, "#ffffff", 0.45), outline="")
            c.create_oval(tip - hr * 0.55, by - hr * 0.55, tip + hr * 0.55, by + hr * 0.55, fill="#ffffff", outline="")
            if run:
                self._spark_burst(c, tip, by, hr, hr * 2.2, 6, int(now * 14), ["#ffffff", col, col2])
        c.create_oval(x0 - orr, by - orr, x0 + orr, by + orr, fill=lerp_color(col2, "#ffffff", 0.5), outline=col)
        c.create_oval(x0 - orr * 0.5, by - orr * 0.5, x0 + orr * 0.5, by + orr * 0.5, fill="#ffffff", outline="")
        if run:                                                    # particles being sucked into the orb
            for j in range(6):
                ph = (t * 1.3 + j / 6) % 1.0
                a = j * 1.05 + 0.4
                rr = orr * (3.2 - 2.6 * ph)
                xx, yy = x0 + math.cos(a) * rr, by + math.sin(a) * rr * 0.8
                c.create_oval(xx - 1, yy - 1, xx + 1, yy + 1, fill=lerp_color(P["bg"], "#ffffff", 0.3 + 0.6 * ph), outline="")
        if S["met"]:                                               # the blast hits the far end
            ph = (now * 1.6) % 1.0
            for k in range(2):
                rr = (ph + k * 0.5) % 1.0 * h * 0.62
                c.create_oval(x1 - rr, by - rr, x1 + rr, by + rr,
                              outline=lerp_color("#ffd700", P["bg"], ((ph + k * 0.5) % 1.0) ** 1.5), width=2)
            self._halo(c, x1, by, h * 0.12, "#ffd700", P, 3, 0.6)

    # ═════════════════════════════════════════════════════════════════
    # 2. Spiral Orb - a spinning energy sphere that swells as the day fills
    # ═════════════════════════════════════════════════════════════════
    def _draw_vortex(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        d, R, cx, cy = self._icon_geom(w, h)
        u = max(0.8, h / 66)
        col, col2 = P["fg"], P["fg2"]
        self._arc_progress(c, cx, cy, R - 1.5, pct, P, max(2, R * 0.07))
        rr = R * 0.80 * (0.42 + 0.58 * pct) * (1 + (0.03 * math.sin(t * 9) if run else 0))
        self._halo(c, cx, cy, rr, col, P, 4, 0.5)
        c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill=lerp_color(P["bg"], col, 0.30), outline=lerp_color(col, "#ffffff", 0.4))
        arms = 5
        for a in range(arms):
            pts = []
            for i in range(0, 25):
                s = i / 24
                ang = a * 360 / arms + t * 150 * (1.25 - s) + s * 250
                x, y = polar(cx, cy, rr * 0.96 * s, ang)
                pts += [x, y]
            c.create_line(*pts, smooth=True, fill=lerp_color(col, col2, 0.5), width=max(2, 4 * u))
            c.create_line(*pts, smooth=True, fill=lerp_color(col2, "#ffffff", 0.75), width=max(1, 1.4 * u))
        core = rr * 0.30
        self._halo(c, cx, cy, core, "#ffffff", P, 2, 0.5)
        c.create_oval(cx - core, cy - core, cx + core, cy + core, fill="#ffffff", outline="")
        if run:                                                    # orbiting sparks
            for k in range(5):
                x, y = polar(cx, cy, min(R - 3, rr * 1.18 + 3), t * 70 + k * 72)
                c.create_polygon(star4(x, y, 2.4 * u), fill=lerp_color(col2, "#ffffff", 0.6), outline="")
        if S["met"]:
            for k in range(10):
                x0, y0 = polar(cx, cy, R * 0.95, k * 36 + t * 50)
                x1, y1 = polar(cx, cy, R * 1.12, k * 36 + t * 50)
                c.create_line(x0, y0, x1, y1, fill="#ffd700", width=2)
        self._side_text(c, d + 14, w, h, S, P)

    # ═════════════════════════════════════════════════════════════════
    # 3. Wave Slash - traditional wave scales light up behind a crescent slash
    # ═════════════════════════════════════════════════════════════════
    def _draw_wave(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        rs = max(7.0, h * 0.21)
        rows = int(h / (rs * 0.5)) + 3
        cols = int(w / (2 * rs)) + 3
        head = w * pct
        for r in range(rows):
            y = r * rs * 0.5 + rs * 0.1
            depth = r / max(1, rows - 1)
            off = rs if r % 2 else 0
            for k in range(-1, cols):
                x = off + k * 2 * rs
                lit = x <= head
                if lit:
                    ph = (0.5 + 0.5 * math.sin(t * 2.4 + x * 0.07 + r * 0.9)) if run else 0.5
                    base = lerp_color(bg, lerp_color(col2, col, ph), 0.28 + 0.50 * depth)
                else:
                    base = lerp_color(bg, P["dim"], 0.55 + 0.35 * depth)
                edge = lerp_color(base, bg, 0.55)
                for j, f in enumerate((1.0, 0.68, 0.36)):
                    fc = base if j % 2 == 0 else lerp_color(base, "#ffffff", 0.22 if lit else 0.06)
                    c.create_oval(x - rs * f, y - rs * f, x + rs * f, y + rs * f, fill=fc, outline=edge)
        if pct > 0.01:                                             # the slash itself
            hx = clamp(head, rs, w - 3)
            ar = h * 0.62
            outer, inner = [], []
            for i in range(13):
                a = math.radians(-62 + 124 * i / 12)
                outer.append((hx + math.cos(a) * ar - ar * 0.55, h / 2 + math.sin(a) * ar))
            for i in range(12, -1, -1):
                a = math.radians(-62 + 124 * i / 12)
                inner.append((hx + math.cos(a) * ar * 0.86 - ar * 0.55 - ar * 0.10 * math.cos(a), h / 2 + math.sin(a) * ar * 0.98))
            pts = [v for p in outer + inner for v in p]
            c.create_polygon(pts, fill=lerp_color(col, "#ffffff", 0.8), outline=lerp_color(col, bg, 0.2))
            if run:                                                # spray
                rng = random.Random(int(now * 9))
                for _ in range(5):
                    c.create_oval(hx + rng.uniform(-4, 9), h / 2 + rng.uniform(-ar * 0.7, ar * 0.7),
                                  hx + rng.uniform(5, 12), h / 2 + rng.uniform(-ar * 0.7, ar * 0.7) + 2, fill="#ffffff", outline="")
        px = self._fit(S["text"], w * 0.62, h * 0.52)
        self._outlined(c, w / 2, h / 2, S["text"], px, "#ffffff" if run else P["fg"], lerp_color(bg, "#000000", 0.7))

    # ═════════════════════════════════════════════════════════════════
    # 4. Seal Chain - twelve glyph seals ignite one after another
    # ═════════════════════════════════════════════════════════════════
    def _draw_seals(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        px = self._fit(S["text"], w * 0.60, h * 0.40)
        self._text(c, w / 2, h * 0.27, S["text"], px, col, P)
        n = 12
        slot = (w - 8) / n
        rad = min(slot * 0.46, h * 0.20)
        y = h * 0.75
        fam = self._cjk_family()
        chain_y = y
        c.create_line(4 + slot / 2, chain_y, w - 4 - slot / 2, chain_y, fill=P["dim"], width=2)
        lit_end = 4 + slot / 2 + (w - 8 - slot) * clamp(pct * n / (n - 1) if n > 1 else pct)
        if pct > 0.01:
            c.create_line(4 + slot / 2, chain_y, min(lit_end, w - 4 - slot / 2), chain_y, fill=col2, width=2)
        for i in range(n):
            f = clamp(pct * n - i)
            x = 4 + slot * (i + 0.5)
            cur = (f > 0 and f < 1)
            pulse = 0.5 + 0.5 * math.sin(t * 7 + i) if run else 0.5
            if f >= 1 or S["met"]:
                body = lerp_color(bg, col, 0.55)
                edge = lerp_color(col, "#ffffff", 0.45)
                self._halo(c, x, y, rad, col, P, 2, 0.35)
                ink = "#ffffff"
            elif cur:
                body = lerp_color(bg, col2, 0.20 + 0.35 * pulse)
                edge = col2
                self._halo(c, x, y, rad, col2, P, 2, 0.25 * pulse)
                ink = lerp_color(col2, "#ffffff", 0.6)
            else:
                body, edge, ink = P["ghost"], P["dim"], P["dim"]
            c.create_oval(x - rad, y - rad, x + rad, y + rad, fill=body, outline=edge)
            c.create_text(x, y, text=SEAL_GLYPHS[i], fill=ink, font=(fam, -max(7, int(rad * 1.25)), "bold"))
        if S["met"] and int(now * 3) % 2 == 0:
            for i in range(n):
                x = 4 + slot * (i + 0.5)
                c.create_polygon(star4(x, y - rad - 2, 2.6), fill="#fff3b0", outline="")

    # ═════════════════════════════════════════════════════════════════
    # 5. Barrier Dome - a dark domain swells outward until it fills the frame
    # ═════════════════════════════════════════════════════════════════
    def _draw_dome(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        cx, cy = w / 2, h / 2
        for x in range(6, int(w), 14):                              # the world outside the barrier
            for y in range(6, int(h), 14):
                c.create_rectangle(x, y, x + 1, y + 1, fill=P["dim"], outline="")
        ex, ey = (w / 2 - 3) * (0.10 + 0.90 * ease_out(pct)), (h / 2 - 2) * (0.16 + 0.84 * ease_out(pct))
        dark = lerp_color(bg, "#000000", 0.62)
        c.create_oval(cx - ex, cy - ey, cx + ex, cy + ey, fill=dark, outline="")
        rng = random.Random(11)
        for i in range(26):                                         # drifting energy motes inside
            ang = rng.uniform(0, math.tau)
            rr = rng.uniform(0.1, 0.92)
            sp = rng.uniform(0.15, 0.45)
            a2 = ang + (t * sp if run else 0)
            x, y = cx + math.cos(a2) * ex * rr, cy + math.sin(a2) * ey * rr
            b = 0.25 + 0.55 * (0.5 + 0.5 * math.sin(now * 2 + i))
            c.create_oval(x - 0.9, y - 0.9, x + 0.9, y + 0.9, fill=lerp_color(dark, col2, b), outline="")
        for k, wd in ((0, 3), (1, 1)):                              # glowing shell
            e = 1 + 0.03 * k
            c.create_oval(cx - ex * e, cy - ey * e, cx + ex * e, cy + ey * e,
                          outline=lerp_color(col if k == 0 else col2, "#ffffff", 0.2 + 0.5 * k), width=wd)
        n = 22                                                      # rotating glyph ticks on the shell
        for i in range(n):
            a = math.radians(i * 360 / n + (t * 24 if run else 0))
            r0, r1 = 0.88, 0.96 if i % 2 else 0.99
            c.create_line(cx + math.cos(a) * ex * r0, cy + math.sin(a) * ey * r0,
                          cx + math.cos(a) * ex * r1, cy + math.sin(a) * ey * r1, fill=col)
        px = self._fit(S["text"], max(30, ex * 1.25), h * 0.42)
        self._outlined(c, cx, cy - 2, S["text"], px, "#ffffff" if not S["met"] else "#fff3b0", dark)
        if S["met"]:
            ph = (now * 1.2) % 1.0
            c.create_oval(cx - ex * (1 + ph * 0.5), cy - ey * (1 + ph * 0.5), cx + ex * (1 + ph * 0.5), cy + ey * (1 + ph * 0.5),
                          outline=lerp_color("#ffd700", bg, ph), width=2)

    # ═════════════════════════════════════════════════════════════════
    # 6. One Piece Voyage - a Straw Hat ship sails the CANON route between islands
    #    (random start island + destination picked at first login, stored in today's log entry)
    # ═════════════════════════════════════════════════════════════════
    def _vy_tone(self, col, P, amount=0.72):
        """Fixed brand colours go grey while the HUD is paused / waiting."""
        return col if P["running"] else lerp_color(col, "#6b7280", amount)

    def _vy_outlined(self, c, x, y, text, px, fill, P, anchor="center", bold=True, edge=None):
        """Text with a hard 1px outline - stays readable on any background."""
        font = self._f(px, bold)
        edge = edge or lerp_color(P["bg"], "#000000", 0.55)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            c.create_text(x + dx, y + dy, text=text, fill=edge, font=font, anchor=anchor)
        c.create_text(x, y, text=text, fill=fill, font=font, anchor=anchor)

    def _vy_sky(self, c, x0, y0, x1, y1, pct, P, n=8):
        """Time-of-day sky gradient (dawn -> day -> sunset). Returns (top, bottom)."""
        top = self._vy_tone(mix_multi(_SKY_TOP, pct), P, 0.55)
        bot = self._vy_tone(mix_multi(_SKY_BOT, pct), P, 0.55)
        for i in range(n):
            ya = y0 + (y1 - y0) * i / n
            yb = y0 + (y1 - y0) * (i + 1) / n
            c.create_rectangle(x0, ya, x1, yb + 1, fill=lerp_color(top, bot, (i + 0.5) / n), outline="")
        return top, bot

    def _vy_sun(self, c, x, y, r, pct, P):
        col = self._vy_tone(mix_multi(_SUN_COL, pct), P, 0.6)
        c.create_oval(x - r * 1.9, y - r * 1.9, x + r * 1.9, y + r * 1.9,
                      fill=lerp_color(col, mix_multi(_SKY_BOT, pct), 0.78), outline="")
        c.create_oval(x - r * 1.35, y - r * 1.35, x + r * 1.35, y + r * 1.35,
                      fill=lerp_color(col, mix_multi(_SKY_BOT, pct), 0.55), outline="")
        c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="")

    # ═════════════════════════════════════════════════════════════════════
    #  ONE PIECE  -  VOYAGE
    # ═════════════════════════════════════════════════════════════════════

    def _ensure_voyage(self, force=False):
        """Today's voyage: picked once at first login, then stored in the day entry."""
        day = self._day
        if force or not valid_voyage(day.get("voyage")):
            day["voyage"] = new_voyage()
            return True
        return False

    def _voyage_info(self, pct):
        self._ensure_voyage()
        return voyage_progress(self._day["voyage"], pct)

    def _vy_island(self, c, idx, x, y, u, P, dest=False, now=0.0, lit=True):
        """A small island silhouette sitting on the horizon at (x, y)."""
        name = ROUTE[idx][0]
        rng = random.Random(idx * 7919 + 17)
        base = self._vy_tone(_ISLAND_TINT.get(name, "#3f9a5d"), P, 0.5)
        dark = lerp_color(base, "#10261c", 0.38)
        wd = (17 + rng.random() * 8) * u
        ht = (6 + rng.random() * 5) * u
        # two overlapping humps = a tiny island with a hill
        for off, k, col in ((-0.20, 0.78, dark), (0.10, 1.0, base)):
            pts = [x + off * wd - wd * 0.42 * k, y + 1]
            for i in range(1, 8):
                t = i / 8
                pts += [x + off * wd - wd * 0.42 * k + wd * 0.84 * k * t,
                        y + 1 - ht * k * (math.sin(math.pi * t) ** 0.85) * (0.88 + 0.12 * rng.random())]
            pts += [x + off * wd + wd * 0.42 * k, y + 1]
            c.create_polygon(pts, fill=col, outline="")
        # a palm / hut on top
        tx = x - wd * 0.05
        c.create_line(tx, y - ht * 0.85, tx, y - ht * 1.5, fill=self._vy_tone("#6b4a2a", P), width=1)
        c.create_oval(tx - 2.2 * u, y - ht * 1.75, tx + 2.2 * u, y - ht * 1.35,
                      fill=self._vy_tone("#2e8b57", P), outline="")
        if dest:       # destination flag
            fx = x + wd * 0.38
            c.create_line(fx, y - ht * 0.9, fx, y - ht * 2.4, fill="#d9d9d9", width=1)
            wave = math.sin(now * 5) * 1.2 * u
            c.create_polygon(fx, y - ht * 2.4, fx + 6 * u, y - ht * 2.15 + wave, fx, y - ht * 1.9,
                             fill=self._vy_tone("#ff4d4d", P), outline="")

    def _vy_ship(self, c, x, y, u, kind, P, now):
        """Going Merry (kind='merry') or Thousand Sunny (kind='sunny'), facing right.
        (x, y) = waterline centre; u = scale."""
        def pt(*pairs):
            out = []
            for px_, py_ in zip(pairs[0::2], pairs[1::2]):
                out += [x + px_ * u, y + py_ * u]
            return out
        t = self._vy_tone
        wood, wood_d = t("#8a5a2b", P), t("#4b2f14", P)
        sail, sail_e = t("#fff6e2", P), t("#c9b78c", P)
        skull = t("#1c1c1c", P)
        if kind == "sunny":
            hull, hull_d = t("#e8a33d", P), t("#7a4a12", P)
            c.create_polygon(pt(-13, -1, -11, -6.5, 10, -6.5, 15, -8.5, 13.5, -3, 10, 1, -10, 1),
                             fill=hull, outline=hull_d)
            c.create_line(pt(-11, -6.5, 10, -6.5), fill=sail, width=1)
            for mx, mh in ((-3.5, 25), (6.5, 19)):
                c.create_line(pt(mx, -6.5, mx, -mh), fill=wood_d, width=2)
            c.create_polygon(pt(-4.5, -23, 4.8, -22, 5.5, -13.5, 4.8, -8, -4.5, -7.5), fill=sail, outline=sail_e)
            c.create_polygon(pt(7, -18, 12.5, -16.5, 13, -11, 12, -8, 7, -8), fill=sail, outline=sail_e)
            sx, sy = -0.2, -15.0
            # lion figurehead
            c.create_oval(*pt(12.8, -11.8, 19.6, -5.2), fill=t("#e0831f", P), outline="")
            c.create_oval(*pt(14.0, -10.6, 18.4, -6.4), fill=t("#ffd23f", P), outline="")
            flag_x, flag_top = -3.5, -25
        else:
            hull, hull_d = t("#8a5a2b", P), t("#4b2f14", P)
            c.create_polygon(pt(-12.5, -1, -10.5, -6.5, 8, -6.5, 14, -9.5, 12.5, -4, 9, 1, -9, 1),
                             fill=hull, outline=hull_d)
            c.create_line(pt(-10.5, -6.5, 8, -6.5), fill=t("#c79a5b", P), width=1)
            c.create_line(pt(0, -6.5, 0, -25), fill=wood_d, width=2)
            c.create_polygon(pt(-1.2, -24, 9.8, -22.6, 11, -14.5, 9.8, -8, -1.2, -7.4), fill=sail, outline=sail_e)
            sx, sy = 4.9, -15.4
            # sheep figurehead
            c.create_oval(*pt(11.8, -13.0, 17.6, -7.4), fill=t("#fff1c9", P), outline=t("#8a6b3f", P))
            c.create_oval(*pt(12.2, -13.4, 14.2, -11.6), fill=t("#fff1c9", P), outline=t("#8a6b3f", P))
            flag_x, flag_top = 0, -25
        # Straw Hat jolly roger on the main sail
        c.create_oval(*pt(sx - 3.0, sy - 2.6, sx + 3.0, sy + 3.4), fill=skull, outline="")
        c.create_oval(*pt(sx - 1.8, sy - 0.6, sx - 0.4, sy + 0.8), fill="#ffffff", outline="")
        c.create_oval(*pt(sx + 0.4, sy - 0.6, sx + 1.8, sy + 0.8), fill="#ffffff", outline="")
        c.create_oval(*pt(sx - 4.4, sy - 5.4, sx + 4.4, sy - 2.4), fill=t("#ffd54f", P), outline=t("#b98900", P))
        c.create_line(pt(sx - 3.2, sy - 3.2, sx + 3.2, sy - 3.2), fill=t("#d62828", P), width=max(1, int(u * 1.2)))
        # pennant
        c.create_polygon(pt(flag_x, flag_top, flag_x, flag_top - 4, flag_x + 6, flag_top - 2), fill=skull, outline="")

    def _draw_voyage(self, c, w, h, S, P):
        pct, now = S["pct"], S["now"]
        info = self._voyage_info(pct)
        u = h / 80.0
        start, dest, legs = info["start"], info["dest"], info["legs"]
        strip = max(18, int(h * 0.30))                    # text strip on top
        x0, x1, y0, y1 = 2, w - 2, strip, h - 2           # scene box
        hor = y0 + (y1 - y0) * 0.46                        # horizon line

        # sky + sun + clouds
        top, bot = self._vy_sky(c, x0, y0, x1, hor, pct, P)
        sun_r = max(3.0, 4.2 * u)
        sx = x0 + 18 + (x1 - x0 - 36) * pct
        sy = hor + sun_r * 0.6 - math.sin(math.pi * pct) * (hor - y0 - sun_r * 1.2)
        self._vy_sun(c, sx, sy, sun_r, pct, P)
        cloud = self._vy_tone(lerp_color("#ffffff", bot, 0.25), P)
        for k, (spd, cy_f, sz) in enumerate(((3.0, 0.30, 1.0), (2.0, 0.58, 0.75))):
            cx_ = ((now * spd + k * 97) % (w + 50)) - 25
            cy_ = y0 + (hor - y0) * cy_f
            for dx, dy, rr in ((0, 0, 5), (5, -1.5, 4), (-5, 0.5, 3.5), (10, 1, 3)):
                c.create_oval(cx_ + (dx - rr) * sz * u * 1.2, cy_ + (dy - rr * 0.55) * sz * u * 1.2,
                              cx_ + (dx + rr) * sz * u * 1.2, cy_ + (dy + rr * 0.55) * sz * u * 1.2,
                              fill=cloud, outline="")

        # clouds drift in from outside the frame - mask the margins
        c.create_rectangle(0, y0 - 1, x0, y1 + 2, fill=P["bg"], outline="")
        c.create_rectangle(x1, y0 - 1, w, y1 + 2, fill=P["bg"], outline="")

        # sea (drawn over the sun's lower half)
        sea_top = self._vy_tone(lerp_color(bot, "#1f7fbf", 0.62), P, 0.55)
        sea_bot = self._vy_tone("#0a2f55", P, 0.55)
        n = 5
        for i in range(n):
            ya = hor + (y1 - hor) * i / n
            yb = hor + (y1 - hor) * (i + 1) / n
            c.create_rectangle(x0, ya, x1, yb + 1, fill=lerp_color(sea_top, sea_bot, (i + 0.5) / n), outline="")
        wave_col = lerp_color(sea_top, "#ffffff", 0.35)
        for r in range(3):
            wy = hor + (y1 - hor) * (0.22 + 0.27 * r)
            pts = []
            for xx in range(int(x0), int(x1) + 1, 6):
                pts += [xx, wy + math.sin(xx * 0.28 + now * (1.6 + r * 0.4) + r * 2) * 1.3 * u]
            c.create_line(pts, fill=lerp_color(sea_top, wave_col, 0.5 + 0.2 * r), smooth=True)

        # route: islands + dotted course
        xl, xr = x0 + 22 * u + 8, x1 - 22 * u - 8
        lane = hor + (y1 - hor) * 0.36
        for k in range(legs + 1):
            ix = xl + (xr - xl) * k / legs
            self._vy_island(c, start + k, ix, hor, u * 1.05, P, dest=(k == legs), now=now)
        ship_x = xl + (xr - xl) * pct
        c.create_line(xl, lane + 6 * u, xr, lane + 6 * u, fill=lerp_color(sea_top, "#ffffff", 0.35), dash=(2, 4))
        if ship_x > xl + 1:
            c.create_line(xl, lane + 6 * u, ship_x, lane + 6 * u, fill=self._vy_tone("#ffe27a", P), dash=(2, 3))

        # ship (+ wake)
        bob = math.sin(now * 2.1) * 1.3 * u if P["running"] else 0.0
        ship_y = lane + 4 * u + bob
        if P["running"] and not info["arrived"]:
            for i in range(4):
                fx = ship_x - (14 + i * 6) * u
                c.create_line(fx, ship_y + 2 * u, fx - 5 * u, ship_y + 2 * u,
                              fill=lerp_color(sea_top, "#ffffff", 0.75 - i * 0.16))
        self._vy_ship(c, ship_x, ship_y, u * 1.08, info["ship"], P, now)

        # scene frame + island labels
        c.create_rectangle(x0, y0, x1, y1, outline=lerp_color(P["bg"], P["fg"], 0.30))
        lpx = max(7, int(h * 0.105))
        a, b = ROUTE[start][1], ROUTE[dest][1]
        self._vy_outlined(c, x0 + 4, y1 - lpx * 0.85, a, lpx, "#eef6ff", P, anchor="w", bold=False)
        self._vy_outlined(c, x1 - 4, y1 - lpx * 0.85, b, lpx, "#fff2b8", P, anchor="e", bold=False)

        # top strip: time (left) + where we're headed (right)
        px = self._fit(S["text"], w * 0.44, strip * 0.82)
        self._text(c, 4, strip / 2, S["text"], px, P["fg"], P, anchor="w")
        if info["arrived"]:
            l1, l2, col = "LAND HO!", f"Arrived: {ROUTE[dest][1]}", "#ffd700"
        else:
            l1 = f"→ {ROUTE[info['nxt']][1]}"
            l2 = f"{int(pct * 100)}% · island {info['leg'] + 1}/{legs}"
            col = P["fg2"] if P["running"] else P["muted"]
        p1 = self._fit(l1, w * 0.48, strip * 0.46)
        p2 = self._fit(l2, w * 0.48, strip * 0.38, bold=False)
        c.create_text(w - 5, strip * 0.30, text=l1, fill=col, font=self._f(p1), anchor="e")
        c.create_text(w - 5, strip * 0.76, text=l2, fill=P["bar"] if P["running"] else P["muted"],
                      font=self._f(p2, False), anchor="e")

    # ═════════════════════════════════════════════════════════════════
    # 7. Ninja Scroll - the scroll unrolls, a throwing star rides the edge
    # ═════════════════════════════════════════════════════════════════
    def _draw_ninja(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        u = max(0.8, h / 52)
        rollw = 10.0 * u
        top, bot = h * 0.16, h * 0.84
        x_left, x_full = 4 + rollw, w - 4 - rollw
        xe = x_left + (x_full - x_left) * pct
        paper_dim = lerp_color(bg, P["dim"], 0.55)
        c.create_rectangle(x_left, top + 3, x_full, bot - 3, fill=lerp_color(bg, "#000000", 0.2), outline=P["dim"], dash=(2, 3))
        if pct > 0.004:
            paper = lerp_color("#e8d6a8", col, 0.10) if run else lerp_color("#cfc7b0", P["muted"], 0.3)
            ink = lerp_color("#2b1a10", bg, 0.15)
            c.create_rectangle(x_left, top + 3, xe, bot - 3, fill=paper, outline=lerp_color(paper, "#6b4a2a", 0.5))
            c.create_line(x_left, top + 6, xe, top + 6, fill=lerp_color(paper, "#8d5a2b", 0.55))
            c.create_line(x_left, bot - 6, xe, bot - 6, fill=lerp_color(paper, "#8d5a2b", 0.55))
            rng = random.Random(5)
            for i in range(9):                                      # brush strokes on the paper
                xx = x_left + (x_full - x_left) * (i + 0.5) / 9
                if xx < xe - 4:
                    yy = rng.uniform(top + 9, bot - 9)
                    c.create_line(xx - 4, yy, xx + 4, yy + rng.uniform(-3, 3), fill=lerp_color(paper, ink, 0.35), width=2)
        def roll(x, lit):
            c.create_rectangle(x - rollw / 2, top, x + rollw / 2, bot, fill=lerp_color("#c9a16a", bg, 0.15 if lit else 0.5), outline=lerp_color("#6b4a2a", bg, 0.1))
            c.create_rectangle(x - rollw / 2 + 2, top, x - rollw / 2 + 4, bot, fill=lerp_color("#f0d9a8", bg, 0.1 if lit else 0.5), outline="")
            c.create_oval(x - rollw / 2 - 1, top - 3, x + rollw / 2 + 1, top + 3, fill=lerp_color("#8d5a2b", bg, 0.1), outline="")
            c.create_oval(x - rollw / 2 - 1, bot - 3, x + rollw / 2 + 1, bot + 3, fill=lerp_color("#8d5a2b", bg, 0.1), outline="")
        roll(4 + rollw / 2, True)
        roll(max(xe, x_left) + rollw / 2 if pct > 0.004 else x_left + rollw / 2, True)
        px = self._fit(S["text"], w * 0.52, h * 0.44)
        self._outlined(c, w / 2, h / 2, S["text"], px, "#ffffff" if run else P["fg"], lerp_color(bg, "#000000", 0.8))
        sxr = clamp(max(xe, x_left) + rollw / 2, x_left, w - 8)           # spinning throwing star on the edge
        sr = h * 0.15
        pts = []
        for i in range(4):
            a = math.radians((t * 380 if run else 0) + i * 90)
            pts += [sxr + math.cos(a) * sr, h / 2 + math.sin(a) * sr]
            a2 = a + math.radians(45)
            pts += [sxr + math.cos(a2) * sr * 0.38, h / 2 + math.sin(a2) * sr * 0.38]
        c.create_polygon(pts, fill=lerp_color("#cfd8dc", col, 0.2), outline="#37474f")
        c.create_oval(sxr - 1.6, h / 2 - 1.6, sxr + 1.6, h / 2 + 1.6, fill="#37474f", outline="")
        if S["met"]:                                                # red hanko seal
            st = self._anim_state.setdefault("ninja", {"t0": now})
            k = clamp((now - st["t0"]) / 0.3)
            sc = 1 + 0.35 * math.sin(math.pi * k) if k < 1 else 1.0
            s0 = h * 0.22 * sc
            hx, hy = w - 30 * u, h / 2
            c.create_rectangle(hx - s0, hy - s0, hx + s0, hy + s0, fill="#d62839", outline="#ffd0d0")
            c.create_text(hx, hy, text="完", fill="#fff5f5", font=(self._cjk_family(), -int(s0 * 1.5), "bold"), angle=-6)

    # ═════════════════════════════════════════════════════════════════
    # 8. Hex Shield - a honeycomb force-field powers up from left to right
    # ═════════════════════════════════════════════════════════════════
    def _draw_hexshield(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        r = max(7.0, h * 0.165)
        dx, dy = r * 1.5, r * math.sqrt(3) / 2
        ncol = int(w / dx) + 2
        nrow = int(h / (dy * 2)) + 2
        head = w * pct
        for ci in range(-1, ncol):
            for ri in range(-1, nrow):
                x = ci * dx + r
                y = ri * dy * 2 + (dy if ci % 2 else 0) + dy * 0.4
                pts = [(x + (r - 1) * math.cos(math.radians(60 * k)), y + (r - 1) * math.sin(math.radians(60 * k))) for k in range(6)]
                lit = x <= head
                if lit:
                    edge_d = head - x
                    glow = clamp(1 - edge_d / (w * 0.18))
                    flick = (0.5 + 0.5 * math.sin(t * 3 + ci * 1.7 + ri * 2.3)) if run else 0.4
                    f = lerp_color(bg, lerp_color(col2, col, x / max(w, 1)), 0.18 + 0.20 * flick + 0.45 * glow)
                    o = lerp_color(col, "#ffffff", 0.25 * glow)
                else:
                    f, o = P["ghost"], lerp_color(bg, P["dim"], 0.8)
                c.create_polygon([v for p in pts for v in p], fill=f, outline=o)
        if pct > 0.01 and run:                                        # scan line at the front
            c.create_line(head, 0, head, h, fill=lerp_color(col, "#ffffff", 0.7), width=2)
        px = self._fit(S["text"], w * 0.58, h * 0.44)
        tw = self._font_obj(px, True).measure(S["text"])
        c.create_polygon(rrect_points(w / 2 - tw / 2 - 8, h / 2 - px * 0.62, w / 2 + tw / 2 + 8, h / 2 + px * 0.62, 5), smooth=True,
                         fill=lerp_color(bg, "#000000", 0.55), outline=lerp_color(bg, col, 0.45))
        self._text(c, w / 2, h / 2, S["text"], px, col, P)
        if S["met"] and int(now * 5) % 2 == 0:
            c.create_rectangle(1, 1, w - 2, h - 2, outline="#ffd700", width=2)

    # ═════════════════════════════════════════════════════════════════
    # 9. Court Shot - the ball flies its arc towards the hoop
    # ═════════════════════════════════════════════════════════════════
    def _draw_court(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        u = max(0.8, h / 62)
        sx, sy = 16.0 * u, h * 0.74
        hx, hy = w - 24.0 * u, h * 0.40
        apex = h * 0.06

        def path(k):
            x = sx + (hx - sx) * k
            y = (1 - k) * (1 - k) * sy + 2 * (1 - k) * k * (apex - h * 0.30) + k * k * hy
            return x, y
        c.create_line(0, h - 2, w, h - 2, fill=P["dim"])                 # floor
        for i in range(0, 27):                                            # dotted trajectory
            k = i / 26
            x, y = path(k)
            c.create_oval(x - u, y - u, x + u, y + u, fill=P["dim"] if k > pct else lerp_color(col2, bg, 0.2), outline="")
        wc = lerp_color(P["dim"], "#ffffff", 0.3)
        c.create_rectangle(hx + 8 * u, hy - 15 * u, hx + 11 * u, hy + 8 * u, fill=wc, outline="")           # backboard
        c.create_rectangle(hx + 3 * u, hy - 9 * u, hx + 8 * u, hy - 2 * u, outline=wc)
        sway = math.sin(now * 12) * 2.5 * u if S["met"] else 0
        for k in range(6):                                                # net
            xa = hx - 8 * u + k * 3.2 * u
            c.create_line(xa, hy, hx - 5 * u + k * 2.0 * u + sway, hy + 12 * u, fill=lerp_color(bg, "#ffffff", 0.55))
        c.create_line(hx - 6 * u + sway * 0.5, hy + 6 * u, hx + 8 * u + sway * 0.5, hy + 6 * u, fill=lerp_color(bg, "#ffffff", 0.35))
        c.create_line(hx - 9 * u, hy, hx + 8 * u, hy, fill="#ff6a2b", width=max(2, 2 * u))                  # rim
        bxp, byp = path(clamp(pct))
        if S["met"]:
            bxp, byp = hx - u, hy + 6 * u + (now * 20 * u % (7 * u))
        bob = abs(math.sin(t * 6)) * 1.5 * u if (run and not S["met"]) else 0
        byp -= bob
        br = h * 0.10
        c.create_oval(bxp - br, byp - br, bxp + br, byp + br, fill="#ff8a3d", outline="#7a3410", width=1.4)
        a = (t * 400 if run else 0)
        for k in range(2):
            ang = math.radians(a + k * 90)
            c.create_line(bxp - math.cos(ang) * br, byp - math.sin(ang) * br, bxp + math.cos(ang) * br, byp + math.sin(ang) * br, fill="#7a3410")
        px = self._fit(S["text"], w * 0.40, h * 0.32)
        self._outlined(c, w * 0.46, h * 0.83, S["text"], px, "#ffffff" if run else P["fg"], lerp_color(bg, "#000000", 0.7))
        if S["met"]:
            if int(now * 6) % 2 == 0:
                self._outlined(c, w * 0.5, h * 0.16, "SWISH!", max(8, int(h * 0.20)), "#fff3b0", lerp_color(bg, "#000000", 0.7))
            for k in range(5):
                a2 = (now * 3 + k * 1.3)
                c.create_polygon(star4(hx + math.cos(a2) * 14 * u, hy + math.sin(a2) * 10 * u, 2.2 * u), fill="#fff3b0", outline="")

    # ═════════════════════════════════════════════════════════════════
    # 10. Idol Stage - spotlights sweep while an equalizer climbs
    # ═════════════════════════════════════════════════════════════════
    def _draw_idol(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        dark = lerp_color(bg, "#000000", 0.35)
        c.create_rectangle(0, 0, w, h, fill=dark, outline="")
        for k, (bx_, ccol) in enumerate(((0.2, col), (0.5, col2), (0.8, col))):      # stage spotlights
            sway = math.sin(t * 0.9 + k * 2.1) * w * 0.12 if run else 0
            ax = w * bx_
            tx = ax + sway + (k - 1) * w * 0.10
            c.create_polygon(ax - 3, 0, ax + 3, 0, tx + w * 0.12, h * 0.78, tx - w * 0.12, h * 0.78,
                             fill=lerp_color(dark, ccol, 0.13), outline="")
            c.create_oval(ax - 3, -2, ax + 3, 4, fill=lerp_color(ccol, "#ffffff", 0.6), outline="")
        n = 26
        slot = (w - 8) / n
        base = h - 4
        for i in range(n):
            x = 4 + slot * i
            lit = (i + 0.5) / n <= pct
            beat = 0.5 + 0.5 * math.sin(t * 5.3 + i * 0.9) * math.sin(t * 2.1 + i * 0.37) if run else 0.35
            top = base - (h * 0.18 + h * 0.34 * beat) * (1.0 if lit else 0.55)
            if lit:
                colr = lerp_color(col2, col, i / n)
                c.create_rectangle(x + 1, top, x + slot - 1, base, fill=colr, outline="")
                c.create_rectangle(x + 1, top, x + slot - 1, top + 2, fill=lerp_color(colr, "#ffffff", 0.6), outline="")
            else:
                c.create_rectangle(x + 1, top, x + slot - 1, base, fill=P["ghost"], outline="")
        px = self._fit(S["text"], w * 0.62, h * 0.40)
        self._outlined(c, w / 2, h * 0.30, S["text"], px, "#ffffff" if run else P["fg"], dark)
        if S["met"]:
            rng = random.Random(int(now * 8))
            for _ in range(10):
                c.create_polygon(star4(rng.uniform(4, w - 4), rng.uniform(3, h * 0.7), rng.uniform(1.6, 3.2)),
                                 fill=rng.choice(["#fff3b0", "#ffb7d5", "#aef2ff"]), outline="")

    # ═════════════════════════════════════════════════════════════════
    # 11. Star Wand - five star points charge up, ribbons swirl around the wand
    # ═════════════════════════════════════════════════════════════════
    def _draw_wand(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        d, R, cx, cy = self._icon_geom(w, h)
        sc = R * 0.92
        sway = math.sin(t * 2.0) * 5 if run else 0
        hx, hy = cx + sc * 0.62, cy + sc * 0.78                          # handle end
        c.create_line(cx, cy + sc * 0.1, hx, hy, fill=lerp_color("#f5d6a8", bg, 0.15), width=max(3, R * 0.14), capstyle="round")
        c.create_oval(hx - 3, hy - 3, hx + 3, hy + 3, fill=col2, outline="")
        for ri in range(2):                                              # ribbons
            pts = []
            for i in range(0, 17):
                s = i / 16
                ang = math.radians(135 + ri * 160 + sway * 3)
                x = cx + math.cos(ang) * s * R * 1.25 + math.sin(s * 6 + t * 3 + ri * 2) * 4 * s
                y = cy + math.sin(ang) * s * R * 0.9 + math.cos(s * 6 + t * 3 + ri * 2) * 3 * s
                pts += [x, y]
            c.create_line(*pts, smooth=True, fill=lerp_color(col2 if ri else col, bg, 0.25), width=2)
        self._halo(c, cx, cy, sc * 0.55, col, P, 3, 0.35 * (0.3 + pct))
        for i in range(5):                                               # five spikes light one by one
            f = clamp(pct * 5 - i)
            a0 = -90 + i * 72
            tip = polar(cx, cy, sc, a0)
            l1 = polar(cx, cy, sc * 0.42, a0 - 36)
            l2 = polar(cx, cy, sc * 0.42, a0 + 36)
            fill = lerp_color(P["ghost"], lerp_color(col2, col, i / 4), f) if f > 0 else P["ghost"]
            c.create_polygon(cx, cy, *l1, *tip, *l2, fill=fill, outline=lerp_color(P["dim"], "#ffffff", 0.5 * f))
        c.create_oval(cx - sc * 0.17, cy - sc * 0.17, cx + sc * 0.17, cy + sc * 0.17, fill=lerp_color(col, "#ffffff", 0.7), outline=col2)
        if run:
            for k in range(4):
                a = t * 90 + k * 90
                x, y = polar(cx, cy, sc * (1.12 + 0.1 * math.sin(t * 5 + k)), a)
                c.create_polygon(star4(x, y, 2.4), fill=lerp_color(col2, "#ffffff", 0.7), outline="")
        if S["met"]:
            self._spark_burst(c, cx, cy, sc, sc * 1.4, 8, int(now * 7), ["#fff3b0", "#ffffff", col2])
        self._side_text(c, d + 14, w, h, S, P)

    # ═════════════════════════════════════════════════════════════════
    # 12. Slime Hop - a squishy slime hops towards the treasure chest
    # ═════════════════════════════════════════════════════════════════
    def _draw_slime(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        u = max(0.8, h / 58)
        gy = h * 0.86
        c.create_rectangle(0, gy, w, h, fill=lerp_color(bg, "#2e7d32", 0.25), outline="")
        for i in range(0, int(w), int(9 * u)):                           # grass tufts
            hh = (2 + (i * 7 % 4)) * u
            c.create_line(i, gy, i - u, gy - hh, fill=lerp_color(bg, "#66bb6a", 0.55))
        x0, x1 = 20.0 * u, w - 40 * u
        px_ = x0 + (x1 - x0) * pct
        hop = abs(math.sin(t * 4.0)) if run else 0.0
        sqx, sqy = 1 + 0.18 * (1 - hop), 1 - 0.18 * (1 - hop)
        base = h * 0.16 * (0.75 + 0.25 * pct)
        rx, ry = base * 1.15 * sqx, base * sqy
        cy = gy - ry - hop * h * 0.20
        body = lerp_color(col, "#ffffff", 0.18) if run else lerp_color(col, bg, 0.3)
        edge = lerp_color(body, "#000000", 0.4)
        c.create_oval(px_ - rx * (0.7 + 0.3 * (1 - hop)), gy - 2, px_ + rx * (0.7 + 0.3 * (1 - hop)), gy + 2, fill=lerp_color(bg, "#000000", 0.5), outline="")
        c.create_polygon(px_ - rx, cy + ry * 0.5, px_ - rx * 0.6, cy - ry * 0.4, px_, cy - ry * 1.55, px_ + rx * 0.6, cy - ry * 0.4,
                         px_ + rx, cy + ry * 0.5, px_ + rx * 0.7, cy + ry, px_ - rx * 0.7, cy + ry, fill=body, outline=edge, smooth=True)
        c.create_oval(px_ - rx * 0.55, cy - ry * 0.55, px_ - rx * 0.15, cy - ry * 0.15, fill=lerp_color(body, "#ffffff", 0.7), outline="")
        ink = lerp_color(bg, "#000000", 0.8)
        er = max(2.0, rx * 0.17)
        for sgn in (-1, 1):
            ex = px_ + sgn * rx * 0.34
            if not run or (now % 3.7) < 0.12:
                c.create_line(ex - er, cy + ry * 0.08, ex + er, cy + ry * 0.08, fill=ink, width=2)
            else:
                c.create_oval(ex - er, cy - ry * 0.15, ex + er, cy + ry * 0.35, fill=ink, outline="")
                c.create_oval(ex - er * 0.6, cy - ry * 0.10, ex - er * 0.1, cy + ry * 0.08, fill="#ffffff", outline="")
        c.create_arc(px_ - er * 1.4, cy + ry * 0.18, px_ + er * 1.4, cy + ry * 0.62, start=200, extent=140, style="arc", outline=ink, width=1.5)
        if S["met"]:                                                     # crown
            q = rx * 0.45
            c.create_polygon(px_ - q, cy - ry * 1.45, px_ - q, cy - ry * 1.9, px_ - q * 0.5, cy - ry * 1.65, px_, cy - ry * 2.0,
                             px_ + q * 0.5, cy - ry * 1.65, px_ + q, cy - ry * 1.9, px_ + q, cy - ry * 1.45, fill="#ffd700", outline="#b8860b")
        chx, chy = w - 19 * u, gy                                        # treasure chest
        c.create_rectangle(chx - 10 * u, chy - 9 * u, chx + 10 * u, chy, fill="#8d5a2b", outline="#4e2f12")
        c.create_line(chx - 10 * u, chy - 5 * u, chx + 10 * u, chy - 5 * u, fill="#4e2f12")
        c.create_rectangle(chx - 2 * u, chy - 6 * u, chx + 2 * u, chy - 2 * u, fill="#ffd700", outline="")
        if S["met"]:
            c.create_polygon(chx - 10 * u, chy - 9 * u, chx + 10 * u, chy - 9 * u, chx + 8 * u, chy - 18 * u, chx - 8 * u, chy - 18 * u,
                             fill="#a1672f", outline="#4e2f12")
            self._halo(c, chx, chy - 11 * u, 6 * u, "#ffd700", P, 3, 0.6)
            rng = random.Random(int(now * 7))
            for _ in range(4):
                c.create_polygon(star4(chx + rng.uniform(-9, 9) * u, chy - rng.uniform(12, 28) * u, rng.uniform(1.6, 3) * u), fill="#fff3b0", outline="")
        else:
            c.create_arc(chx - 10 * u, chy - 15 * u, chx + 10 * u, chy - 3 * u, start=0, extent=180, fill="#a1672f", outline="#4e2f12")
        px = self._fit(S["text"], w * 0.50, h * 0.30)
        self._outlined(c, w * 0.5, h * 0.17, S["text"], px, "#ffffff" if run else P["fg"], lerp_color(bg, "#000000", 0.7))

    # ═════════════════════════════════════════════════════════════════
    # 13. Sky Train - a night train races across the stars; the headlight shows progress
    # ═════════════════════════════════════════════════════════════════
    def _draw_train(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        night = lerp_color(bg, "#000000", 0.3)
        c.create_rectangle(0, 0, w, h, fill=night, outline="")
        rng = random.Random(3)
        for i in range(22):                                              # parallax stars
            sx = (rng.uniform(0, w) - t * (6 + 9 * rng.random())) % w if run else rng.uniform(0, w)
            sy = rng.uniform(2, h * 0.62)
            b = 0.3 + 0.6 * (0.5 + 0.5 * math.sin(now * 1.5 + i))
            c.create_oval(sx - 0.8, sy - 0.8, sx + 0.8, sy + 0.8, fill=lerp_color(night, "#ffffff", b), outline="")
        mx, my = w * 0.82, h * 0.26                                       # moon
        c.create_oval(mx - 7, my - 7, mx + 7, my + 7, fill=lerp_color(night, "#fff3c4", 0.8), outline="")
        c.create_oval(mx - 3, my - 8, mx + 10, my + 5, fill=night, outline="")
        ry = h * 0.84
        c.create_line(0, ry, w, ry, fill=lerp_color(P["dim"], "#ffffff", 0.25), width=2)
        off = (t * 40) % 8 if run else 0
        for x in range(-8, int(w) + 8, 8):                                 # sleepers
            c.create_line(x - off, ry + 1, x - off - 2, ry + 5, fill=P["dim"])
        n_car = 3
        car_w, car_h = h * 0.30, h * 0.20
        front = 14 + car_w * (n_car + 1) + (w - 24 - car_w * (n_car + 1)) * pct
        engine_x1 = front
        bump = math.sin(t * 17) * 0.5 if run else 0
        yb = ry - car_h - 1 + bump
        for k in range(n_car):                                            # carriages (rear to front)
            x1 = front - car_w * 1.15 * (k + 1) - 2
            x0 = x1 - car_w
            c.create_polygon(rrect_points(x0, yb, x1, yb + car_h, 3), smooth=True, fill=lerp_color(night, col2, 0.55), outline=lerp_color(col2, "#ffffff", 0.3))
            for wi in range(3):
                wx = x0 + 3 + wi * (car_w - 6) / 3
                lit = lerp_color(night, "#ffe9a0", 0.55 + 0.35 * math.sin(now * 2 + k + wi) * 0.3)
                c.create_rectangle(wx, yb + 3, wx + (car_w - 6) / 3 - 2, yb + car_h * 0.55, fill=lit, outline="")
            c.create_line(x1, yb + car_h * 0.7, x1 + car_w * 0.15, yb + car_h * 0.7, fill=P["dim"], width=2)
            for wx in (x0 + 4, x1 - 4):
                c.create_oval(wx - 1.8, yb + car_h - 1, wx + 1.8, yb + car_h + 2.4, fill=P["dim"], outline="")
        ex0 = engine_x1 - car_w * 1.1
        c.create_polygon(rrect_points(ex0, yb - 2, engine_x1, yb + car_h, 3), smooth=True, fill=lerp_color(night, col, 0.65), outline=lerp_color(col, "#ffffff", 0.35))
        c.create_rectangle(ex0 + 2, yb - 6, ex0 + car_w * 0.35, yb - 2, fill=lerp_color(night, col, 0.55), outline="")      # cab
        c.create_rectangle(engine_x1 - car_w * 0.38, yb - 6, engine_x1 - car_w * 0.28, yb - 2, fill="#37474f", outline="")  # chimney
        for wx in (ex0 + 4, ex0 + car_w * 0.55, engine_x1 - 4):
            c.create_oval(wx - 2.4, yb + car_h - 2, wx + 2.4, yb + car_h + 2.8, fill=P["dim"], outline="")
        if run:                                                           # steam
            for k in range(4):
                ph = (t * 0.9 + k / 4) % 1.0
                sx2 = engine_x1 - car_w * 0.33 - ph * 18
                sy2 = yb - 7 - ph * 12
                rr = 1.5 + ph * 3
                c.create_oval(sx2 - rr, sy2 - rr, sx2 + rr, sy2 + rr, fill=lerp_color(night, "#ffffff", 0.45 * (1 - ph)), outline="")
        c.create_polygon(engine_x1, yb + 2, w, yb - 3 + 0, w, yb + car_h + 3, engine_x1, yb + car_h - 2,       # headlight beam
                         fill=lerp_color(night, "#fff3b0", 0.16), outline="")
        c.create_oval(engine_x1 - 2, yb + 2, engine_x1 + 2, yb + 6, fill="#fff3b0", outline="")
        px = self._fit(S["text"], w * 0.52, h * 0.30)
        self._outlined(c, w * 0.42, h * 0.20, S["text"], px, "#ffffff" if run else P["fg"], night)
        if S["met"]:
            for k in range(6):
                c.create_polygon(star4((now * 40 + k * 31) % w, (k * 13) % (h * 0.6) + 4, 2.4), fill="#fff3b0", outline="")
