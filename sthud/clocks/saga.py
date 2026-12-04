"""Anime clock skins: titan, blade, purple, striker, quest, bus stop."""
import math
import random

from .registry import ClockSpec
from ..util import lerp_color, polar, rrect_points, star4


CLOCKS = (
    ClockSpec('titan', 'Titan Wall', '🧱', (200, 78), 'adv',
              'A colossal titan rises behind the wall while scouts swing past', finale='titan', order=45),
    ClockSpec('blade', 'Breathing Blade', '🌊', (212, 62), 'adv',
              'Water coils along a katana, then ignites into sun breathing', finale='blade', order=46),
    ClockSpec('purple', 'Hollow Purple', '🟣', (200, 68), 'magic',
              'Blue and red energy drift together and fuse into purple', finale='purple', order=47),
    ClockSpec('striker', 'Ego Striker', '⚽', (220, 70), 'sport',
              'Dribble past three defenders; the shot goes in at your goal', finale='goal', order=48),
    ClockSpec('quest', 'System Quest', '🗡', (190, 74), 'tech',
              'A hunter status window: rank climbs E to S, then level up', finale='quest', order=49),
    ClockSpec('busstop', 'Rainy Bus Stop', '☔', (188, 74), 'cute',
              'A forest spirit waits in the rain as the night bus gets closer', finale='busstop', order=50),
)


class AnimeSagaMixin:

    # ═════════════════════════════════════════════════════════════════
    # TITAN WALL - a colossal head rises behind the wall as the day fills
    # ═════════════════════════════════════════════════════════════════
    def _draw_titan(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        self._vy_sky(c, 0, 0, w, h, pct, P, n=7)
        top = h * 0.60                                                  # top edge of the wall
        R = h * 0.27
        hx = w * 0.76
        hy = top + R * 0.62 - R * 1.55 * pct + math.sin(t * 1.3) * 0.8
        if not met:
            flesh, flesh_d, bone = tone("#b4493b", P), tone("#7e2c25", P), tone("#efe3c8", P)
            c.create_polygon(hx - R * 1.35, top + 3, hx - R * 0.55, hy + R * 0.5, hx + R * 0.55, hy + R * 0.5,
                             hx + R * 1.35, top + 3, fill=flesh_d, outline="")                    # neck and shoulders
            c.create_oval(hx - R * 0.86, hy - R, hx + R * 0.86, hy + R, fill=flesh, outline=flesh_d)
            for k in (-0.62, -0.31, 0.0, 0.31, 0.62):                   # muscle fibres
                c.create_line(hx + R * k * 0.5, hy - R * 0.97, hx + R * k, hy - R * 0.45,
                              hx + R * k * 0.9, hy + R * 0.1, smooth=True, fill=flesh_d, width=max(1, R * 0.07))
            glow = tone("#ffe066" if int(now * 2) % 7 else "#fff7c2", P)
            for s in (-1, 1):                                           # sunken glowing eyes
                ex, ey = hx + s * R * 0.34, hy - R * 0.14
                c.create_oval(ex - R * 0.25, ey - R * 0.17, ex + R * 0.25, ey + R * 0.17, fill=tone("#2a0d0b", P), outline="")
                c.create_oval(ex - R * 0.09, ey - R * 0.08, ex + R * 0.09, ey + R * 0.08, fill=glow, outline="")
            my = hy + R * 0.40                                          # bared teeth
            c.create_rectangle(hx - R * 0.52, my - R * 0.14, hx + R * 0.52, my + R * 0.20, fill=bone, outline=flesh_d)
            for k in range(-4, 5):
                c.create_line(hx + k * R * 0.115, my - R * 0.14, hx + k * R * 0.115, my + R * 0.20, fill=flesh_d)
            c.create_line(hx - R * 0.52, my + R * 0.03, hx + R * 0.52, my + R * 0.03, fill=flesh_d)
        # steam
        for i in range(7):
            ph = (t * (0.22 + 0.03 * (i % 3)) + i / 7.0) % 1.0
            sx = hx + (i - 3) * R * 0.42 + math.sin(t * 1.5 + i) * 3
            sy = top - ph * top * (0.9 if met else 0.45 + 0.4 * pct)
            rr = 1.5 + ph * (R * (0.55 if met else 0.28))
            c.create_oval(sx - rr, sy - rr, sx + rr, sy + rr, outline="",
                          fill=lerp_color(tone("#f4f1ea", P, 0.4), P["bg"], 0.15 + 0.55 * ph), stipple="gray50")
        # the wall
        stone, mortar = tone("#a39a88", P, 0.5), tone("#5f584b", P, 0.5)
        c.create_rectangle(0, top, w, h, fill=stone, outline="")
        c.create_rectangle(0, top, w, top + 3, fill=tone("#cfc6b2", P, 0.5), outline="")
        rows, bw = 3, max(14.0, w / 11)
        rh = (h - top - 3) / rows
        for r in range(rows):
            y = top + 3 + r * rh
            c.create_line(0, y, w, y, fill=mortar)
            x = (r % 2) * bw / 2
            while x < w:
                c.create_line(x, y, x, y + rh, fill=mortar)
                x += bw
        if not met and pct > 0.42:                                      # fingers grip the top of the wall
            grip = min(1.0, (pct - 0.42) * 6)
            for s in (-1, 1):
                gx = hx + s * R * 1.38
                for k in range(4):
                    fx = gx + (k - 1.5) * R * 0.17
                    c.create_line(fx, top - R * 0.18 * grip, fx, top + R * 0.30 * grip, fill=tone("#b4493b", P),
                                  width=max(2, R * 0.13), capstyle="round")
        # two scouts swinging on their wires
        if run or met:
            for i, off in enumerate((0.0, 0.5)):
                ph = (t * 0.17 + off) % 1.0
                x = w * 0.50 + (w * 0.46) * ph
                y = top - h * 0.12 - math.sin(ph * math.pi) * h * (0.22 + 0.08 * i)
                ax = x + w * 0.09
                c.create_line(x, y, min(w, ax), top + 2, fill=lerp_color(tone("#20242c", P), "#ffffff", 0.35))
                c.create_polygon(x - 5, y - 1, x - 1, y - 5, x + 1, y, fill=tone("#2f6b3f", P), outline="")   # cape
                c.create_oval(x - 1.8, y - 4.4, x + 1.8, y - 0.8, fill=tone("#f1c59a", P), outline="")
                c.create_line(x, y - 1, x + 1.5, y + 4, fill=tone("#4a3524", P), width=2)
        if met:                                                         # green signal flare: the wall held
            fx = w * 0.60
            for k in range(8):
                yy = top - k * top / 9
                rr = 2 + k * 0.7 + math.sin(now * 5 + k) * 0.6
                c.create_oval(fx - rr + k * 1.4, yy - rr, fx + rr + k * 1.4, yy + rr, fill=tone("#35d16f", P), outline="")
        px = self._fit(S["text"], w * 0.50, h * 0.31)
        self._vy_outlined(c, 6, h * 0.20, S["text"], px, P["fg"], P, anchor="w")
        cap = "THE WALL HELD!" if met else self._caption_text(S)
        cpx = self._fit(cap, w * 0.50, max(8, px * 0.52), bold=False)
        self._vy_outlined(c, 6, h * 0.20 + px * 0.82, cap, cpx, "#ffffff" if run or met else P["muted"], P,
                          anchor="w", bold=False)
        c.create_text(w - 5, h - 8, text=f"{int(pct * 60)}m" if not met else "60m", anchor="e",
                      fill=tone("#2d2922", P, 0.4), font=self._f(max(7, h * 0.12)))

    # ═════════════════════════════════════════════════════════════════
    # BREATHING BLADE - water coils along a katana, then ignites at the goal
    # ═════════════════════════════════════════════════════════════════
    def _draw_blade(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        y = h * 0.70
        th = max(3.0, h * 0.09)                                         # half blade width
        x0, x1 = w * 0.215, w * 0.96
        main = tone("#ff7a1a" if met else "#1f8fe0", P)
        light = tone("#ffd35c" if met else "#8fe3ff", P)
        foam = tone("#fff6d6" if met else "#f2fdff", P)
        # handle with diamond wrap, pommel and guard
        c.create_rectangle(w * 0.035, y - th * 0.85, w * 0.195, y + th * 0.85, fill=tone("#1b1b24", P), outline="")
        step = (w * 0.16) / 5
        for k in range(5):
            mx = w * 0.035 + step * (k + 0.5)
            c.create_polygon(mx - step * 0.34, y, mx, y - th * 0.7, mx + step * 0.34, y, mx, y + th * 0.7,
                             fill=tone("#2e7d6a", P), outline="")
        c.create_oval(w * 0.020, y - th, w * 0.048, y + th, fill=tone("#caa648", P), outline="")
        c.create_oval(w * 0.193, y - th * 2.1, x0 + 1, y + th * 2.1, fill=tone("#2a2a33", P), outline=tone("#caa648", P), width=2)
        # blade: dark steel, coloured up to the progress point
        blade = [x0, y - th, x1 - th * 3.2, y - th, x1, y - th * 1.25, x1 - th * 2.2, y + th, x0, y + th]
        c.create_polygon(*blade, fill=tone("#2b303c", P, 0.4), outline=tone("#8c95a6", P, 0.5))
        xp = x0 + (x1 - x0) * pct
        if pct > 0.005:
            xe = min(xp, x1 - th * 3.2)
            pts = [x0, y - th, xe, y - th]
            if xp > x1 - th * 3.2:
                pts += [xp, y - th * (1 + 0.25 * (xp - (x1 - th * 3.2)) / (th * 3.2)), min(xp, x1 - th * 2.2), y + th]
            else:
                pts += [xe, y + th]
            pts += [x0, y + th]
            c.create_polygon(*pts, fill=main, outline="")
            c.create_line(x0 + 2, y - th * 0.45, xe, y - th * 0.45, fill=light)
        # the breathing technique: a wave coiling around the lit part of the blade
        span = max(0.0, xp - x0)
        if span > 6:
            for strand, (col, wd, off) in enumerate(((main, max(2.0, th * 0.75), 0.0), (light, max(1.0, th * 0.38), 1.9))):
                pts = []
                n = max(6, int(span / 5))
                for i in range(n + 1):
                    x = x0 + span * i / n
                    amp = th * (1.2 + 1.5 * (i / n)) * (1.35 if met else 1.0)
                    pts += [x, y + math.sin(x * 0.085 - t * 4.2 + off) * amp]
                c.create_line(*pts, fill=col, width=wd, smooth=True, capstyle="round")
            for i in range(int(span / 20) + 1):                         # curling crests / flames
                x = x0 + (i * 20 + t * 14) % max(1.0, span)
                a = x * 0.085 - t * 4.2
                yy = y + math.sin(a) * th * 2.2
                rr = th * (0.55 + 0.25 * math.sin(i * 2.4 + t * 3))
                if met:
                    c.create_polygon(x - rr, yy, x, yy - rr * 2.8, x + rr, yy, fill=light, outline="", smooth=True)
                else:
                    c.create_arc(x - rr * 1.5, yy - rr * 1.5, x + rr * 1.5, yy + rr * 1.5, start=20, extent=200,
                                 style="arc", outline=foam, width=max(1, th * 0.3))
        if (run or met) and pct > 0.01:                                 # spray at the leading edge
            rng = random.Random(int(now * 9))
            for _ in range(7):
                dx, dy = rng.uniform(-th * 2, th * 3), rng.uniform(-th * 3.4, th * 2.4)
                rr = rng.uniform(0.7, 1.8)
                c.create_oval(xp + dx - rr, y + dy - rr, xp + dx + rr, y + dy + rr, fill=foam, outline="")
        px = self._fit(S["text"], w * 0.52, h * 0.40)
        self._vy_outlined(c, 5, h * 0.23, S["text"], px, P["fg"], P, anchor="w")
        cap = "SUN BREATHING!" if met else self._caption_text(S)
        cpx = self._fit(cap, w * 0.44, max(8, px * 0.50), bold=False)
        c.create_text(w - 5, h * 0.23, text=cap, anchor="e", font=self._f(cpx, met),
                      fill=light if met else (P["bar"] if run else P["muted"]))

    # ═════════════════════════════════════════════════════════════════
    # HOLLOW PURPLE - blue and red drift together and fuse at the goal
    # ═════════════════════════════════════════════════════════════════
    def _energy_orb(self, c, x, y, r, col, t, P, inward):
        tone = self._vy_tone
        col = tone(col, P)
        for k in range(4, 0, -1):
            rr = r * (1 + k * 0.22 + 0.05 * math.sin(t * 5 + k))
            c.create_oval(x - rr, y - rr, x + rr, y + rr, fill=lerp_color(P["bg"], col, 0.10 + 0.09 * (4 - k)), outline="")
        c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline=lerp_color(col, "#ffffff", 0.5))
        c.create_oval(x - r * 0.48, y - r * 0.52, x + r * 0.22, y + r * 0.14, fill=lerp_color(col, "#ffffff", 0.65), outline="")
        for i in range(9):                                              # sparks pulled in (blue) / thrown out (red)
            ph = (t * 0.85 + i / 9.0) % 1.0
            if inward:
                ph = 1 - ph
            a = i * 40 + (t * 90 if inward else -t * 60)
            x0, y0 = polar(x, y, r * (1.15 + ph * 0.95), a)
            x1, y1 = polar(x, y, r * (1.15 + ph * 0.95) + 3, a + (8 if inward else 0))
            c.create_line(x0, y0, x1, y1, fill=lerp_color(col, "#ffffff", 0.35), width=1)

    def _draw_purple(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        for i in range(5):
            c.create_rectangle(0, h * i / 5, w, h * (i + 1) / 5 + 1,
                               fill=lerp_color(tone("#07061a", P, 0.5), tone("#1a1033", P, 0.5), i / 4), outline="")
        rng = random.Random(5)
        for i in range(22):
            x, y = rng.random() * w, rng.random() * h
            c.create_oval(x, y, x + 1.3, y + 1.3, fill=lerp_color("#0b0a20", "#ffffff", 0.25 + 0.5 * rng.random()), outline="")
        cy = h * 0.68
        r = h * 0.17
        mid = w / 2
        if not met:
            e = pct ** 1.15
            bx = w * 0.13 + (mid - r * 0.85 - w * 0.13) * e
            rx = w * 0.87 - (w * 0.87 - (mid + r * 0.85)) * e
            bob = math.sin(t * 2.4) * 2.0
            if pct > 0.55 and run:                                      # lightning between the two
                z = random.Random(int(now * 14))
                for _ in range(1 + int(pct * 3)):
                    pts = [bx, cy + bob]
                    for k in range(1, 6):
                        pts += [bx + (rx - bx) * k / 6, cy + z.uniform(-r, r)]
                    pts += [rx, cy - bob]
                    c.create_line(*pts, fill=tone("#d9b3ff", P), width=1)
            self._energy_orb(c, bx, cy + bob, r, "#2f7bff", t, P, True)
            self._energy_orb(c, rx, cy - bob, r, "#ff3355", t, P, False)
        else:
            for k in range(4):                                          # shockwaves
                ph = (now * 0.6 + k / 4.0) % 1.0
                rr = r * 1.4 + ph * w * 0.5
                c.create_oval(mid - rr, cy - rr * 0.42, mid + rr, cy + rr * 0.42,
                              outline=lerp_color(tone("#b05cff", P), tone("#120b28", P), ph), width=max(1, 3 * (1 - ph)))
            self._energy_orb(c, mid, cy, r * 1.35 * (1 + 0.06 * math.sin(now * 9)), "#9b3dff", t * 1.8, P, True)
        px = self._fit(S["text"], w * 0.62, h * 0.34)
        self._vy_outlined(c, mid, h * 0.20, S["text"], px, "#f4eeff" if run or met else P["muted"], P)
        cpx = max(7, int(h * 0.12))
        if met:
            self._vy_outlined(c, w - 5, h * 0.92, "HOLLOW PURPLE", cpx, "#e2bcff", P, anchor="e")
        else:
            c.create_text(5, h * 0.92, text="BLUE", anchor="w", fill=tone("#7fb0ff", P), font=self._f(cpx))
            c.create_text(w - 5, h * 0.92, text="RED", anchor="e", fill=tone("#ff8a9c", P), font=self._f(cpx))
            self._vy_outlined(c, mid, h * 0.92, f"{int(pct * 100)}%", cpx, tone("#e6d6ff", P), P)

    # ═════════════════════════════════════════════════════════════════
    # EGO STRIKER - dribble past three defenders; the shot goes in at the goal
    # ═════════════════════════════════════════════════════════════════
    def _runner(self, c, x, fy, u, P, shirt, hair, phase, fallen=False, aura=None):
        tone = self._vy_tone
        skin, shorts = tone("#f1c59a", P), tone("#12141c", P)
        if fallen:                                                      # a beaten defender on the turf
            c.create_line(x - 7 * u, fy - 2 * u, x + 2 * u, fy - 2.5 * u, fill=tone(shirt, P), width=max(3, 4 * u), capstyle="round")
            c.create_line(x + 2 * u, fy - 2.5 * u, x + 8 * u, fy - 1 * u, fill=skin, width=max(2, 2 * u), capstyle="round")
            c.create_oval(x - 12 * u, fy - 5.5 * u, x - 6 * u, fy + 0.5 * u, fill=skin, outline="")
            c.create_arc(x - 12 * u, fy - 5.5 * u, x - 6 * u, fy + 0.5 * u, start=70, extent=180, style="chord", fill=tone(hair, P), outline="")
            return
        sw = math.sin(phase)
        hip = (x, fy - 11 * u)
        sh = (x + 2.2 * u, fy - 20 * u)
        if aura:
            for k in range(3):
                rr = (13 + k * 3.5 + math.sin(phase * 0.7 + k) * 1.2) * u
                c.create_oval(x - rr * 0.7, fy - 13 * u - rr, x + rr * 0.7, fy - 13 * u + rr, outline=tone(aura, P), width=1)
        for s in (-1, 1):                                               # legs
            foot = (x + s * sw * 6.5 * u, fy - max(0.0, s * math.cos(phase)) * 3.5 * u)
            knee = ((hip[0] + foot[0]) / 2 + 2.2 * u, (hip[1] + foot[1]) / 2)
            c.create_line(*hip, *knee, *foot, fill=skin, width=max(2, 2.4 * u), capstyle="round", joinstyle="round")
            c.create_line(foot[0] - 0.5 * u, foot[1], foot[0] + 2.4 * u, foot[1], fill=tone("#f4f4f4", P), width=max(2, 1.8 * u))
        c.create_line(*sh, sh[0] - sw * 5 * u, sh[1] + 7 * u, fill=skin, width=max(1.5, 1.8 * u), capstyle="round")
        c.create_line(*hip, *sh, fill=tone(shirt, P), width=max(4, 5.6 * u), capstyle="round")
        c.create_oval(hip[0] - 2.8 * u, hip[1] - 1.5 * u, hip[0] + 2.8 * u, hip[1] + 2.5 * u, fill=shorts, outline="")
        c.create_line(*sh, sh[0] + sw * 5 * u, sh[1] + 7 * u, fill=skin, width=max(1.5, 1.8 * u), capstyle="round")
        hx, hy, hr = sh[0] + 1.0 * u, sh[1] - 4.6 * u, 3.4 * u
        c.create_oval(hx - hr, hy - hr, hx + hr, hy + hr, fill=skin, outline="")
        c.create_polygon(hx - hr * 1.5, hy - hr * 0.1, hx - hr * 0.9, hy - hr * 1.1, hx - hr * 0.2, hy - hr * 1.55,
                         hx + hr * 0.4, hy - hr * 1.0, hx + hr * 1.15, hy - hr * 0.35, hx, hy - hr * 0.45,
                         fill=tone(hair, P), outline="")

    def _soccer_ball(self, c, x, y, r, spin, P):
        tone = self._vy_tone
        c.create_oval(x - r, y - r, x + r, y + r, fill=tone("#f8f8f8", P), outline=tone("#20232c", P))
        c.create_oval(x - r * 0.32, y - r * 0.32, x + r * 0.32, y + r * 0.32, fill=tone("#20232c", P), outline="")
        for k in range(4):
            px_, py_ = polar(x, y, r * 0.72, spin + k * 90)
            c.create_oval(px_ - r * 0.17, py_ - r * 0.17, px_ + r * 0.17, py_ + r * 0.17, fill=tone("#20232c", P), outline="")

    def _draw_striker(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        strip = max(17, int(h * 0.28))
        fy = h * 0.90
        u = (fy - strip) / 31.0
        c.create_rectangle(0, strip, w, h, fill=tone("#0c1530", P, 0.5), outline="")
        for i in range(24):                                             # stadium lights
            x = (i + 0.5) * w / 24
            c.create_oval(x - 1, strip + 4 + (i % 3) * 3, x + 1, strip + 6 + (i % 3) * 3,
                          fill=lerp_color(tone("#0c1530", P), "#9fd0ff", 0.25 + 0.4 * ((i * 7 + int(t * 2)) % 5) / 4), outline="")
        turf_top = fy - 9 * u
        n = 9
        for i in range(n):
            c.create_rectangle(w * i / n, turf_top, w * (i + 1) / n + 1, h,
                               fill=tone("#2e9447" if i % 2 else "#27813d", P, 0.55), outline="")
        c.create_line(0, turf_top, w, turf_top, fill=tone("#dff5e3", P, 0.5))
        # goal
        gx, gy, bulge = w * 0.885, fy - 21 * u, (4 * u if met else 0)
        for k in range(1, 5):
            yy = gy + (fy - gy) * k / 5
            c.create_line(gx, yy, w - 3 + bulge * math.sin(k / 5 * math.pi), yy, fill=tone("#b9c4d6", P, 0.5))
        for k in range(1, 4):
            xx = gx + (w - 3 - gx) * k / 4
            c.create_line(xx, gy, xx + bulge * 0.5, fy, fill=tone("#b9c4d6", P, 0.5))
        c.create_line(gx, fy, gx, gy, w - 3, gy, w - 3, fy, fill=tone("#ffffff", P), width=2)
        # striker and defenders
        x_start, x_end = w * 0.07, w * 0.69
        sx = x_start + (x_end - x_start) * pct
        beaten = 0
        for i, frac in enumerate((0.26, 0.54, 0.82)):
            dx = x_start + (x_end - x_start) * frac + 9 * u
            down = met or sx > dx - 5 * u
            beaten += 1 if down else 0
            self._runner(c, dx, fy, u * 0.92, P, "#c23b4b", "#3a2312",
                         t * 3 + i * 2 if not down else 0, fallen=down)
        phase = t * 9 if (run and not met) else (math.pi / 2 if met else 0.6)
        jump = abs(math.sin(now * 5)) * 4 * u if met else 0.0
        self._runner(c, sx, fy - jump, u, P, "#2f6fe0", "#141821", phase,
                     aura="#5ee6ff" if (met or (run and pct > 0.75)) else None)
        br = max(2.4, 3.0 * u)
        if met:
            bx, by = w * 0.945, fy - 10 * u
        else:
            kick = abs(math.sin(t * 4.5)) if run else 0.2
            bx, by = sx + (8 + 4 * kick) * u, fy - br - kick * 2.5 * u
        self._soccer_ball(c, bx, by, br, t * 300, P)
        # scoreboard strip
        c.create_rectangle(0, 0, w, strip, fill=lerp_color(P["bg"], "#000000", 0.25), outline="")
        px = self._fit(S["text"], w * 0.46, strip * 0.84)
        self._text(c, 4, strip / 2, S["text"], px, P["fg"], P, anchor="w")
        if met:
            fl = "#ffd700" if int(now * 3) % 2 == 0 else "#fff3b0"
            c.create_text(w - 6, strip / 2, text="GOAL!!", fill=fl, font=self._f(max(8, strip * 0.64)), anchor="e")
        else:
            lab = f"BEATEN {beaten}/3  ·  {int(pct * 100)}%"
            c.create_text(w - 5, strip / 2, text=lab, anchor="e", fill=P["bar"] if run else P["muted"],
                          font=self._f(self._fit(lab, w * 0.48, strip * 0.50, bold=False), False))

    # ═════════════════════════════════════════════════════════════════
    # SYSTEM QUEST - a hunter status window: rank climbs from E to S
    # ═════════════════════════════════════════════════════════════════
    def _draw_quest(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        edge = tone("#ffd24a" if met else "#4fc3ff", P)
        panel = tone("#0a1830", P, 0.5)
        c.create_rectangle(1, 1, w - 2, h - 2, fill=panel, outline=lerp_color(panel, edge, 0.45))
        for yy in range(4, int(h) - 3, 4):                              # scan lines
            c.create_line(3, yy, w - 3, yy, fill=lerp_color(panel, edge, 0.07))
        sweep = (t * 22) % (h + 12) - 6
        if 2 < sweep < h - 3:
            c.create_line(3, sweep, w - 3, sweep, fill=lerp_color(panel, edge, 0.35))
        L = min(14.0, w * 0.09)
        for xa, ya, sx, sy in ((1, 1, 1, 1), (w - 2, 1, -1, 1), (1, h - 2, 1, -1), (w - 2, h - 2, -1, -1)):
            c.create_line(xa + sx * L, ya, xa, ya, xa, ya + sy * L, fill=edge, width=2)
        for i in range(int(3 + pct * 11)):                              # shadows rise as the hunter levels up
            ph = (t * (0.13 + 0.02 * (i % 4)) + i * 0.173) % 1.0
            x = 8 + (i * 47.3) % max(1.0, w - 16)
            y = h - 4 - ph * (h * 0.8)
            c.create_polygon(star4(x, y, 1.4 + 1.6 * (1 - ph)), fill=lerp_color(tone("#9a6bff", P), panel, ph), outline="")
        head = h * 0.20
        title = "QUEST COMPLETE" if met else "! DAILY QUEST"
        tpx = self._fit(title, w * 0.62, head * 0.70)
        c.create_text(8, head * 0.72, text=title, anchor="w", fill=edge, font=self._f(tpx))
        rank = "S" if met else "EDCBA"[min(4, int(pct * 5))]
        bx, by, br = w - h * 0.27, h * 0.40, h * 0.22
        pts = []
        for k in range(6):
            pts += list(polar(bx, by, br * (1 + (0.07 * math.sin(now * 5) if met else 0)), k * 60 + (t * 12 if met else 0)))
        c.create_polygon(*pts, fill=lerp_color(panel, edge, 0.22), outline=edge, width=2)
        self._vy_outlined(c, bx, by, rank, max(9, int(br * 1.25)), "#ffffff" if run or met else P["muted"], P)
        avail = w - h * 0.58 - 10
        px = self._fit(S["text"], avail, h * 0.30)
        self._vy_outlined(c, 8, h * 0.45, S["text"], px, "#eaf7ff" if run or met else P["muted"], P, anchor="w")
        ex0, ex1, ey, eh = 8, w - 8, h * 0.66, max(4.0, h * 0.10)
        c.create_rectangle(ex0, ey, ex1, ey + eh, fill=tone("#050b18", P), outline=lerp_color(panel, edge, 0.6))
        if pct > 0:
            xf = ex0 + (ex1 - ex0) * pct
            c.create_rectangle(ex0 + 1, ey + 1, max(ex0 + 1, xf - 1), ey + eh - 1, fill=edge, outline="")
            if run and not met:
                gx = ex0 + ((t * 40) % max(1.0, xf - ex0))
                c.create_line(gx, ey + 1, gx - 3, ey + eh - 1, fill="#ffffff", width=2)
        for k in range(1, 10):
            x = ex0 + (ex1 - ex0) * k / 10
            c.create_line(x, ey + 1, x, ey + eh - 1, fill=panel)
        sub = self._caption_text(S)
        exp = f"EXP {int(pct * 100)}%"
        if sub.startswith(f"{int(pct * 100)}%"):
            exp, sub = "EXP", sub
        cap = "LEVEL UP!  ·  rank S" if met else (f"{exp} {sub}" if exp == "EXP" else f"{exp}  ·  {sub}")
        cpx = self._fit(cap, w - 16, h * 0.125, bold=False)
        c.create_text(w / 2, h * 0.88, text=cap, fill=tone("#bfe6ff", P, 0.5), font=self._f(cpx, False))

    # ═════════════════════════════════════════════════════════════════
    # RAINY BUS STOP - a round forest spirit waits; the night bus gets closer
    # ═════════════════════════════════════════════════════════════════
    def _draw_busstop(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        ground = h * 0.86
        for i in range(6):
            c.create_rectangle(0, ground * i / 6, w, ground * (i + 1) / 6 + 1,
                               fill=lerp_color(tone("#0b1b2e", P, 0.5), tone("#1f4650", P, 0.5), i / 5), outline="")
        rng = random.Random(23)
        for i in range(12):                                             # dark tree line
            x = i * w / 11 + rng.uniform(-6, 6)
            top = h * rng.uniform(0.30, 0.56)
            c.create_polygon(x - 12, ground, x, top, x + 12, ground, fill=tone("#0c2423", P, 0.5), outline="")
        c.create_rectangle(0, ground, w, h, fill=tone("#273238", P, 0.5), outline="")
        # the bus approaches from the right, headlights first
        bw, bh = w * 0.30, h * 0.34
        bx = w + 4 - (w + 4 - w * 0.55) * (1.0 if met else pct ** 1.6)
        by = ground - bh - 3 + (math.sin(t * 10) * 0.7 if run and not met else 0)
        if bx < w - 1:
            c.create_polygon(bx, by + bh * 0.62, bx - w * 0.16, by + bh * 0.30, bx - w * 0.16, by + bh * 1.05,
                             fill=lerp_color(tone("#1f4650", P), "#ffe9a0", 0.35), outline="", stipple="gray50")
            c.create_polygon(rrect_points(bx, by, bx + bw, by + bh, 9), smooth=True, fill=tone("#c9852f", P), outline=tone("#4a2f10", P))
            for k in range(3):
                x = bx + bw * (0.12 + 0.28 * k)
                c.create_rectangle(x, by + bh * 0.18, x + bw * 0.20, by + bh * 0.55, fill=tone("#ffe9a0", P), outline=tone("#4a2f10", P))
            c.create_oval(bx - 2, by + bh * 0.62, bx + 6, by + bh * 0.88, fill=tone("#fff6c8", P), outline="")
            for k in range(5):                                          # many little legs / wheels
                x = bx + bw * (0.10 + 0.19 * k)
                lift = math.sin(t * 9 + k * 1.4) * 1.6 if run and not met else 0
                c.create_oval(x - 3.5, ground - 6 + lift, x + 3.5, ground + 1 + lift, fill=tone("#5a3a16", P), outline="")
        # bus stop sign and lamp
        px_ = w * 0.085
        c.create_line(px_, ground, px_, h * 0.48, fill=tone("#8d9aa5", P), width=2)
        c.create_oval(px_ - 7, h * 0.40, px_ + 7, h * 0.40 + 14, fill=tone("#e8e2c8", P), outline=tone("#7a3b2e", P), width=2)
        c.create_line(px_ - 4, h * 0.40 + 7, px_ + 4, h * 0.40 + 7, fill=tone("#2b2b2b", P), width=2)
        # the spirit, holding an umbrella
        cx = w * 0.30
        R = h * 0.20
        breathe = math.sin(t * 2.0) * 0.8
        body, belly = tone("#7d8a8f", P), tone("#e6e0cc", P)
        top = ground - R * 2.35 - breathe
        for s in (-1, 1):
            c.create_polygon(cx + s * R * 0.62, top + R * 0.55, cx + s * R * 0.50, top - R * 0.38,
                             cx + s * R * 0.18, top + R * 0.30, fill=body, outline="", smooth=False)
        c.create_oval(cx - R, top, cx + R, ground + 1, fill=body, outline="")
        c.create_oval(cx - R * 0.72, top + R * 1.00, cx + R * 0.72, ground, fill=belly, outline="")
        for k, dx in enumerate((-0.32, 0.0, 0.32)):
            yy = top + R * (1.25 + 0.04 * (k % 2))
            c.create_line(cx + R * (dx - 0.11), yy + 3, cx + R * dx, yy, cx + R * (dx + 0.11), yy + 3, fill=body, width=max(1, R * 0.09))
        blink = (now % 4.3) < 0.14
        for s in (-1, 1):
            ex, ey = cx + s * R * 0.40, top + R * 0.52
            if blink:
                c.create_line(ex - R * 0.13, ey, ex + R * 0.13, ey, fill=tone("#101418", P), width=1)
            else:
                c.create_oval(ex - R * 0.15, ey - R * 0.15, ex + R * 0.15, ey + R * 0.15, fill="#ffffff", outline="")
                c.create_oval(ex - R * 0.06, ey - R * 0.06, ex + R * 0.08, ey + R * 0.08, fill=tone("#101418", P), outline="")
            for k in range(3):                                          # whiskers
                c.create_line(cx + s * R * 0.55, top + R * (0.68 + k * 0.10), cx + s * R * 1.18, top + R * (0.56 + k * 0.18),
                              fill=tone("#dfe6e8", P, 0.5))
        if met:                                                         # a huge grin when the bus arrives
            c.create_arc(cx - R * 0.55, top + R * 0.35, cx + R * 0.55, top + R * 0.98, start=200, extent=140,
                         style="chord", fill="#ffffff", outline=tone("#101418", P))
        else:
            c.create_oval(cx - R * 0.09, top + R * 0.62, cx + R * 0.09, top + R * 0.74, fill=tone("#101418", P), outline="")
        uy = top - R * 0.62
        c.create_line(cx + R * 0.78, ground - R * 0.9, cx + R * 0.30, uy, fill=tone("#c9b28a", P), width=2)
        c.create_arc(cx - R * 0.95, uy - R * 0.55, cx + R * 1.55, uy + R * 0.75, start=0, extent=180, style="chord",
                     fill=tone("#b3342f", P), outline=tone("#5c1712", P))
        c.create_oval(cx + R * 0.72, ground - R * 1.04, cx + R * 1.00, ground - R * 0.76, fill=body, outline="")
        # rain and ripples
        drop = lerp_color(tone("#1f4650", P), "#bfe4ff", 0.55)
        for i in range(30):
            x = (i * 37.7 + t * 9) % (w + 10) - 5
            y = (i * 23.9 + t * (95 + (i % 5) * 9)) % (ground + 8) - 8
            if cx - R * 0.95 < x < cx + R * 1.55 and y > uy - R * 0.4:     # kept dry under the umbrella
                continue
            c.create_line(x, y, x - 1.6, y + 6, fill=drop)
        for i in range(4):
            ph = (t * 0.9 + i * 0.27) % 1.0
            x = (i * 61.0 + 18) % w
            c.create_oval(x - ph * 7, ground + 4 - ph * 2, x + ph * 7, ground + 4 + ph * 2,
                          outline=lerp_color(drop, tone("#273238", P), ph))
        px = self._fit(S["text"], w * 0.50, h * 0.30)
        self._vy_outlined(c, w - 6, h * 0.19, S["text"], px, P["fg"], P, anchor="e")
        cap = "The bus is here!" if met else self._caption_text(S)
        cpx = self._fit(cap, w * 0.50, max(8, px * 0.55), bold=False)
        self._vy_outlined(c, w - 6, h * 0.19 + px * 0.82, cap, cpx, "#ffffff" if run or met else P["muted"], P,
                          anchor="e", bold=False)
