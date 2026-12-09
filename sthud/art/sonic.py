"""Sonic: the hedgehog, rings, the goal sign and a Green Hill style floor."""
import math

from ..util import star4

SKY = "#2f8df2"
_BLUE, _DEEP, _PEACH, _LINE = "#1c54d8", "#10338c", "#f6c795", "#0a1030"


def sonic(c, x, fy, u, mode="stand", t=0.0, face=1, tone=None):
    """Sonic with his feet at (x, fy), about 42 body units tall.  mode: stand, run, spin, tap, point."""
    tone = tone or (lambda col: col)
    line = tone(_LINE)
    ow = max(1.0, 0.8 * u)

    def q(*xy):
        return [x + v * face * u if i % 2 == 0 else fy + v * u for i, v in enumerate(xy)]

    def oval(cx, cy, rx, ry, fill, outline=line):
        px, py = q(cx, cy)
        c.create_oval(px - rx * u, py - ry * u, px + rx * u, py + ry * u, fill=tone(fill), outline=outline, width=ow)

    def poly(pts, fill, smooth=False, outline=line):
        c.create_polygon(q(*pts), fill=tone(fill), outline=outline, width=ow, smooth=smooth)

    if mode == "spin":                                               # curled into a ball
        cy, r = -16.0, 15.0
        pts = []
        for i in range(18):
            a = -face * t * 900 + i * 20
            rr = r * (1.25 if i % 3 == 0 else 0.95)
            pts += [math.cos(math.radians(a)) * rr, cy + math.sin(math.radians(a)) * rr]
        poly(pts, _BLUE)
        oval(0, cy, r * 0.78, r * 0.78, _BLUE, "")
        for k in range(3):
            a = math.radians(-face * t * 900 + k * 120)
            c.create_line(*q(math.cos(a) * 3, cy + math.sin(a) * 3), *q(math.cos(a + 0.8) * 11, cy + math.sin(a + 0.8) * 11),
                          fill=tone("#8fb8ff"), width=max(1.0, 1.8 * u), capstyle="round")
        return

    lean = 4.0 if mode == "run" else 0.0
    # quills
    poly((2 + lean, -42, -12 + lean, -45, -25, -38, -11 + lean, -35), _BLUE)
    poly((-4 + lean, -37, -19, -33, -28, -24, -11 + lean, -27), _BLUE)
    poly((-6 + lean, -29, -19, -20, -23, -9, -6 + lean, -20), _DEEP)

    if mode == "run":                                               # legs blurred into a wheel
        oval(0, -7, 12, 7, "#c41818")
        for k in range(3):
            a = t * 38 + k * math.tau / 3
            px, py = math.cos(a) * 8.5, -7 + math.sin(a) * 4.8
            oval(px, py, 4.4, 2.8, "#e8262a")
            c.create_line(*q(px - 2.2, py - 1.6), *q(px + 1.4, py + 1.8), fill=tone("#ffffff"), width=max(1.0, 1.3 * u))
    else:
        tap = max(0.0, math.sin(t * 12)) * 3.0 if mode == "tap" else 0.0
        for hip, foot, up in ((-3.0, -6.0, 0.0), (3.0, 7.0, tap)):
            c.create_line(*q(hip, -12), *q(foot, -4 - up), fill=tone(_BLUE), width=max(2.0, 3.0 * u), capstyle="round")
            poly((foot - 5, -5 - up, foot + 3, -6 - up * 1.4, foot + 8, -2.5 - up * 1.8, foot + 8, 0 - up * 1.8, foot - 5, 0 - up * 0.2),
                 "#e8262a", True)
            c.create_line(*q(foot - 1, -5.4 - up), *q(foot + 1.5, -0.6 - up), fill=tone("#ffffff"), width=max(1.0, 1.7 * u))

    oval(lean * 0.4, -17, 7.0, 8.0, _BLUE)                            # body
    oval(2.4 + lean * 0.4, -16, 3.8, 5.6, _PEACH, "")
    oval(3 + lean, -31, 11.5, 11.0, _BLUE)                            # head
    poly((-2 + lean, -39, 0 + lean, -50, 7 + lean, -41), _BLUE)       # ear
    poly((0 + lean, -41, 1.4 + lean, -46.5, 4.6 + lean, -41.6), _PEACH, False, "")
    oval(9 + lean, -26, 7.4, 5.2, _PEACH)                             # muzzle
    oval(8.5 + lean, -34, 6.6, 6.0, "#ffffff")                        # eyes
    oval(11 + lean, -33.5, 2.0, 3.3, "#18a838", "")
    oval(11.5 + lean, -33.5, 1.0, 2.0, "#08080c", "")
    c.create_line(*q(2 + lean, -39.5), *q(15 + lean, -37.5), fill=tone(_DEEP), width=max(1.5, 2.2 * u), capstyle="round")
    oval(16.2 + lean, -28.5, 2.2, 1.8, "#0a0a10", "")                 # nose
    c.create_line(*q(7 + lean, -23.4), *q(11 + lean, -22.2), *q(14 + lean, -23.8), fill=line, width=max(1.0, 0.8 * u), smooth=True)

    if mode == "run":
        hand = (-13.0, -14.0)
    elif mode == "point":
        hand = (18.0, -22.0)
    elif mode == "tap":
        hand = (8.0, -14.0)
    else:
        hand = (9.0, -9.0)
    c.create_line(*q(0 + lean * 0.4, -20), *q(*hand), fill=tone(_PEACH), width=max(2.0, 2.8 * u), capstyle="round")
    oval(hand[0], hand[1], 3.6, 3.4, "#ffffff")
    if mode == "point":                                              # one finger up
        c.create_line(*q(hand[0] + 1, hand[1] - 2), *q(hand[0] + 3, hand[1] - 8), fill=tone("#ffffff"), width=max(2.0, 2.4 * u), capstyle="round")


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
        sonic(c, x - s * 0.1, cy + s * 1.05, s / 31.0, "stand", 0.0, 1, tone)
    elif k > 0.3:
        c.create_text(x, cy, text="GOAL", fill=tone("#d01c24" if front else "#ffffff"), font=("Consolas", -max(7, int(s * 0.55 * k)), "bold"))
    c.create_oval(x - s * 0.18, ground - s * 3.62, x + s * 0.18, ground - s * 3.26, fill=tone("#e8262a"), outline=tone("#5a0a0c"))
