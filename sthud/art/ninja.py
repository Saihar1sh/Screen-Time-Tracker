"""Naruto and Sasuke: the Valley of the End, the Rasengan and the Chidori, shared by the Ninja Duel clock and its scene.

The two pictures (naruto_rasengan, sasuke_chidori) are drawn by artwork/naruto.py and artwork/sasuke.py: Naruto runs
to the right with the Rasengan raised, Sasuke dives to the left with the Chidori raised, so on screen they face
each other as drawn.  The valley has the two giant statues, Hashirama and Madara, facing across the waterfall.
"""
import math
import random

from ..util import lerp_color, polar

# where the jutsu sits in each picture, as fractions of its width and height (before mirroring)
HANDS = {"naruto_rasengan": (0.7061, 0.0829), "sasuke_chidori": (0.3268, 0.0926)}
RASENGAN, CHIDORI = "#5cc8ff", "#cfe9ff"


def hand_at(sprites, name, x, foot, height, flip=False):
    """Screen position of the jutsu hand of a picture drawn centred on x, standing on foot."""
    w, h = sprites.size(name, height)
    rx, ry = HANDS[name]
    return x - w / 2 + (1 - rx if flip else rx) * w, foot - h + ry * h


STONE, STONE_D, STONE_L, MOSS = "#7d8676", "#535b4e", "#a9b29e", "#5f7a46"


def statue(c, x, base, height, face, mane, tone):
    """One of the two giant statues: armoured, one hand raised before the chest in a seal, facing across the river.

    face 1 = looking right.  mane: "straight" (Hashirama, long hair down his back) or "spiky" (Madara, a wild mane).
    """
    u = height / 100.0

    def p(dx, dy):                                                  # statue units: x forward, y up from the base
        return x + dx * u * face, base - dy * u

    def poly(points, fill, outline=STONE_D):
        c.create_polygon([v for q in points for v in p(*q)], fill=tone(fill), outline=tone(outline))

    poly(((-14, 0), (14, 0), (13, 30), (-13, 30)), STONE_D)                                   # legs, half under water
    poly(((-18, 26), (18, 26), (15, 48), (-15, 48)), STONE)                                   # armoured skirt
    for k in (-9, 0, 9):
        c.create_line(*p(k, 27), *p(k * 0.85, 47), fill=tone(STONE_D))
    if mane == "straight":                                                                   # hair hanging down the back
        poly(((-10, 92), (-20, 86), (-26, 50), (-12, 46), (-6, 76)), STONE_D)
    else:
        poly(((-8, 94), (-22, 96), (-18, 88), (-32, 84), (-24, 76), (-34, 66), (-22, 62), (-28, 48), (-12, 52), (-6, 74)), STONE_D)
    poly(((-16, 48), (16, 48), (19, 74), (12, 82), (-12, 82), (-19, 74)), STONE)              # chest plate
    poly(((-19, 74), (-27, 78), (-25, 86), (-12, 82)), STONE_L)                               # shoulder guards
    poly(((19, 74), (26, 78), (24, 86), (12, 82)), STONE_L)
    c.create_line(*p(-12, 62), *p(12, 62), fill=tone(STONE_D))
    poly(((16, 76), (24, 66), (20, 56), (12, 58), (8, 66)), STONE)                            # the arm raised in a seal
    poly(((8, 66), (12, 72), (10, 84), (6, 84), (4, 70)), STONE_L)                            # two fingers up
    poly(((-7, 82), (8, 82), (10, 96), (2, 102), (-8, 100), (-10, 90)), STONE)                # head
    if mane == "straight":
        poly(((-10, 90), (-6, 103), (6, 104), (11, 97), (4, 99), (-4, 98)), STONE_D)
    else:
        poly(((-10, 90), (-12, 104), (-4, 100), (0, 108), (4, 101), (10, 104), (11, 97), (2, 98)), STONE_D)
    c.create_line(*p(4, 93), *p(8, 93), fill=tone(STONE_D))
    for k in range(5):                                                                       # moss in the cracks
        mx, my = p(-14 + k * 7, 30 + (k * 13) % 40)
        c.create_oval(mx - 2 * u, my - 1.2 * u, mx + 2 * u, my + 1.2 * u, fill=tone(MOSS), outline="")


def statue_height(ground):
    return ground * 0.6


def statue_top(ground, H):
    """Where someone standing on a statue's head has his feet."""
    return ground + H * 0.02 - statue_height(ground) * 1.04


def valley(c, W, H, ground, tone=None, t=0.0, dusk=0.0):
    """Dusk sky, the gorge, the waterfall, and the statues of Hashirama and Madara facing each other across it."""
    tone = tone or (lambda col: col)
    top, bot = lerp_color("#24305a", "#2a1238", dusk), lerp_color("#f0a060", "#ff6a40", dusk)
    for i in range(10):
        c.create_rectangle(0, ground * i / 10, W, ground * (i + 1) / 10 + 1, fill=tone(lerp_color(top, bot, i / 9)), outline="")
    c.create_polygon(0, ground, 0, ground * 0.30, W * 0.18, ground * 0.22, W * 0.36, ground * 0.30, W * 0.42, ground * 0.18,
                     W * 0.58, ground * 0.18, W * 0.64, ground * 0.30, W * 0.82, ground * 0.22, W, ground * 0.32, W, ground,
                     fill=tone("#3c4a3a"), outline="")
    for x0, x1 in ((0.0, 0.42), (0.58, 1.0)):                                                 # moss along the cliff tops
        c.create_line(W * x0, ground * 0.28, W * (x0 + x1) / 2, ground * 0.22, W * x1, ground * 0.2, fill=tone(MOSS), width=max(1, H * 0.012))
    fall_l, fall_r = W * 0.43, W * 0.57
    c.create_rectangle(fall_l, ground * 0.18, fall_r, ground, fill=tone("#a8d4ee"), outline="")
    for i in range(7):                                              # the falling water, streaming down
        x0 = fall_l + (fall_r - fall_l) * (i + 0.5) / 7
        y = ground * 0.18 + ((t * 0.8 + i * 0.37) % 1.0) * ground * 0.82
        c.create_line(x0, y, x0, y + H * 0.08, fill=tone("#ffffff"), width=max(1, W * 0.004))
    c.create_line(fall_l, ground * 0.18, fall_l, ground, fill=tone("#6a9ab8"))
    c.create_line(fall_r, ground * 0.18, fall_r, ground, fill=tone("#6a9ab8"))
    tall = statue_height(ground)
    statue(c, W * 0.25, ground + H * 0.02, tall, 1, "straight", tone)                       # Hashirama, looking right
    statue(c, W * 0.75, ground + H * 0.02, tall, -1, "spiky", tone)                         # Madara, looking left
    c.create_rectangle(0, ground, W, H, fill=tone("#2a6a8a"), outline="")
    c.create_oval(fall_l - W * 0.04, ground - H * 0.02, fall_r + W * 0.04, ground + H * 0.04, fill=tone("#d8f0ff"), outline="")   # foam
    for i in range(6):                                              # ripples on the river
        y = ground + (H - ground) * (i + 0.5) / 6
        x = (W * (0.08 + 0.16 * i) + t * W * 0.02) % W
        c.create_line(x, y, x + W * 0.07, y, fill=tone("#8fd0f0"))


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
