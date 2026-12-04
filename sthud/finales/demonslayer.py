"""Demon Slayer scenes."""
import math
import random

from .registry import FinaleSpec
from ..art.effects import sweep_arc
from ..art.fighter import blend, draw_fighter
from ..art.slayers import SWORD_CUT, SWORD_GUARD, SWORD_RAISE, nichirin, tanjiro
from ..util import _smooth, clamp, ease_out, lerp_color


SCENES = (
    FinaleSpec('blade', 'SUN BREATHING', 'final form: target met', appear=2.9),
)

WATER = ("#0d3f8f", "#1f82da", "#86d4ff", "#f0fbff")
FIRE = ("#8c1507", "#e2400e", "#ff9a1c", "#ffe784")
_IGNITE, _DAWN, _CYCLE = 1.5, 2.45, 1.7


def _stance(a, b, k):
    return blend(a[0], b[0], k), a[1] + (b[1] - a[1]) * k


class DemonslayerScenes:
    # ═════════════════════════════════════════════════════════════════
    # BLADE - water breathing catches fire, the sun rises and the swordsman dances the Hinokami Kagura
    # ═════════════════════════════════════════════════════════════════
    def _fin_blade(self, c, W, H, u, t, P, info):
        heat = clamp((t - _IGNITE) / (_DAWN - _IGNITE))
        dawn = ease_out(clamp((t - _DAWN) / 0.7))
        flash = clamp(1 - (t - _DAWN) / 0.4) if t >= _DAWN else 0.0
        top = lerp_color(lerp_color("#050918", "#1c0508", dawn), "#fff1c8", flash * 0.8)
        bot = lerp_color(lerp_color("#12294a", "#6e1d0a", dawn), "#ffd27a", flash * 0.8)
        self._fin_sky(c, W, H, top, bot)
        gy = H * 0.885
        fx_, uf = W * 0.44, 2.22 * u
        cx, cy = fx_ + 14 * uf, gy - 62 * uf
        sky = lerp_color(top, bot, 0.6)
        if dawn > 0:                                                 # the sun behind the dancer
            self._fin_rays(c, cx, cy, W * 0.66 * dawn, t, "#ff9a2a", sky, n=24, speed=11)
            for k, col in ((1.0, "#a52c0c"), (0.86, "#e25a12"), (0.70, "#ff9a22"), (0.52, "#ffc64a")):
                r = 128 * u * dawn * k * (1 + 0.025 * math.sin(t * 5 + k * 9))
                c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=lerp_color(col, "#ffffff", flash * 0.6), outline="")
        else:
            self._fin_stars(c, W, H, t, n=46, base=top)
            mx, my, mr = W * 0.80, H * 0.24, 34 * u
            c.create_oval(mx - mr, my - mr, mx + mr, my + mr, fill="#e8eefc", outline="")
            c.create_oval(mx - mr * 0.55, my - mr * 0.35, mx - mr * 0.05, my + mr * 0.15, fill="#cdd7ee", outline="")
        c.create_polygon(0, H, 0, gy - 26 * u, W * 0.16, gy - 54 * u, W * 0.31, gy, W * 0.70, gy + 2 * u, W * 0.85, gy - 44 * u,
                         W, gy - 14 * u, W, H, fill=lerp_color("#0a0d18", "#1a0807", dawn), outline="")

        # ── the sword dance ─────────────────────────────────────────────
        cut = 0.0                                                    # how far the current cut has travelled
        trail = 0.0                                                  # how bright its flame trail still is
        if t < _IGNITE:
            pose, angle = SWORD_GUARD
        elif t < _DAWN:
            pose, angle = _stance(SWORD_GUARD, SWORD_RAISE, _smooth(heat))
        else:
            ph = (t - _DAWN) % _CYCLE
            if ph < 0.22:                                            # strike
                cut = ease_out(ph / 0.22)
                pose, angle = _stance(SWORD_RAISE, SWORD_CUT, cut)
                trail = 1.0
            elif ph < 1.0:                                           # hold, the flames linger
                cut, trail = 1.0, clamp(1 - (ph - 0.22) / 0.65)
                pose, angle = SWORD_CUT
            else:                                                    # turn back up for the next form
                pose, angle = _stance(SWORD_CUT, SWORD_RAISE, _smooth((ph - 1.0) / (_CYCLE - 1.0)))

        if t < _DAWN:                                                # water rolling round the blade, then catching fire
            fade = clamp(t / 0.5)
            cols = tuple(lerp_color(sky, lerp_color(w_, f_, heat), fade) for w_, f_ in zip(WATER, FIRE))
            for k in range(2):
                sweep_arc(c, cx, cy + (k * 2 - 1) * 18 * u, (150 - k * 34) * u, (66 + k * 22) * u, t * (230 + k * 60) + k * 180,
                          215, 0.20 + 0.06 * heat, cols, t, tongues=heat > 0.55)
        else:                                                        # the halo of the sun dance
            for k in range(2):
                sweep_arc(c, cx, cy, (168 - k * 30) * u * dawn, (132 - k * 24) * u * dawn, t * (150 + k * 55) + k * 175,
                          200 - k * 30, 0.19 - k * 0.03, FIRE, t)

        P_ = draw_fighter(c, fx_, gy, uf, pose, tanjiro(), face=1, shout=t >= _DAWN and trail > 0.3)
        nichirin(c, P_, uf, angle, heat=heat)
        if trail > 0:                                                # the arc the blade has just carved
            sx_, sy_ = P_["sh_f"]
            r = 84 * uf
            cols = tuple(lerp_color(sky, col, 0.35 + 0.65 * trail) for col in FIRE)
            span = (SWORD_CUT[1] + 6 - SWORD_RAISE[1]) * cut
            sweep_arc(c, sx_, sy_, r, r * 0.94, SWORD_RAISE[1] - 6, span, 0.26 * (0.4 + 0.6 * trail), cols, t)
            nichirin(c, P_, uf, angle, heat=heat)

        rng = random.Random(41)
        for i in range(60):                                          # snow before the dawn, embers after it
            ph = (t * (0.14 + (i % 5) * 0.03) + rng.random()) % 1.0
            x = rng.random() * W + math.sin(t * 2 + i) * 14 * u
            if dawn > 0.2:
                y, r, col = H - ph * H * (1.2 + (i % 3) * 0.3), rng.uniform(1.4, 4.0) * u * (1 - ph), "#ffb42e"
            else:
                y, r, col = ph * H, rng.uniform(1.0, 2.4) * u, "#dfe9ff"
            c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="")
