"""Auras, lightning and sweeping flame / water arcs."""
import math
import random

from ..util import lerp_color, star4


def aura(c, x, fy, u, col, bg, t, flame=False, power=1.0, seed=0):
    """A pillar of ki round a fighter standing at (x, fy).  Draw it before the fighter."""
    height, width = 138 * u * power, 50 * u * power
    for layer, (k, mix) in enumerate(((1.0, 0.62), (0.80, 0.38), (0.58, 0.20))):
        pts = [x - width * 0.55 * k, fy + 3 * u]
        n = 20
        for i in range(n + 1):
            f = i / n
            ang = math.pi * (1 - f)
            beat = math.sin(t * (8 if flame else 13) + i * 2.3 + layer * 1.7 + seed)
            if i % 2:
                s = (1.07 + 0.07 * beat) if flame else (1.13 + 0.13 * beat)
            else:
                s = (0.94 + 0.03 * beat) if flame else 0.88
            px = x + math.cos(ang) * width * k * (1 + (s - 1) * 0.5)
            py = fy - 18 * u - (math.sin(ang) ** 0.85) * (height - 18 * u) * k * s
            pts += [px, py]
        pts += [x + width * 0.55 * k, fy + 3 * u]
        c.create_polygon(pts, fill=lerp_color(bg, col, mix), outline="", smooth=flame)


def crackles(c, x, fy, u, col, t, n=4, seed=0):
    """Short forks of lightning that jump around a fighter."""
    rng = random.Random(int(t * 11) * 31 + seed)
    for _ in range(n):
        px = x + rng.uniform(-34, 34) * u
        py = fy - rng.uniform(8, 112) * u
        pts = [px, py]
        for _k in range(4):
            px += rng.uniform(-9, 9) * u
            py += rng.uniform(3, 10) * u
            pts += [px, py]
        c.create_line(*pts, fill=col, width=max(1.0, 1.5 * u))


def motes(c, x, fy, u, col, t, n=9, seed=0):
    """Glittering motes drifting up through an aura."""
    for i in range(n):
        ph = (t * (0.35 + (i % 3) * 0.08) + i * 0.173 + seed * 0.31) % 1.0
        px = x + math.sin(i * 2.7 + seed + t) * (22 + (i * 7) % 24) * u
        py = fy - ph * 125 * u
        c.create_polygon(star4(px, py, max(1.0, 3.6 * u * (1 - ph))), fill=col, outline="")


def sweep_arc(c, cx, cy, rx, ry, start, span, thick, colors, t, tongues=True):
    """A tapered crescent along an ellipse, thick at its leading end.

    With tongues it licks outward like flame; without, it rolls smoothly like water.  Angles are in
    degrees, clockwise from twelve o'clock; ``colors`` run from the outer layer to the core.
    """
    n = 34
    for layer, color in enumerate(colors):
        shrink = 1 - layer / (len(colors) + 0.35)
        outer, inner = [], []
        for i in range(n + 1):
            f = i / n
            a = math.radians(start + span * f)
            taper = (f ** 0.75) * (1 - f ** 9) * shrink
            if tongues:
                lick = (1.75 + 0.35 * math.sin(t * 17 + i * 1.9)) if i % 4 == 2 else (1.18 if i % 4 in (1, 3) else 0.9)
                lag = -0.10 if i % 4 == 2 else 0.0
            else:
                lick, lag = 1.0 + 0.22 * math.sin(i * 0.9 - t * 9), 0.0
            a2 = a + lag * (1 if span > 0 else -1)
            ro = 1 + thick * taper * lick
            ri = 1 - thick * taper * 0.45
            outer.append((cx + math.sin(a2) * rx * ro, cy - math.cos(a2) * ry * ro))
            inner.append((cx + math.sin(a) * rx * ri, cy - math.cos(a) * ry * ri))
        pts = [v for p in outer + inner[::-1] for v in p]
        c.create_polygon(pts, fill=color, outline="", smooth=not tongues)
