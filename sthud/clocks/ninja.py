"""Anime clock skin: Ninja Duel.

Naruto and Sasuke face each other across the Valley of the End.  Through the day the Rasengan and the Chidori grow
in their hands and the two edge closer; at the target they charge and the jutsu meet in the middle.
"""
import math

from .registry import ClockSpec
from ..art import ninja, sprites
from ..util import clamp, ease_out, lerp, lerp_color

CLOCKS = (
    ClockSpec("duel", "Ninja Duel", "🌀", (250, 112), "adv",
              "Naruto's Rasengan against Sasuke's Chidori, growing all day and clashing at your goal", finale="duel", order=40.6),
)
DUELLISTS = (("naruto_rasengan", -1, ninja.rasengan), ("sasuke_chidori", 1, ninja.chidori))   # (picture, side, jutsu)


def duel_label(pct, met=False):
    return "RASENGAN VS CHIDORI!" if met else ("RASENGAN..." if pct < 0.5 else "CHIDORI!")


class NinjaClocks:

    def _draw_duel(self, c, w, h, S, P):
        pct, t, now, run, met = clamp(S["pct"]), S["t"], S["now"], P["running"], S["met"]

        def toned(color):
            return self._vy_tone(color, P, 0.55)

        k = h / 112.0
        ground = h - 12 * k
        ninja.valley(c, w, h, ground, toned, t if run else 0.0, dusk=pct)
        tall = h * 0.62
        fade = 0.0 if run or met else 0.55
        if not sprites.available(*(name for name, _, _ in DUELLISTS)):
            return
        # each stands on his cliff and edges in; at the target they lunge so the jutsu meet in the middle
        meet = ease_out(clamp((now % 3.0) / 0.35)) if met else 0.0
        hands = []
        for name, side, jutsu in DUELLISTS:
            reach = abs(ninja.hand_at(sprites, name, 0, 0, tall)[0])     # hand's distance from his centre
            sw, _ = sprites.size(name, tall)
            far = w / 2 + side * max(w * lerp(0.36, 0.28, pct), sw / 2 + reach * 0.2)
            near = w / 2 + side * (reach + 3 * k)                        # the two hands side by side in the middle
            x = lerp(far, near, meet)
            foot = ground + 3 * k - (tall * 0.12 if side > 0 else 0)     # Sasuke is in the air, diving
            foot -= math.sin(t * 2.2 + side) * 1.2 * k if run and not met else 0
            sprites.draw(c, name, x, foot, tall, fade=fade)
            hands.append((ninja.hand_at(sprites, name, x, foot, tall), jutsu))
        power = 1.0 if met else pct
        if met and meet > 0.95:
            (x0, y0), _ = hands[0]
            (x1, y1), _ = hands[1]
            ninja.clash(c, (x0 + x1) / 2, (y0 + y1) / 2, (10 + 2 * math.sin(now * 17)) * k, now, toned("#2a1030"))
        else:
            for (hx, hy), jutsu in hands:
                jutsu(c, hx, hy, (2.5 + 5.5 * power) * k, t if run else 0.0, toned)

        px = self._fit(S["text"], w * 0.46, h * 0.19)
        self._vy_outlined(c, w / 2, h * 0.115, S["text"], px, P["fg"] if run or met else P["muted"], P)
        label = duel_label(pct, met) if met else f"NARUTO VS SASUKE · {int(pct * 100)}%"
        lpx = self._fit(label, w * 0.8, max(8, h * 0.085))
        self._vy_outlined(c, w / 2, h - 6 * k, label, lpx, "#ffe45c" if met else lerp_color("#ffffff", "#bfe6ff", 0.5), P)
