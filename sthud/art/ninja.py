"""Naruto and Sasuke: the Valley of the End, the Rasengan and the Chidori, shared by the Ninja Duel clock and its scene.

The two pictures (naruto_rasengan, sasuke_chidori) are drawn by artwork/naruto.py and artwork/sasuke.py.  Naruto's
picture faces left and Sasuke's right; both are mirrored on screen so they face each other.
"""
import math
import random

from ..util import lerp_color, polar

# where the jutsu sits in each picture, as fractions of its width and height (before mirroring)
HANDS = {"naruto_rasengan": (0.1305, 0.3879), "sasuke_chidori": (0.8364, 0.4309)}
RASENGAN, CHIDORI = "#5cc8ff", "#cfe9ff"


def hand_at(sprites, name, x, foot, height, flip):
    """Screen position of the jutsu hand of a picture drawn centred on x, standing on foot."""
    w, h = sprites.size(name, height)
    rx, ry = HANDS[name]
    return x - w / 2 + (1 - rx if flip else rx) * w, foot - h + ry * h


def valley(c, W, H, ground, tone=None, t=0.0, dusk=0.0):
    """Dusk sky, the two cliffs and the waterfall between them."""
    tone = tone or (lambda col: col)
    top, bot = lerp_color("#1a1f4a", "#2a1030", dusk), lerp_color("#e88a4a", "#ff5a3a", dusk)
    for i in range(10):
        c.create_rectangle(0, ground * i / 10, W, ground * (i + 1) / 10 + 1, fill=tone(lerp_color(top, bot, i / 9)), outline="")
    sun_r = H * 0.09
    c.create_oval(W / 2 - sun_r, ground * 0.62 - sun_r, W / 2 + sun_r, ground * 0.62 + sun_r, fill=tone("#ffd28a"), outline="")
    fall_l, fall_r = W * 0.42, W * 0.58
    for i in range(6):                                              # the waterfall, streaming
        x0 = fall_l + (fall_r - fall_l) * i / 6
        c.create_rectangle(x0, ground * 0.55, x0 + (fall_r - fall_l) / 6 + 1, ground,
                           fill=tone(lerp_color("#7fb6d8", "#d8f0ff", (i % 2) * 0.5)), outline="")
    rng = random.Random(3)
    for i in range(10):
        y = ground * 0.55 + ((t * 0.9 + i / 10) % 1.0) * ground * 0.45
        x = fall_l + rng.random() * (fall_r - fall_l)
        c.create_line(x, y, x, y + H * 0.04, fill=tone("#ffffff"))
    rock, edge = tone("#3a2c30"), tone("#5a4448")
    c.create_polygon(0, H, 0, ground * 0.5, W * 0.12, ground * 0.44, W * 0.3, ground * 0.52, fall_l, ground * 0.55, fall_l, H,
                     fill=rock, outline=edge)
    c.create_polygon(fall_r, H, fall_r, ground * 0.55, W * 0.7, ground * 0.5, W * 0.88, ground * 0.43, W, ground * 0.49, W, H,
                     fill=rock, outline=edge)
    c.create_rectangle(0, ground, W, H, fill=tone("#2a6a8a"), outline="")
    for i in range(5):                                              # ripples on the river
        y = ground + (H - ground) * (i + 0.5) / 5
        c.create_line(W * (0.1 + 0.17 * i) % W, y, W * (0.1 + 0.17 * i) % W + W * 0.08, y, fill=tone("#8fd0f0"))


def rasengan(c, x, y, r, t, tone=None):
    """The spinning ball of chakra."""
    tone = tone or (lambda col: col)
    rr = r * 1.3
    c.create_oval(x - rr, y - rr, x + rr, y + rr, fill=tone(lerp_color("#9fd8ff", RASENGAN, 0.4)), outline="")
    c.create_oval(x - r, y - r, x + r, y + r, fill=tone(lerp_color(RASENGAN, "#ffffff", 0.35)), outline=tone("#2a8ad8"))
    for i in range(5):                                              # the swirl
        a0 = t * 540 + i * 72
        pts = []
        for j in range(7):
            pts += polar(x, y, r * (0.25 + 0.11 * j), a0 + j * 28)
        c.create_line(*pts, fill=tone("#ffffff"), width=max(1, r * 0.08), smooth=True)
    c.create_oval(x - r * 0.3, y - r * 0.3, x + r * 0.3, y + r * 0.3, fill=tone("#ffffff"), outline="")


def chidori(c, x, y, r, t, tone=None):
    """Lightning gathered round a hand: a white core and forks that jump every frame."""
    tone = tone or (lambda col: col)
    rng = random.Random(int(t * 24))
    c.create_oval(x - r * 0.8, y - r * 0.8, x + r * 0.8, y + r * 0.8, fill=tone(lerp_color("#9fc8ff", CHIDORI, 0.5)), outline="")
    for _ in range(9):
        a = rng.uniform(0, 360)
        px, py = x, y
        pts = [px, py]
        for step in range(4):
            px, py = polar(px, py, r * rng.uniform(0.35, 0.6), a + rng.uniform(-40, 40))
            pts += [px, py]
        c.create_line(*pts, fill=tone(rng.choice(("#ffffff", CHIDORI, "#8fd8ff"))), width=max(1, r * 0.07))
    c.create_oval(x - r * 0.35, y - r * 0.35, x + r * 0.35, y + r * 0.35, fill=tone("#ffffff"), outline="")


def clash(c, x, y, r, t, bg):
    """Rasengan meets Chidori: a dome of light, blue on Naruto's side and white-violet on Sasuke's, with sparks."""
    rr = r * 1.25
    c.create_oval(x - rr, y - rr, x + rr, y + rr, fill=lerp_color(bg, "#dff2ff", 0.8), outline="")
    c.create_arc(x - r, y - r, x + r, y + r, start=90, extent=180, fill="#5cc8ff", outline="", style="pieslice")
    c.create_arc(x - r, y - r, x + r, y + r, start=-90, extent=180, fill="#d8d0ff", outline="", style="pieslice")
    c.create_oval(x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55, fill="#ffffff", outline="")
    rng = random.Random(int(t * 20))
    for _ in range(16):
        a = rng.uniform(0, 360)
        c.create_line(*polar(x, y, r * 0.9, a), *polar(x, y, r * rng.uniform(1.3, 2.2), a), fill="#ffffff", width=max(1, r * 0.04))
    beat = 0.5 + 0.5 * math.sin(t * 20)
    c.create_oval(x - r * 1.05, y - r * 1.05, x + r * 1.05, y + r * 1.05, outline=lerp_color("#5cc8ff", "#ffffff", beat), width=max(1, r * 0.06))
