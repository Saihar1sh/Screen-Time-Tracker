"""Fusion scene: the dance, the flash, Gotenks, then Super Saiyan Gotenks sends you home."""
import math
import random

from .registry import FinaleSpec
from ..art import arena, sprites
from ..clocks.fusion import BOX_FOOT, REACH, dancers
from ..sound import FUSION_FLASH, FUSION_FU, FUSION_HA, FUSION_READY, FUSION_SION, FUSION_SSJ
from ..util import clamp, ease_out, lerp, lerp_color


SCENES = (
    FinaleSpec('fusion', 'FUSION COMPLETE!', 'Gotenks is here: target met', appear=FUSION_FLASH + 0.5, sound="fusion"),
)


class FusionScenes:

    def _fin_fusion(self, c, W, H, u, t, P, info):
        ground = H * 0.93
        mid = W / 2
        arena.draw(c, W, H, H * 0.66)
        tall = H * 0.62
        if t < FUSION_FLASH:
            beats = ((0.0, "stand", ""), (FUSION_READY, "ready", ""), (FUSION_FU, "swing", "FU..."),
                     (FUSION_SION, "sion", "...SION!"), (FUSION_HA, "ha", "HA!!"))
            pose, shout, since = "stand", "", 0.0
            for at, p, s in beats:
                if t >= at:
                    pose, shout, since = p, s, t - at
            far, close = W * 0.33, REACH * tall
            half = lerp(far, close * 1.6, ease_out(clamp((t - FUSION_FU) / (FUSION_HA - FUSION_FU))))
            half = lerp(half, close * 1.18, ease_out(clamp((t - FUSION_HA) / 0.35)))
            dancers(c, mid, half, ground, tall, pose)
            if shout:
                pop = 1.0 + 0.5 * (1 - clamp(since / 0.25))
                self._fin_text(c, mid, H * 0.24, shout, 52 * u * pop, "#ffe45c", edge="#10206e")
            if pose == "ha":                                              # energy gathers where the fingers meet
                glow = clamp(since / (FUSION_FLASH - FUSION_HA))
                for i in range(5):
                    r = (14 + 150 * glow * (i + 1) / 5) * u
                    c.create_oval(mid - r, ground - tall * 0.8 - r, mid + r, ground - tall * 0.8 + r,
                                  outline=lerp_color("#ffffff", "#7fd0ff", i / 4), width=max(1, (6 - i) * u))
            return

        since = t - FUSION_FLASH
        ssj = t >= FUSION_SSJ
        big = tall * 1.05
        if ssj:
            surge = ease_out(clamp((t - FUSION_SSJ) / 0.4))
            sprites.draw(c, f"aura_ffc414_{int(t * 10) % 3}", mid, H + 12 * u, big * (0.8 + 0.3 * surge))
        sprites.draw(c, f"fusion_gotenks{'_ssj' if ssj else ''}", mid, ground + BOX_FOOT * big, big)
        rng = random.Random(7)
        for i in range(36):                                               # sparks drifting up
            x = mid + rng.uniform(-170, 170) * u
            y = ground - ((since * rng.uniform(40, 120) + rng.uniform(0, 260)) % 260) * u
            r = rng.uniform(1, 3.4) * u
            c.create_oval(x - r, y - r, x + r, y + r, fill="#fff0a0" if ssj else "#cfefff", outline="")
        for start in (FUSION_FLASH, FUSION_SSJ):                          # shock rings
            age = t - start
            if 0 <= age < 0.9:
                for lag in (0.0, 0.18):
                    r = (30 + 520 * ease_out(clamp((age - lag) / 0.8))) * u
                    c.create_oval(mid - r, ground - big * 0.5 - r * 0.7, mid + r, ground - big * 0.5 + r * 0.7,
                                  outline="#ffffff", width=max(1, 7 * u * (1 - age / 0.9)))
        flash = 1 - since / 0.55
        if flash > 0:                                                     # the blinding light of the fusion
            r = (60 + 700 * flash) * u
            c.create_oval(mid - r, ground - big * 0.5 - r, mid + r, ground - big * 0.5 + r, fill="#ffffff", outline="")
        if t >= FUSION_SSJ + 0.8:
            self._fin_bubble(c, W * 0.78, H * 0.42, W * 0.19, 52 * u, (mid + 46 * u, ground - big * 0.7),
                             ("NOW GO HOME!",), 30 * u, clamp((t - FUSION_SSJ - 0.8) / 0.2), u, ink="#10206e")
