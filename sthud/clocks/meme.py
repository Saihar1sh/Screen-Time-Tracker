"""Meme clock skin: Just Do It.

A motivator in front of a green screen winds up and yells, louder as the day goes on.  At the
target there is only one thing left to do: get home.
"""
import math

from .registry import ClockSpec
from ..art.fighter import blend, draw_fighter
from ..art.motivator import CLASP, GREEN, IDLE, POINT, SHOUT, motivator
from ..util import clamp, ease_out, lerp_color

# (from this share of the target, what he is shouting)
CHANTS = ((0.0, "START IT."), (0.2, "DO IT."), (0.4, "JUST DO IT!"), (0.6, "DON'T STOP!"), (0.8, "KEEP DOING IT!"),
          (0.94, "SO CLOSE. DO IT!"))


def chant(pct, met=False):
    if met:
        return "GET HOME. DO IT!"
    return next(line for start, line in reversed(CHANTS) if pct >= start)


CLOCKS = (
    ClockSpec("justdoit", "Just Do It", "💪", (250, 112), "sport",
              "A motivator who yells harder as the day goes on, then sends you home", finale="justdoit", order=40.9),
)


class MemeClocks:

    def _draw_justdoit(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone

        def toned(color):
            return tone(color, P, 0.55)

        k = h / 112.0
        floor = h - 8 * k
        for i in range(8):                                             # green screen, lit from above
            c.create_rectangle(0, floor * i / 8, w, floor * (i + 1) / 8 + 1, fill=toned(lerp_color("#3fcf5c", GREEN, i / 7)), outline="")
        c.create_rectangle(0, floor, w, h, fill=toned("#0e6a26"), outline="")

        heat = 1.0 if met else clamp(pct)
        period = 3.4 - 1.5 * heat
        beat = (now % period) / period
        shouting = 0.0
        if not run and not met:
            pose = IDLE
        elif beat < 0.35:
            pose = blend(IDLE, CLASP, ease_out(beat / 0.25))
        elif beat < 0.78:
            shouting = ease_out((beat - 0.35) / 0.08)
            pose = blend(CLASP, SHOUT, shouting)
        else:
            pose = blend(SHOUT if int(now / period) % 2 else POINT, IDLE, ease_out((beat - 0.78) / 0.22))
        shake = math.sin(now * 70) * 1.4 * k * shouting * heat
        x = w * 0.22 + shake
        u = 0.78 * k
        draw_fighter(c, x, floor + 2 * k, u, pose, motivator(), face=1, tone=toned, shout=shouting > 0.3)

        lines = chant(pct, met)
        cut = lines.find(" ", len(lines) // 2 - 3)
        parts = (lines[:cut], lines[cut + 1:]) if cut > 0 and len(lines) > 9 else (lines,)
        grow = 1.0 + 0.16 * shouting * (0.4 + heat)
        cx = w * 0.69
        size = min(self._fit(max(parts, key=len), w * 0.52, h * 0.18), h * 0.18) * grow
        for i, part in enumerate(parts):
            y = h * (0.56 if len(parts) == 1 else 0.47 + 0.22 * i) - shake
            self._meme_text(c, cx, y, part, size, toned("#ffe45c" if met or shouting > 0.5 else "#ffffff"))

        px = self._fit(S["text"], w * 0.46, h * 0.19)
        self._vy_outlined(c, cx, h * 0.14, S["text"], px, "#ffffff" if run or met else "#d0d8d0", P)
        c.create_rectangle(0, h - 4 * k, w * heat, h, fill=toned("#ffe45c" if met else "#ffffff"), outline="")

    @staticmethod
    def _meme_text(c, x, y, text, size, color, edge="#000000"):
        """Heavy white capitals with a black edge, the way a meme says it."""
        font = ("Impact", -max(8, int(size)))
        d = max(1, int(size / 13))
        for dx, dy in ((-d, 0), (d, 0), (0, -d), (0, d), (-d, -d), (d, d), (d, -d), (-d, d)):
            c.create_text(x + dx, y + dy, text=text, fill=edge, font=font)
        c.create_text(x, y, text=text, fill=color, font=font)
