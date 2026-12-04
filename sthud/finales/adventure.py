"""Journey and story scenes."""
import math
import random

from .registry import FinaleSpec
from ..util import clamp, ease_out, lerp_color, polar, rrect_points, star4
from ..voyage import ROUTE


SCENES = (
    FinaleSpec('voyage', 'LAND HO!', 'the voyage is complete', appear=3.6),
    FinaleSpec('titan', 'THE WALL HELD', 'humanity wins today'),
    FinaleSpec('quest', 'QUEST COMPLETE', 'you have levelled up'),
    FinaleSpec('busstop', 'THE BUS IS HERE', 'time to head home', appear=3.4),
    FinaleSpec('gotcha', 'GOTCHA!', "today's target was caught", appear=3.6),
    FinaleSpec('train', 'FINAL STATION', 'target reached right on time', appear=3.0),
)


class AdventureScenes:
    def _fin_voyage_info(self, info):
        place = ROUTE[self._voyage_info(1.0)["nxt"]][0]
        info["place"], info["sub"] = place, f"arrived at {place}"

    # ═════════════════════════════════════════════════════════════════
    # VOYAGE - the ship docks at today's destination island
    # ═════════════════════════════════════════════════════════════════
    def _fin_voyage(self, c, W, H, u, t, P, info):
        sea = H * 0.66
        self._fin_sky(c, W, sea, "#241a52", "#ff9e5e")
        sx, sy = W * 0.24, sea - 12 * u
        self._fin_rays(c, sx, sy, W * 0.5, t, "#ffe08a", "#7a4a6a", n=14, speed=5)
        c.create_oval(sx - 38 * u, sy - 38 * u, sx + 38 * u, sy + 38 * u, fill="#ffe9a8", outline="")
        self._fin_fireworks(c, W, sea, u, t, ["#ff5d73", "#ffd23a", "#59e1ff", "#9dff7a"], n=9, start=3.4)
        c.create_polygon(W * 0.62, sea + 4, W * 0.68, sea - 62 * u, W * 0.75, sea - 40 * u, W * 0.82, sea - 105 * u,
                         W * 0.90, sea - 52 * u, W * 0.96, sea - 70 * u, W + 5, sea - 20 * u, W + 5, sea + 4, fill="#243a2c", outline="")
        for px_, ht in ((0.67, 92), (0.73, 70), (0.93, 100)):
            x = W * px_
            c.create_line(x, sea - 4, x + 6 * u, sea - ht * u, fill="#3a2616", width=max(2, 4 * u))
            for a in (-100, -55, -15, 30, 75):
                c.create_line(x + 6 * u, sea - ht * u, *polar(x + 6 * u, sea - ht * u, 26 * u, a), fill="#1f5c33", width=max(2, 4 * u))
        for i in range(10):
            c.create_rectangle(0, sea + (H - sea) * i / 10, W, sea + (H - sea) * (i + 1) / 10 + 1,
                               fill=lerp_color("#2a6f9e", "#08233c", i / 9), outline="")
        c.create_rectangle(W * 0.60, sea + 6 * u, W * 0.70, sea + 14 * u, fill="#6b4a2a", outline="")
        k = ease_out(clamp(t / 3.8))
        x = -W * 0.22 + (W * 0.44 - -W * 0.22) * k
        y = sea + 22 * u + math.sin(t * 2.6) * 4 * u
        c.create_polygon(x - 92 * u, y - 26 * u, x + 96 * u, y - 26 * u, x + 66 * u, y + 24 * u, x - 66 * u, y + 24 * u,
                         fill="#a8672f", outline="#4a2a12", width=2)
        c.create_line(x - 84 * u, y - 8 * u, x + 86 * u, y - 8 * u, fill="#e8b24a", width=max(2, 4 * u))
        c.create_oval(x + 82 * u, y - 52 * u, x + 122 * u, y - 14 * u, fill="#ffb02e", outline="#7a4a12")      # lion figurehead
        c.create_oval(x + 93 * u, y - 42 * u, x + 111 * u, y - 24 * u, fill="#ffe9b0", outline="")
        c.create_line(x, y - 26 * u, x, y - 168 * u, fill="#5a3a1e", width=max(3, 6 * u))
        c.create_polygon(x - 64 * u, y - 152 * u, x + 58 * u, y - 152 * u, x + 74 * u, y - 102 * u, x + 56 * u, y - 52 * u,
                         x - 62 * u, y - 52 * u, x - 48 * u, y - 102 * u, fill="#f7f1df", outline="#8c7b55", smooth=False)
        cx_, cy_ = x + 3 * u, y - 108 * u                                                        # straw-hat jolly roger
        for s in (-1, 1):
            c.create_line(cx_ - 28 * u, cy_ - s * 20 * u, cx_ + 28 * u, cy_ + s * 20 * u, fill="#22222a", width=max(3, 5 * u), capstyle="round")
        c.create_oval(cx_ - 18 * u, cy_ - 16 * u, cx_ + 18 * u, cy_ + 18 * u, fill="#ffffff", outline="#22222a", width=2)
        for s in (-1, 1):
            c.create_oval(cx_ + s * 7 * u - 4 * u, cy_ - 1 * u, cx_ + s * 7 * u + 4 * u, cy_ + 7 * u, fill="#22222a", outline="")
        c.create_arc(cx_ - 19 * u, cy_ - 27 * u, cx_ + 19 * u, cy_ + 6 * u, start=0, extent=180, style="chord", fill="#e8c15a", outline="#7a5a1e")
        c.create_line(cx_ - 24 * u, cy_ - 10 * u, cx_ + 24 * u, cy_ - 10 * u, fill="#e8c15a", width=max(2, 5 * u))
        c.create_line(cx_ - 19 * u, cy_ - 15 * u, cx_ + 19 * u, cy_ - 15 * u, fill="#d12f2f", width=max(2, 4 * u))
        c.create_polygon(x, y - 190 * u, x - 40 * u, y - 182 * u + math.sin(t * 8) * 5 * u, x, y - 168 * u, fill="#d12f2f", outline="")
        for j in range(26):                                                                      # waves
            wx = (j * 71 + t * 40) % (W + 80) - 40
            wy = sea + 16 * u + (j % 6) * (H - sea - 24 * u) / 6
            c.create_arc(wx, wy, wx + 30 * u, wy + 12 * u, start=20, extent=140, style="arc", outline="#a9ddf5")

    # ═════════════════════════════════════════════════════════════════
    # TITAN - the colossus dissolves into steam, signal flares, scouts fly past
    # ═════════════════════════════════════════════════════════════════
    def _fin_titan(self, c, W, H, u, t, P, info):
        top = H * 0.70
        dawn = clamp(t / 6.0)
        self._fin_sky(c, W, top + 4, lerp_color("#3a1220", "#2d5c9e", dawn), lerp_color("#c2452f", "#ffd59a", dawn))
        cx = W * 0.5
        sink = clamp((t - 0.8) / 5.0)
        if sink < 1:
            R = 80 * u
            hy = top - R * 0.85 + sink * R * 1.9
            c.create_polygon(cx - R * 1.5, top + 6, cx - R * 0.6, hy + R * 0.5, cx + R * 0.6, hy + R * 0.5, cx + R * 1.5, top + 6, fill="#7e2c25", outline="")
            c.create_oval(cx - R * 0.88, hy - R, cx + R * 0.88, hy + R, fill="#b4493b", outline="#7e2c25", width=2)
            for k in (-0.64, -0.32, 0.0, 0.32, 0.64):
                c.create_line(cx + R * k * 0.5, hy - R * 0.96, cx + R * k, hy - R * 0.42, cx + R * k * 0.9, hy + R * 0.2, smooth=True, fill="#7e2c25", width=max(2, R * 0.05))
            for s in (-1, 1):
                ex, ey = cx + s * R * 0.35, hy - R * 0.13
                c.create_oval(ex - R * 0.24, ey - R * 0.17, ex + R * 0.24, ey + R * 0.17, fill="#2a0d0b", outline="")
                c.create_line(ex - R * 0.1, ey - R * 0.07, ex + R * 0.1, ey + R * 0.07, fill="#ffe066", width=max(2, 3 * u))
                c.create_line(ex - R * 0.1, ey + R * 0.07, ex + R * 0.1, ey - R * 0.07, fill="#ffe066", width=max(2, 3 * u))
            c.create_rectangle(cx - R * 0.5, hy + R * 0.32, cx + R * 0.5, hy + R * 0.62, fill="#efe3c8", outline="#7e2c25")
            for k in range(-5, 6):
                c.create_line(cx + k * R * 0.09, hy + R * 0.32, cx + k * R * 0.09, hy + R * 0.62, fill="#7e2c25")
        for i in range(26):                                          # steam
            ph = (t * (0.28 + 0.02 * (i % 4)) + i / 26) % 1.0
            x = cx + ((i * 41) % 220 - 110) * u + math.sin(t * 1.4 + i) * 9 * u
            y = top - ph * H * 0.55
            r = (7 + 36 * ph) * u * clamp(t / 1.5)
            self._fin_haze(c, x, y, r, r, "#f4efe6", "gray25" if ph > 0.45 else "gray50")
        for col, fx, t0 in (("#35d16f", 0.16, 0.6), ("#35d16f", 0.84, 1.1), ("#ff5a4a", 0.30, 1.7)):
            a = clamp((t - t0) / 2.4)
            for k in range(int(22 * a)):
                y = top - k * 11 * u
                r = (4 + k * 0.85) * u
                x = W * fx + math.sin(k * 0.5 + t * 2) * 3 * u + k * 1.6 * u
                c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="")
        c.create_rectangle(0, top, W, H, fill="#a39a88", outline="")
        c.create_rectangle(0, top, W, top + 8 * u, fill="#d4cbb6", outline="")
        bw, rh = 62 * u, (H - top - 8 * u) / 4
        for r in range(4):
            y = top + 8 * u + r * rh
            c.create_line(0, y, W, y, fill="#5f584b")
            x = (r % 2) * bw / 2
            while x < W:
                c.create_line(x, y, x, y + rh, fill="#5f584b")
                x += bw
        for i in range(4):                                           # scouts
            ph = (t * 0.33 + i * 0.27) % 1.0
            x = W * (ph if i % 2 == 0 else 1 - ph)
            y = H * (0.34 + 0.07 * i) - math.sin(ph * math.pi) * 52 * u
            d = 1 if i % 2 == 0 else -1
            c.create_line(x, y, x + d * 90 * u, top, fill="#e8ecf2")
            c.create_polygon(x - d * 30 * u, y + 2 * u, x - d * 5 * u, y - 14 * u, x + d * 3 * u, y + 5 * u, fill="#2f6b3f", outline="")
            c.create_oval(x - 6 * u, y - 15 * u, x + 6 * u, y - 3 * u, fill="#f1c59a", outline="")
            c.create_line(x, y - 3 * u, x + d * 6 * u, y + 17 * u, fill="#4a3524", width=max(3, 6 * u))

    # ═════════════════════════════════════════════════════════════════
    # QUEST - system windows, rank up, shadows rise
    # ═════════════════════════════════════════════════════════════════
    def _fin_quest(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, "#030612", "#14103a")
        for i in range(60):                                          # shadow flames
            ph = (t * (0.22 + (i % 5) * 0.03) + i * 0.073) % 1.0
            x = (i * 89) % W + math.sin(t * 2 + i) * 10 * u
            y = H - ph * H * 0.6
            r = (16 * (1 - ph) + 2) * u
            c.create_polygon(x - r, y + r, x, y - r * 2.6, x + r, y + r, smooth=True, fill=lerp_color("#7a3dff", "#14103a", ph), outline="")
        if t > 4.0:
            rise = ease_out(clamp((t - 4.0) / 2.0))
            for fx, s in ((0.09, 1.0), (0.20, 0.8), (0.80, 0.8), (0.91, 1.0)):
                x, base = W * fx, H + 90 * u * (1 - rise)
                h_ = 150 * u * s
                c.create_polygon(x - 42 * u * s, base, x - 28 * u * s, base - h_ * 0.7, x - 12 * u * s, base - h_ * 0.72,
                                 x, base - h_, x + 12 * u * s, base - h_ * 0.72, x + 28 * u * s, base - h_ * 0.7, x + 42 * u * s, base,
                                 fill="#05030f", outline="#8a5bff", width=2)
                for e in (-1, 1):
                    c.create_oval(x + e * 6 * u - 3 * u, base - h_ * 0.80, x + e * 6 * u + 3 * u, base - h_ * 0.80 + 5 * u, fill="#7fe4ff", outline="")
        k = ease_out(clamp((t - 0.2) / 0.6))
        x0, x1, y0, y1 = W / 2 - W * 0.27 * k, W / 2 + W * 0.27 * k, H * 0.36, H * 0.84
        c.create_rectangle(x0, y0, x1, y1, fill="#08183a", outline="#4fc3ff", width=2)
        c.create_rectangle(x0 + 5, y0 + 5, x1 - 5, y1 - 5, outline="#1d4a7a")
        if k >= 1:
            fx = lambda txt, px: self._fit_exact(txt, W * 0.48, px)
            rank = "EDCBAS"[min(5, int(clamp((t - 0.9) / 2.2) * 6))]
            self._fin_text(c, W / 2, y0 + 28 * u, "[ DAILY QUEST ]", fx("[ DAILY QUEST ]", 19 * u), "#8fdcff", "#04102a")
            self._fin_text(c, W / 2, y0 + 88 * u, rank, 72 * u * (1 + 0.1 * math.sin(t * 8)), "#ffd23a" if rank == "S" else "#bfe6ff", "#04102a")
            rows = (("Floor time", info["worked"], 1.4), ("Reward", "free evening", 1.9), ("Title", "Monarch of Focus", 2.4))
            for i, (a, b, t0) in enumerate(rows):
                if t > t0:
                    y = y0 + (138 + i * 24) * u
                    f = (self.prefs.get("font", "Consolas"), -max(9, int(15 * u)), "bold")
                    c.create_text(x0 + 22 * u, y, text=a, anchor="w", fill="#7fb6e0", font=f)
                    c.create_text(x1 - 22 * u, y, text=b, anchor="e", fill="#eaf7ff", font=f)
        if t > 5.2:
            self._fin_text(c, W / 2, H * 0.93, "“ARISE.”", 34 * u * (1 + 0.5 * max(0.0, 1 - (t - 5.2) * 3)), "#c9a6ff")

    # ═════════════════════════════════════════════════════════════════
    # BUS STOP - the rain stops, a rainbow, the cat bus pulls in
    # ═════════════════════════════════════════════════════════════════
    def _fin_busstop(self, c, W, H, u, t, P, info):
        gy = H * 0.84
        clear = clamp((t - 2.5) / 3.0)
        self._fin_sky(c, W, gy + 4, lerp_color("#0b1b2e", "#4a8fd6", clear), lerp_color("#1f4650", "#ffe1b0", clear))
        if clear > 0:
            for i, col in enumerate(("#ff5d5d", "#ffa94d", "#ffe066", "#69db7c", "#4dabf7", "#9775fa")):
                r = W * 0.46 - i * 9 * u
                c.create_arc(W / 2 - r, gy - r * 0.78, W / 2 + r, gy + r * 0.78, start=0, extent=180 * clear, style="arc", outline=col, width=max(3, 9 * u))
        rng = random.Random(23)
        for i in range(18):
            x = i * W / 17
            top = H * rng.uniform(0.45, 0.68)
            c.create_polygon(x - 30 * u, gy, x, top, x + 30 * u, gy, fill=lerp_color("#0c2423", "#2f6b3f", clear), outline="")
        c.create_rectangle(0, gy, W, H, fill="#273238", outline="")
        k = ease_out(clamp((t - 0.4) / 3.0))
        bx = W + 60 * u - (W + 60 * u - W * 0.45) * k
        self._fin_catbus(c, bx, gy - 128 * u, W * 0.46, 100 * u, u, t, gy, 1 - k, lerp_color("#0c2423", "#4a8fd6", clear))
        hop = abs(math.sin(t * 5)) * 22 * u if t > 3.4 else 0.0
        self._fin_forest_spirit(c, W * 0.21, gy - hop, u, t, hop)
        for i in range(int(110 * (1 - clear))):
            x = (i * 37.7 + t * 30) % W
            y = (i * 53.9 + t * 420) % H
            c.create_line(x, y, x - 4 * u, y + 15 * u, fill="#9fc8e8")

    def _fin_catbus(self, c, x, y, w, h, u, t, gy, moving, dusk):
        """The many-legged cat bus; its head is at the left and it pads in from the right."""
        fur, dark, edge = "#cf8b2c", "#8a5317", "#4a2c0c"

        def leg(i, back):
            lx = x + w * (0.14 + 0.15 * i) + (9 * u if back else 0)
            step = math.sin(t * 14 + i * 1.5 + (math.pi if back else 0)) * moving
            fx_, fy = lx - step * 20 * u, gy - max(0.0, step) * 13 * u - (4 * u if back else -3 * u)
            col = dark if back else fur
            for wd, fill in ((21 * u, edge), (17 * u, col)):
                c.create_line(lx, y + h * 0.82, lx + 4 * u, (y + h + fy) / 2, fx_, fy - 6 * u, fill=fill, width=max(3, wd), smooth=True, capstyle="round")
            c.create_oval(fx_ - 16 * u, fy - 12 * u, fx_ + 10 * u, fy + 3 * u, fill=col, outline=edge)
            for j in (-9, -1):
                c.create_line(fx_ + j * u, fy - 2 * u, fx_ + (j - 2) * u, fy + 3 * u, fill=edge)

        for i in range(6):
            leg(i, True)
        wag = math.sin(t * 4) * 12 * u                               # the great striped tail
        tail = ((x + w - 12 * u, y + h * 0.55), (x + w + 40 * u, y + h * 0.40), (x + w + 48 * u, y - 4 * u + wag * 0.4),
                (x + w + 24 * u, y - 44 * u + wag))
        pts = [v for p in tail for v in p]
        c.create_line(*pts, fill=edge, width=max(8, 30 * u), smooth=True, capstyle="round")
        c.create_line(*pts, fill=fur, width=max(6, 26 * u), smooth=True, capstyle="round")
        for k in (0.35, 0.65):
            i = 1 if k < 0.5 else 2
            px, py = (tail[i][0] + tail[i + 1][0]) / 2, (tail[i][1] + tail[i + 1][1]) / 2
            c.create_oval(px - 8 * u, py - 8 * u, px + 8 * u, py + 8 * u, fill=dark, outline="")
        for s, top_ in ((0.05, -30), (0.22, -34)):                    # ears
            ex = x + w * s
            c.create_polygon(ex - 2 * u, y + 14 * u, ex + 5 * u, y + top_ * u, ex + 32 * u, y + 5 * u, fill=fur, outline=edge, width=2)
            c.create_polygon(ex + 6 * u, y + 5 * u, ex + 9 * u, y + (top_ + 14) * u, ex + 22 * u, y + 3 * u, fill="#e9b36a", outline="")
        body = (x, y + h * 0.48, x + 2 * u, y + h * 0.14, x + w * 0.12, y, x + w * 0.30, y + 4 * u, x + w * 0.45, y - 8 * u, x + w * 0.72, y - 8 * u,
                x + w * 0.93, y + 2 * u, x + w * 1.01, y + h * 0.36, x + w * 0.98, y + h * 0.84, x + w * 0.82, y + h * 1.02,
                x + w * 0.50, y + h * 0.96, x + w * 0.28, y + h * 1.03, x + w * 0.05, y + h * 0.90)
        c.create_polygon(body, fill=fur, outline=edge, width=max(1, 2 * u), smooth=True)
        for j in range(7):                                           # tabby stripes
            sx_ = x + w * (0.36 + 0.095 * j)
            c.create_polygon(sx_ - 8 * u, y - 3 * u, sx_ + 8 * u, y - 3 * u, sx_ + 1 * u, y + 17 * u, fill=dark, outline="")
            c.create_polygon(sx_ - 6 * u, y + h * 0.97, sx_ + 6 * u, y + h * 0.97, sx_, y + h * 0.78, fill=dark, outline="")
        for j in range(3):                                           # lit windows with riders
            wx = x + w * (0.385 + 0.19 * j)
            c.create_polygon(rrect_points(wx, y + 18 * u, wx + w * 0.145, y + 64 * u, 17 * u), smooth=True, fill="#ffe9a0", outline=edge, width=max(1, 3 * u))
            if j != 1:
                mx = wx + w * 0.072
                c.create_oval(mx - 8 * u, y + 34 * u, mx + 8 * u, y + 50 * u, fill="#6b4a2c", outline="")
                c.create_oval(mx - 15 * u, y + 47 * u, mx + 15 * u, y + 66 * u, fill="#6b4a2c", outline="")
        blink = 0.15 if (t % 2.7) < 0.12 else 1.0
        for ex in (x + w * 0.075, x + w * 0.225):                    # headlamp eyes
            if moving > 0.03:
                self._fin_haze(c, ex - 46 * u, y + 36 * u, 62 * u, 17 * u, "#fff7a8", "gray25")
            c.create_oval(ex - 17 * u, y + 35 * u - 17 * u * blink, ex + 17 * u, y + 35 * u + 17 * u * blink, fill="#fff36b", outline=edge, width=max(1, 2 * u))
            c.create_oval(ex - 4 * u, y + 35 * u - 13 * u * blink, ex + 4 * u, y + 35 * u + 13 * u * blink, fill="#141018", outline="")
        c.create_polygon(x + w * 0.135, y + 47 * u, x + w * 0.165, y + 47 * u, x + w * 0.15, y + 57 * u, fill=edge, outline="")
        grin = (x + w * 0.005, y + 54 * u, x + w * 0.08, y + 62 * u, x + w * 0.15, y + 60 * u, x + w * 0.22, y + 62 * u, x + w * 0.305, y + 52 * u,
                x + w * 0.27, y + 82 * u, x + w * 0.15, y + 91 * u, x + w * 0.035, y + 82 * u)
        c.create_polygon(grin, fill="#fffbee", outline=edge, width=max(1, 2 * u), smooth=True)
        c.create_line(x + w * 0.025, y + 70 * u, x + w * 0.15, y + 76 * u, x + w * 0.285, y + 69 * u, fill=edge, smooth=True)
        for j in range(1, 8):
            gx = x + w * (0.025 + 0.0325 * j)
            c.create_line(gx, y + 62 * u, gx, y + 86 * u, fill=edge)
        for s in (-1, 1):                                            # whiskers
            rx_ = x + w * (0.02 if s < 0 else 0.29)
            for j in range(3):
                c.create_line(rx_, y + (50 + j * 7) * u, rx_ + s * 40 * u, y + (40 + j * 14) * u, fill="#fff1d6")
        for i in range(6):
            leg(i, False)

    def _fin_forest_spirit(self, c, x, y, u, t, hop):
        """The big grey forest spirit waiting at the stop, under a leaf."""
        fur, dark, pale = "#7d8a90", "#333c42", "#e9e3cf"
        R = 56 * u
        top = y - R * 2.35
        sway = math.sin(t * 2.4) * 3 * u
        for s in (-1, 1):                                            # ears
            c.create_polygon(x + s * R * 0.58, top + R * 0.52, x + s * R * 0.60, top - R * 0.08, x + s * R * 0.42 + sway, top - R * 0.52,
                             x + s * R * 0.24, top - R * 0.02, x + s * R * 0.18, top + R * 0.34, fill=fur, outline=dark, smooth=True)
        body = (x - R * 0.52, top + R * 0.22, x, top + R * 0.08, x + R * 0.52, top + R * 0.22, x + R * 0.80, top + R * 0.80,
                x + R * 1.06, top + R * 1.58, x + R * 0.86, y - 2 * u, x, y + 4 * u, x - R * 0.86, y - 2 * u, x - R * 1.06, top + R * 1.58,
                x - R * 0.80, top + R * 0.80)
        c.create_polygon(body, fill=fur, outline=dark, width=max(1, 2 * u), smooth=True)
        c.create_oval(x - R * 0.76, top + R * 1.02, x + R * 0.76, y - 3 * u, fill=pale, outline="")
        for row, n in ((0, 4), (1, 3)):                              # chest marks
            for i in range(n):
                mx = x + (i - (n - 1) / 2) * R * 0.30
                my = top + R * (1.28 + row * 0.24)
                c.create_line(mx - R * 0.10, my + R * 0.07, mx, my - R * 0.03, mx + R * 0.10, my + R * 0.07, fill=fur, width=max(2, 4 * u))
        for s in (-1, 1):
            ex = x + s * R * 0.40
            c.create_oval(ex - 9 * u, top + R * 0.36, ex + 9 * u, top + R * 0.36 + 18 * u, fill="#ffffff", outline=dark)
            c.create_oval(ex - 3.5 * u, top + R * 0.36 + 5 * u, ex + 3.5 * u, top + R * 0.36 + 13 * u, fill="#101418", outline="")
            for j in range(3):                                       # whiskers
                c.create_line(x + s * R * 0.52, top + R * (0.70 + j * 0.09), x + s * R * 1.22, top + R * (0.58 + j * 0.17), fill="#dfe5e8")
            c.create_polygon(x + s * R * 0.80, top + R * 0.95, x + s * R * 1.14, top + R * 1.55, x + s * R * 0.92, top + R * 1.85,
                             x + s * R * 0.76, top + R * 1.40, fill=fur, outline=dark, smooth=True)
            for j in (-1, 0, 1):
                cx_ = x + s * (R * 0.92 + j * 5 * u)
                c.create_line(cx_, top + R * 1.78, cx_ + j * 2 * u, top + R * 1.93, fill="#eef0ea", width=max(1, 2 * u))
            fx_ = x + s * R * 0.50
            c.create_oval(fx_ - 15 * u, y - 7 * u + (-4 * u if hop > 2 else 0), fx_ + 15 * u, y + 7 * u, fill=fur, outline=dark)
        c.create_polygon(x - 7 * u, top + R * 0.56, x + 7 * u, top + R * 0.56, x, top + R * 0.66, fill=dark, outline="")
        if t > 3.4:                                                  # a delighted grin once the bus arrives
            c.create_polygon(x - R * 0.52, top + R * 0.74, x, top + R * 0.80, x + R * 0.52, top + R * 0.74, x + R * 0.30, top + R * 1.00,
                             x, top + R * 1.05, x - R * 0.30, top + R * 1.00, fill="#ffffff", outline=dark, smooth=True)
            for j in range(-2, 3):
                c.create_line(x + j * R * 0.15, top + R * 0.78, x + j * R * 0.15, top + R * 1.01, fill=dark)
        else:
            c.create_line(x - R * 0.22, top + R * 0.82, x, top + R * 0.86, x + R * 0.22, top + R * 0.82, fill=dark, width=max(1, 2 * u), smooth=True)
        ly = top - R * 0.06 + sway * 0.5                             # leaf hat
        c.create_polygon(x - R * 0.46, ly + 9 * u, x - R * 0.12, ly - 14 * u, x + R * 0.46, ly - 4 * u, x + R * 0.10, ly + 13 * u,
                         fill="#4f9a45", outline="#26521f", smooth=True)
        c.create_line(x - R * 0.58, ly + 13 * u, x, ly + 2 * u, x + R * 0.34, ly - 3 * u, fill="#26521f", smooth=True)

    # ═════════════════════════════════════════════════════════════════
    # GOTCHA - the ball drops, wiggles three times, clicks shut
    # ═════════════════════════════════════════════════════════════════
    def _fin_gotcha(self, c, W, H, u, t, P, info):
        self._fin_sky(c, W, H, "#1b1440", "#5a2a6e")
        cx, floor = W / 2, H * 0.80
        got = t > 3.6
        if got:
            self._fin_rays(c, cx, floor - 58 * u, W * 0.7 * ease_out(clamp((t - 3.6) / 0.6)), t, "#ffd23a", "#3a1c58", n=20)
        c.create_oval(cx - 130 * u, floor - 14 * u, cx + 130 * u, floor + 22 * u, fill="#120c2c", outline="")
        R = 60 * u
        if t < 1.1:
            k = t / 1.1
            y = -R + (floor - R + R) * min(1.0, (k / 0.65) ** 2) if k < 0.65 else floor - R - abs(math.sin((k - 0.65) / 0.35 * math.pi)) * 55 * u
        else:
            y = floor - R
        wig = 0.0
        for w0 in (1.3, 2.05, 2.8):
            if 0 <= t - w0 < 0.5:
                wig = math.sin((t - w0) / 0.5 * math.tau * 1.5) * 26
        x = cx + wig * 1.1 * u
        th = math.radians(wig)
        box = (x - R, y - R, x + R, y + R)
        c.create_oval(*box, fill="#f6f6f6", outline="")
        c.create_arc(*box, start=wig, extent=180, style="chord", fill="#e63946", outline="")
        c.create_arc(x - R * 0.75, y - R * 0.75, x + R * 0.75, y + R * 0.75, start=wig + 112, extent=36, style="arc", outline="#ff9aa2", width=max(3, 9 * u))
        for s in (-1, 1):
            c.create_line(x, y, x + s * R * math.cos(th), y - s * R * math.sin(th), fill="#1c1c24", width=max(4, 9 * u))
        c.create_oval(*box, outline="#1c1c24", width=max(3, 5 * u))
        r = R * 0.28
        blink = "#ffd700" if got else ("#ff5d5d" if int(t * 5) % 2 else "#ffffff")
        c.create_oval(x - r, y - r, x + r, y + r, fill="#ffffff", outline="#1c1c24", width=max(3, 5 * u))
        c.create_oval(x - r * 0.5, y - r * 0.5, x + r * 0.5, y + r * 0.5, fill=blink, outline="")
        if got:
            a = t - 3.6
            for i in range(26):
                ang = i * 360 / 26
                d = (40 + 220 * ease_out(clamp(a / 1.2))) * u + (i % 3) * 18 * u
                px, py = polar(x, y, d, ang + a * 20)
                c.create_polygon(star4(px, py, max(1.0, (11 - a * 1.2) * u)), fill=("#ffd23a", "#ffffff")[i % 2], outline="")
            self._fin_confetti(c, W, H, u, a, ["#e63946", "#ffffff", "#ffd23a", "#59e1ff"], n=80)

    # ═════════════════════════════════════════════════════════════════
    # TRAIN - the night train pulls into the last station
    # ═════════════════════════════════════════════════════════════════
    def _fin_train(self, c, W, H, u, t, P, info):
        gy = H * 0.82
        self._fin_sky(c, W, gy + 4, "#050a22", "#2c3f74")
        self._fin_stars(c, W, H, t, n=90)
        self._fin_fireworks(c, W, gy, u, t, ["#ffd23a", "#59e1ff", "#ff8ab5"], n=8, start=3.2)
        c.create_rectangle(0, gy, W, H, fill="#15171f", outline="")
        c.create_line(0, gy + 6 * u, W, gy + 6 * u, fill="#8a8f9c", width=2)
        k = ease_out(clamp(t / 3.6))
        head = -40 + (W * 0.80 + 40) * k
        cw, ch = 138 * u, 78 * u
        for i in range(6):
            x1 = head - i * (cw + 8 * u)
            x0 = x1 - cw
            if x1 < 0:
                continue
            c.create_polygon(rrect_points(x0, gy - ch - 10 * u, x1 + (18 * u if i == 0 else 0), gy - 10 * u, (34 if i == 0 else 10) * u), smooth=True,
                             fill="#2f6b52" if i else "#8a2f3a", outline="#d9c27a", width=2)
            for j in range(3):
                wx = x0 + cw * (0.10 + 0.30 * j)
                c.create_rectangle(wx, gy - ch + 6 * u, wx + cw * 0.20, gy - ch + 38 * u, fill="#ffe9a0", outline="#5a4a1a")
            for wx in (x0 + 26 * u, x1 - 26 * u):
                c.create_oval(wx - 11 * u, gy - 17 * u, wx + 11 * u, gy + 5 * u, fill="#0c0d12", outline="#8a8f9c", width=2)
        if head > 0:
            c.create_polygon(head + 14 * u, gy - 46 * u, W, gy - 96 * u, W, gy - 4 * u, fill="#fff3b0", outline="", stipple="gray12")
        for i in range(14):
            ph = (t * 0.45 + i / 14) % 1.0
            x = head - 40 * u - ph * 260 * u
            y = gy - ch - 22 * u - ph * 110 * u
            r = (8 + 30 * ph) * u
            self._fin_haze(c, x, y, r, r, "#d9deea", "gray25")
