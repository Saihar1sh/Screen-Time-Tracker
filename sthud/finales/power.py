"""Power-attack scenes."""
import math

from .registry import FinaleSpec
from ..art import sprites
from ..art.effects import crackles, motes
from ..art.fighter import CHARGE, FIRE, POWER, STANCE, blend, draw_fighter
from ..art.saiyans import GOKU_FORMS, VEGETA_FORMS, goku
from ..themes import PINKS
from ..util import clamp, ease_out, lerp_color, petal_points, polar, star4


KAME_FIRE = 2.4                     # seconds of charging before the beam
KAME = {"charge": (0.2706, 0.2925), "fire": (0.767, 0.353)}   # the hands, as fractions of each picture (left-facing / right-facing)

SCENES = (
    FinaleSpec('purple', 'HOLLOW PURPLE', 'target obliterated', appear=3.0),
    FinaleSpec('powerup', 'LIMIT BROKEN', 'power level maximum'),
    FinaleSpec('beam', 'FULL POWER BLAST', 'target blown away'),
    FinaleSpec('sync', 'SYNC RATE 400%', 'all systems: target met'),
    FinaleSpec('summon', 'SEAL COMPLETE', 'the circle is closed'),
    FinaleSpec('slash', 'ONE CLEAN CUT', 'mission complete'),
)


class PowerScenes:
    # ═════════════════════════════════════════════════════════════════
    # PURPLE - blue and red collide, a white flash, the purple sphere sweeps the screen
    # ═════════════════════════════════════════════════════════════════
    def _fin_purple(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, "#04030c", "#1a0c30")
        self._fin_stars(c, W, H / 0.75, t, n=80)
        cx, cy = W / 2, H * 0.62
        if t < 2.2:
            k = (t / 2.2) ** 2.2
            for sx, col, inward in ((cx - W * 0.40 * (1 - k) - 18 * u, "#2f7bff", True), (cx + W * 0.40 * (1 - k) + 18 * u, "#ff3355", False)):
                self._energy_orb(c, sx, cy, (34 + 12 * k) * u, col, t * 1.6, P, inward)
            if t > 0.9:
                for j in range(3):
                    self._fin_bolt(c, cx - W * 0.40 * (1 - k), cy, cx + W * 0.40 * (1 - k), cy + (j - 1) * 30 * u, int(t * 18) + j, u * 0.7, "#e7c9ff")
            return
        a = t - 2.2
        R = (60 + 55 * ease_out(clamp(a / 1.4)) + 6 * math.sin(t * 11)) * u
        for k in range(7):
            ph = (a * 0.75 + k / 7) % 1.0
            rr = R + ph * W * 0.72
            c.create_oval(cx - rr, cy - rr * 0.46, cx + rr, cy + rr * 0.46, outline=lerp_color("#c77dff", "#12082a", ph), width=max(1, 9 * u * (1 - ph)))
        for j in range(8):
            ang = j * 45 + t * 55
            if (int(t * 11) + j) % 3 == 0:
                self._fin_bolt(c, *polar(cx, cy, R * 0.9, ang), *polar(cx, cy, R * 2.1, ang + 12), int(t * 15) + j, u * 0.55, "#f0dcff")
        self._energy_orb(c, cx, cy, R, "#9b3dff", t * 2.2, P, True)
        c.create_oval(cx - R * 0.22, cy - R * 0.22, cx + R * 0.22, cy + R * 0.22, fill="#ffffff", outline="")
        if a < 0.4:
            c.create_rectangle(0, 0, W, H, fill=lerp_color("#ffffff", "#9b3dff", a / 0.4), outline="", stipple="" if a < 0.15 else "gray50")

    # ═════════════════════════════════════════════════════════════════
    # POWER UP - an aura erupts, rocks lift, lightning crackles   (aura, vortex)
    # ═════════════════════════════════════════════════════════════════
    def _fin_powerup(self, c, W, H, u, t, P, info):
        burst = clamp(1 - (t - 1.7) / 0.4) if t >= 1.7 else 0.0
        form = VEGETA_FORMS[1] if t >= 1.7 else VEGETA_FORMS[0]
        self._fin_sky(c, W, H, lerp_color("#090a1e", "#fff6c8", burst * 0.85), lerp_color("#3b2a08", "#ffe98a", burst))
        cx, gy = W / 2, H * 0.87
        k = ease_out(clamp(t / 1.5))
        self._fin_rays(c, cx, gy - 90 * u, W * 0.75 * k, t, "#ffd23a", "#1c1608", n=24, speed=30)
        uf = 2.15 * u
        quake = (1.2 * u if t < 1.7 else 7 * u * burst) * math.sin(t * 61)
        grow = ease_out(clamp((t - 1.7) / 0.35))
        tall = H * 0.66
        if t >= 1.7:
            sprites.draw(c, f"aura_{form.aura[1:]}_{int(t * 10) % 3}", cx + quake, gy + 24 * u, tall * (1.05 + 0.2 * grow + 0.1 * burst))
        else:                                                        # ki gathering
            sprites.draw(c, f"aura_e4ecff_{int(t * 10) % 3}", cx + quake, gy + 14 * u, tall * (0.6 + 0.35 * k))
        c.create_rectangle(0, gy, W, H, fill="#241a10", outline="")
        for i in range(9):
            a = -80 + i * 20
            c.create_line(cx, gy + 4 * u, cx + math.sin(math.radians(a)) * 250 * u * k, gy + (14 + (i % 3) * 12) * u, fill="#ffd23a" if int(t * 8 + i) % 3 else "#6b5320", width=2)
        sprites.draw(c, f"vegeta_guard_{form.key}", cx + quake, gy + 4 * u, tall)
        if t >= 1.7:
            crackles(c, cx, gy, uf, "#bfefff", t, n=5, seed=7)
            motes(c, cx, gy, uf, "#fff6c0", t, n=12, seed=7)
        for i in range(16):                                          # floating rocks
            ph = (t * 0.26 + i * 0.17) % 1.0
            x = cx + (1 if i % 2 else -1) * (96 + (i * 29) % 260) * u
            y = gy - ph * 230 * u
            r = (5 + i % 4 * 3) * u
            c.create_polygon(x - r, y, x - r * 0.2, y - r, x + r, y - r * 0.2, x + r * 0.4, y + r, fill="#5a4a38", outline="#2a2018")
        if t > 1.7:
            for j in range(4):
                if (int(t * 12) + j) % 3 == 0:
                    x = cx + (j - 1.5) * 190 * u
                    self._fin_bolt(c, x, gy - 250 * u, x + 40 * u, gy - 20 * u, int(t * 14) + j, u * 0.7, "#d9f6ff")

    # ═════════════════════════════════════════════════════════════════
    # BEAM - charge, then a wide blast across the screen
    # ═════════════════════════════════════════════════════════════════
    def _fin_beam(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, "#030a1c", "#0c3050")
        self._fin_stars(c, W, H, t)
        gy = H * 0.93
        fire = t >= KAME_FIRE
        pose = "fire" if fire else "charge"
        tall = H * (0.66 if fire else 0.6)
        fx_ = W * (0.2 if fire else 0.17)
        if not sprites.available(f"goku_kame_{pose}_ssj1"):
            return self._fin_beam_figure(c, W, H, u, t, P)
        kick = 1 - ease_out(clamp((t - KAME_FIRE) / 0.2)) if fire else 0.0    # the thrust knocks him back a little
        fx_ -= 14 * u * kick
        flip = not fire                                              # the charge picture faces left
        w_, h_ = sprites.size(f"goku_kame_{pose}_ssj1", tall)
        rx, ry = KAME[pose]
        sx = fx_ - w_ / 2 + (1 - rx if flip else rx) * w_          # where the hands are
        sy = gy - h_ + ry * h_
        glow = clamp(t / KAME_FIRE)
        aura_h = H * (0.62 + 0.14 * glow) if not fire else H * 0.8
        sprites.draw(c, f"aura_ffc414_{int(t * 10) % 3}", fx_, gy + 24 * u, aura_h)
        c.create_polygon(0, H, 0, gy - 4 * u, W * 0.32, gy, W * 0.44, gy + 14 * u, W, gy + 18 * u, W, H, fill="#0a1522", outline="#1c4a6e")
        if fire:
            a = t - KAME_FIRE
            reach = sx + (W - sx + 60) * ease_out(clamp(a / 0.45))
            half = (52 + 7 * math.sin(t * 27)) * u * clamp(1 - (a - 6.8) / 1.5)
            for col, k in (("#0f6fb8", 1.45), ("#38c8ff", 1.0), ("#bff2ff", 0.62), ("#ffffff", 0.3)):
                c.create_polygon(sx, sy - half * k * 0.22, sx + 46 * u, sy - half * k * 0.9, reach, sy - half * k * 1.15,
                                 reach, sy + half * k * 1.15, sx + 46 * u, sy + half * k * 0.9, sx, sy + half * k * 0.22, fill=col, outline="")
            for i in range(24):
                x = sx + (i * 83 + t * 900) % max(1.0, reach - sx)
                y = sy + ((i * 37) % 100 - 50) / 50 * half * 1.5
                c.create_line(x, y, x + 48 * u, y, fill="#ffffff")
        sprites.draw(c, f"goku_kame_{pose}_ssj1", fx_, gy, tall, flip=flip)
        if not fire:                                                 # energy gathers between the palms
            for i in range(30):
                a, d = i * 12 + t * 40, (1 - (t * 1.4 + i * 0.07) % 1.0) * 130 * u + 18 * u
                c.create_line(*polar(sx, sy, d, a), *polar(sx, sy, d + 20 * u, a), fill="#8fe8ff", width=2)
            self._energy_orb(c, sx, sy, (6 + 24 * glow) * u, "#38c8ff", t * 2, P, True)
        else:
            self._energy_orb(c, sx, sy, 25 * u * (1 + 0.1 * math.sin(t * 23)), "#38c8ff", t * 2, P, False)
        crackles(c, fx_, gy, 1.95 * u, "#aeeaff", t, n=2 if not fire else 4, seed=9)

    def _fin_beam_figure(self, c, W, H, u, t, P):
        """The old code-drawn Goku, for a copy that has no pictures."""
        fx_, gy, uf = W * 0.19, H * 0.91, 1.95 * u
        thrust = ease_out(clamp((t - KAME_FIRE) / 0.2))
        pose = blend(STANCE, CHARGE, ease_out(clamp(t / 0.5))) if t < KAME_FIRE else blend(CHARGE, FIRE, thrust)
        draw_fighter(c, fx_, gy, uf, pose, goku(GOKU_FORMS[1]), face=1, shout=t > 1.8)

    # ═════════════════════════════════════════════════════════════════
    # SYNC - hexes lock in and the meter slams past 100%        (mecha, gears, hexshield)
    # ═════════════════════════════════════════════════════════════════
    def _fin_sync(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, "#04070a", "#0d1f18")
        cx, cy, r = W / 2, H * 0.62, 25 * u
        col = "#ff8a1a"
        for row in range(-8, 9):
            for k in range(-10, 11):
                x = cx + k * r * 1.75 + (row % 2) * r * 0.87
                y = cy + row * r * 1.52
                d = math.hypot(x - cx, y - cy)
                lit = d < t * 220 * u
                pts = []
                for j in range(6):
                    pts += list(polar(x, y, r * 0.92, j * 60))
                pulse = 0.5 + 0.5 * math.sin(t * 7 - d / (38 * u))
                c.create_polygon(pts, fill=lerp_color("#07100d", col, 0.10 + 0.30 * pulse) if lit else "", outline=lerp_color("#0d1f18", col, 0.55 if lit else 0.15))
        for k, (rr, sp) in enumerate(((118, 46), (96, -70), (74, 110))):
            for j in range(3):
                c.create_arc(cx - rr * u, cy - rr * u, cx + rr * u, cy + rr * u, start=t * sp + j * 120, extent=70, style="arc", outline=("#39ffb0", "#ffd23a", "#ffffff")[k], width=max(3, (9 - k * 2) * u))
        c.create_oval(cx - 58 * u, cy - 58 * u, cx + 58 * u, cy + 58 * u, fill="#050b09", outline="#39ffb0", width=2)
        val = int(400 * ease_out(clamp((t - 0.5) / 3.5)))
        self._fin_text(c, cx, cy, f"{val}%", 40 * u, "#39ffb0", "#02100a")
        for i in range(14):
            h_ = (0.15 + 0.85 * abs(math.sin(t * (3 + i % 4) + i))) * clamp(t / 2) * 120 * u
            for x in (24 * u + i * 9 * u, W - 24 * u - i * 9 * u):
                c.create_rectangle(x - 3 * u, H * 0.92 - h_, x + 3 * u, H * 0.92, fill=lerp_color("#39ffb0", "#ff3b3b", h_ / (120 * u)), outline="")

    # ═════════════════════════════════════════════════════════════════
    # SUMMON - a great circle completes and a pillar of light rises   (magic, dome, seals, wand, tomoe, hexshield)
    # ═════════════════════════════════════════════════════════════════
    def _fin_summon(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, "#080320", "#2a0f4a")
        self._fin_stars(c, W, H, t, n=70)
        cx, cy = W / 2, H * 0.68
        k = ease_out(clamp(t / 2.0))
        col, col2 = P["fg"], P["fg2"]
        if t > 2.0:
            pw = 90 * u * ease_out(clamp((t - 2.0) / 0.6))
            for f, a in ((1.5, 0.16), (1.0, 0.3), (0.55, 0.6), (0.2, 1.0)):
                c.create_polygon(cx - pw * f, cy, cx - pw * f * 0.7, 0, cx + pw * f * 0.7, 0, cx + pw * f, cy,
                                 fill=lerp_color("#2a0f4a", lerp_color(col, "#ffffff", 0.55), a), outline="")
        for rr, wd in ((250, 3), (220, 1), (160, 2), (96, 1)):
            c.create_oval(cx - rr * u * k, cy - rr * 0.34 * u * k, cx + rr * u * k, cy + rr * 0.34 * u * k, outline=col if wd > 1 else col2, width=wd)
        for rot, rr, n, colr in ((t * 30, 220, 3, col), (-t * 30 + 60, 220, 3, col), (t * 55, 160, 5, col2)):
            pts = []
            for j in range(n):
                a = math.radians(rot + j * 360 / n * (2 if n == 5 else 1))
                pts += [cx + math.sin(a) * rr * u * k, cy - math.cos(a) * rr * 0.34 * u * k]
            c.create_polygon(pts, fill="", outline=colr, width=2)
        for j in range(24):
            a = math.radians(j * 15 - t * 24)
            x, y = cx + math.sin(a) * 235 * u * k, cy - math.cos(a) * 235 * 0.34 * u * k
            self._rune(c, x, y, 3 * u, 11 * u, j * 37, j, lerp_color(col2, "#ffffff", 0.4))
        for i in range(60):
            ph = (t * (0.3 + (i % 5) * 0.05) + i * 0.091) % 1.0
            x = cx + math.sin(i * 2.4 + t) * (40 + (i * 23) % 190) * u
            y = cy - ph * H * 0.62
            c.create_polygon(star4(x, y, (2 + 5 * (1 - ph)) * u * k), fill=lerp_color("#ffffff", col, ph), outline="")

    # ═════════════════════════════════════════════════════════════════
    # SLASH - a great wave, then a single cut splits the screen          (slash, wave, ninja)
    # ═════════════════════════════════════════════════════════════════
    def _fin_slash(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, "#0a0d1c", "#26324e")
        c.create_oval(W * 0.68, H * 0.24, W * 0.68 + 140 * u, H * 0.24 + 140 * u, fill="#e8434a", outline="")
        k = ease_out(clamp(t / 2.2))
        for layer, (col, base, amp) in enumerate((("#16407a", 0.80, 70), ("#2266b0", 0.88, 56), ("#3a8fd6", 0.96, 40))):
            pts = [0, H]
            for i in range(0, 41):
                x = W * i / 40
                swell = math.exp(-((x - W * (0.18 + 0.16 * layer)) / (150 * u)) ** 2) * (170 - layer * 40) * u
                y = H * base - (math.sin(x / (46 * u) + t * (2 + layer) + layer) * amp * 0.35 * u + swell) * k
                pts += [x, y]
            pts += [W, H]
            c.create_polygon(pts, fill=col, outline="#e8f6ff", width=2, smooth=True)
        for i in range(34):
            x = (i * 67 + t * 46) % W
            y = H * 0.55 + (i * 31) % int(H * 0.4) - abs(math.sin(t * 4 + i)) * 18 * u
            r = (2 + i % 3) * u
            c.create_oval(x - r, y - r, x + r, y + r, fill="#eaf8ff", outline="")
        if t > 1.2:
            a = t - 1.2
            g = ease_out(clamp(a / 0.18))
            x0, y0, x1, y1 = -20, H * 0.86, W + 20, H * 0.20
            ex, ey = x0 + (x1 - x0) * g, y0 + (y1 - y0) * g
            th = max(2.0, 34 * u * (1 - clamp((a - 0.2) / 1.6)) + 2)
            c.create_polygon(x0, y0, (x0 + ex) / 2 - th * 0.5, (y0 + ey) / 2 - th, ex, ey, (x0 + ex) / 2 + th * 0.5, (y0 + ey) / 2 + th, fill="#ffffff", outline="#8fd8ff")
            if a < 0.15:
                c.create_rectangle(0, 0, W, H, fill="#ffffff", outline="", stipple="gray50")
        for i in range(30):
            x = (i * 89 + t * 70) % W
            y = (i * 43 + t * (60 + i % 4 * 18)) % H
            c.create_polygon(petal_points(x, y, t * 90 + i * 40, 11 * u, 7 * u), smooth=True, fill=PINKS[i % len(PINKS)], outline="")
