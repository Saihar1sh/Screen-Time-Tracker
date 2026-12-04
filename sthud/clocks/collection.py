"""Anime clock skins: Haikyuu rally, dragon balls, Log Pose, capture ball, ramen."""
import math
import random

from .registry import ClockSpec
from ..util import _smooth, lerp_color, polar, star4
from ..voyage import ROUTE


CLOCKS = (
    ClockSpec('haikyuu', 'Haikyuu Rally', '🏐', (216, 86), 'sport',
              'Receive → set → spike: the ball is passed on as your day fills', finale='champions', order=39),
    ClockSpec('dragonballs', 'Dragon Balls', '🐉', (200, 58), 'adv',
              'Seven dragon balls, SHENRON at the goal', finale='shenron', order=41),
    ClockSpec('logpose', 'Log Pose', '🧭', (176, 66), 'adv',
              'A Log Pose pointing at the next island', finale='voyage', order=42),
    ClockSpec('gotcha', 'Gotcha Ball', '🔴', (172, 66), 'adv',
              'A capture ball charges, wiggles, then catches', finale='gotcha', order=43),
    ClockSpec('ramen', 'Ramen Break', '🍜', (172, 66), 'cute',
              'A ramen bowl fills up: steam and toppings', finale='party', order=44),
)


_BALL_STARS = {   # star dots inside each Dragon Ball (unit-circle offsets)
    1: [(0, 0)],
    2: [(-.30, 0), (.30, 0)],
    3: [(0, -.32), (-.30, .26), (.30, .26)],
    4: [(-.28, -.28), (.28, -.28), (-.28, .28), (.28, .28)],
    5: [(-.30, -.30), (.30, -.30), (-.30, .30), (.30, .30), (0, 0)],
    6: [(.36 * math.sin(math.radians(a)), -.36 * math.cos(math.radians(a))) for a in range(0, 360, 60)],
    7: [(.40 * math.sin(math.radians(a)), -.40 * math.cos(math.radians(a))) for a in range(0, 360, 60)] + [(0, 0)],
}


class AnimeExtraMixin:

    # ── shared helpers ──────────────────────────────────────────────────────
    def _cap_side(self, c, x0, w, h, S, P, caption, cap_col=None):
        """Time (big) + one caption line, left-aligned from x0 - for icon-left styles."""
        avail = max(24, w - x0 - 4)
        px = self._fit(S["text"], avail, h * 0.30)
        self._text(c, x0, h / 2 - px * 0.55, S["text"], px, P["fg"], P, anchor="w")
        cpx = self._fit(caption, avail, max(8, px * 0.62), bold=False)
        c.create_text(x0, h / 2 + px * 0.75, text=caption,
                      fill=cap_col or (P["bar"] if P["running"] else P["muted"]),
                      font=self._f(cpx, False), anchor="w")

    # ═════════════════════════════════════════════════════════════════
    # HAIKYUU RALLY - receive -> set -> spike
    #   0-33 %   the libero RECEIVES: bump after bump keeps the ball alive
    #   33-67 %  the ball is passed to the setter, who SETS it up again and again
    #   67-100 % the setter sets, the ace SPIKES it over the net (full rally, looping)
    #   100 %    the last spike lands: POINT!
    # ═════════════════════════════════════════════════════════════════
    def _hq_ball(self, c, x, y, r, spin, P):
        tone = self._vy_tone
        c.create_oval(x - r, y - r, x + r, y + r, fill=tone("#fbfbf4", P), outline=tone("#3b3b4a", P))
        blue, gold = tone("#2f6fd6", P), tone("#ffc928", P)
        for k, col in enumerate((blue, gold, blue)):                  # the classic three-colour panels
            a = spin + k * 120
            c.create_arc(x - r * 0.95, y - r * 0.95, x + r * 0.95, y + r * 0.95, start=a, extent=58,
                         style="arc", outline=col, width=max(1.0, r * 0.38))

    def _hq_figure(self, c, x, fy, u, P, jersey, num, hair, crouch=0.0, lean=0.0, jump=0.0,
                   front=(3.0, -13.0), back=(0.5, -13.0), elbow_f=None, elbow_b=None, face=1):
        """One player in side view, facing right.  Units are 'u' pixels, feet at (x, fy).
        hand/elbow positions are relative to the feet of a standing player; 'jump' lifts everything."""
        tone = self._vy_tone
        skin, skin_d = tone("#f1c59a", P), tone("#c99466", P)
        shorts, shoe = tone("#15151d", P), tone("#f4f4f4", P)
        jersey, hair = tone(jersey, P), tone(hair, P)
        outline = tone("#0b0b12", P, 0.4)

        def pt(px_, py_):
            return (x + px_ * face * u, fy + (py_ - jump) * u)

        hip = (lean * 0.8, -12.5 + 5.0 * crouch)
        sh = (hip[0] + lean * 4.2 + 0.4, hip[1] - 9.5 + 1.0 * crouch)
        head = (sh[0] + 0.7 + lean * 0.9, sh[1] - 4.6)
        # legs (back leg first)
        ff, fb = (2.9, 0.0), (-2.7, 0.0)
        if jump > 1.0:                                              # tuck the legs in the air
            ff, fb = (2.2, -2.5), (-2.0, -1.5)
        for foot, col in ((fb, skin_d), (ff, skin)):
            knee = (hip[0] + (1.6 + 3.2 * crouch) * (1 if foot is ff else 0.4), (hip[1] + foot[1]) * 0.5)
            c.create_line(*pt(hip[0] + (0.8 if foot is ff else -0.8), hip[1]), *pt(*knee), *pt(*foot),
                          fill=col, width=max(2.0, 2.7 * u), capstyle="round", joinstyle="round")
            c.create_oval(*pt(foot[0] - 1.9, foot[1] - 0.9), *pt(foot[0] + 2.4, foot[1] + 0.9), fill=shoe, outline=outline)

        def arm(hand, elbow, col):
            e = elbow or ((sh[0] + 0.3 + hand[0]) / 2, (sh[1] + 1.0 + hand[1]) / 2 + 1.2)
            c.create_line(*pt(sh[0] + 0.3, sh[1] + 1.0), *pt(*e), *pt(*hand),
                          fill=col, width=max(2.0, 2.5 * u), capstyle="round", joinstyle="round")
            c.create_oval(*pt(hand[0] - 1.1, hand[1] - 1.1), *pt(hand[0] + 1.1, hand[1] + 1.1), fill=col, outline="")

        arm(back, elbow_b, skin_d)                                  # far arm
        c.create_polygon(*pt(hip[0] - 3.2, hip[1] - 0.6), *pt(hip[0] + 3.2, hip[1] - 0.6),
                         *pt(hip[0] + 3.6, hip[1] + 3.4), *pt(hip[0] - 3.6, hip[1] + 3.4),
                         fill=shorts, outline="")
        c.create_polygon(*pt(sh[0] - 3.5, sh[1]), *pt(sh[0] + 3.5, sh[1]), *pt(hip[0] + 3.2, hip[1]),
                         *pt(hip[0] - 3.2, hip[1]), fill=jersey, outline=outline)
        nx_, ny_ = pt((sh[0] + hip[0]) / 2, (sh[1] + hip[1]) / 2)
        if u >= 0.9:
            c.create_text(nx_, ny_, text=num, fill=tone("#ffffff", P), font=self._f(max(6, int(5.0 * u))))
        # head + spiky hair
        hx, hy = pt(*head)
        hr = 3.5 * u
        c.create_oval(hx - hr, hy - hr, hx + hr, hy + hr, fill=skin, outline="")
        c.create_arc(hx - hr - 0.4, hy - hr - 0.8, hx + hr + 0.4, hy + hr * 0.5, start=18 if face > 0 else 0,
                     extent=162, style="chord", fill=hair, outline="")
        for k in range(3):
            sx_ = hx + (k - 1) * hr * 0.75
            c.create_polygon(sx_ - hr * 0.35, hy - hr * 0.7, sx_, hy - hr * 1.45 - (k == 1) * u * 0.8,
                             sx_ + hr * 0.35, hy - hr * 0.7, fill=hair, outline="")
        c.create_oval(hx + hr * 0.30 * face - 0.8, hy - 0.4, hx + hr * 0.30 * face + 0.8, hy + 1.2, fill=outline, outline="")
        arm(front, elbow_f, skin)                                   # near arm

    def _draw_haikyuu(self, c, w, h, S, P):
        t, pct, now, run, met = S["t"], S["pct"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        strip = max(17, int(h * 0.27))
        y0, y1 = strip, h - 1
        fy = y1 - (y1 - y0) * 0.17                                  # feet line
        u = (fy - y0) / 47.5
        edge = lerp_color(P["bg"], P["fg"], 0.30)

        # arena: dark hall with spotlights, wooden floor, court line
        for i in range(6):
            col = lerp_color(tone("#1a2347", P, 0.5), tone("#0b0f22", P, 0.5), i / 5)
            c.create_rectangle(0, y0 + (fy - y0) * i / 6, w, y0 + (fy - y0) * (i + 1) / 6 + 1, fill=col, outline="")
        rng = random.Random(11)
        for k in range(26):                                         # crowd lights
            c.create_oval(*(lambda xx, yy: (xx, yy, xx + 1.6, yy + 1.6))(rng.random() * w, y0 + 2 + rng.random() * (fy - y0) * 0.35),
                          fill=lerp_color(P["bg"], rng.choice((P["fg"], P["fg2"], "#ffffff")), 0.20 + 0.3 * rng.random()),
                          outline="")
        for i in range(4):
            c.create_rectangle(0, fy + (y1 - fy) * i / 4, w, fy + (y1 - fy) * (i + 1) / 4 + 1,
                               fill=lerp_color(tone("#c98a4b", P, 0.5), tone("#7a4a22", P, 0.5), i / 3), outline="")
        for xx in range(-8, int(w) + 14, 17):
            c.create_line(xx, fy, xx - 5, y1, fill=lerp_color(tone("#7a4a22", P, 0.5), "#000000", 0.25))
        c.create_line(0, fy + (y1 - fy) * 0.55, w, fy + (y1 - fy) * 0.55, fill=tone("#f2f2f2", P, 0.4))

        # net
        nx_ = w * 0.875
        net_top = fy - 33.5 * u
        c.create_line(nx_, net_top, nx_, fy, fill=tone("#9aa0ad", P), width=max(2, 1.6 * u))
        c.create_rectangle(nx_ - 2.2 * u, net_top + 1.6 * u, nx_ + 2.2 * u, net_top + 11 * u,
                           fill=tone("#10131c", P), outline="")
        for k in range(1, 5):
            yy = net_top + 1.6 * u + k * 2.0 * u
            c.create_line(nx_ - 2.2 * u, yy, nx_ + 2.2 * u, yy, fill=tone("#cfd4de", P, 0.5))
        c.create_rectangle(nx_ - 2.6 * u, net_top, nx_ + 2.6 * u, net_top + 1.7 * u, fill=tone("#f6f6f6", P), outline="")
        c.create_line(nx_ + 2.2 * u, net_top - 4 * u, nx_ + 2.2 * u, net_top + 1 * u, fill=tone("#e63946", P), width=max(1, 1.2 * u))

        # who has the ball?
        stage = 3 if met else (0 if pct < 1 / 3 else 1 if pct < 2 / 3 else 2)
        st = self._anim_state.setdefault("haikyuu", {"stage": stage, "t0": t, "prev": None})
        if st["stage"] != stage:
            st["prev"], st["stage"], st["t0"] = st["stage"], stage, t
        tt = t - st["t0"]
        rx, sx, kx = w * 0.125, w * 0.43, w * 0.665
        R_c = (rx + 7.4 * u, fy - 14.5 * u)
        S_c = (sx + 3.0 * u, fy - 37.5 * u)
        L = (w * 0.945, fy - 2.0 * u)
        br = max(2.8, 3.9 * u)

        recv = dict(crouch=0.55, lean=0.55, front=(7.0, -10.0), back=(6.0, -10.5))
        setr = dict(crouch=0.15, lean=0.1, front=(3.4, -17.0), back=(0.8, -17.5))
        spk = dict(crouch=0.25, lean=0.35, front=(-2.0, -12.0), back=(-4.0, -11.0))
        spk_x = kx - 10 * u
        ball = None                                                  # (x, y) of the ball, None = hidden
        spin = t * 140
        fx = []                                                      # (extra draw calls after the figures)

        if stage == 0:                                               # RECEIVE - bump, bump, bump
            ph = (tt % 1.8) / 1.8
            push = max(0.0, 1 - min(ph, 1 - ph) * 9)
            recv = dict(crouch=0.65 - 0.38 * push, lean=0.55 - 0.15 * push,
                        front=(7.0, -10.0 - 4.5 * push), back=(6.0, -10.5 - 4.5 * push))
            ball = (R_c[0], R_c[1] - 22 * u * 4 * ph * (1 - ph))
        elif stage == 1:                                             # pass to the setter, then SET
            if tt < 1.25:
                p = tt / 1.25
                ball = (R_c[0] + (S_c[0] - R_c[0]) * p, R_c[1] + (S_c[1] - R_c[1]) * p - 15 * u * 4 * p * (1 - p))
                recv = dict(crouch=0.30, lean=0.3, front=(7.0, -14.0), back=(6.0, -14.5))
                setr = dict(crouch=0.10 + 0.1 * (1 - p), lean=0.0, front=(3.6, -33.0), back=(0.6, -33.4))
            else:
                ph = ((tt - 1.25) % 1.5) / 1.5
                push = max(0.0, 1 - min(ph, 1 - ph) * 9)
                setr = dict(crouch=0.12 - 0.1 * push, lean=-0.05, front=(3.6, -33.0 - 2.6 * push),
                            back=(0.6, -33.4 - 2.6 * push))
                ball = (S_c[0], S_c[1] - 13 * u * 4 * ph * (1 - ph))
        elif stage == 2:                                             # SET -> SPIKE rally (loops)
            T = 2.8
            ph = (tt % T) / T
            up = 1.0 if ph < 0.15 else (max(0.0, 1 - (ph - 0.15) / 0.3) if ph < 0.45 else max(0.0, (ph - 0.80) / 0.2))
            setr = dict(crouch=0.1, lean=0.0, front=(3.6, -17.0 - 16.0 * up), back=(0.6, -17.5 - 16.0 * up))
            # spiker: run-up, jump, swing
            q = (ph - 0.12) / 0.62
            jump = 12.0 * 4 * q * (1 - q) if 0 <= q <= 1 else 0.0
            spk_x = kx - 10 * u * (1 - _smooth(ph / 0.14)) + (2.0 * u * max(0.0, min(1.0, q)))
            if ph < 0.12:
                spk = dict(crouch=0.55, lean=0.45, front=(-5.0, -11.0), back=(-6.0, -10.0))
            elif ph < 0.40:
                p = (ph - 0.12) / 0.28
                spk = dict(crouch=0.0, lean=-0.1, jump=jump, front=(-3.5 - p, -27.0 - 4 * p), elbow_f=(-5.5, -23.0),
                           back=(4.0 + p, -27.0 - 5 * p))
            elif ph < 0.50:
                p = _smooth((ph - 0.40) / 0.10)
                spk = dict(crouch=0.0, lean=0.2 * p, jump=jump, front=(-4.5 + 10.0 * p, -31.0 + 0.0 * p),
                           elbow_f=(-5.5 + 8.0 * p, -26.0 - 1 * p), back=(5.0 - 3 * p, -32.0 + 5 * p))
            elif ph < 0.66:
                p = (ph - 0.50) / 0.16
                spk = dict(crouch=0.1, lean=0.5, jump=jump, front=(5.5 + 0.5 * p, -31.0 + 6 * p),
                           back=(1.0, -22.0))
            else:
                p = _smooth((ph - 0.66) / 0.14)
                spk = dict(crouch=0.5 * (1 - p) + 0.25, lean=0.4, front=(5.0, -22.0 + 9 * p), back=(1.5, -20.0 + 8 * p))
            K = (spk_x + 7.0 * u + 0, fy - (12.0 + 31.0) * u)        # contact point, high above the net line
            if ph < 0.43:
                p = ph / 0.43
                bx = S_c[0] + (K[0] - S_c[0]) * p
                by = S_c[1] + (K[1] - S_c[1]) * p - 8 * u * 4 * p * (1 - p)
                ball = (bx, by)
            elif ph < 0.62:
                p = (ph - 0.43) / 0.19
                C = (w * 0.93, fy - 50 * u)
                bx = (1 - p) ** 2 * K[0] + 2 * (1 - p) * p * C[0] + p * p * L[0]
                by = (1 - p) ** 2 * K[1] + 2 * (1 - p) * p * C[1] + p * p * L[1]
                ball = (bx, by)
                for k in range(1, 4):                                # speed lines
                    pk = max(0.0, p - k * 0.05)
                    fx.append((bx - (bx - ((1 - pk) ** 2 * K[0] + 2 * (1 - pk) * pk * C[0] + pk * pk * L[0])) * 0.9,
                               by - (by - ((1 - pk) ** 2 * K[1] + 2 * (1 - pk) * pk * C[1] + pk * pk * L[1])) * 0.9, bx, by))
            elif ph < 0.82:
                q2 = (ph - 0.62) / 0.20
                ball = (L[0] + 5 * u * q2, L[1] - 8 * u * abs(math.sin(q2 * math.pi * 1.7)) * (1 - q2))
        else:                                                        # POINT! - the last spike has landed
            ball = (L[0], L[1])
            ex = 2.5 * u * (0.5 + 0.5 * math.sin(now * 9))
            recv = dict(crouch=0.0, lean=0.0, jump=max(0.0, 2.5 * math.sin(now * 6)), front=(5.0, -30.0 - ex / u),
                        back=(-1.5, -30.0), )
            setr = dict(crouch=0.0, lean=0.0, jump=max(0.0, 2.5 * math.sin(now * 6 + 1)), front=(4.0, -31.0),
                        back=(0.0, -31.0))
            spk = dict(crouch=0.0, lean=0.0, jump=max(0.0, 3 * math.sin(now * 6 + 2)), front=(5.0, -32.0 - ex / u),
                       back=(-2.0, -22.0))

        # players: libero (receiver, pale yellow), setter + ace (team orange)
        self._hq_figure(c, rx, fy, u, P, "#e9d84a", "L", "#2a1d12", **recv)
        self._hq_figure(c, sx, fy, u, P, "#ff7a1a", "2", "#1c1410", **setr)
        self._hq_figure(c, spk_x, fy, u, P, "#ff7a1a", "10", "#3b2616", **spk)
        for (xa, ya, xb, yb) in fx:
            c.create_line(xa, ya, xb, yb, fill=tone("#ffffff", P, 0.5), width=max(1, u))
        if ball is not None:
            bx, by = ball
            by = max(by, y0 + br + 1)
            c.create_oval(bx - br * 0.9, fy + 1.2 * u - 1, bx + br * 0.9, fy + 1.2 * u + 1,        # soft shadow
                          fill=lerp_color(tone("#7a4a22", P, 0.5), "#000000", 0.3), outline="") if by < fy - 4 * u else None
            self._hq_ball(c, bx, by, br, spin, P)
        if met:                                                      # POINT! sparkles
            rng = random.Random(int(now * 4))
            for _ in range(6):
                c.create_polygon(star4(rng.uniform(w * 0.55, w * 0.99), rng.uniform(y0 + 3, fy - 6 * u), rng.uniform(1.6, 3.2)),
                                 fill="#fff3b0", outline="")
        c.create_rectangle(0, y0, w - 1, y1, outline=edge)

        # top strip: time on the left, the three roles on the right (current one lit)
        px = self._fit(S["text"], w * 0.40, strip * 0.84)
        self._text(c, 4, strip / 2, S["text"], px, P["fg"], P, anchor="w")
        if met:
            fl = "#ffd700" if int(now * 3) % 2 == 0 else "#fff3b0"
            c.create_text(w - 6, strip / 2, text="POINT!", fill=fl, font=self._f(max(8, strip * 0.62)), anchor="e")
        else:
            names = ("RECEIVE", "SET", "SPIKE")
            cell = w * 0.145
            spx = self._fit("RECEIVE", cell - 1, strip * 0.46)
            for i, nm in enumerate(names):
                xr = w - 4 - (2 - i) * cell
                on = i == stage
                col = (P["fg2"] if run else P["muted"]) if on else lerp_color(P["bg"], P["muted"], 0.55)
                c.create_text(xr, strip * 0.42, text=nm, fill=col, font=self._f(spx, on), anchor="e")
                if on:
                    c.create_line(xr - cell * 0.86, strip * 0.78, xr, strip * 0.78, fill=col, width=2)

    # ═════════════════════════════════════════════════════════════════
    # DRAGON BALLS - seven balls charge up one after another
    # ═════════════════════════════════════════════════════════════════
    def _dragon_ball(self, c, cx, cy, r, stars, fill, P):
        """fill 0..1 = how much of the ball has been collected (charges from the bottom)."""
        t = self._vy_tone
        dim, dim_e = t("#3b2a14", P, 0.4), t("#6b4a1e", P, 0.4)
        orange, orange_hi = t("#ff9d00", P), t("#ffd35c", P)
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=dim, outline=dim_e)
        if fill >= 0.995:
            c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=orange, outline=t("#ffcf5a", P))
            c.create_oval(cx - r * 0.72, cy - r * 0.72, cx + r * 0.05, cy + r * 0.05, fill=orange_hi, outline="")
            c.create_oval(cx - r * 0.55, cy - r * 0.62, cx - r * 0.18, cy - r * 0.28, fill="#fff6d6", outline="")
        elif fill > 0.01:
            dy = 1 - 2 * fill
            psi = math.degrees(math.asin(max(-1.0, min(1.0, -dy))))
            c.create_arc(cx - r, cy - r, cx + r, cy + r, start=180 - psi, extent=180 + 2 * psi,
                         style="chord", fill=orange, outline="")
        star_col = t("#c1121f", P) if fill >= 0.995 else lerp_color(dim, "#c1121f", 0.45 + 0.4 * fill)
        sr = max(1.1, r * 0.17)
        for ox, oy in _BALL_STARS[stars]:
            sx_, sy_ = cx + ox * r, cy + oy * r
            c.create_oval(sx_ - sr, sy_ - sr, sx_ + sr, sy_ + sr, fill=star_col, outline="")

    def _draw_dragonballs(self, c, w, h, S, P):
        pct, now = S["pct"], S["now"]
        pad = 8
        slot = (w - 2 * pad) / 7.0
        r = min(slot * 0.44, h * 0.27)
        cy = r + 4
        done = pct * 7
        for k in range(7):
            cx = pad + slot * (k + 0.5)
            frac = max(0.0, min(1.0, done - k))
            bob = math.sin(now * 3 + k) * 1.0 if (P["running"] and 0 < frac < 1) else 0.0
            self._dragon_ball(c, cx, cy + bob, r, k + 1, frac, P)
        if S["met"]:
            for k in range(7):
                cx = pad + slot * (k + 0.5)
                c.create_oval(cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2,
                              outline=lerp_color(P["bg"], "#ffd700", 0.5 + 0.5 * math.sin(now * 4 + k)), width=1)
        px = self._fit(S["text"], w * 0.54, (h - 2 * r - 8) * 0.95)
        ty = h - px * 0.62 - 3
        self._text(c, w * 0.38, ty, S["text"], px, P["fg"], P)
        if S["met"]:
            c.create_text(w - 4, ty, text="SHENRON!", fill="#ffd700", font=self._f(max(7, px * 0.40)), anchor="e")
        else:
            c.create_text(w - 4, ty, text=f"{min(7, int(done))}/7", fill=P["bar"] if P["running"] else P["muted"],
                          font=self._f(max(7, px * 0.5)), anchor="e")

    # ═════════════════════════════════════════════════════════════════
    # LOG POSE - the needle points at the next island of today's One Piece voyage
    # ═════════════════════════════════════════════════════════════════
    def _draw_logpose(self, c, w, h, S, P):
        pct, now = S["pct"], S["now"]
        info = self._voyage_info(pct)
        tone = self._vy_tone
        d = min(h - 6, w * 0.42)
        r = d / 2
        cx, cy = r + 5, h / 2
        rim, rim_hi = tone("#7a5a1e", P), tone("#e0b850", P)
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=rim, outline=rim_hi, width=2)
        g = r - 3.5
        glass_edge, glass_mid = tone("#0c2438", P), tone("#1d6b9a", P)
        for i in range(6):
            rr = g * (1 - i / 6.0)
            c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill=lerp_color(glass_edge, glass_mid, i / 5.0), outline="")
        for k in range(12):
            a = k * 30
            x_a, y_a = polar(cx, cy, g - 0.5, a)
            x_b, y_b = polar(cx, cy, g - (4 if k % 3 == 0 else 2.5), a)
            c.create_line(x_a, y_a, x_b, y_b, fill=tone("#9fd3f0", P, 0.6))
        target = (info["nxt"] * 137.508) % 360
        st = self._anim_state.setdefault("logpose", {"ang": target})
        diff = ((target - st["ang"] + 540) % 360) - 180
        st["ang"] += diff * 0.12
        ang = st["ang"] + (math.sin(now * 1.9) * 3.5 if P["running"] else 0)
        if info["arrived"]:
            ang = (now * 90) % 360
        tip = polar(cx, cy, g * 0.80, ang)
        tail = polar(cx, cy, g * 0.58, ang + 180)
        lf = polar(cx, cy, g * 0.16, ang - 90)
        rt = polar(cx, cy, g * 0.16, ang + 90)
        c.create_polygon(*tip, *lf, *rt, fill=tone("#ff3b3b", P), outline="")
        c.create_polygon(*tail, *lf, *rt, fill=tone("#f4f4f4", P), outline="")
        c.create_oval(cx - 2.6, cy - 2.6, cx + 2.6, cy + 2.6, fill=rim_hi, outline=rim)
        c.create_arc(cx - g * 0.8, cy - g * 0.8, cx + g * 0.8, cy + g * 0.8, start=105, extent=50,
                     style="arc", outline=tone("#bfe8ff", P, 0.5), width=2)
        cap = "⚓ Arrived!" if info["arrived"] else f"→ {ROUTE[info['nxt']][1]}"
        self._cap_side(c, d + 16, w, h, S, P, cap, cap_col=P["fg2"] if P["running"] else None)

    # ═════════════════════════════════════════════════════════════════
    # GOTCHA BALL - a capture ball charges up and wiggles until the catch
    # ═════════════════════════════════════════════════════════════════
    def _draw_gotcha(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        d = min(h - 18, w * 0.40)
        R = d / 2
        cx, cy = R + 11, h / 2
        # a wiggle burst (three rocks) every few seconds, harder as the day fills
        cyc = (t % 6.0) if run else 0.0
        wig = 0.0
        if cyc < 1.5:
            wig = math.sin(cyc / 1.5 * math.pi * 6) * math.sin(cyc / 1.5 * math.pi) * (10 + 14 * pct)
        if met:
            wig = 0.0
        th = math.radians(wig)
        self._arc_progress(c, cx, cy, R + 4.5, pct, P, max(2.0, R * 0.12))
        bbox = (cx - R, cy - R, cx + R, cy + R)
        red = tone("#e63946", P)
        c.create_oval(*bbox, fill=tone("#f6f6f6", P), outline="")
        c.create_arc(*bbox, start=wig, extent=180, style="chord", fill=red, outline="")
        c.create_arc(cx - R * 0.78, cy - R * 0.78, cx + R * 0.78, cy + R * 0.78, start=wig + 112, extent=34,
                     style="arc", outline=tone("#ff9aa2", P), width=max(1, R * 0.12))       # gloss
        for sgn in (-1, 1):                                          # black belt (rotates with the wiggle)
            xa, ya = cx + sgn * R * math.cos(th), cy - sgn * R * math.sin(th)
            c.create_line(cx, cy, xa, ya, fill=tone("#1c1c24", P), width=max(2, R * 0.13))
        c.create_oval(*bbox, outline=tone("#1c1c24", P), width=max(1.5, R * 0.08))
        br_ = R * 0.30
        glow = tone(lerp_color("#ffffff", "#ffd700", min(1.0, pct * 1.2)), P)
        if met:
            for k in range(3):
                rr = br_ * (1.6 + k * 0.6) * (1 + 0.1 * math.sin(now * 6 + k))
                c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=lerp_color(P["bg"], "#ffd700", 0.7 - k * 0.2))
        c.create_oval(cx - br_, cy - br_, cx + br_, cy + br_, fill=glow, outline=tone("#1c1c24", P), width=max(1.5, R * 0.09))
        c.create_oval(cx - br_ * 0.5, cy - br_ * 0.5, cx + br_ * 0.5, cy + br_ * 0.5,
                      fill=lerp_color(glow, "#ffffff", 0.6 if (run and int(now * 2) % 2) else 0.2), outline="")
        if met:
            rng = random.Random(int(now * 5))
            for _ in range(5):
                c.create_polygon(star4(cx + rng.uniform(-R * 1.4, R * 1.4), cy + rng.uniform(-R * 1.1, R * 1.1),
                                       rng.uniform(1.8, 3.4)), fill="#fff3b0", outline="")
        cap = "GOTCHA!" if met else self._caption_text(S)
        self._cap_side(c, d + 28, w, h, S, P, cap, cap_col="#ffd700" if met else None)

    # ═════════════════════════════════════════════════════════════════
    # RAMEN BREAK - the bowl fills, toppings pile on, steam rises
    # ═════════════════════════════════════════════════════════════════
    def _draw_ramen(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        d = min(h - 16, w * 0.46)
        R = d / 2
        cx, cy = R + 7, h - R * 1.08 - 3
        rim_y = cy - R * 0.18
        # steam (more of it the fuller the bowl)
        for k in range(3):
            ph = (t * 0.55 + k * 0.33) % 1.0 if run else 0.2 + k * 0.2
            alpha = (1 - ph) * (0.15 + 0.55 * pct)
            sx0 = cx + (k - 1) * R * 0.55
            pts = []
            for j in range(9):
                yy = rim_y - 4 - ph * R * 0.55 - j * R * 0.06
                pts += [sx0 + math.sin(j * 0.9 + t * 2.0 + k * 2) * R * 0.10, yy]
            c.create_line(*pts, fill=lerp_color(P["bg"], "#ffffff", alpha), width=max(1.2, R * 0.07), smooth=True)
        # bowl body
        bowl = tone("#c1272d", P)
        c.create_arc(cx - R, cy - R, cx + R, cy + R, start=180, extent=180, style="chord",
                     fill=bowl, outline=tone("#7a1218", P), width=1)
        c.create_arc(cx - R * 0.62, cy - R * 0.62, cx + R * 0.62, cy + R * 0.62, start=200, extent=140, style="arc",
                     outline=tone("#f4d35e", P), width=max(1, R * 0.07))                     # bowl pattern
        c.create_rectangle(cx - R * 0.32, cy + R * 0.93, cx + R * 0.32, cy + R * 1.04, fill=tone("#7a1218", P), outline="")
        # broth: rises from the bottom of the bowl towards the rim
        lvl = max(0.0, min(1.0, pct))
        inner = R * 0.90
        broth = tone("#d98a2b", P)
        if lvl > 0.01:
            wl = cy + inner * (1 - lvl)
            for yy in range(int(wl), int(cy + inner) + 1):
                dy = max(0.0, yy - cy)
                half = math.sqrt(max(0.0, inner * inner - dy * dy))
                c.create_line(cx - half, yy, cx + half, yy, fill=broth)
            c.create_line(cx - inner * 0.9, wl, cx + inner * 0.9, wl, fill=tone("#f2b85a", P))
        top_y = rim_y
        if pct > 0.18:                                                # noodles heaped above the rim
            n = int(2 + pct * 5)
            for k in range(n):
                pts = []
                for j in range(14):
                    xx = cx - R * 0.78 + (R * 1.56) * j / 13
                    hump = math.sin(math.pi * j / 13) * R * (0.10 + 0.05 * k)
                    pts += [xx, top_y - hump + math.sin(j * 1.7 + k * 2.1) * 1.3]
                c.create_line(*pts, fill=tone("#f6e3a1", P), width=max(1.2, R * 0.06), smooth=True)
        if pct > 0.40:                                                # naruto slice
            nx_, ny_, nr = cx - R * 0.36, top_y - R * 0.10, R * 0.20
            c.create_oval(nx_ - nr, ny_ - nr * 0.75, nx_ + nr, ny_ + nr * 0.75, fill=tone("#fbfbf6", P), outline=tone("#d99aa8", P))
            c.create_arc(nx_ - nr * 0.6, ny_ - nr * 0.45, nx_ + nr * 0.6, ny_ + nr * 0.45, start=20, extent=250,
                         style="arc", outline=tone("#ee6f95", P), width=max(1, R * 0.06))
        if pct > 0.62:                                                # soft-boiled egg
            ex_, ey_ = cx + R * 0.34, top_y - R * 0.08
            c.create_oval(ex_ - R * 0.22, ey_ - R * 0.17, ex_ + R * 0.22, ey_ + R * 0.17, fill=tone("#fff7e0", P), outline=tone("#d8c7a0", P))
            c.create_oval(ex_ - R * 0.10, ey_ - R * 0.08, ex_ + R * 0.10, ey_ + R * 0.08, fill=tone("#ffb300", P), outline="")
        if pct > 0.80:                                                # green onion
            rng = random.Random(3)
            for _ in range(9):
                gx, gy = cx + rng.uniform(-R * 0.6, R * 0.6), top_y - rng.uniform(0.0, R * 0.20)
                c.create_oval(gx - 1.4, gy - 1.0, gx + 1.4, gy + 1.0, fill=tone("#5cc16a", P), outline="")
        c.create_oval(cx - R, rim_y - R * 0.16, cx + R, rim_y + R * 0.16, outline=tone("#f3d9a4", P), width=max(1.5, R * 0.07))
        if met:                                                       # chopsticks rest on the bowl
            for off in (0, 1):
                c.create_line(cx - R * 1.05, rim_y - R * (0.55 - off * 0.10), cx + R * 0.55, rim_y - R * (0.05 - off * 0.10),
                              fill=tone("#c8964f", P), width=max(1.5, R * 0.07))
        cap = "Itadakimasu!" if met else self._caption_text(S)
        self._cap_side(c, d + 20, w, h, S, P, cap, cap_col="#ffd700" if met else None)
