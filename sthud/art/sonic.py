"""Sonic: the hedgehog, rings, the goal sign and a Green Hill style floor."""
import math

from . import sprites
from ..util import star4

SKY = "#2f8df2"


def sonic(c, x, fy, u, mode="stand", t=0.0, face=1, tone=None):
    """Sonic with his feet at (x, fy), about 52 body units tall.  mode: stand, run, spin, tap, point."""
    if mode == "run":
        name = f"sonic_run{int(t * 14) % 4}"
    elif mode == "spin":
        name = f"sonic_spin{int(t * 20) % 3}"
    elif mode == "tap":
        name = "sonic_tap" if int(t * 6) % 2 else "sonic_stand"
    else:
        name = f"sonic_{mode}"
    # the pictures face left, so they are mirrored when he faces right
    sprites.draw(c, name, x, fy + u, (66 if mode == "spin" else 52) * u, flip=face > 0, fade=sprites.faded(tone))


def ring(c, x, y, r, t, tone=None):
    tone = tone or (lambda col: col)
    k = max(0.22, abs(math.cos(t * 5)))
    c.create_oval(x - r * k, y - r, x + r * k, y + r, outline=tone("#ffd21a"), width=max(1.5, r * 0.42))
    c.create_oval(x - r * k * 0.6, y - r * 0.9, x - r * k * 0.2, y - r * 0.5, fill=tone("#fff6c0"), outline="")


def sparkle(c, x, y, r):
    c.create_polygon(star4(x, y, r), fill="#fff6c0", outline="")


def checker_ground(c, x0, x1, y, bottom, offset, size, tone=None):
    """Brown checkerboard earth under a ragged grass lip."""
    tone = tone or (lambda col: col)
    c.create_rectangle(x0, y, x1, bottom, fill=tone("#b8702c"), outline="")
    row, top = 0, y
    while top < bottom:
        x = x0 - (offset % (2 * size)) + (size if row % 2 else 0) - 2 * size
        while x < x1:
            c.create_rectangle(max(x0, x), top, max(x0, min(x1, x + size)), min(bottom, top + size), fill=tone("#6e3a14"), outline="")
            x += 2 * size
        top += size
        row += 1
    pts = [x0, y - size * 0.35]
    x = x0 - (offset % size)
    while x < x1 + size:
        pts += [x + size * 0.5, y + size * 0.75, x + size, y + size * 0.15]
        x += size
    pts += [x1, y - size * 0.35]
    c.create_polygon(pts, fill=tone("#2fbf2a"), outline=tone("#0e6014"))


def palm(c, x, ground, h, t, tone=None):
    tone = tone or (lambda col: col)
    top = (x + h * 0.12, ground - h)
    c.create_line(x, ground, x + h * 0.02, ground - h * 0.55, *top, fill=tone("#c98a3a"), width=max(2.0, h * 0.09), smooth=True)
    sway = math.sin(t * 2 + x) * h * 0.04
    for dx, dy in ((-0.45, 0.16), (-0.30, -0.18), (0.08, -0.28), (0.40, -0.10), (0.48, 0.22)):
        tip = (top[0] + dx * h + sway, top[1] + dy * h)
        mid = (top[0] + dx * h * 0.55, top[1] + dy * h * 0.55 - h * 0.12)
        c.create_polygon(*top, *mid, *tip, mid[0], mid[1] + h * 0.14, fill=tone("#1f9a3c"), outline=tone("#0a4a1c"), smooth=True)


def goal_sign(c, x, ground, s, spin, done, tone=None):
    """The end-of-act sign.  spin turns it; once done it shows Sonic."""
    tone = tone or (lambda col: col)
    c.create_rectangle(x - s * 0.1, ground - s * 1.6, x + s * 0.1, ground, fill=tone("#c8ccd8"), outline=tone("#3a3e4a"))
    k = 1.0 if done else max(0.08, abs(math.cos(spin)))
    cy = ground - s * 2.45
    front = done or math.cos(spin) > 0
    c.create_rectangle(x - s * k, cy - s * 0.9, x + s * k, cy + s * 0.9, fill=tone("#2a6ae0" if (done or not front) else "#e8e4d8"),
                       outline=tone("#fbd000"), width=max(1.5, s * 0.13))
    if done:
        sprites.draw(c, "sonic_head", x, cy + s * 0.72, s * 1.36, flip=True, fade=sprites.faded(tone))
    elif k > 0.3:
        c.create_text(x, cy, text="GOAL", fill=tone("#d01c24" if front else "#ffffff"), font=("Consolas", -max(7, int(s * 0.55 * k)), "bold"))
    c.create_oval(x - s * 0.18, ground - s * 3.62, x + s * 0.18, ground - s * 3.26, fill=tone("#e8262a"), outline=tone("#5a0a0c"))
