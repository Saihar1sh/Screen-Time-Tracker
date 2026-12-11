"""Anime clock skin: Kamehameha.

Goku holds the charge all day.  The ball of ki between his hands grows with the day's progress while he chants
KA... ME... HA... ME...; in the last quarter he goes Super Saiyan Blue.  At the target he fires and the beam
crosses the clock.
"""
import math
import random

from .registry import ClockSpec
from ..art import sprites
from ..art.saiyans import KAME
from ..util import clamp, lerp_color, polar

CHANT = ("KA...", "KA-ME...", "KA-ME-HA...", "KA-ME-HA-ME...")
BLUE_FROM = 0.75                       # share of the day after which he is Super Saiyan Blue
FORM_AURA = {"ssj1": "ffc414", "blue": "1484ff"}


def kame_chant(pct, met=False):
    """The part of the word he has got to."""
    return "HAAAA!!" if met else CHANT[min(len(CHANT) - 1, int(clamp(pct) * len(CHANT)))]


def kame_form(pct, met=False):
    return "blue" if met or pct >= BLUE_FROM else "ssj1"


CLOCKS = (
    ClockSpec("kamehameha", "Kamehameha", "🌀", (250, 112), "adv",
              "Goku charges a Kamehameha all day and fires it at your goal", finale="beam", order=40.52),
)


class KamehamehaClocks:

    def _draw_kamehameha(self, c, w, h, S, P):
        pct, t, now, run, met = clamp(S["pct"]), S["t"], S["now"], P["running"], S["met"]

        def toned(color):
            return self._vy_tone(color, P, 0.55)

        k = h / 112.0
        ground = h - 14 * k
        form = kame_form(pct, met)
        beam_col = "#38c8ff"
        sky_top, sky_bot = toned("#030a1c"), toned(lerp_color("#0c3050", "#1a5a8a", pct if run else 0))
        for i in range(8):
            c.create_rectangle(0, ground * i / 8, w, ground * (i + 1) / 8 + 1, fill=lerp_color(sky_top, sky_bot, i / 7), outline="")
        rng = random.Random(5)
        for i in range(18):                                              # a few stars
            x, y = rng.random() * w, rng.random() * ground * 0.7
            c.create_oval(x - 0.8, y - 0.8, x + 0.8, y + 0.8, fill=lerp_color(sky_top, "#ffffff", 0.35 + 0.3 * math.sin(t * 2 + i)), outline="")
        c.create_polygon(0, h, 0, ground - 2 * k, w * 0.35, ground, w * 0.5, ground + 4 * k, w, ground + 5 * k, w, h,
                         fill=toned("#0a1522"), outline=toned("#1c4a6e"))

        pose = "fire" if met else "charge"
        name = f"goku_kame_{pose}_{form}"
        fade = sprites.faded(None if run or met else (lambda col: lerp_color(col, "#6b7280", 0.55)))
        tall = h * (0.74 if met else 0.68)
        fx = w * (0.2 if met else 0.17)
        if met:
            fx -= 5 * k * (1 - clamp((now % 2.4) / 0.15))               # a kick back each time the beam pulses
        if not sprites.available(name):
            return
        sw, sh = sprites.size(name, tall)
        rx, ry = KAME[pose]
        flip = not met                                                   # the charge picture faces left
        hx = fx - sw / 2 + (1 - rx if flip else rx) * sw
        hy = ground - sh + ry * sh
        power = 1.0 if met else pct
        if run or met:
            sprites.draw(c, f"aura_{FORM_AURA[form]}_{int(t * 9) % 3}", fx, ground + 6 * k, h * (0.55 + 0.3 * power))

        if met:                                                          # the beam, out to the far edge
            reach = w + 10
            half = (10 + 1.5 * math.sin(now * 25)) * k
            for col, f in (("#0f6fb8", 1.45), (beam_col, 1.0), ("#bff2ff", 0.62), ("#ffffff", 0.3)):
                c.create_polygon(hx, hy - half * f * 0.25, hx + 12 * k, hy - half * f * 0.9, reach, hy - half * f * 1.15,
                                 reach, hy + half * f * 1.15, hx + 12 * k, hy + half * f * 0.9, hx, hy + half * f * 0.25,
                                 fill=col, outline="")
            for i in range(10):
                x = hx + (i * 53 + now * 380) % max(1.0, reach - hx)
                y = hy + ((i * 37) % 100 - 50) / 50 * half * 1.3
                c.create_line(x, y, x + 12 * k, y, fill="#ffffff")
        halo = (2 + 7 * power) * k
        for f, mix in ((2.6, 0.16), (1.8, 0.32)):
            r = halo * f
            c.create_oval(hx - r, hy - r, hx + r, hy + r, fill=lerp_color(sky_bot, toned(beam_col), mix), outline="")
        sprites.draw(c, name, fx, ground, tall, flip=flip, fade=fade)

        orb = (2 + 7 * power) * k * (1 + (0.08 * math.sin(t * 9) if run or met else 0))
        glow = toned(beam_col)
        c.create_oval(hx - orb * 0.5, hy - orb * 0.5, hx + orb * 0.5, hy + orb * 0.5, fill=toned("#ffffff"), outline="")
        c.create_oval(hx - orb, hy - orb, hx + orb, hy + orb, fill=lerp_color(glow, "#ffffff", 0.45), outline="")
        c.create_oval(hx - orb * 0.5, hy - orb * 0.5, hx + orb * 0.5, hy + orb * 0.5, fill=toned("#ffffff"), outline="")
        if run and not met:                                              # ki drawn into his hands
            for i in range(10):
                ph = (t * 0.9 + i * 0.1) % 1.0
                d = orb * 1.3 + (1 - ph) * 34 * k
                a = i * 36 + t * 30
                c.create_line(*polar(hx, hy, d, a), *polar(hx, hy, d + 6 * k, a), fill=lerp_color(sky_bot, "#8fe8ff", 1 - ph * 0.6), width=1)

        mid = w * 0.62
        px = self._fit(S["text"], w * 0.66, h * 0.21)
        self._vy_outlined(c, mid, h * 0.15, S["text"], px, P["fg"] if run or met else P["muted"], P)
        chant = kame_chant(pct, met)
        cpx = self._fit(chant, w * 0.62, max(8, h * (0.15 if met else 0.11)))
        self._vy_outlined(c, mid, h * 0.42 if not met else h * 0.36, chant, cpx,
                          "#ffe45c" if met else toned(lerp_color("#bff2ff", "#ffffff", pct)), P)
        if not met:
            label = f"{'SUPER SAIYAN BLUE' if form == 'blue' else 'SUPER SAIYAN'} · {int(pct * 100)}%"
            lpx = self._fit(label, w * 0.6, max(7, h * 0.075))
            self._vy_outlined(c, mid, h - 7 * k, label, lpx, P["muted"], P)
