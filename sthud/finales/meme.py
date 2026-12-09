"""Just Do It scene: the speech builds, then he tells you to get home. Do it."""
import math
import random

from .registry import FinaleSpec
from ..art.fighter import blend, draw_fighter
from ..art.motivator import CLASP, GREEN, IDLE, POINT, SHOUT, motivator
from ..sound import MEME_BOOM, MEME_LINES
from ..util import clamp, ease_out, lerp, lerp_color


SCENES = (
    FinaleSpec('justdoit', 'GET HOME. DO IT!', 'you did it: target met', appear=MEME_BOOM, sound="doit"),
)

_SPEECH = (("YOU HIT YOUR TARGET.",), ("SO WHAT ARE YOU", "WAITING FOR?"), ("THE CHAIR WILL SURVIVE", "WITHOUT YOU."), ("GET. HOME.",))
_POSES = (IDLE, POINT, CLASP, CLASP)


class MemeScenes:

    def _fin_justdoit(self, c, W, H, u, t, P, info):
        boom = clamp(1 - (t - MEME_BOOM) / 0.45) if t >= MEME_BOOM else 0.0
        said = sum(1 for s in MEME_LINES if t >= s) - 1                # which line he is on
        since = t - (MEME_LINES[said] if said >= 0 else 0.0)
        punch = clamp(1 - since / 0.3) if said >= 0 and t < MEME_BOOM else 0.0
        quake = (13 * boom + 4 * punch + (2.5 if t >= MEME_BOOM else 0.0)) * u
        rng = random.Random(int(t * 30))
        sx, sy = rng.uniform(-quake, quake), rng.uniform(-quake, quake)

        self._fin_sky(c, W, H, lerp_color("#46d764", "#ffffff", boom), lerp_color(GREEN, "#ffffff", boom))
        if t >= MEME_BOOM:
            self._fin_rays(c, W / 2, H * 0.62, W * 0.85, t, "#e8ff9a", GREEN, n=22, speed=34)
        floor = H * 1.13 + sy                                          # framed from the shins up

        if t < MEME_BOOM:
            target = _POSES[max(0, said)]
            before = _POSES[max(0, said - 1)]
            pose = blend(before, target, ease_out(clamp(since / 0.25))) if said >= 0 else IDLE
            if said == 3:                                              # the long wind-up
                wind = clamp(since / (MEME_BOOM - MEME_LINES[3]))
                pose = blend(CLASP, dict(CLASP, head=(14, -70), chest=(6, -53), hip=(-3, -33)), wind)
            uf = lerp(3.0, 3.25, clamp(t / MEME_BOOM)) * u
        else:
            pose = blend(CLASP, SHOUT, ease_out(clamp((t - MEME_BOOM) / 0.14)))
            uf = (3.4 + 0.06 * math.sin(t * 19)) * u
        draw_fighter(c, W * 0.44 + sx, floor, uf, pose, motivator(), face=1, shout=punch > 0.25 or t >= MEME_BOOM)

        if t < MEME_BOOM and said >= 0:
            lines = _SPEECH[said]
            grow = 1 + 0.5 * clamp(1 - since / 0.16)
            for i, line in enumerate(lines):
                size = self._fit_exact(line, W * 0.86, 40 * u * grow, family="Impact", bold=False)
                self._meme_text(c, W / 2 + sx * 0.5, (44 + i * 46) * u, line, size, "#ffffff" if said < 3 else "#ffe45c")
        elif t >= MEME_BOOM + 0.7:
            beat = (t * 1.9) % 1.0
            size = (58 + 20 * clamp(1 - beat / 0.3)) * u
            self._meme_text(c, W * 0.80 + sx, H * 0.74 + sy, "JUST", size, "#ffffff")
            self._meme_text(c, W * 0.80 + sx, H * 0.74 + size + sy, "DO IT.", size, "#ffe45c")
        if boom > 0:
            for i in range(26):
                a = i * math.tau / 26
                r0, r1 = (150 + 190 * (1 - boom)) * u, (220 + 330 * (1 - boom)) * u
                c.create_line(W / 2 + math.cos(a) * r0, H * 0.55 + math.sin(a) * r0, W / 2 + math.cos(a) * r1, H * 0.55 + math.sin(a) * r1,
                              fill="#ffffff", width=max(1, 7 * u * boom))
