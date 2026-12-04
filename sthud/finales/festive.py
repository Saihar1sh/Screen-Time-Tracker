"""Festivals, parties and the classic fireworks."""
import math
import random

from .registry import FinaleSpec
from ..art.athletes import DANCE_A, DANCE_B, idol
from ..art.fighter import blend, draw_fighter
from ..themes import PINKS
from ..util import lerp_color, petal_points, rrect_points, star4


SCENES = (
    FinaleSpec('festival', 'FESTIVAL NIGHT', 'target met: celebrate'),
    FinaleSpec('party', 'YATTA!', 'you did it'),
    FinaleSpec('concert', 'ENCORE!', 'the crowd goes wild'),
    FinaleSpec('classic', 'TARGET MET!', 'great work today'),
)


class FestiveScenes:
    # ═════════════════════════════════════════════════════════════════
    # FESTIVAL - torii, rising lanterns, petals, fireworks      (sakura, lantern, torii, moon, kanji)
    # ═════════════════════════════════════════════════════════════════
    def _fin_festival(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, "#070a24", "#46215a")
        self._fin_stars(c, W, H, t)
        mx, my = W * 0.16, H * 0.40
        c.create_oval(mx - 44 * u, my - 44 * u, mx + 44 * u, my + 44 * u, fill="#fdf3c4", outline="")
        self._fin_fireworks(c, W, H * 0.9, u, t, ["#ff5d9e", "#ffd23a", "#59e1ff", "#b78cff", "#9dff7a"], n=11)
        gy = H * 0.88
        cx = W / 2
        red = "#c8323c"
        for s in (-1, 1):
            c.create_rectangle(cx + s * 118 * u - 12 * u, gy - 190 * u, cx + s * 118 * u + 12 * u, gy, fill=red, outline="#5c1216")
        c.create_polygon(cx - 185 * u, gy - 222 * u, cx - 150 * u, gy - 200 * u, cx + 150 * u, gy - 200 * u, cx + 185 * u, gy - 222 * u,
                         cx + 172 * u, gy - 184 * u, cx - 172 * u, gy - 184 * u, fill=red, outline="#5c1216", width=2)
        c.create_rectangle(cx - 148 * u, gy - 155 * u, cx + 148 * u, gy - 138 * u, fill=red, outline="#5c1216")
        c.create_rectangle(cx - 26 * u, gy - 184 * u, cx + 26 * u, gy - 136 * u, fill="#14101c", outline="#e8c15a", width=2)
        c.create_text(cx, gy - 160 * u, text="達成", fill="#ffd23a", font=(self._cjk_family(), -max(10, int(19 * u)), "bold"))
        c.create_rectangle(0, gy, W, H, fill="#100b1c", outline="")
        for i in range(18):
            ph = (t * (0.07 + (i % 4) * 0.012) + i * 0.161) % 1.0
            x = (i * 131) % W + math.sin(t * 1.3 + i) * 14 * u
            y = H - ph * H * 0.9
            s = (13 + i % 3 * 4) * u * (1 - ph * 0.45)
            self._fin_haze(c, x, y, s * 1.6, s * 1.8, "#ff8a2a", "gray25")
            c.create_polygon(rrect_points(x - s * 0.75, y - s, x + s * 0.75, y + s, s * 0.6), smooth=True, fill="#ff9d3a", outline="#8a3a10")
            c.create_line(x - s * 0.75, y, x + s * 0.75, y, fill="#ffe6a0")
        for i in range(55):
            x = (i * 73 + t * (30 + i % 5 * 8)) % (W + 40) - 20
            y = (i * 47 + t * (55 + i % 4 * 14)) % (H + 20) - 10
            c.create_polygon(petal_points(x, y, t * 80 + i * 31, 10 * u, 6.5 * u), smooth=True, fill=PINKS[i % len(PINKS)], outline="")

    # ═════════════════════════════════════════════════════════════════
    # PARTY - bouncing friends (kawaii, slime) and a giant bowl (ramen)
    # ═════════════════════════════════════════════════════════════════
    def _fin_party(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, "#ffb7d5", "#8fd3ff")
        self._fin_rays(c, W / 2, H * 0.68, W * 0.8, t, "#ffffff", "#e0c2ea", n=18)
        gy = H * 0.86
        c.create_rectangle(0, gy, W, H, fill="#7ac77a", outline="")
        for i, (fx, col, size) in enumerate(((0.14, "#7fd0ff", 46), (0.31, "#ffd36b", 54), (0.50, "#ff9ecb", 72), (0.70, "#9dff9a", 56), (0.86, "#c7a8ff", 44))):
            if i == 2 and self.prefs.get("clock_style") == "ramen":
                continue
            j = abs(math.sin(t * 4.2 + i * 0.9))
            sq = 1 - 0.22 * max(0.0, 1 - j * 4)
            R = size * u
            x, base = W * fx, gy - j * 70 * u
            c.create_oval(x - R * 0.8, gy - 5 * u, x + R * 0.8, gy + 9 * u, fill="#5aa75a", outline="")
            for s in (-1, 1):
                c.create_polygon(x + s * R * 0.75, base - R * 1.1 * sq, x + s * R * 0.60, base - R * 2.0 * sq, x + s * R * 0.2, base - R * 1.45 * sq, fill=col, outline="#3a2a4a")
            c.create_oval(x - R / sq * 0.95, base - R * 1.6 * sq, x + R / sq * 0.95, base, fill=col, outline="#3a2a4a", width=2)
            for s in (-1, 1):
                ex, ey = x + s * R * 0.34, base - R * 0.92 * sq
                c.create_arc(ex - R * 0.16, ey - R * 0.12, ex + R * 0.16, ey + R * 0.2, start=0, extent=180, style="arc", outline="#2a1a3a", width=max(2, 4 * u))
                c.create_oval(ex + s * R * 0.12 - R * 0.13, ey + R * 0.2, ex + s * R * 0.12 + R * 0.13, ey + R * 0.34, fill="#ff6f9c", outline="")
            c.create_arc(x - R * 0.28, base - R * 0.84 * sq, x + R * 0.28, base - R * 0.30 * sq, start=180, extent=180, style="chord", fill="#7a1f3a", outline="#2a1a3a")
        if self.prefs.get("clock_style") == "ramen":
            x, y, R = W / 2, gy - 2 * u, 108 * u
            c.create_arc(x - R, y - R * 1.25, x + R, y + R * 0.35, start=180, extent=180, style="chord", fill="#d6342f", outline="#6a1410", width=2)
            c.create_oval(x - R, y - R * 0.74, x + R, y - R * 0.16, fill="#f3c56a", outline="#6a1410", width=2)
            for i in range(7):
                c.create_line(x - R * 0.7 + i * R * 0.2, y - R * 0.56, x - R * 0.5 + i * R * 0.2, y - R * 0.36, x - R * 0.66 + i * R * 0.2, y - R * 0.28, fill="#fff0b0", width=max(2, 4 * u), smooth=True)
            c.create_oval(x - R * 0.5, y - R * 0.66, x - R * 0.12, y - R * 0.36, fill="#ffffff", outline="#6a1410")
            c.create_oval(x - R * 0.38, y - R * 0.58, x - R * 0.22, y - R * 0.45, fill="#ffb02e", outline="")
            c.create_oval(x + R * 0.18, y - R * 0.62, x + R * 0.52, y - R * 0.36, fill="#ffffff", outline="#6a1410")
            c.create_arc(x + R * 0.24, y - R * 0.59, x + R * 0.46, y - R * 0.40, start=20, extent=300, style="arc", outline="#ff6f9c", width=2)
            for i in range(4):
                sx = x - R * 0.45 + i * R * 0.3
                c.create_line(sx, y - R * 0.8, sx + math.sin(t * 3 + i) * 14 * u, y - R * 1.05, sx - math.sin(t * 3 + i) * 12 * u, y - R * 1.35, fill="#ffffff", width=max(2, 4 * u), smooth=True)
        self._fin_confetti(c, W, H, u, t, ["#ff4d8d", "#ffd23a", "#38b6ff", "#7b5cff", "#35d16f"])

    # ═════════════════════════════════════════════════════════════════
    # CONCERT - lights, an equaliser wall and glowsticks
    # ═════════════════════════════════════════════════════════════════
    def _fin_concert(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, "#0d0420", "#3a0a4e")
        beams = ("#ff4d8d", "#38d6ff", "#ffd23a", "#9dff7a")
        for i in range(6):
            x0 = W * (i + 0.5) / 6
            x1 = x0 + math.sin(t * 2.2 + i * 1.3) * W * 0.24
            c.create_polygon(x0, 0, x1 - 40 * u, H * 0.84, x1 + 40 * u, H * 0.84, fill=beams[i % 4], outline="", stipple="gray25")
        n = 26
        for i in range(n):
            h_ = (0.2 + 0.8 * abs(math.sin(t * (4 + i % 3) + i * 0.7))) * 180 * u
            x = W * i / n
            for k in range(int(h_ / (11 * u))):
                y = H * 0.80 - k * 11 * u
                c.create_rectangle(x + 3, y - 8 * u, x + W / n - 3, y, fill=lerp_color("#38d6ff", "#ff4d8d", k / 15), outline="")
        c.create_rectangle(0, H * 0.80, W, H * 0.84, fill="#f2e8ff", outline="")
        move = 0.5 + 0.5 * math.sin(t * 5.2)                         # the idol dances and hops on the beat
        hop = max(0.0, math.sin(t * 5.2 + 1.2)) * 20 * u
        face = 1 if int(t / 2.4) % 2 == 0 else -1
        for r, col in ((92, "#3c1257"), (62, "#612072")):
            c.create_oval(W / 2 - r * u, H * 0.80 - 9 * u, W / 2 + r * u, H * 0.80 + 9 * u, fill=col, outline="")
        draw_fighter(c, W / 2, H * 0.80 - hop, 1.75 * u, blend(DANCE_A, DANCE_B, move), idol(), face=face, shout=move > 0.45)
        for i in range(6):
            a = t * 80 + i * 60
            x, y = W / 2 + math.cos(math.radians(a)) * 100 * u, H * 0.52 + math.sin(math.radians(a * 1.6)) * 70 * u
            c.create_polygon(star4(x, y, (5 + 4 * abs(math.sin(t * 6 + i))) * u), fill="#fff3b8", outline="")
        for i in range(60):
            x = (i * 41) % W
            y = H * 0.90 + (i % 3) * 12 * u
            a = math.sin(t * 5 + i * 0.6) * 28
            c.create_oval(x - 9 * u, y, x + 9 * u, y + 20 * u, fill="#08030f", outline="")
            c.create_line(x, y, x + math.sin(math.radians(a)) * 27 * u, y - math.cos(math.radians(a)) * 27 * u, fill=beams[i % 4], width=max(2, 4 * u), capstyle="round")
        self._fin_confetti(c, W, H, u, t, list(beams), n=70)

    # ═════════════════════════════════════════════════════════════════
    # CLASSIC - fireworks over a skyline in the theme colours
    # ═════════════════════════════════════════════════════════════════
    def _fin_classic(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, "#04060f", lerp_color("#0b1020", P["fg"], 0.22))
        self._fin_stars(c, W, H, t)
        cols = [P["fg"], P["fg2"], P["accent"], "#ffd700", "#ffffff"]
        self._fin_fireworks(c, W, H * 0.92, u, t, cols, n=14)
        rng = random.Random(31)
        x = 0.0
        while x < W:
            bw, bh = rng.uniform(30, 62) * u, rng.uniform(40, 130) * u
            c.create_rectangle(x, H - bh, x + bw, H, fill="#070a14", outline=lerp_color("#070a14", P["fg"], 0.35))
            for wy in range(int(H - bh + 10 * u), int(H - 8 * u), max(6, int(15 * u))):
                for wx in range(int(x + 6 * u), int(x + bw - 6 * u), max(5, int(12 * u))):
                    if (wx * 7 + wy * 3 + int(t * 2)) % 5 < 2:
                        c.create_rectangle(wx, wy, wx + 4 * u, wy + 6 * u, fill="#ffe9a0", outline="")
            x += bw + 3 * u
        self._fin_confetti(c, W, H, u, t, cols, n=70)
