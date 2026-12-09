"""Sonic scene: the loop, the goal sign, the tally, and then gotta go home."""
import math

from .registry import FinaleSpec
from ..art import sonic
from ..sound import SONIC_CLEAR, SONIC_GOTTA, SONIC_HOME, SONIC_LOOP, SONIC_SIGN, SONIC_ZOOM
from ..util import clamp, ease_in, ease_out, lerp


SCENES = (
    FinaleSpec('sonic', 'ACT CLEAR!', 'Sonic got through: target met', appear=SONIC_CLEAR, sound="zone"),
)


class SonicScenes:

    def _fin_sonic(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, sonic.SKY, "#c8ecff")
        ground = H * 0.82
        zoom = clamp((t - SONIC_ZOOM) / 0.7)
        scroll = (min(t, SONIC_SIGN) * 330 + ease_in(zoom) * 900) * u
        c.create_rectangle(0, ground - 62 * u, W, ground, fill="#1570c8", outline="")
        for i in range(16):
            gx = (i * 93 * u - scroll * 0.1 + t * 14 * u) % (W + 80 * u) - 40 * u
            gy = ground - (10 + i % 4 * 13) * u
            c.create_line(gx, gy, gx + 30 * u, gy, fill="#9fd8ff", width=max(1, 2 * u))
        span = W + 260 * u
        for i in range(4):
            hx = (i * span / 4 - scroll * 0.2) % span - 130 * u
            c.create_polygon(hx - 120 * u, ground, hx - 56 * u, ground - 74 * u, hx + 30 * u, ground - 86 * u, hx + 130 * u, ground,
                             fill="#2a9a48", outline="#10602c", smooth=True)
        for i in range(2):
            sonic.palm(c, (W * (0.12 + 0.55 * i) - scroll * 0.45) % span - 130 * u, ground, 150 * u, t)

        loop_x, loop_r = W * 0.36, 96 * u
        if t < SONIC_SIGN:                                             # the loop
            c.create_oval(loop_x - loop_r - 15 * u, ground - 2 * loop_r - 15 * u, loop_x + loop_r + 15 * u, ground + 15 * u,
                          outline="#6e3a14", width=max(6, 25 * u))
            c.create_oval(loop_x - loop_r - 3 * u, ground - 2 * loop_r - 3 * u, loop_x + loop_r + 3 * u, ground + 3 * u,
                          outline="#2fbf2a", width=max(3, 7 * u))
        sonic.checker_ground(c, 0, W, ground, H, scroll, 26 * u)

        sign_x = W * 0.72
        spin = clamp((t - SONIC_SIGN) / (SONIC_CLEAR - SONIC_SIGN))
        if t >= SONIC_SIGN - 0.5:
            slide = ease_out(clamp((t - SONIC_SIGN + 0.5) / 0.5))
            sonic.goal_sign(c, lerp(W + 90 * u, sign_x, slide) + ease_in(zoom) * -W * 0.0, ground, 40 * u,
                            (1 - (1 - spin) ** 3) * 34, t >= SONIC_CLEAR)

        uf = 3.1 * u
        a, b = SONIC_LOOP
        for i in range(9):                                             # rings along the way
            when = 0.15 + i * 0.22
            rx, ry = (W * 0.1 + i * 46 * u, ground - 40 * u)
            if when < a or when > b:
                ang = None
            else:
                ang = (when - a) / (b - a) * math.tau
                rx, ry = loop_x + math.sin(ang) * (loop_r - 34 * u), ground - loop_r + math.cos(ang) * (loop_r - 34 * u)
            if t < when:
                sonic.ring(c, rx, ry, 11 * u, t + i * 0.3)
            elif t < when + 0.3:
                sonic.sparkle(c, rx, ry, 24 * u * (1 - (t - when) / 0.3))
        if t < a:
            sonic.sonic(c, lerp(-60 * u, loop_x, t / a), ground, uf, "run", t)
        elif t < b:
            ang = (t - a) / (b - a) * math.tau
            sonic.sonic(c, loop_x + math.sin(ang) * (loop_r - 40 * u), ground - loop_r + 44 * u + math.cos(ang) * (loop_r - 40 * u), uf * 0.9, "spin", t)
        elif t < SONIC_SIGN + 0.3:
            k = clamp((t - b) / (SONIC_SIGN + 0.3 - b))
            sonic.sonic(c, lerp(loop_x, sign_x + 20 * u, k), ground - math.sin(k * math.pi) * 150 * u, uf * 0.9, "spin", t)
        elif t < SONIC_ZOOM:
            x = lerp(sign_x + 20 * u, W * 0.24, ease_out(clamp((t - SONIC_SIGN - 0.3) / 0.8)))
            mode = "point" if SONIC_CLEAR <= t < SONIC_GOTTA else ("tap" if t >= SONIC_GOTTA else "stand")
            sonic.sonic(c, x, ground, uf, mode, t)
        else:                                                          # spin dash, then gone
            k = ease_in(zoom)
            x = lerp(W * 0.24, W * 1.5, k)
            sonic.sonic(c, x, ground, uf, "spin" if zoom < 0.35 else "run", t)
            for i in range(12):
                y = ground - (6 + i * 11) * u
                c.create_line(x - (40 + i * 13 % 50) * u, y, x - (150 + i * 31 % 190) * u * (0.4 + k), y, fill="#ffffff", width=max(1, 3 * u))
            for i in range(7):
                px = W * 0.24 - i * 12 * u + (t - SONIC_ZOOM) * (i - 3) * 55 * u
                r = (9 + i % 3 * 6) * u * (1 - zoom * 0.6)
                c.create_oval(px - r, ground - r * 1.5, px + r, ground, fill="#e8dcc0", outline="")

        if SONIC_CLEAR + 0.45 <= t < SONIC_GOTTA:                      # the tally counts up
            k = clamp((t - SONIC_CLEAR - 0.45) / 1.6)
            minutes = int(max(self._elapsed(), 0) // 60) or 510
            for i, (name, value) in enumerate((("TIME BONUS", 10000), ("RING BONUS", minutes * 100))):
                y = H * 0.32 + i * 38 * u
                self._fin_text(c, W * 0.34, y, name, 25 * u, "#ffe45c")
                self._fin_text(c, W * 0.62, y, f"{int(value * k):>6}", 25 * u, "#ffffff")
        if t >= SONIC_ZOOM + 0.35:                                     # he is gone: the order stays up
            self._fin_text(c, W * 0.46, H * 0.42, "GO HOME!", 62 * u, "#ffffff", edge="#c3121c")
        elif t >= SONIC_GOTTA:
            home = t >= SONIC_HOME
            lines = ("GO HOME!",) if home else ("GOTTA GO...",)
            self._fin_bubble(c, W * 0.46, H * 0.40, W * 0.22 if home else W * 0.18, (54 if home else 38) * u,
                             (W * 0.28, ground - 118 * u), lines, (44 if home else 28) * u,
                             clamp((t - (SONIC_HOME if home else SONIC_GOTTA)) / 0.2), u, ink="#c3121c" if home else "#10338c")
