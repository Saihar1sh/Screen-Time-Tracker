"""The Demon Slayer swordsman: look, sword stances and the black Nichirin blade."""
import math

from .fighter import GUARD, PUNCH, RAISE, Look

_HAIR = ((0.98, -0.55), (0.62, -0.62), (0.44, -0.34), (0.16, -0.76), (-0.16, -0.42), (-0.30, 0.08), (-0.55, 0.22), (-0.66, 0.80),
         (-0.94, 0.38), (-1.38, 0.58), (-1.16, 0.02), (-1.68, -0.12), (-1.22, -0.46), (-1.62, -0.98), (-1.06, -0.98), (-1.20, -1.58),
         (-0.60, -1.36), (-0.44, -1.92), (0.02, -1.46), (0.48, -1.86), (0.56, -1.36), (1.14, -1.40), (0.96, -1.02), (1.28, -0.74))


def tanjiro():
    return Look(hair=_HAIR, hair_col="#3d1419", hair_hi="#a8434a", eye="#b3262f", sleeves="#29242f", top="#29242f", pants="#29242f",
                belt="#e9e5da", boots="#e9e4d6", trim="#8a2630", haori=("#2f8a64", "#14191a"), scar=True, earrings=True)


# two-handed sword stances: (pose, blade angle in degrees clockwise from straight up, facing right)
SWORD_GUARD = (dict(GUARD, el_f=(21, -58), ha_f=(31, -61), el_b=(8, -54), ha_b=(26, -57)), 52.0)
SWORD_RAISE = (dict(RAISE, el_f=(18, -84), ha_f=(10, -99), el_b=(-1, -87), ha_b=(5, -96)), -48.0)
SWORD_CUT = (dict(PUNCH, el_f=(30, -55), ha_f=(40, -46), el_b=(15, -51), ha_b=(34, -45)), 112.0)


def nichirin(c, P, u, angle, heat=0.0, glow="#ff4a1a"):
    """The black blade held in a fighter's hands; heat (0..1) makes it burn from the guard to the tip."""
    hx, hy = P["ha_f"]
    a = math.radians(angle)
    dx, dy = math.sin(a), -math.cos(a)
    nx, ny = -dy, dx

    def at(along, side=0.0):
        return hx + (dx * along + nx * side) * u, hy + (dy * along + ny * side) * u

    c.create_line(*at(-13), *at(5), fill="#0c0a10", width=max(3.0, 5.4 * u), capstyle="round")
    for k in (-9, -5, -1):
        c.create_line(*at(k - 1.2, -2), *at(k + 1.2, 2), fill="#7a1f2a", width=max(1.0, u))
    blade = (at(6, -2.6), at(34, -3.6), at(60, -4.2), at(72, -1.0), at(62, 1.6), at(34, 2.0), at(6, 2.4))
    c.create_polygon([v for p in blade for v in p], fill="#17151f", outline="#05040a", width=max(1.0, u))
    c.create_line(*at(8, -0.4), *at(34, -1.2), *at(62, -1.8), fill="#6d6a80", width=max(1.0, 0.8 * u), smooth=True)
    if heat > 0:
        reach = 6 + 66 * min(1.0, heat)
        edge = [at(8, 2.0), at(min(34, reach), 1.8)]
        if reach > 34:
            edge.append(at(reach, 1.0 - max(0.0, reach - 62) * 0.2))
        pts = [v for p in edge for v in p]
        c.create_line(*pts, fill=glow, width=max(2.0, 3.2 * u), capstyle="round")
        c.create_line(*pts, fill="#fff0b8", width=max(1.0, 1.1 * u))
    guard = [at(5.2 + 1.7 * math.cos(i * math.tau / 10), 6.0 * math.sin(i * math.tau / 10)) for i in range(10)]
    c.create_polygon([v for p in guard for v in p], fill="#2b2630", outline="#d8aa45", width=max(1.0, u))
    for key in ("ha_b", "ha_f"):                                      # the hands stay in front of the grip
        x, y = P[key] if key == "ha_f" else at(-8)
        r = 4.2 * u
        c.create_oval(x - r, y - r, x + r, y + r, fill="#f4c398", outline="#0e0b14", width=max(1.0, 0.7 * u))
    return at(70)
