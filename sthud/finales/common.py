"""Drawing pieces shared by the finale scenes."""
import math
import random

from .engine import FINALE_SECONDS
from ..util import ease_out, lerp_color, polar


class FinaleToolkit:
    # ── shared pieces ───────────────────────────────────────────────────────
    @staticmethod
    def _fin_haze(c, x, y, rx, ry, fill, stipple):
        """A see-through glow.  (Tk on Windows ignores stipple on ovals, so it is a polygon.)"""
        pts = []
        for i in range(14):
            a = i * math.tau / 14
            pts += [x + math.cos(a) * rx, y + math.sin(a) * ry]
        c.create_polygon(pts, fill=fill, outline="", stipple=stipple)

    def _fin_text(self, c, x, y, text, px, fill, edge="#12060a"):
        font = (self.prefs.get("font", "Consolas"), -max(8, int(px)), "bold")
        d = max(1, int(px / 14))
        for dx, dy in ((-d, 0), (d, 0), (0, -d), (0, d), (-d, -d), (d, d), (-d, d), (d, -d), (d + 2, d + 2)):
            c.create_text(x + dx, y + dy, text=text, fill=edge, font=font)
        c.create_text(x, y, text=text, fill=fill, font=font)

    def _fin_bubble(self, c, cx, cy, rx, ry, mouth, lines, px, pop, u, ink="#141018", paper="#ffffff"):
        """A speech bubble with its tail to the speaker's mouth; pop (0..1) grows it in."""
        pop = 0.55 + 0.45 * ease_out(max(0.0, min(1.0, pop)))
        rx, ry, px = rx * pop, ry * pop, px * pop
        wide = max(2, 3 * u)
        dx, dy = mouth[0] - cx, mouth[1] - cy
        d = math.hypot(dx / rx, dy / ry) or 1.0
        ex, ey = cx + dx / d * 0.9, cy + dy / d * 0.9                 # where the tail leaves the bubble
        n = math.hypot(dx, dy) or 1.0
        sx, sy = -dy / n * 17 * u, dx / n * 17 * u
        c.create_polygon(ex + sx, ey + sy, mouth[0], mouth[1], ex - sx, ey - sy, fill=paper, outline=ink, width=wide)
        c.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, fill=paper, outline=ink, width=wide)
        size = min(self._fit_exact(line, rx * 1.7, px) for line in lines)
        for i, line in enumerate(lines):
            y = cy + (i - (len(lines) - 1) / 2) * size * 1.15
            c.create_text(cx, y, text=line, fill=ink, font=(self.prefs.get("font", "Consolas"), -max(8, int(size)), "bold"))

    @staticmethod
    def _fin_sky(c, W, H, top, bot, n=28):
        for i in range(n):
            c.create_rectangle(0, H * i / n, W, H * (i + 1) / n + 1, fill=lerp_color(top, bot, i / (n - 1)), outline="")

    @staticmethod
    def _fin_stars(c, W, H, t, n=60, seed=3, base="#0b0a20"):
        rng = random.Random(seed)
        for i in range(n):
            x, y = rng.random() * W, rng.random() * H * 0.75
            a = 0.25 + 0.55 * (0.5 + 0.5 * math.sin(t * 2.5 + i * 1.7))
            r = 0.8 + rng.random()
            c.create_oval(x - r, y - r, x + r, y + r, fill=lerp_color(base, "#ffffff", a), outline="")

    @staticmethod
    def _fin_bolt(c, x0, y0, x1, y1, seed, u, col="#fff9d6"):
        rng = random.Random(seed)
        pts = [x0, y0]
        for k in range(1, 9):
            pts += [x0 + (x1 - x0) * k / 9 + rng.uniform(-28, 28) * u, y0 + (y1 - y0) * k / 9 + rng.uniform(-9, 9) * u]
        pts += [x1, y1]
        c.create_line(*pts, fill="#7fb8ff", width=max(3, 7 * u), joinstyle="round")
        c.create_line(*pts, fill=col, width=max(1.5, 2.6 * u), joinstyle="round")
        k = rng.randrange(2, 7)
        bx, by = pts[2 * k], pts[2 * k + 1]
        c.create_line(bx, by, bx + rng.uniform(-70, 70) * u, by + rng.uniform(30, 80) * u, fill=col, width=max(1, 1.5 * u))

    @staticmethod
    def _fin_fireworks(c, W, H, u, t, cols, n=11, seed=9, start=0.3):
        rng = random.Random(seed)
        for i in range(n):
            t0 = start + i * (FINALE_SECONDS - start - 2.0) / n + rng.uniform(-0.2, 0.2)
            x, y = rng.uniform(W * 0.12, W * 0.88), rng.uniform(H * 0.20, H * 0.55)
            col = rng.choice(cols)
            a = t - t0
            if -0.7 < a < 0:
                yy = y + (H - y) * (-a / 0.7)
                c.create_line(x, yy, x, yy + 16 * u, fill=col, width=2)
            elif 0 <= a < 1.7:
                k = a / 1.7
                for j in range(30):
                    ang = j * 12 + (i * 7) % 12
                    rad = (95 + (j % 3) * 18) * u * ease_out(min(1.0, a / 0.9))
                    px, py = polar(x, y, rad, ang)
                    py += 55 * u * k * k
                    qx, qy = polar(x, y, rad * 0.82, ang)
                    c.create_line(qx, qy + 52 * u * k * k, px, py, fill=lerp_color(col, "#101020", k ** 2), width=max(1, 2.4 * u * (1 - k)))
                if a < 0.18:
                    r = 34 * u * (a / 0.18)
                    c.create_oval(x - r, y - r, x + r, y + r, fill="#ffffff", outline="")

    @staticmethod
    def _fin_confetti(c, W, H, u, t, cols, n=110, seed=4):
        rng = random.Random(seed)
        for i in range(n):
            x0, sp, ph = rng.random() * W, rng.uniform(70, 160) * u, rng.random() * 6.3
            y = (rng.random() * H * 1.6 - H * 1.2) + sp * t
            y = y % (H + 40) - 20 if y > H else y
            x = x0 + math.sin(t * 2 + ph) * 16 * u
            s = rng.uniform(3, 6) * u
            wob = abs(math.sin(t * 6 + ph))
            c.create_polygon(x - s, y, x, y - s * wob, x + s, y, x, y + s * wob, fill=cols[i % len(cols)], outline="")

    @staticmethod
    def _fin_rays(c, cx, cy, R, t, col, bg, n=18, speed=14):
        for i in range(n):
            a = i * 360 / n + t * speed
            c.create_polygon(cx, cy, *polar(cx, cy, R, a - 4), *polar(cx, cy, R, a + 4), fill=lerp_color(bg, col, 0.22 + 0.1 * (i % 2)), outline="")
