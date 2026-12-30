"""Particles, ambient layers, banners and the in-clock celebration."""
import math
import random
import time
import tkinter.font as tkfont

from .clocks.registry import STYLE_CAT
from .milestones import BANNERS, CATEGORY_MOMENTS, CLOCK_MOMENTS, MILESTONES
from .themes import PINKS
from .util import clamp, ease_in, ease_out, lerp_color, petal_points, polar, star4


AMBIENT_MODES = [("none", "Off", "⛔"), ("sparkles", "Sparkles", "✨"), ("sakura", "Sakura", "🌸"),
                 ("snow", "Snow", "❄"), ("embers", "Embers", "🔥"), ("bubbles", "Bubbles", "🫧"),
                 ("fireflies", "Fireflies", "🟡"), ("matrix", "Matrix", "01"), ("focus", "Focus lines", "⚡")]
CELEBRATIONS = [("random", "Random"), ("confetti", "Confetti"), ("fireworks", "Fireworks"),
                ("sakura", "Sakura"), ("burst", "Burst")]
CHEERS = ["Ganbatte!", "Keep the momentum!", "Level up!", "Focus mode: ON", "You got this!",
          "Power rising!", "Nakama energy!", "One more push!", "Stay sharp!", "Into the zone!"]
AMB_COUNT = {"sparkles": 9, "sakura": 7, "snow": 14, "embers": 10, "bubbles": 7, "fireflies": 8, "matrix": 12}


class FxMixin:

    def _fx_init(self):
        self._parts = []
        self._amb, self._amb_mode = [], None
        self._toast, self._toast_q = None, []
        self._shake_until, self._shake_amp, self._shake_home = 0.0, 0, None
        self._glitch_until = 0.0
        self._frame_t = self._fx_t = time.time()
        self._aclock = 0.0

    # ── helpers ─────────────────────────────────────────────────────────────
    def _cv_size(self):
        c = self.style_canvas
        return max(c.winfo_width(), 60), max(c.winfo_height(), 30)

    def _fit_exact(self, text, max_w, max_px, family=None, bold=True):
        fam = family or self.prefs.get("font", "Consolas")
        px = max(7, int(max_px))
        while px > 7:
            f = tkfont.Font(family=fam, size=-px, weight="bold" if bold else "normal")
            if f.measure(text) <= max_w:
                break
            px -= 1
        return px

    # ── spawners ────────────────────────────────────────────────────────────
    def _add_part(self, **kw):
        if len(self._parts) < 260:
            kw.setdefault("age", 0.0); kw.setdefault("delay", 0.0)
            self._parts.append(kw)

    def fx_ring(self, x, y, col, maxr, life=0.6, width=2, delay=0.0):
        self._add_part(k="ring", x=x, y=y, col=col, maxr=maxr, life=life, width=width, delay=delay)

    def fx_sparks(self, x, y, n, cols, speed=(40, 170), life=(0.5, 1.1), size=(1.2, 2.4), grav=120):
        for _ in range(n):
            a, sp = random.uniform(0, math.tau), random.uniform(*speed)
            self._add_part(k="spark", x=x, y=y, vx=math.cos(a) * sp, vy=math.sin(a) * sp,
                           life=random.uniform(*life), col=random.choice(cols),
                           size=random.uniform(*size), grav=grav)

    def fx_stars(self, x, y, n, cols, spread=40):
        for _ in range(n):
            self._add_part(k="star", x=x + random.uniform(-spread, spread), y=y + random.uniform(-spread / 2, spread / 2),
                           life=random.uniform(0.5, 1.1), col=random.choice(cols), size=random.uniform(3, 7),
                           delay=random.uniform(0, 0.25))

    def fx_ripple(self, x, y):
        if not self.prefs.get("ripple", True):
            return
        P = self._palette(self._state())
        self.fx_ring(x, y, P["fg2"], 24 * self.prefs.get("scale", 1.0), 0.5, 2)
        self.fx_ring(x, y, P["fg"], 14 * self.prefs.get("scale", 1.0), 0.35, 1, delay=0.06)
        self.fx_sparks(x, y, 6, [P["fg"], P["fg2"], "#ffffff"], speed=(20, 70), life=(0.3, 0.6), size=(1, 1.8), grav=0)

    def fx_transition(self):
        """Burst played when the clock style changes."""
        w, h = self._cv_size()
        P = self._palette(self._state())
        self.fx_ring(w / 2, h / 2, P["fg"], max(w, h) * 0.6, 0.55, 3)
        self.fx_sparks(w / 2, h / 2, 16, [P["fg"], P["fg2"], "#ffffff"], speed=(60, 190), life=(0.35, 0.8))
        self._glitch_until = time.time() + 0.28

    # ── celebration & milestone ─────────────────────────────────────────────
    def _celebrate(self, test=False):
        S = self._state(); P = self._palette(S)
        w, h = self._cv_size()
        cols = [P["fg"], P["fg2"], P["accent"], P["bar"], "#ffd700", "#ffffff", "#ff4d6d", "#00e5ff"]
        style = self.prefs.get("celebrate_style", "random")
        if style == "random" or style not in ("confetti", "fireworks", "sakura", "burst"):
            style = random.choice(["confetti", "fireworks", "sakura", "burst"])
        getattr(self, "_cel_" + style)(w, h, cols)
        self._flash_until = time.time() + 3.2
        self._shake(5, 0.6)
        shown = self.play_finale(test=test)
        if not self._finale_pending or test:
            self._snd(self._finale_sound(shown))
        self.toast("★ PREVIEW ★" if test else "TARGET MET!  ★", "#ffd700", 2.8, sfx=None)

    def _cel_confetti(self, w, h, cols):
        for _ in range(80):
            a, sp = random.uniform(0, math.tau), random.uniform(50, 210)
            self._add_part(k="confetti", x=w / 2, y=h / 2, vx=math.cos(a) * sp * 1.4, vy=math.sin(a) * sp - 70,
                           life=random.uniform(1.2, 2.6), col=random.choice(cols),
                           size=random.uniform(1.6, 3.6), round=random.random() < 0.4)
        self.fx_ring(w / 2, h / 2, "#ffd700", max(w, h) * 0.7, 0.8, 3)

    def _cel_fireworks(self, w, h, cols):
        for i in range(5):
            life = random.uniform(0.5, 0.8)
            ty = random.uniform(h * 0.15, h * 0.5)
            self._add_part(k="rocket", x=random.uniform(w * 0.15, w * 0.85), y=h + 4, ty=ty, life=life,
                           vy=(ty - (h + 4)) / life, col=random.choice(cols), delay=i * 0.28)

    def _cel_sakura(self, w, h, cols):
        for _ in range(55):
            self._add_part(k="petal", x=random.uniform(-10, w + 10), y=random.uniform(-h, -2),
                           vx=random.uniform(-10, 30), vy=random.uniform(30, 70), life=random.uniform(2.2, 3.6),
                           col=random.choice(PINKS + ["#ffd700"]), size=random.uniform(2.4, 4.2),
                           ph=random.uniform(0, 6.3), delay=random.uniform(0, 0.7))

    def _cel_burst(self, w, h, cols):
        cx, cy = w / 2, h / 2
        for i in range(34):
            a = i * 360 / 34 + random.uniform(-4, 4)
            self._add_part(k="line", x=cx, y=cy, ang=a, r0=random.uniform(4, 14),
                           r1=random.uniform(max(w, h) * 0.55, max(w, h) * 0.9),
                           life=random.uniform(0.45, 0.8), col=random.choice(["#ffffff", "#ffd700", cols[0]]))
        for d in (0.0, 0.12, 0.24):
            self.fx_ring(cx, cy, random.choice(["#ffd700", cols[0], "#ffffff"]), max(w, h) * 0.8, 0.7, 3, delay=d)
        self.fx_stars(cx, cy, 10, ["#ffd700", "#ffffff"], spread=max(w, h) * 0.4)

    def _cel_coins(self, w, h, cols):
        for i in range(18):
            self._add_part(k="confetti", x=random.uniform(w * 0.1, w * 0.9), y=h, vx=random.uniform(-12, 12),
                           vy=-random.uniform(1.3, 2.1) * math.sqrt(260 * h), life=1.6,
                           col=random.choice(["#ffd700", "#fcc84c", "#fff3b0"]), size=random.uniform(2.4, 3.8),
                           round=True, delay=i * 0.06)

    def _cel_power(self, w, h, cols):
        for i in range(48):
            self._add_part(k="spark", x=random.uniform(0, w), y=h, vx=random.uniform(-10, 10), vy=-random.uniform(40, 120),
                           life=random.uniform(0.5, 1.0), col=random.choice(["#ffe45c", "#ffffff", cols[0]]),
                           size=random.uniform(1.4, 2.8), grav=-120, delay=i * 0.03)
        for d in (0.0, 0.35, 0.7):
            self.fx_ring(w / 2, h / 2, "#ffe45c", max(w, h) * 0.7, 0.6, 3, delay=d)

    # ── milestones ──────────────────────────────────────────────────────────
    def _play_milestone(self, stage):
        """The moment for the stage-th milestone (1 = the first), themed to the selected clock."""
        key = self.prefs.get("clock_style", "digital")
        effect, lines = CLOCK_MOMENTS.get(key) or CATEGORY_MOMENTS[STYLE_CAT.get(key, "classic")]
        P = self._palette(self._state())
        w, h = self._cv_size()
        getattr(self, "_cel_" + effect)(w, h, [P["fg"], P["fg2"], P["accent"], "#ffd700", "#ffffff"])
        self._snd("hour")
        self.toast(f"{int(MILESTONES[stage - 1] * 100)}%  {lines[stage - 1]}", BANNERS[effect], 2.8, sfx=None)

    def _mini_burst(self):
        w, h = self._cv_size()
        P = self._palette(self._state())
        self.fx_ring(w / 2, h / 2, P["fg"], max(w, h) * 0.55, 0.7, 3)
        self.fx_sparks(w / 2, h / 2, 22, [P["fg"], P["fg2"], "#ffd700", "#ffffff"], speed=(50, 160))
        self.fx_stars(w / 2, h / 2, 5, ["#ffd700", "#ffffff"], spread=w * 0.3)

    # ── window shake ────────────────────────────────────────────────────────
    def _shake(self, amp=4, dur=0.5):
        if not self.prefs.get("shake", True) or getattr(self, "_dragged", False):
            return
        try:
            self._shake_home = (self.root.winfo_x(), self.root.winfo_y())
        except Exception:
            return
        self._shake_until, self._shake_amp = time.time() + dur, amp

    def _apply_shake(self):
        if self._shake_home is None:
            return
        hx, hy = self._shake_home
        now = time.time()
        if now >= self._shake_until:
            self._shake_home = None
            self.root.geometry(f"+{hx}+{hy}")
            return
        a = max(1, int(self._shake_amp * (self._shake_until - now) / 0.6))
        self.root.geometry(f"+{hx + random.randint(-a, a)}+{hy + random.randint(-a, a)}")

    # ── toasts ──────────────────────────────────────────────────────────────
    def toast(self, text, col=None, dur=2.4, sfx="notify"):
        if not self.prefs.get("toasts", True):
            return
        if len(self._toast_q) < 3:
            self._toast_q.append({"text": text, "col": col, "dur": dur, "sfx": sfx})

    def _draw_toast(self, c, w, h, S, P):
        now = S["now"]
        if self._toast is None:
            if not self._toast_q:
                return
            self._toast = self._toast_q.pop(0)
            self._toast["t0"] = now
            if self._toast.get("sfx"):
                self._snd(self._toast["sfx"])
        tt = self._toast
        u = (now - tt["t0"]) / tt["dur"]
        if u >= 1:
            self._toast = None
            return
        inn, out = 0.14, 0.86
        if u < inn:
            off = -(1 - ease_out(u / inn)) * (w + 24)
        elif u > out:
            off = ease_in((u - out) / (1 - out)) * (w + 24)
        else:
            off = 0.0
        col = tt["col"] or P["fg"]
        sl = min(12, h * 0.35) * min(1.0, abs(off) / (w * 0.25 + 1))
        c.create_polygon(off + 5, 0, off + w + sl + 5, 0, off + w + 5, h, off - sl + 5, h,
                         fill=lerp_color(col, "#000000", 0.45), outline="")
        c.create_polygon(off, 0, off + w + sl, 0, off + w, h, off - sl, h, fill=col, outline="")
        c.create_polygon(off + 3, 0, off + 11 + sl, 0, off + 11, h, off + 3 - sl, h,
                         fill=lerp_color(col, "#ffffff", 0.7), outline="")
        if u < 0.4 or u > out:                                      # speed lines while sliding
            for _ in range(5):
                y = random.uniform(1, h - 1)
                c.create_line(off + random.uniform(0, w * 0.5), y, off + random.uniform(w * 0.5, w), y,
                              fill=lerp_color(col, "#ffffff", 0.65))
        text = tt["text"]
        px = self._fit_exact(text, w * 0.82, h * 0.58)
        font = (self.prefs.get("font", "Consolas"), -px, "bold")
        dark = lerp_color(col, "#000000", 0.82)
        c.create_text(w / 2 + off + 1, h / 2 + 1, text=text, fill=lerp_color(col, "#ffffff", 0.45), font=font)
        c.create_text(w / 2 + off, h / 2, text=text, fill=dark, font=font)

    # ── glitch ──────────────────────────────────────────────────────────────
    def _draw_glitch(self, c, w, h, P):
        if time.time() >= self._glitch_until:
            return
        for _ in range(6):
            y = random.uniform(0, h)
            x0 = random.uniform(-10, w * 0.7)
            c.create_rectangle(x0, y, x0 + random.uniform(w * 0.15, w * 0.6), y + random.uniform(1, 3),
                               fill=random.choice(["#ff2a6d", "#05d9e8", P["fg"], "#ffffff"]), outline="")

    # ── particle update + draw ──────────────────────────────────────────────
    def _draw_fx(self, c, w, h, P, S):
        now = time.time()
        dt = min(0.1, now - self._fx_t)
        self._fx_t = now
        if not self._parts:
            return
        alive = []
        for p in self._parts:
            if p["delay"] > 0:
                p["delay"] -= dt
                alive.append(p)
                continue
            p["age"] += dt
            k = p["k"]
            if p["age"] >= p["life"]:
                if k == "rocket":
                    self._explode(p)
                continue
            u = p["age"] / p["life"]
            fade = lerp_color(p["col"], P["bg"], u ** 2)
            if k in ("confetti", "spark"):
                p["vy"] += (260 if k == "confetti" else p.get("grav", 120)) * dt
                if k == "spark":
                    p["vx"] *= 0.985
                p["x"] += p["vx"] * dt; p["y"] += p["vy"] * dt
                if p["y"] > h + 6:
                    continue
                s = p["size"]
                if k == "spark":
                    c.create_line(p["x"], p["y"], p["x"] - p["vx"] * 0.04, p["y"] - p["vy"] * 0.04,
                                  fill=fade, width=max(1, s))
                elif p.get("round"):
                    c.create_oval(p["x"] - s, p["y"] - s, p["x"] + s, p["y"] + s, fill=fade, outline="")
                else:
                    c.create_rectangle(p["x"] - s, p["y"] - s * 0.6, p["x"] + s, p["y"] + s * 0.6, fill=fade, outline="")
            elif k == "petal":
                p["x"] += (p["vx"] + math.sin(p["age"] * 3 + p["ph"]) * 24) * dt
                p["y"] += p["vy"] * dt
                if p["y"] > h + 8:
                    continue
                s = p["size"]
                c.create_polygon(petal_points(p["x"], p["y"], p["age"] * 140 + p["ph"] * 57, s * 2.2, s * 1.5),
                                 smooth=True, fill=fade, outline="")
            elif k == "ring":
                r = p["maxr"] * ease_out(u)
                c.create_oval(p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r, outline=fade, width=p["width"])
            elif k == "rocket":
                p["y"] += p["vy"] * dt
                c.create_line(p["x"], p["y"], p["x"], p["y"] + 9, fill=lerp_color(p["col"], P["bg"], 0.5), width=2)
                c.create_oval(p["x"] - 1.5, p["y"] - 1.5, p["x"] + 1.5, p["y"] + 1.5, fill="#ffffff", outline="")
            elif k == "star":
                s = p["size"] * math.sin(math.pi * u)
                c.create_polygon(star4(p["x"], p["y"], max(0.5, s)), fill=lerp_color(p["col"], P["bg"], u * 0.6), outline="")
            elif k == "line":
                g = ease_out(min(1.0, u * 2.2))
                ra, rb = p["r0"] + (p["r1"] - p["r0"]) * g * 0.5, p["r0"] + (p["r1"] - p["r0"]) * g
                x0, y0 = polar(p["x"], p["y"], ra, p["ang"]); x1, y1 = polar(p["x"], p["y"], rb, p["ang"])
                c.create_line(x0, y0, x1, y1, fill=fade, width=2 if u < 0.5 else 1)
            alive.append(p)
        self._parts = alive

    def _explode(self, p):
        cols = [p["col"], "#ffffff", "#ffd700"]
        self.fx_sparks(p["x"], p["y"], 28, cols, speed=(30, 120), life=(0.7, 1.3), size=(1.2, 2.2), grav=70)
        self.fx_ring(p["x"], p["y"], p["col"], 22, 0.5, 1)
        self._add_part(k="star", x=p["x"], y=p["y"], life=0.5, col="#ffffff", size=7)

    # ── ambient layers ──────────────────────────────────────────────────────
    def _amb_new(self, mode, w, h, prefill):
        r = random.random
        y = r() * h if prefill else -4
        p = {"x": r() * w, "y": y, "age": r() * 2 if prefill else 0.0, "ph": r() * 6.3,
             "size": 1 + r() * 2, "life": 1.2 + r() * 1.6, "vx": 0.0, "vy": 0.0}
        k = self.prefs.get("scale", 1.0)
        if mode == "sparkles":
            p.update(x=r() * w, y=r() * h, size=2 + r() * 3)
        elif mode == "sakura":
            p.update(x=r() * w * 0.8 - 10, vx=(8 + r() * 12) * k, vy=(14 + r() * 14) * k, size=1.8 + r() * 1.4)
        elif mode == "snow":
            p.update(vy=(10 + r() * 14) * k, size=1 + r() * 1.2)
        elif mode == "embers":
            p.update(y=h + 3 if not prefill else r() * h, vy=-(12 + r() * 20) * k, size=1 + r() * 1.3, life=1.6 + r() * 1.8)
        elif mode == "bubbles":
            p.update(y=h + 4 if not prefill else r() * h, vy=-(10 + r() * 12) * k, size=2 + r() * 2.2)
        elif mode == "fireflies":
            p.update(x=r() * w, y=r() * h, vx=(r() - .5) * 14, vy=(r() - .5) * 10, size=1.4 + r() * 1.2)
        elif mode == "matrix":
            p.update(vy=(36 + r() * 26) * k, ch=random.choice("01"), y=y - r() * h * 0.2)
        return p

    def _draw_ambient(self, c, w, h, S, P):
        mode = self.prefs.get("ambient", "sparkles")
        if mode == "none" or mode not in dict((m[0], 1) for m in AMBIENT_MODES):
            self._amb, self._amb_mode = [], None
            return
        if mode == "focus":
            if P["running"]:
                rng = random.Random(int(S["now"] * 10))
                cx, cy = w / 2, h / 2
                for _ in range(16):
                    a = rng.uniform(0, math.tau)
                    r0 = rng.uniform(0.66, 0.84); r1 = r0 + rng.uniform(0.12, 0.3)
                    c.create_line(cx + math.cos(a) * w * .5 * r0, cy + math.sin(a) * h * .55 * r0,
                                  cx + math.cos(a) * w * .5 * r1, cy + math.sin(a) * h * .55 * r1,
                                  fill=lerp_color(P["bg"], P["fg"], rng.uniform(0.12, 0.36)))
            return
        if mode != self._amb_mode:
            self._amb_mode = mode
            self._amb = [self._amb_new(mode, w, h, True) for _ in range(AMB_COUNT.get(mode, 8))]
        dt = S["dt"] if P["running"] else 0.0
        t = S["now"]
        for i, p in enumerate(self._amb):
            p["age"] += dt
            u = p["age"] / p["life"] if mode in ("sparkles", "embers") else 0.0
            if mode in ("sparkles", "embers") and u >= 1:
                self._amb[i] = p = self._amb_new(mode, w, h, False)
                if mode == "sparkles":
                    p["y"] = random.random() * h
                u = 0.0
            if mode == "fireflies":
                p["vx"] += random.uniform(-1, 1) * 30 * dt; p["vy"] += random.uniform(-1, 1) * 24 * dt
                p["vx"] = clamp(p["vx"], -16, 16); p["vy"] = clamp(p["vy"], -12, 12)
                if not 0 < p["x"] + p["vx"] * dt < w: p["vx"] *= -1
                if not 0 < p["y"] + p["vy"] * dt < h: p["vy"] *= -1
            p["x"] += p["vx"] * dt + (math.sin(p["age"] * 2 + p["ph"]) * 6 * dt if mode in ("snow", "embers", "bubbles") else 0)
            p["y"] += p["vy"] * dt
            if p["y"] > h + 8 or p["y"] < -10 or p["x"] > w + 10:
                self._amb[i] = p = self._amb_new(mode, w, h, False)
                if mode in ("sakura", "snow", "matrix"):
                    p["y"] = -4
            x, y, s = p["x"], p["y"], p["size"]
            if mode == "sparkles":
                a = math.sin(math.pi * u)
                c.create_polygon(star4(x, y, max(0.6, s * (0.4 + 0.6 * a))),
                                 fill=lerp_color(P["bg"], lerp_color(P["fg2"], "#ffffff", 0.55), 0.15 + 0.65 * a), outline="")
            elif mode == "sakura":
                c.create_polygon(petal_points(x, y, p["age"] * 90 + p["ph"] * 50, s * 2.4, s * 1.6), smooth=True,
                                 fill=lerp_color(P["bg"], PINKS[i % 4], 0.72), outline="")
            elif mode == "snow":
                c.create_oval(x - s, y - s, x + s, y + s, fill=lerp_color(P["bg"], "#ffffff", 0.6), outline="")
            elif mode == "embers":
                c.create_oval(x - s, y - s, x + s, y + s, fill=lerp_color(P["bg"], lerp_color(P["fg2"], "#ff9d00", .5), .85 * (1 - u)), outline="")
            elif mode == "bubbles":
                c.create_oval(x - s, y - s, x + s, y + s, outline=lerp_color(P["bg"], P["fg2"], 0.55))
                c.create_oval(x - s * .5, y - s * .55, x - s * .1, y - s * .15, fill=lerp_color(P["bg"], "#ffffff", 0.45), outline="")
            elif mode == "fireflies":
                pulse = 0.5 + 0.5 * math.sin(t * 3 + p["ph"])
                c.create_oval(x - s * 2.6, y - s * 2.6, x + s * 2.6, y + s * 2.6, fill=lerp_color(P["bg"], "#d8ff6a", 0.08 + 0.12 * pulse), outline="")
                c.create_oval(x - s, y - s, x + s, y + s, fill=lerp_color(P["bg"], "#e9ff9a", 0.35 + 0.6 * pulse), outline="")
            elif mode == "matrix":
                c.create_text(x, y, text=p["ch"], fill=lerp_color(P["bg"], P["fg"], 0.42), font=("Consolas", -7, "bold"))
