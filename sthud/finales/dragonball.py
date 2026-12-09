"""Dragon Ball scenes: Shenron, and Goku against Vegeta."""
import math
import random

from .registry import FinaleSpec
from ..art.effects import aura, crackles, motes
from ..art.fighter import DASH, POWER, PUNCH, STANCE, blend, draw_fighter, limb
from ..art.saiyans import GOKU_FORMS, STAGE_COUNT, VEGETA_FORMS, goku, vegeta
from ..sound import CLASH_IMPACT, CLASH_STEP, THUNDER_STRIKES
from ..util import _smooth, clamp, ease_in, ease_out, lerp_color, polar, star4


# what Shenron says, each line landing on a thunder strike
SHENRON_ASKS, SHENRON_SAYS, SHENRON_SAYS_RUDE = "STATE YOUR WISH...", "GO HOME!", "GO HOME, BITCH!"
_ASK_AT, _SAY_AT = THUNDER_STRIKES[5], THUNDER_STRIKES[7]

SCENES = (
    FinaleSpec('shenron', 'SHENRON HAS AWAKENED', 'your wish is granted: target met', appear=5.2, sound="thunder"),
    FinaleSpec('saiyan', 'FINAL CLASH!', 'Ultra Instinct meets Ultra Ego: target met', appear=CLASH_IMPACT + 0.45, sound="clash"),
)


class DragonballScenes:
    # ═════════════════════════════════════════════════════════════════
    # SHENRON - the sky darkens, thunder, the seven balls blaze, the dragon rises
    # ═════════════════════════════════════════════════════════════════
    _STRIKES = THUNDER_STRIKES

    def _fin_shenron(self, c, W, H, u, t, P, info):
        dark = min(1.0, t / 1.6)
        flash = max([0.0] + [1 - (t - s) / 0.22 for s in self._STRIKES if 0 <= t - s < 0.22])
        top = lerp_color(lerp_color("#f2913d", "#05070f", dark), "#cfe4ff", flash * 0.75)
        bot = lerp_color(lerp_color("#ffd27a", "#10231c", dark), "#9fc6e8", flash * 0.5)
        self._fin_sky(c, W, H, top, bot)
        for i in range(16):                                          # storm clouds swirling above the balls
            a = i * 22.5 + t * (22 + (i % 4) * 7)
            cx = W / 2 + math.cos(math.radians(a)) * W * (0.16 + 0.025 * (i % 5)) * (1 + (i % 3) * 0.55)
            cy = H * 0.13 + math.sin(math.radians(a)) * H * 0.07 + (i % 4) * 9 * u
            rx, ry = (64 + (i % 3) * 20) * u * dark, (22 + (i % 4) * 6) * u * dark
            col = lerp_color(lerp_color("#2b2f3d", "#171b27", (i % 5) / 4), "#e8f2ff", flash * 0.6)
            c.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, fill=col, outline="")
        for k, s in enumerate(self._STRIKES):
            if 0 <= t - s < 0.26:
                x0 = W * (0.12 + ((k * 37) % 76) / 100)
                self._fin_bolt(c, x0, 0, x0 + ((k % 3) - 1) * 80 * u, H * (0.62 + 0.1 * (k % 3)), 40 + k + int((t - s) * 14), u)
        gy = H * 0.86
        c.create_polygon(0, H, 0, gy + 8 * u, W * 0.18, gy - 14 * u, W * 0.38, gy + 4 * u, W * 0.62, gy - 4 * u,
                         W * 0.82, gy - 20 * u, W, gy + 2 * u, W, H, fill=lerp_color("#07100c", "#2c4436", flash), outline="")
        bx, by = W / 2, gy - 4 * u
        rise = clamp((t - 2.0) / 3.0)
        if t > 1.7:                                                  # golden pillar of light
            pw = (20 + 62 * clamp((t - 1.7) / 0.6)) * u * (1 + 0.08 * math.sin(t * 19))
            fade = clamp(1 - (t - 5.0) / 2.0, 0.25, 1.0)
            for k, a in ((1.9, 0.20), (1.25, 0.40), (0.62, 0.70), (0.25, 1.0)):
                c.create_polygon(bx - pw * k * 0.45, by, bx - pw * k, 0, bx + pw * k, 0, bx + pw * k * 0.45, by,
                                 fill=lerp_color(bot, "#ffe98a", a * fade), outline="", stipple="gray50" if k > 1 else "")
        if rise > 0:
            self._fin_dragon(c, W, H, u, t, rise, flash)
        balls = []
        for k in range(7):                                           # the seven dragon balls
            a = math.radians(k * 60 + (min(t, 2.2) - 2.2) * 40)
            x, y = (bx, by - 6 * u) if k == 6 else (bx + math.cos(a) * 76 * u, by + math.sin(a) * 19 * u)
            balls.append((y, x, k, (16 + 5 * abs(math.sin(t * 5 + k))) * u))
        balls.sort()                                                 # nearer balls overlap farther ones
        for f_, col_ in ((1.0, "#4c3a10"), (0.84, "#8a600c")):       # all the glows go underneath
            for y, x, k, glow in balls:
                c.create_oval(x - glow * f_, y - glow * f_, x + glow * f_, y + glow * f_, fill=col_, outline="")
        for y, x, k, glow in balls:
            self._dragon_ball(c, x, y, 12.5 * u, k + 1, 1.0, P)
        if t >= _ASK_AT:
            self._shenron_speech(c, W, H, u, t)

    def _shenron_speech(self, c, W, H, u, t):
        """A speech bubble from the dragon's mouth: the question, then the booming answer."""
        shout = t >= _SAY_AT
        since = t - (_SAY_AT if shout else _ASK_AT)
        pop = 0.55 + 0.45 * ease_out(clamp(since / 0.22))
        shake = 5 * u * clamp(1 - since / 0.6) * math.sin(t * 75) if shout else 0.0
        cx, cy = W * 0.285 + shake, H * 0.47 - shake * 0.5
        rx, ry = W * 0.22 * pop, (58 if shout else 36) * u * pop
        paper, ink = ("#fff7e0", "#c3121c") if shout else ("#072812", "#8dff9c")
        wide = max(2, (4.5 if shout else 2.5) * u)
        c.create_polygon(cx + rx * 0.75, cy - ry * 0.30, W * 0.66 - 34 * u, H * 0.45 + 30 * u, cx + rx * 0.70, cy + ry * 0.42,
                         fill=paper, outline=ink, width=wide)
        if shout:                                                    # a jagged burst
            pts = []
            for i in range(32):
                a = i * math.tau / 32
                k = (1.22 if i % 2 == 0 else 0.98) * (1 + 0.03 * math.sin(i * 3 + t * 31))
                pts += [cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k]
            c.create_polygon(pts, fill=paper, outline=ink, width=wide)
        else:
            c.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, fill=paper, outline=ink, width=wide)
        line = (SHENRON_SAYS_RUDE if self.prefs.get("shenron_rude") else SHENRON_SAYS) if shout else SHENRON_ASKS
        px = self._fit_exact(line, rx * 1.72, (34 if shout else 22) * u * pop)
        self._fin_text(c, cx, cy, line, px, ink, edge="#ffd23a" if shout else "#020c05")

    def _fin_dragon(self, c, W, H, u, t, rise, flash):
        """Serpentine Shenron: the body trails along a path from the balls up to a hovering head."""
        bx, by = W / 2, H * 0.84

        def path(s):                                                 # s: 0 = at the balls, 1 = the head's resting place
            sway = math.sin(t * 1.6 + s * 8.5)
            x = bx + math.sin(s * math.pi * 3.1 - 0.25) * W * (0.07 + 0.25 * math.sin(math.pi * s * 0.92)) + sway * 8 * u
            y = by - s * (by - H * 0.43) + math.cos(s * math.pi * 6.2 + t) * 20 * u
            if s > 0.86:                                             # neck turns to face the viewer, right of centre
                k = _smooth((s - 0.86) / 0.14)
                x += (W * 0.66 - x) * k
                y += (H * 0.45 + math.sin(t * 1.9) * 7 * u - y) * k
            return x, y

        n = 74
        head_s = ease_out(rise)
        pts = [path(head_s * i / n) for i in range(n + 1)]
        green, dkgreen = lerp_color("#2fae4e", "#d8ffe0", flash * 0.5), "#0f5c28"
        belly = "#e8d36a"
        radii = [(4 + 19 * math.sin(math.pi * min(1.0, 0.08 + i / n * 0.80))) * u for i in range(n + 1)]
        for wide, col_ in ((3.1, "#123322"), (2.55, "#1a4d30")):     # aura
            for i in range(n):
                c.create_line(*pts[i], *pts[i + 1], fill=lerp_color(col_, "#bfffd0", flash * 0.5), width=radii[i] * wide, capstyle="round")
        for i in range(n + 1):                                       # dorsal spines
            if i % 3 == 0 and 3 < i < n - 3:
                (x, y), (x2, y2) = pts[i], pts[i + 1]
                d = math.hypot(x2 - x, y2 - y) or 1
                nx_, ny_ = (y2 - y) / d, -(x2 - x) / d
                r = radii[i]
                c.create_polygon(x + nx_ * r * 0.7 - 5 * u, y + ny_ * r * 0.7, x + nx_ * r * 1.75, y + ny_ * r * 1.75,
                                 x + nx_ * r * 0.7 + 5 * u, y + ny_ * r * 0.7, fill="#8ff08a", outline=dkgreen)
        sides = []
        for i in range(n + 1):
            (ax, ay), (zx, zy) = pts[max(0, i - 1)], pts[min(n, i + 1)]
            d = math.hypot(zx - ax, zy - ay) or 1
            nx_, ny_ = (zy - ay) / d, -(zx - ax) / d
            (x, y), r = pts[i], radii[i]
            sides.append(((x + nx_ * r, y + ny_ * r), (x - nx_ * r, y - ny_ * r)))

        def belly_to(i):                                             # the pale underside, segment i -> i+1
            (x, y), (x2, y2), r = pts[i], pts[i + 1], radii[i]
            c.create_line(x, y + r * 0.46, x2, y2 + radii[i + 1] * 0.46, fill=belly, width=max(1, r * 0.72), capstyle="round")
            if i % 3 == 0:
                c.create_line(x - r * 0.28, y + r * 0.26, x, y + r * 0.40, x + r * 0.28, y + r * 0.26, fill="#a8892c")

        for i in range(n + 1):                                       # body, tail first so the head end lies on top
            (x, y), r = pts[i], radii[i]
            if i:
                (l0, r0), (l1, r1) = sides[i - 1], sides[i]
                c.create_polygon(*l0, *l1, *r1, *r0, fill=green, outline="")
                c.create_oval(x - r * 0.96, y - r * 0.96, x + r * 0.96, y + r * 0.96, fill=green, outline="")
                c.create_line(*l0, *l1, fill=dkgreen, width=max(1.0, 2 * u))
                c.create_line(*r0, *r1, fill=dkgreen, width=max(1.0, 2 * u))
            if i % 3 == 1:
                c.create_arc(x - r * 0.62, y - r * 0.80, x + r * 0.62, y + r * 0.30, start=30, extent=120, style="arc", outline=dkgreen)
            if i >= 5:
                belly_to(i - 5)
        for i in range(max(0, n - 4), n):
            belly_to(i)
        for frac in (0.36, 0.70):                                    # short, strong arms with curved talons
            (x, y), r = pts[int(n * frac)], radii[int(n * frac)]
            for side in (-1, 1):
                grip = math.sin(t * 2.6 + frac * 9 + side) * 3 * u
                shoulder = (x + side * r * 0.45, y + r * 0.30)
                elbow = (x + side * (r * 0.55 + 21 * u), y + r * 0.72 + 3 * u)
                wrist = (x + side * (r * 0.55 + 18 * u), y + r * 0.95 + 19 * u + grip)
                limb(c, (shoulder, elbow, wrist), (8.5 * u, 6.2 * u, 4.4 * u), (green, green), dkgreen, max(1.0, 1.8 * u))
                for spread, length in ((-13, 13), (-3, 16), (7, 14), (side * 17, 9)):
                    kx, ky = wrist[0] + (spread * 0.75 + side * 2) * u, wrist[1] + length * 0.55 * u
                    tx, ty = wrist[0] + (spread * 0.9 - side * 1) * u, wrist[1] + (length + 5) * u
                    c.create_line(wrist[0], wrist[1], kx, ky, fill=green, width=max(2, 4.2 * u), capstyle="round")
                    c.create_polygon(kx - 2.4 * u, ky - 1 * u, kx + 2.4 * u, ky + 1 * u, tx, ty, fill="#f4f0d8", outline=dkgreen)
                c.create_oval(wrist[0] - 5 * u, wrist[1] - 4 * u, wrist[0] + 5 * u, wrist[1] + 5 * u, fill=green, outline=dkgreen)
        hx, hy = pts[-1]
        k = 1.0 * u * (0.55 + 0.45 * head_s)

        def q(*xy):
            return [hx + v * k if j % 2 == 0 else hy + v * k for j, v in enumerate(xy)]

        for s in (-1, 1):                                            # antlers
            c.create_line(*q(s * 16, -24, s * 34, -52, s * 58, -64), fill="#d9b877", width=max(3, 7 * k), smooth=True, capstyle="round")
            c.create_line(*q(s * 33, -50, s * 31, -70), fill="#d9b877", width=max(2, 5 * k), capstyle="round")
        for s in (-1, 1):                                            # mane
            for j in range(4):
                c.create_polygon(*q(s * 24, -16 + j * 11, s * (58 + 6 * math.sin(t * 7 + j)), -14 + j * 15, s * 22, -4 + j * 11),
                                 fill="#1f8a3c", outline=dkgreen)
        c.create_polygon(*q(-30, -18, -18, -31, 0, -34, 18, -31, 30, -18, 25, 4, 17, 20, 0, 24, -17, 20, -25, 4),
                         fill=green, outline=dkgreen, width=max(1, 2 * k))
        roar = 0.5 + 0.5 * math.sin(t * 3.4)
        if 0 <= t - _ASK_AT < 1.1:                                   # the jaws move while it talks
            roar = abs(math.sin(t * 12))
        elif 0 <= t - _SAY_AT < 1.3:
            roar = 0.75 + 0.25 * abs(math.sin(t * 17))
        c.create_polygon(*q(-20, 17, 20, 17, 14, 30 + 14 * roar, 0, 34 + 16 * roar, -14, 30 + 14 * roar), fill="#6a0f12", outline=dkgreen)
        for s in (-1, 1):
            for tx in (5, 11, 16):
                c.create_polygon(*q(s * tx - 2.2, 18, s * tx + 2.2, 18, s * tx, 25 + (tx == 16) * 5), fill="#fffbe8", outline="")
                c.create_polygon(*q(s * tx - 2, 31 + 13 * roar, s * tx + 2, 31 + 13 * roar, s * tx, 25 + 13 * roar), fill="#fffbe8", outline="")
        c.create_polygon(*q(-18, 8, -9, 1, 9, 1, 18, 8, 13, 19, -13, 19), fill="#49c964", outline=dkgreen)
        for s in (-1, 1):
            c.create_oval(*q(s * 7 - 2.4, 8, s * 7 + 2.4, 12), fill=dkgreen, outline="")
            gr = 12 + 2.5 * math.sin(t * 9)
            self._fin_haze(c, hx + s * 14 * k, hy - 11 * k, gr * k, gr * k, "#ff2d2d", "gray25")
            c.create_polygon(*q(s * 4, -9, s * 14, -18, s * 26, -15, s * 21, -5, s * 10, -4), fill="#ff2a1f", outline="#ffd23a")
            c.create_oval(*q(s * 15 - 2.2, -13, s * 15 + 2.2, -8), fill="#fff3a0", outline="")
            c.create_line(*q(s * 2, -15, s * 15, -25, s * 31, -21), fill=dkgreen, width=max(2, 4.5 * k), capstyle="round")
            wob = math.sin(t * 3 + s) * 14
            c.create_line(*q(s * 15, 9, s * 52, 0 + wob, s * 78, 24 - wob * 0.6, s * 104, 16 + wob), fill="#b9ffb0",
                          width=max(1.5, 3 * k), smooth=True, capstyle="round")

    # ═════════════════════════════════════════════════════════════════
    # SAIYAN - eight stages, a charge from both sides, one punch
    # ═════════════════════════════════════════════════════════════════
    def _fin_saiyan(self, c, W, H, u, t, P, info):
        ramp = STAGE_COUNT * CLASH_STEP                             # the last form is reached before the dash
        stage = min(STAGE_COUNT - 1, int(t / CLASH_STEP))
        since = t - stage * CLASH_STEP                              # seconds in the current form
        gform, vform = GOKU_FORMS[stage], VEGETA_FORMS[stage]
        dash = clamp((t - ramp) / (CLASH_IMPACT - ramp))
        hit = t - CLASH_IMPACT                                      # >= 0 once the fists have met
        flash = clamp(1 - since / 0.22) if stage and t < ramp else 0.0
        boom = clamp(1 - hit / 0.55) if hit >= 0 else 0.0
        quake = (9 * boom + 1.6 * (hit >= 0) + 3.5 * flash) * u
        rng = random.Random(int(t * 30))
        sx, sy = rng.uniform(-quake, quake), rng.uniform(-quake, quake)

        both = lerp_color(gform.aura or "#3d5a8a", vform.aura or "#3d5a8a", 0.5)
        glow = "#7b5cff" if hit >= 0 else both                      # violet shock where silver meets purple
        top = lerp_color("#05060f", "#ffffff", max(flash * 0.35, boom * 0.9))
        bot = lerp_color(lerp_color("#141c36", glow, 0.5 if hit >= 0 else 0.34), "#ffffff", max(flash * 0.5, boom * 0.9))
        self._fin_sky(c, W, H, top, bot)
        mid, gy = W / 2 + sx, H * 0.90 + sy
        uf = 2.05 * u
        iy = gy - 66 * uf
        if hit >= 0:
            self._fin_rays(c, mid, iy, W * 0.8, t, "#c9b8ff", lerp_color(top, bot, 0.5), n=26, speed=40)
        else:
            self._fin_stars(c, W, H, t, n=40, base=top)
        c.create_polygon(0, H, 0, gy - 24 * u, W * 0.09, gy - 52 * u, W * 0.15, gy - 8 * u, W * 0.3, gy + 4 * u, W * 0.7, gy + 4 * u,
                         W * 0.86, gy - 10 * u, W * 0.92, gy - 62 * u, W, gy - 20 * u, W, H,
                         fill=lerp_color("#1b1417", glow, 0.16), outline=lerp_color("#3a2c2e", glow, 0.4))
        if hit >= 0:                                                # cracked ground under the clash
            for k in range(7):
                a = -1 + k / 3.0
                reach = ease_out(min(1.0, hit / 0.5))
                c.create_line(mid, gy + 6 * u, mid + a * 130 * u * reach, gy + (14 + (k % 3) * 7) * u,
                              mid + a * 250 * u * reach, gy + (12 + (k % 2) * 24) * u, fill="#08060a", width=max(2, 3.5 * u))

        grow = ease_out(min(1.0, since / 0.3)) if stage < STAGE_COUNT - 1 else 1.0
        home = 0.215 * W
        if hit >= 0:
            pose = PUNCH
        elif dash > 0:
            pose = blend(blend(POWER, DASH, min(1.0, dash * 3)), PUNCH, ease_in(clamp((dash - 0.7) / 0.3)))
        else:
            pose = blend(STANCE, POWER, ease_out(since / 0.28)) if stage else STANCE
        sky_here = lerp_color(top, bot, 0.62)
        shiver = math.sin(t * 70) * 1.6 * u if hit >= 0 else 0.0
        for side, form, look in ((1, gform, goku(gform)), (-1, vform, vegeta(vform))):
            reach = 49 * uf * look.height                           # how far the punching fist sticks out
            meet = W / 2 - reach
            off = home + (meet - home) * ease_in(dash)
            fx_ = (off if side > 0 else W - off) + sx + side * shiver
            lift = math.sin(dash * math.pi) * 22 * u
            fy = gy - lift - (66 * uf * (1 - look.height) if hit >= 0 else 0)
            if form.aura:
                aura(c, fx_, fy, uf * (0.82 + 0.18 * grow) * form.swell, form.aura, sky_here, t * 1.2, flame=form.flame,
                     power=1.0 + 0.12 * flash + 0.1 * boom, seed=side)
            if 0 < dash < 1:                                        # after-images and speed lines
                for k in (2, 1):
                    ghost = form.aura or "#7f97e0"
                    draw_fighter(c, fx_ - side * k * 62 * u * dash, fy, uf, pose, look, face=side,
                                 tone=lambda col, g=ghost, k=k: lerp_color(lerp_color(col, g, 0.65), sky_here, 0.28 * k))
                for i in range(9):
                    y = fy - (12 + i * 12) * uf
                    x = fx_ - side * (30 + (i * 37) % 60) * u
                    c.create_line(x, y, x - side * (70 + (i * 53) % 110) * u * dash, y, fill="#eaf2ff", width=max(1, 2 * u))
            draw_fighter(c, fx_, fy, uf, pose, look, face=side, shout=stage > 0 or dash > 0)
            if form.bolts or hit >= 0:
                crackles(c, fx_, fy, uf, "#aeeaff", t, n=4, seed=side + 4)
            if form.sparks:
                motes(c, fx_, fy, uf, lerp_color(form.aura, "#ffffff", 0.55), t, n=9, seed=side)
            if flash > 0:
                for k in (0.0, 0.3):
                    r = (30 + 190 * (1 - flash) + 90 * k) * u
                    c.create_oval(fx_ - r, fy - 56 * uf - r, fx_ + r, fy - 56 * uf + r,
                                  outline=lerp_color(sky_here, "#ffffff", flash * (1 - k)), width=max(1, 6 * u * flash))

        if hit >= 0:
            self._saiyan_impact(c, W, H, u, hit, t, mid, iy, gy, sky_here)
        else:                                                       # both names as each form arrives
            pop = 1 + 0.4 * clamp(1 - since / 0.2)
            for form, x in ((gform, W * 0.255), (vform, W * 0.745)):
                col = "#ffffff" if dash > 0 else lerp_color(form.aura or "#dfe6ff", "#ffffff", 0.45)
                px = self._fit_exact(form.label, W * 0.43, 30 * u * pop)
                self._fin_text(c, x, 44 * u, form.label, px, col)
            for i, (g, v) in enumerate(zip(GOKU_FORMS, VEGETA_FORMS)):
                x = W / 2 + (i - (STAGE_COUNT - 1) / 2) * 24 * u
                r = (7.5 if i == stage else 5.0) * u
                for f, y in ((g, 76 * u), (v, 94 * u)):             # Goku's row above Vegeta's
                    fill = (f.aura or "#8a86a0") if i <= stage else "#242436"
                    c.create_polygon(star4(x, y, r * 1.25), fill=fill, outline="")

    def _saiyan_impact(self, c, W, H, u, hit, t, x, y, gy, sky):
        """Shock waves, the burst where the fists meet, lightning and flying rock."""
        for k in range(4):
            ph = (hit * 0.95 + k / 4.0) % 1.0
            if hit < k * 0.12:
                continue
            r = (24 + 400 * ph) * u
            c.create_oval(x - r * 0.74, y - r, x + r * 0.74, y + r, outline=lerp_color("#ffffff", sky, ph), width=max(1, 9 * u * (1 - ph)))
        for k, s in enumerate((-1, 1, -1, 1)):
            if int(t * 9 + k) % 3:
                dy = (60 + 18 * k) if k % 2 else -(250 - 10 * k)          # steep or low, clear of the faces
                self._fin_bolt(c, x, y, x + s * (140 + 70 * k) * u, y + dy * u, int(t * 14) + k, u)
        rng = random.Random(77)
        for i in range(26):                                          # rocks thrown up from the ground
            a = hit * rng.uniform(0.6, 1.5)
            px = x + rng.uniform(-1, 1) * (60 + 330 * min(1.0, a)) * u
            py = gy - rng.uniform(140, 330) * u * a + 150 * u * a * a
            if py > H or a <= 0:
                continue
            r = rng.uniform(3, 10) * u
            spin = t * rng.uniform(-5, 5)
            pts = []
            for j in range(5):
                q = spin + j * math.tau / 5
                pts += [px + math.cos(q) * r * (1.3 if j % 2 else 0.8), py + math.sin(q) * r]
            c.create_polygon(pts, fill="#4a3a38", outline="#120c0d")
        beat = 1 + 0.14 * math.sin(t * 24)
        grow = ease_out(min(1.0, hit / 0.18))
        for col, r in (("#ffd23a", 50), ("#fff1b0", 35), ("#ffffff", 21)):
            pts = []
            n = 22
            for i in range(n):
                rr = r * u * beat * grow * (1.0 if i % 2 == 0 else 0.42) * (1 + 0.25 * math.sin(i * 5 + t * 31))
                pts += list(polar(x, y, rr, i * 360 / n + t * 60))
            c.create_polygon(pts, fill=col, outline="")
        spark = random.Random(int(t * 20))
        for _ in range(24):
            a, r0 = spark.uniform(0, 360), spark.uniform(36, 70)
            c.create_line(*polar(x, y, r0 * u, a), *polar(x, y, (r0 + spark.uniform(20, 120)) * u, a), fill="#ffffff", width=max(1, 2 * u))
