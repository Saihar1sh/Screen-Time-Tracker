"""Ninja Duel scene: Naruto and Sasuke charge their jutsu on the two cliffs, leap, and Rasengan meets Chidori."""
import math
import random

from .registry import FinaleSpec
from ..art import ninja, sprites
from ..sound import NINJA_CLASH, NINJA_LEAP
from ..util import clamp, ease_in, ease_out, lerp, lerp_color

SCENES = (
    FinaleSpec('duel', 'RASENGAN VS CHIDORI!', 'the valley shakes: target met', appear=NINJA_CLASH + 0.5, sound="duel"),
)


class NinjaScenes:

    def _fin_duel(self, c, W, H, u, t, P, info):
        hit = t - NINJA_CLASH                                        # >= 0 once the jutsu have met
        boom = clamp(1 - hit / 0.5) if hit >= 0 else 0.0
        quake = (10 * boom + (2 if hit >= 0 else 0)) * u
        rng = random.Random(int(t * 30))
        sx, sy = rng.uniform(-quake, quake), rng.uniform(-quake, quake)
        ground = H * 0.86 + sy
        ninja.valley(c, W, H, ground, None, t, dusk=clamp(t / NINJA_CLASH))
        if boom > 0:
            c.create_rectangle(0, 0, W, H, fill=lerp_color("#2a1030", "#ffffff", boom * 0.85), outline="", stipple="gray50")

        tall = H * 0.62
        leap = clamp((t - NINJA_LEAP) / (NINJA_CLASH - NINJA_LEAP))
        hands = []
        for name, side, jutsu in (("naruto_rasengan", -1, ninja.rasengan), ("sasuke_chidori", 1, ninja.chidori)):
            reach = abs(ninja.hand_at(sprites, name, 0, 0, tall, flip=side < 0)[0])
            far = W / 2 + side * W * 0.3
            near = W / 2 + side * (reach + 6 * u)
            x = lerp(far, near, ease_in(leap)) + sx + (math.sin(t * 80) * 3 * u * side if hit >= 0 else 0)
            foot = ground - math.sin(leap * math.pi) * 60 * u * (leap < 1)
            if 0 < leap < 1:                                         # speed lines behind each of them
                for i in range(8):
                    y = foot - tall * (0.2 + 0.08 * i)
                    x0 = x - side * (20 + (i * 37) % 50) * u
                    c.create_line(x0, y, x0 - side * (60 + (i * 53) % 90) * u * leap, y, fill="#ffffff", width=max(1, 2 * u))
            sprites.draw(c, name, x, foot, tall, flip=side < 0)
            hands.append((ninja.hand_at(sprites, name, x, foot, tall, flip=side < 0), jutsu))

        if hit < 0:
            grow = ease_out(clamp(t / NINJA_LEAP))
            for (hx, hy), jutsu in hands:
                jutsu(c, hx, hy, (8 + 18 * grow) * u, t)
            return
        (x0, y0), _ = hands[0]
        (x1, y1), _ = hands[1]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        r = (22 + 26 * ease_out(clamp(hit / 0.35)) + 4 * math.sin(t * 15)) * u
        for k in range(4):                                           # shock waves across the valley
            ph = (hit * 0.9 + k / 4.0) % 1.0
            rr = r + ph * W * 0.6
            c.create_oval(cx - rr, cy - rr * 0.6, cx + rr, cy + rr * 0.6, outline=lerp_color("#ffffff", "#5a3a6a", ph), width=max(1, 6 * u * (1 - ph)))
        ninja.clash(c, cx, cy, r, t, "#2a1030")
        spray = random.Random(int(t * 12))
        for _ in range(18):                                          # spray thrown up off the river
            a = spray.uniform(200, 340)
            d = spray.uniform(0.3, 1.0) * W * 0.4
            x, y = cx + math.cos(math.radians(a)) * d, ground - abs(math.sin(math.radians(a))) * d * 0.5
            c.create_oval(x - 3 * u, y - 3 * u, x + 3 * u, y + 3 * u, fill="#d8f0ff", outline="")
