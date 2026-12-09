"""Game clock skin: Sonic.

Sonic runs through the zone while time counts, one ring for every minute worked.  The day is three
acts; at the target the goal sign spins round.
"""
import math

from .registry import ClockSpec
from ..art import sonic
from ..util import clamp, lerp, lerp_color

FINISH = 0.95


CLOCKS = (
    ClockSpec("sonic", "Sonic Dash", "🦔", (250, 112), "game",
              "Sonic dashes through the zone, a ring a minute, to the goal sign", finale="sonic", order=40.8),
)


class SonicClocks:

    def _draw_sonic(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone

        def toned(color):
            return tone(color, P, 0.55)

        k = h / 112.0
        ground = h - 22 * k
        end = 1.0 if met else clamp((pct - FINISH) / (1 - FINISH))
        sign_x = lerp(w + 40 * k, w * 0.74, end)
        scroll = t * 95 * k if end == 0 else -sign_x

        for i in range(6):
            c.create_rectangle(0, ground * i / 6, w, ground * (i + 1) / 6 + 1, fill=toned(lerp_color(sonic.SKY, "#bfe6ff", i / 5)), outline="")
        c.create_rectangle(0, ground - 17 * k, w, ground, fill=toned("#1570c8"), outline="")
        for i in range(7):                                             # glints on the water
            gx = (i * 61 * k - scroll * 0.12) % (w + 40 * k) - 20 * k
            gy = ground - (4 + i % 3 * 4) * k
            c.create_line(gx, gy, gx + 12 * k, gy, fill=toned("#9fd8ff"))
        span = w + 70 * k
        for i in range(3):                                             # green hills
            hx = (i * span / 3 - scroll * 0.28) % span - 35 * k
            c.create_polygon(hx - 38 * k, ground, hx - 18 * k, ground - 20 * k, hx + 8 * k, ground - 23 * k, hx + 38 * k, ground,
                             fill=toned("#2a9a48"), outline=toned("#10602c"), smooth=True)
        palm_x = (w * 0.8 - scroll * 0.6) % span - 35 * k
        sonic.palm(c, palm_x, ground, 44 * k, t, toned)
        sonic.checker_ground(c, 0, w, ground, h, scroll, 9 * k, toned)

        x = w * 0.28
        u = 0.86 * k
        if met:
            sonic.goal_sign(c, sign_x, ground, 13 * k, now * 9, True, toned)
            sonic.sonic(c, x + 24 * k, ground, u * 1.1, "point" if int(now * 0.6) % 3 else "tap", t, 1, toned)
            for i in range(5):
                a = now * 1.6 + i * math.tau / 5
                sonic.ring(c, sign_x + math.cos(a) * 28 * k, ground - 32 * k + math.sin(a) * 18 * k, 4 * k, now + i, toned)
        else:
            if end > 0:
                sonic.goal_sign(c, sign_x, ground, 13 * k, 0.0, False, toned)
                x = lerp(x, sign_x - 30 * k, end ** 2)
            jump = 0.0
            if run and end == 0:
                gap = 34 * k
                for i in range(4):                                     # a row of rings to run into
                    rx = (w + 20 * k + i * 15 * k - scroll) % (w + 150 * k) - 20 * k
                    if rx > x + 8 * k:
                        sonic.ring(c, rx, ground - 19 * k, 5 * k, t + i * 0.2, toned)
                    elif rx > x - gap:
                        sonic.sparkle(c, rx, ground - 19 * k - (x - rx) * 0.5, max(1.0, 6 * k * (1 - (x - rx) / gap)))
                cycle = t % 4.2
                if cycle < 0.75:
                    jump = math.sin(cycle / 0.75 * math.pi) * 28 * k
                for i in range(5):                                     # speed lines
                    ly = ground - (8 + i * 8) * k
                    lx = x - (22 + (i * 17 + t * 140) % 34) * k
                    c.create_line(lx, ly, lx - 15 * k, ly, fill=toned("#ffffff"))
            mode = "spin" if jump > 1 else ("run" if run else "tap")
            sonic.sonic(c, x, ground - jump, u, mode, t, 1, toned)

        px = self._fit(S["text"], w * 0.46, h * 0.19)
        self._vy_outlined(c, w / 2, h * 0.125, S["text"], px, "#ffffff" if run or met else "#c8d8e8", P)
        small = max(8, h * 0.085)
        sonic.ring(c, 11 * k, h * 0.095, 5 * k, 0.0, toned)
        self._vy_outlined(c, 28 * k, h * 0.095, f"{int(S['el'] // 60)}", small, "#ffe45c", P)
        if not met:
            self._vy_outlined(c, w - 19 * k, h * 0.095, f"{int(pct * 100)}%", small, "#ffffff", P)
        act = min(3, int(clamp(pct) * 3) + 1)
        label = "ACT CLEAR!" if met else f"GREEN HILL ZONE · ACT {act}"
        lpx = self._fit(label, w * 0.8, max(8, h * 0.085))
        self._vy_outlined(c, w / 2, h - 7 * k, label, lpx, "#ffe45c" if met else "#ffffff", P)
