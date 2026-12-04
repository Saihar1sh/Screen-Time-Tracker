"""Sports scenes."""
import math

from ..art.athletes import CHEER, KICK_BACK, KICK_HIT, KICK_THRU, LAND, LEAP, SLAM, forward, hoopster
from ..art.effects import aura
from ..art.fighter import DASH, STANCE, blend, draw_fighter
from ..clocks.hqdata import HQ_TEAMS
from .engine import _bez
from .registry import FinaleSpec
from ..util import _smooth, clamp, ease_out, lerp_color, star4


SCENES = (
    FinaleSpec('champions', 'CHAMPIONS!', 'match point taken'),
    FinaleSpec('goal', 'GOOOAL!!', 'the winning shot is in', appear=2.0),
    FinaleSpec('dunk', 'SLAM DUNK!', 'buzzer beater', appear=1.9),
)


class SportsScenes:
    def _fin_champions_info(self, info):
        m, _ = self._hq_data()
        team = HQ_TEAMS[(m["a"], m["b"])[m["winner"]]]["name"]
        info["jersey"] = self._hq_colors(m)[m["winner"]]
        info["team"], info["place"] = team, m["tour"]
        info["title"], info["sub"] = f"{team.upper()}  CHAMPIONS!", m["tour"]

    # ═════════════════════════════════════════════════════════════════
    # CHAMPIONS - trophy, spotlights, the winning team leaps
    # ═════════════════════════════════════════════════════════════════
    def _fin_champions(self, c, W, H, u, t, P, info):
        fy = H * 0.84
        self._fin_sky(c, W, fy, "#0a0f24", "#222f5c")
        for i, s in enumerate((-1, 1, -1, 1)):                       # sweeping spotlights
            x0 = W * (0.1 + 0.27 * i)
            x1 = W / 2 + math.sin(t * 1.3 + i * 1.8) * W * 0.34
            c.create_polygon(x0, 0, x1 - 52 * u, fy, x1 + 52 * u, fy, fill="#fff3b8", outline="", stipple="gray12")
        for i in range(120):                                         # crowd
            x, y = (i * 53) % W, H * 0.42 + (i % 6) * 16 * u + abs(math.sin(t * 6 + i)) * -5 * u
            c.create_oval(x - 5 * u, y - 5 * u, x + 5 * u, y + 5 * u, fill=lerp_color("#222f5c", ("#ffb36b", "#8fd3ff", "#f4f4f4")[i % 3], 0.38), outline="")
        c.create_rectangle(0, fy, W, H, fill="#b9783c", outline="")
        for x in range(0, W + 40, 34):
            c.create_line(x, fy, x - 16, H, fill="#7a4a22")
        cx, rise = W / 2, ease_out(clamp((t - 0.3) / 1.4))
        cy = fy - 20 * u - rise * 118 * u
        self._fin_rays(c, cx, cy - 20 * u, 190 * u * rise, t, "#ffd23a", "#1a2347", n=16)
        k = u * 1.25
        gold, hi = "#ffc928", "#fff0a8"
        for s in (-1, 1):
            c.create_arc(cx + s * 22 * k - 20 * k, cy - 46 * k, cx + s * 22 * k + 20 * k, cy - 4 * k, start=-90 if s > 0 else 90, extent=180, style="arc", outline=gold, width=max(3, 6 * k))
        c.create_polygon(cx - 32 * k, cy - 52 * k, cx + 32 * k, cy - 52 * k, cx + 22 * k, cy - 6 * k, cx, cy + 8 * k, cx - 22 * k, cy - 6 * k, fill=gold, outline="#8a6a12", width=2)
        c.create_rectangle(cx - 6 * k, cy + 6 * k, cx + 6 * k, cy + 26 * k, fill=gold, outline="#8a6a12")
        c.create_rectangle(cx - 28 * k, cy + 26 * k, cx + 28 * k, cy + 40 * k, fill="#6b4a2a", outline="#8a6a12")
        c.create_line(cx - 18 * k, cy - 46 * k, cx - 12 * k, cy - 14 * k, fill=hi, width=max(2, 5 * k), capstyle="round")
        c.create_polygon(star4(cx + 14 * k, cy - 40 * k, (7 + 4 * math.sin(t * 6)) * k), fill="#ffffff", outline="")
        for i, (fx, num, hair) in enumerate(((0.14, "10", "#e8731a"), (0.27, "9", "#15151d"), (0.73, "4", "#6b4a2b"), (0.86, "1", "#2a1d12"))):
            j = max(0.0, math.sin(t * 5 + i * 1.5)) * 13
            self._hq_figure(c, W * fx, fy + 14 * u, 3.0 * u, P, info.get("jersey", "#f97316"), num, hair, jump=j,
                            front=(4.5, -31.0), back=(-2.5, -30.0), face=1 if fx < 0.5 else -1)
        self._fin_confetti(c, W, H, u, t, [info.get("jersey", "#f97316"), "#ffd23a", "#ffffff", "#59e1ff"])

    # ═════════════════════════════════════════════════════════════════
    # GOAL - the shot flies in, the net bulges, the stadium erupts
    # ═════════════════════════════════════════════════════════════════
    def _fin_goal(self, c, W, H, u, t, P, info):
        turf = H * 0.66
        self._fin_sky(c, W, turf, "#050b1e", "#173a6b")
        for i in range(160):
            x, y = (i * 47) % W, H * 0.34 + (i % 7) * 14 * u - (abs(math.sin(t * 7 + i)) * 8 * u if t > 1.8 else 0)
            c.create_oval(x - 4 * u, y - 4 * u, x + 4 * u, y + 4 * u, fill=lerp_color("#173a6b", ("#ffd23a", "#59e1ff", "#ffffff", "#ff6b8a")[i % 4], 0.45), outline="")
        for i in range(12):
            c.create_rectangle(W * i / 12, turf, W * (i + 1) / 12 + 1, H, fill="#2e9447" if i % 2 else "#27813d", outline="")
        gl, gr, gt, gb = W * 0.52, W * 0.95, H * 0.36, H * 0.82
        hit = (W * 0.86, H * 0.46)
        bulge = ease_out(clamp((t - 1.7) / 0.25)) * (1 - 0.5 * clamp((t - 2.1) / 1.5))
        for i in range(1, 12):
            x = gl + (gr - gl) * i / 12
            pts = []
            for j in range(9):
                y = gt + (gb - gt) * j / 8
                f = math.exp(-(((x - hit[0]) / (60 * u)) ** 2 + ((y - hit[1]) / (50 * u)) ** 2))
                pts += [x + f * bulge * 34 * u, y - f * bulge * 8 * u]
            c.create_line(*pts, fill="#c9d6ea", smooth=True)
        for j in range(1, 9):
            y = gt + (gb - gt) * j / 9
            pts = []
            for i in range(13):
                x = gl + (gr - gl) * i / 12
                f = math.exp(-(((x - hit[0]) / (60 * u)) ** 2 + ((y - hit[1]) / (50 * u)) ** 2))
                pts += [x + f * bulge * 34 * u, y - f * bulge * 8 * u]
            c.create_line(*pts, fill="#c9d6ea", smooth=True)
        c.create_line(gl, gb, gl, gt, gr, gt, gr, gb, fill="#ffffff", width=max(3, 7 * u))
        p0, p1 = (W * 0.215, H * 0.845), (W * 0.50, H * 0.14)
        k = clamp((t - 0.6) / 1.1)
        if k < 1:
            for i in range(12, 0, -1):
                tx, ty = _bez(p0, p1, hit, max(0.0, k - i * 0.025))
                r = (13 - i * 0.8) * u
                if k > 0:
                    c.create_oval(tx - r, ty - r, tx + r, ty + r, fill=lerp_color("#5ee6ff", "#173a6b", i / 13), outline="")
            bx, by = _bez(p0, p1, hit, k)
        else:
            d = clamp((t - 1.7) / 0.9)
            bx, by = hit[0] + 26 * u * (1 - d), hit[1] + (gb - 16 * u - hit[1]) * d ** 2
        self._soccer_ball(c, bx, by, 15 * u, t * 500, P)
        kick = clamp((t - 0.34) / 0.26)
        px, py, uf = W * 0.145, H * 0.87, 1.6 * u
        if t < 0.34:                                                 # run up
            k_ = t / 0.34
            pose = blend(DASH, STANCE, 0.5 + 0.5 * math.sin(k_ * math.pi * 3))
            px -= (1 - k_) * W * 0.11
        elif t < 0.60:                                               # leg swings back, then through the ball
            pose = blend(KICK_BACK, KICK_HIT, kick ** 3)
        elif t < 1.9:
            pose = blend(KICK_HIT, KICK_THRU, ease_out(clamp((t - 0.6) / 0.22)))
        else:                                                        # celebration leaps
            hop = abs(math.sin((t - 1.9) * 4.6))
            pose = blend(LAND, CHEER, _smooth(clamp(hop * 1.7)))
            py -= hop * 34 * u
            aura(c, px, py, uf, "#5ee6ff", lerp_color("#173a6b", "#2e9447", 0.45), t, flame=True, seed=2)
        draw_fighter(c, px, py, uf, pose, forward(), face=1, shout=t > 1.9)
        if t > 1.7:
            if t < 2.0:
                self._fin_rays(c, hit[0], hit[1], W * 0.4, t, "#ffffff", "#173a6b", n=14, speed=60)
            self._fin_confetti(c, W, H, u, t, ["#2f6fe0", "#5ee6ff", "#ffffff", "#ffd23a"])

    # ═════════════════════════════════════════════════════════════════
    # DUNK - the player soars and slams it home
    # ═════════════════════════════════════════════════════════════════
    def _fin_dunk(self, c, W, H, u, t, P, info):
        fy = H * 0.84
        self._fin_sky(c, W, fy, "#1a0d08", "#5a2a14")
        c.create_rectangle(0, fy, W, H, fill="#c98a4b", outline="")
        for x in range(0, W + 40, 36):
            c.create_line(x, fy, x - 18, H, fill="#8a5a2a")
        rx, ry = W * 0.70, H * 0.46
        shake = math.sin(t * 40) * 6 * u * max(0.0, 1 - (t - 1.7) * 1.4) if t > 1.7 else 0.0
        c.create_rectangle(rx + 46 * u, ry - 92 * u, rx + 58 * u, ry + 26 * u, fill="#e8ecf2", outline="#8a8f9c")
        c.create_line(rx + 54 * u, ry - 40 * u, rx + 130 * u, fy, fill="#8a8f9c", width=max(3, 9 * u))
        c.create_line(rx - 40 * u, ry + shake, rx + 48 * u, ry + shake, fill="#ff6a1a", width=max(4, 8 * u))
        for i in range(7):
            x = rx - 38 * u + i * 12.5 * u
            c.create_line(x, ry + shake, rx - 24 * u + i * 8 * u, ry + 46 * u + shake, fill="#ffffff")
        for j in (16, 31, 46):
            c.create_line(rx - 36 * u + j * 0.27 * u, ry + j * u + shake, rx + 36 * u - j * 0.27 * u, ry + j * u + shake, fill="#ffffff")
        uf = 1.45 * u
        p0, p1, p2 = (W * 0.10, fy), (W * 0.36, H * 0.04), (rx - 66 * u, ry + 112 * u)
        k = clamp((t - 0.3) / 1.4)
        if t < 0.3:
            (x, y), pose = p0, LAND
        elif t < 1.7:
            (x, y), pose = _bez(p0, p1, p2, k), blend(LEAP, SLAM, _smooth(clamp((k - 0.72) / 0.28)))
            pose = blend(LAND, pose, clamp(k / 0.18))
        elif t < 2.5:                                                # hanging on the rim
            (x, y), pose = (p2[0] + math.sin((t - 1.7) * 9) * 5 * u * max(0.0, 2.5 - t), p2[1]), SLAM
        elif t < 3.0:
            d = (t - 2.5) / 0.5
            (x, y), pose = (p2[0] - d * 20 * u, p2[1] + (fy - p2[1]) * d * d), blend(SLAM, LAND, d)
        else:
            hop = abs(math.sin((t - 3.0) * 4.4)) if t > 3.5 else 0.0
            x, y = p2[0] - 20 * u, fy - hop * 30 * u
            pose = blend(LAND, CHEER, _smooth(clamp((t - 3.0) / 0.5)))
        if t > 1.7 and t < 2.1:
            self._fin_rays(c, rx, ry, W * 0.55, t, "#ffd23a", "#5a2a14", n=16, speed=80)
        J = draw_fighter(c, x, y, uf, pose, hoopster(), face=1, shout=1.4 < t < 2.5 or t > 3.4)
        if t < 1.7:
            bx, by = J["ha_f"][0] + 8 * u, J["ha_f"][1] - 12 * u
        else:
            d = t - 1.7
            bx, by = rx + max(0.0, d - 0.5) * 26 * u, min(fy - 17 * u, ry + 240 * u * d * d)
            if by >= fy - 17 * u:
                by -= abs(math.sin(d * 6)) * 50 * u * max(0.0, 1 - d / 4)
        r = 17 * u
        c.create_oval(bx - r, by - r, bx + r, by + r, fill="#e8731a", outline="#3a1a08", width=2)
        c.create_line(bx - r, by, bx + r, by, fill="#3a1a08")
        c.create_arc(bx - r * 1.6, by - r, bx - r * 0.1, by + r, start=-70, extent=140, style="arc", outline="#3a1a08")
        c.create_arc(bx + r * 0.1, by - r, bx + r * 1.6, by + r, start=110, extent=140, style="arc", outline="#3a1a08")
        if t > 1.9:
            self._fin_confetti(c, W, H, u, t, ["#d03030", "#ffd23a", "#ffffff"], n=70)
