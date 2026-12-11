"""Anime clock skin: the Fusion Dance.

Goten and Trunks start at opposite ends of the arena and close in as the day goes by, rehearsing the
dance on the way.  At the target they get it right and become Gotenks.
"""
from .registry import ClockSpec
from ..art import arena, sprites
from ..util import clamp, lerp, lerp_color

# one run through the dance: (seconds, pose, what they shout)
DANCE = ((0.8, "ready", ""), (0.8, "swing", "FU..."), (0.9, "sion", "...SION!"), (1.2, "ha", "HA!"))
DANCE_SECONDS = sum(step[0] for step in DANCE)
REST = 6.5                               # seconds between rehearsals, until the last stretch
BOX_FOOT = 12 / 710                      # how far the soles sit above the bottom of a dancer picture
REACH = 220 / 710                        # fingertip distance from a dancer's middle, per unit of picture height


def dance_step(t, rest=REST):
    """(pose, shout) at second t of a loop of standing about, then dancing."""
    t %= rest + DANCE_SECONDS
    if t < rest:
        return "stand", ""
    t -= rest
    for length, pose, shout in DANCE:
        if t < length:
            return pose, shout
        t -= length
    return DANCE[-1][1], DANCE[-1][2]


def dancers(c, mid, half_gap, ground, height, pose, fade=0.0):
    """Goten on the left, Trunks mirrored on the right."""
    for side, name in ((-1, "goten"), (1, "trunks")):
        sprites.draw(c, f"fusion_{name}_{pose}", mid + side * half_gap, ground + BOX_FOOT * height, height, flip=side > 0, fade=fade)


CLOCKS = (
    ClockSpec("fusion", "Fusion Dance", "🤝", (250, 112), "adv",
              "Goten and Trunks close in step by step, and fuse into Gotenks at your goal", finale="fusion", order=40.55),
)


class FusionClocks:

    def _draw_fusion(self, c, w, h, S, P):
        pct, t, run, met = S["pct"], S["t"], P["running"], S["met"]

        def toned(color):
            return self._vy_tone(color, P, 0.55)

        k = h / 112.0
        ground = h - 16 * k
        mid = w / 2
        arena.draw(c, w, h, ground - 13 * k, toned)
        fade = 0.0 if run or met else 0.55
        tall = h * 0.68
        shout = ""
        if met:
            ssj = int(S["now"] / 6) % 2
            if ssj:
                sprites.draw(c, f"aura_ffc414_{int(t * 9) % 3}", mid, ground + 5 * k, tall * 1.06)
            sprites.draw(c, f"fusion_gotenks{'_ssj' if ssj else ''}", mid, ground + BOX_FOOT * tall * 1.02, tall * 1.02)
            label = "SUPER SAIYAN GOTENKS!" if ssj else "GOTENKS!"
        else:
            half = lerp(w * 0.36, REACH * tall, clamp(pct))
            pose, shout = dance_step(t, 0.0 if pct >= 0.97 else REST) if run else ("stand", "")
            dancers(c, mid, half, ground, tall, pose, fade)
            label = shout or f"FUSION DANCE · {int(pct * 100)}%"

        px = self._fit(S["text"], w * 0.46, h * 0.19)
        self._vy_outlined(c, mid, h * 0.115, S["text"], px, P["fg"] if run or met else P["muted"], P)
        lpx = self._fit(label, w * 0.8, max(8, h * (0.12 if shout else 0.085)))
        self._vy_outlined(c, mid, h - 7 * k, label, lpx, "#ffe45c" if shout or met else lerp_color("#ffffff", "#bfe6ff", 0.5), P)
