"""Sekiro: Wolf and Genichiro Ashina, their sword stances, katanas, lightning, deathblow marks and silvergrass."""
import math
import random

from .fighter import PUNCH, STANCE, Look

_WOLF_HAIR = ((0.96, -0.45), (0.66, -0.56), (0.50, -0.22), (0.30, -0.68), (-0.05, -0.30), (-0.30, 0.10), (-0.55, 0.34), (-0.72, 0.88),
              (-0.95, 0.40), (-1.22, 0.46), (-1.05, -0.15), (-1.38, -0.34), (-1.05, -0.62), (-1.85, -1.00), (-2.20, -1.58), (-1.40, -1.40),
              (-1.24, -1.96), (-0.80, -1.30), (-0.32, -1.52), (0.18, -1.32), (0.56, -1.44), (0.70, -1.10), (1.14, -0.94), (0.96, -0.76))
_GENICHIRO_HAIR = ((0.95, -0.56), (0.56, -0.76), (0.22, -0.54), (-0.14, -0.62), (-0.40, -0.10), (-0.55, 0.30), (-0.80, 1.18),
                   (-1.14, 0.56), (-1.62, 1.34), (-1.46, 0.10), (-1.30, -0.70), (-1.90, -0.82), (-2.50, -0.30), (-2.24, -1.24),
                   (-1.56, -1.66), (-0.96, -1.50), (-0.98, -2.02), (-0.46, -1.60), (0.04, -1.48), (0.60, -1.38), (1.06, -1.06))


def wolf():
    return Look(hair=_WOLF_HAIR, hair_col="#2d2623", hair_hi="#a49c93", eye="#3a2415", sleeves="#4a3b31", top="#4a3b31",
                shirt="#2c2420", pants="#302925", belt="#7a5a34", boots="#251f1b", trim="#8a6a3c", scarf="#c0702e",
                prosthetic="#a98a5c", scar=False)


def genichiro(armoured=True):
    """armoured=False is the last stand: the armour thrown off, the way of Tomoe."""
    return Look(hair=_GENICHIRO_HAIR, hair_col="#15131a", hair_hi="#5a566c", eye="#2a1a20",
                sleeves="#2e2730" if armoured else None, samurai="#33262a" if armoured else None,
                pants="#43302c", belt="#8d2b25", boots="#1d191b", trim="#a4342a", wrist="#241d22", height=1.06)


# sword stances: (pose, blade angle in degrees clockwise from straight up, facing right)
THRUST = (dict(PUNCH, el_f=(30, -60), ha_f=(46, -62), el_b=(13, -57), ha_b=(36, -60)), 92.0)
KNEEL = (dict(STANCE, hip=(-6, -27), chest=(-1, -48), head=(7, -65), sh_f=(6, -52), el_f=(15, -37), ha_f=(24, -24),
              sh_b=(-9, -53), el_b=(-18, -37), ha_b=(-11, -22), kn_f=(15, -25), ft_f=(15, 0), kn_b=(-10, -3), ft_b=(-33, -2)), 108.0)


def katana(c, P, u, angle, glow=None, reach=70.0):
    """A steel blade held in a fighter's hands; glow charges it (lightning).  Returns the tip."""
    hx, hy = P["ha_f"]
    a = math.radians(angle)
    dx, dy = math.sin(a), -math.cos(a)
    nx, ny = -dy, dx

    def at(along, side=0.0):
        return hx + (dx * along + nx * side) * u, hy + (dy * along + ny * side) * u

    def flat(points):
        return [v for p in points for v in p]

    if glow:
        c.create_line(*at(6), *at(reach), fill=glow, width=max(3.0, 8.0 * u), capstyle="round")
    c.create_line(*at(-14), *at(5), fill="#14100e", width=max(3.0, 5.0 * u), capstyle="round")
    for k in (-10, -6, -2):
        c.create_line(*at(k - 1.0, -1.8), *at(k + 1.0, 1.8), fill="#c9a45c", width=max(1.0, 0.8 * u))
    blade = (at(6, -2.0), at(reach * 0.55, -2.8), at(reach - 8, -2.6), at(reach, 0.8), at(reach * 0.55, 1.4), at(6, 1.8))
    c.create_polygon(flat(blade), fill="#c9d2de", outline="#232833", width=max(1.0, 0.8 * u))
    c.create_line(*at(8, 0.2), *at(reach * 0.55, -0.4), *at(reach - 6, -0.6), fill="#ffffff", width=max(1.0, 0.7 * u), smooth=True)
    c.create_line(*at(5, -5.0), *at(5, 5.0), fill="#8a7038", width=max(2.0, 2.8 * u), capstyle="round")
    return at(reach)


# lightning as the game shows it: white-hot inside, gold round that, orange at the edge
BOLT_CORE, BOLT_GOLD, BOLT_EDGE = "#fffdf0", "#ffdc7a", "#f09a2c"


def _jagged(x0, y0, x1, y1, rng, rough, n):
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy) or 1.0
    pts = [(x0, y0)]
    for k in range(1, n):
        off = rng.uniform(-rough, rough)
        pts.append((x0 + dx * k / n - dy / length * off, y0 + dy * k / n + dx / length * off))
    pts.append((x1, y1))
    return pts


def _stroke(c, pts, width, tone):
    flat = [v for p in pts for v in p]
    for color, k in ((BOLT_EDGE, 2.4), (BOLT_GOLD, 1.4), (BOLT_CORE, 0.55)):
        c.create_line(*flat, fill=tone(color) if tone else color, width=max(1.0, width * k), capstyle="round", joinstyle="round")


def lightning(c, x0, y0, x1, y1, seed, width, forks=2, tone=None):
    """A forked golden bolt from (x0, y0) to (x1, y1)."""
    rng = random.Random(seed)
    length = math.hypot(x1 - x0, y1 - y0)
    pts = _jagged(x0, y0, x1, y1, rng, length * 0.085, 8)
    for _ in range(forks):
        i = rng.randrange(1, len(pts) - 1)
        ax, ay = pts[i]
        heading = math.atan2(y1 - y0, x1 - x0) + rng.choice((-1, 1)) * rng.uniform(0.4, 1.2)
        reach = length * rng.uniform(0.18, 0.42)
        twig = _jagged(ax, ay, ax + math.cos(heading) * reach, ay + math.sin(heading) * reach, rng, reach * 0.14, 5)
        _stroke(c, twig, width * 0.45, tone)
    _stroke(c, pts, width, tone)


def blaze(c, x0, y0, x1, y1, half, seed, tone=None):
    """A thick ragged column of lightning with loose arcs: down from the sky, or along a weapon."""
    rng = random.Random(seed)
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    for i in range(4):                                                    # arcs peeling off the sides
        f, side = rng.uniform(0.12, 0.95), rng.choice((-1, 1))
        px, py = x0 + dx * f, y0 + dy * f
        reach, drift = half * rng.uniform(2.6, 5.5), rng.uniform(-3.0, 3.0) * half
        lightning(c, px, py, px + nx * side * reach + dx / length * drift, py + ny * side * reach + dy / length * drift,
                  seed * 13 + i, half * 0.13, forks=1, tone=tone)
    for color, scale in ((BOLT_EDGE, 1.0), (BOLT_GOLD, 0.68), (BOLT_CORE, 0.36)):
        left, right = [], []
        for k in range(13):
            f = k / 12
            wide = half * scale * (1.0 if 0 < k < 12 else 0.2)
            a, b = wide * rng.uniform(0.7, 1.3), wide * rng.uniform(0.7, 1.3)
            px, py = x0 + dx * f, y0 + dy * f
            left.append((px + nx * a, py + ny * a))
            right.append((px - nx * b, py - ny * b))
        c.create_polygon([v for p in left + right[::-1] for v in p], fill=tone(color) if tone else color, outline="")


def burst(c, x, y, radius, seed, width, arms=11, tone=None):
    """Lightning caught in a body: arcs thrown out every way from one white-hot point."""
    rng = random.Random(seed)
    for i in range(arms):
        a = math.tau * (i + rng.uniform(-0.3, 0.3)) / arms
        reach = radius * rng.uniform(0.6, 1.25)
        lightning(c, x, y, x + math.cos(a) * reach, y + math.sin(a) * reach * 0.85, seed * 31 + i, width, forks=2, tone=tone)
    spikes = [rng.uniform(0.8, 1.25) for _ in range(18)]
    for color, k in ((BOLT_EDGE, 0.30), (BOLT_GOLD, 0.22), (BOLT_CORE, 0.13)):
        pts = []
        for i, s in enumerate(spikes):
            r = radius * k * s * (1.0 if i % 2 == 0 else 0.55)
            pts += [x + math.cos(i * math.tau / 18) * r, y + math.sin(i * math.tau / 18) * r]
        c.create_polygon(pts, fill=tone(color) if tone else color, outline="")


def shock_kanji(c, x, y, size):
    """The two gold characters the game hangs over someone struck by lightning."""
    font = ("Yu Mincho", -max(8, int(size)), "bold")
    d = max(1, int(size / 14))
    for i, char in enumerate("打雷"):
        cy = y + (i - 0.5) * size * 1.04
        for dx, dy in ((-d, 0), (d, 0), (0, -d), (0, d), (-d, -d), (d, d), (d, -d), (-d, d)):
            c.create_text(x + dx, cy + dy, text=char, fill="#9a4e06", font=font)
        c.create_text(x, cy, text=char, fill="#ffeea4", font=font)


def mark(c, x, y, r, t, alive=True):
    """A deathblow marker: the red dot that says a life is left to take."""
    if not alive:
        c.create_oval(x - r, y - r, x + r, y + r, fill="#241518", outline="#6a4a4c")
        return
    beat = 1 + 0.16 * math.sin(t * 7)
    c.create_oval(x - r * 1.5 * beat, y - r * 1.5 * beat, x + r * 1.5 * beat, y + r * 1.5 * beat, outline="#8a1216")
    c.create_oval(x - r, y - r, x + r, y + r, fill="#e8202a", outline="#ff9a8a")
    c.create_oval(x - r * 0.35, y - r * 0.45, x + r * 0.15, y + r * 0.05, fill="#ffd0c8", outline="")


def silvergrass(c, x0, x1, ground, height, t, n, stalk="#6d6a58", plume="#d9d2bc", seed=0, wind=1.0):
    """A band of pampas grass along the ground, bending in the wind."""
    for i in range(n):
        f = ((i * 0.618034 + seed * 0.137) % 1.0)
        x = x0 + (x1 - x0) * (i + f * 0.8) / n
        h = height * (0.55 + 0.45 * ((i * 7 + seed) % 11) / 10)
        bend = (math.sin(t * 1.7 + i * 0.9 + seed) * 0.12 + 0.22 * wind) * h
        tip = (x + bend, ground - h)
        c.create_line(x, ground + 2, x + bend * 0.25, ground - h * 0.55, *tip, fill=stalk, width=1, smooth=True)
        c.create_line(*tip, tip[0] + h * 0.22, tip[1] + h * 0.09, fill=plume, width=max(1.0, height * 0.075), capstyle="round")
