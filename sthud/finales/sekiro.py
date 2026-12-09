"""Sekiro scene: deflects in the silvergrass, the lightning reversal, the deathblow.

The reversal is staged as the game plays it: Genichiro leaps, a column of gold lightning comes down to
the blade and stretches along it, and he hurls it; Wolf jumps and takes it in mid-air (held in slow
motion), strikes before landing, and it goes back and leaves Genichiro shocked.
"""
import math
import random

from .registry import FinaleSpec
from ..art.effects import crackles
from ..art.fighter import blend, draw_fighter
from ..art.shinobi import KNEEL, THRUST, blaze, burst, genichiro, katana, lightning, mark, shock_kanji, silvergrass, wolf
from ..art.slayers import SWORD_CUT, SWORD_GUARD, SWORD_RAISE
from ..sound import (SEKIRO_BOLT, SEKIRO_CATCH, SEKIRO_CLASHES, SEKIRO_DEATHBLOW, SEKIRO_HURL, SEKIRO_REVERSAL,
                     SEKIRO_UNARMOUR)
from ..util import clamp, ease_in, ease_out, lerp, lerp_color, polar, star4


SCENES = (
    FinaleSpec('sekiro', 'SHINOBI EXECUTION', 'immortality severed: target met', appear=SEKIRO_DEATHBLOW + 0.55, sound="deathblow"),
)

_BROKEN = SEKIRO_REVERSAL + 0.65                      # Genichiro is down on one knee
# (from, to, words): what the player has to do, as it happens
_CALLS = ((SEKIRO_BOLT, SEKIRO_HURL - 0.2, "LIGHTNING!"), (SEKIRO_HURL - 0.2, SEKIRO_CATCH, "JUMP"),
          (SEKIRO_CATCH, SEKIRO_REVERSAL, "CAUGHT IN MID-AIR"), (SEKIRO_REVERSAL, SEKIRO_REVERSAL + 0.9, "LIGHTNING REVERSAL!"))


def _mix(a, b, k):
    """Blend two (pose, blade angle) stances."""
    k = clamp(k)
    return blend(a[0], b[0], k), a[1] + (b[1] - a[1]) * k


class SekiroScenes:

    def _fin_sekiro(self, c, W, H, u, t, P, info):
        done = t - SEKIRO_DEATHBLOW                                      # >= 0 once the blade is in
        bolt = clamp(1 - abs(t - SEKIRO_BOLT) / 0.28)
        back = clamp(1 - (t - SEKIRO_REVERSAL) / 0.4) if t >= SEKIRO_REVERSAL else 0.0
        stab = clamp(1 - done / 0.4) if done >= 0 else 0.0
        caught = clamp(1 - abs(t - SEKIRO_CATCH) / 0.18)
        held = clamp((t - SEKIRO_CATCH) / (SEKIRO_REVERSAL - SEKIRO_CATCH)) if SEKIRO_CATCH <= t < SEKIRO_REVERSAL else -1.0
        flash = max(bolt * 0.35, caught * 0.4, back * 0.55, stab)
        clash = next((s for s in reversed(SEKIRO_CLASHES) if 0 <= t - s < 0.28), None)
        quake = (7 * back + 10 * stab + (3 if clash is not None else 0)) * u
        rng = random.Random(int(t * 31))
        sx, sy = rng.uniform(-quake, quake), rng.uniform(-quake, quake)

        red = clamp(done / 0.5) if done >= 0 else 0.0
        warm = 0.0 if held < 0 else 0.55 + 0.25 * held                   # the whole field lit gold
        glare = "#ffffff" if done >= 0 else "#ffedc0"
        top = lerp_color(lerp_color(lerp_color("#070a18", "#14040a", red), "#3a2410", warm), glare, flash)
        bot = lerp_color(lerp_color(lerp_color("#3a4d70", "#6a201c", red), "#a8742c", warm), glare, flash)
        self._fin_sky(c, W, H, top, bot)
        self._fin_stars(c, W, H, t, n=30, base=top)
        mx, my, mr = W * 0.5 + sx * 0.3, H * 0.50, 108 * u
        c.create_oval(mx - mr * 1.16, my - mr * 1.16, mx + mr * 1.16, my + mr * 1.16, fill=lerp_color(bot, "#dfe6f4", 0.18), outline="")
        c.create_oval(mx - mr, my - mr, mx + mr, my + mr, fill=lerp_color(lerp_color("#d6d9cc", "#cf5546", red), glare, max(flash, warm * 0.6)), outline="")
        gy = H * 0.885 + sy
        c.create_polygon(0, H, 0, gy - 74 * u, W * 0.10, gy - 104 * u, W * 0.18, gy - 58 * u, W * 0.34, gy - 76 * u, W * 0.5, gy - 30 * u,
                         W * 0.68, gy - 66 * u, W * 0.83, gy - 46 * u, W, gy - 98 * u, W, H, fill="#121524", outline="")
        silvergrass(c, 0, W, gy - 6 * u, 74 * u, t, 70, "#46453c", "#8f8b78", seed=2, wind=1.0 + flash)
        c.create_rectangle(0, gy, W, H, fill="#15120e", outline="")

        uf = 1.95 * u
        armoured = t < SEKIRO_UNARMOUR
        wx, gx, wy, gny = W * 0.33, W * 0.67, gy, gy
        wolf_st, gen_st = SWORD_GUARD, SWORD_GUARD
        gen_glow = wolf_glow = None
        if t < SEKIRO_UNARMOUR:                                          # a quickening exchange of cuts
            close = ease_out(clamp(t / SEKIRO_CLASHES[0]))
            wx, gx = W * (0.24 + 0.155 * close), W * (0.76 - 0.155 * close)
            for i, s in enumerate(SEKIRO_CLASHES):
                d = t - s
                if -0.3 <= d < 0.3:
                    move = (_mix(SWORD_GUARD, SWORD_RAISE, (d + 0.3) / 0.18) if d < -0.12
                            else _mix(_mix(SWORD_RAISE, (SWORD_CUT[0], 74.0), (d + 0.12) / 0.12), SWORD_GUARD, (d - 0.08) / 0.22))
                    guard = (SWORD_GUARD[0], 26.0)
                    wolf_st, gen_st = (move, guard) if i % 2 == 0 else (guard, move)
                    push = clamp(1 - abs(d - 0.05) / 0.2) * 15 * u
                    wx, gx = wx - push, gx + push
        elif t < _BROKEN:                                                # armour off, then the lightning
            part = clamp((t - SEKIRO_UNARMOUR) / 0.25)
            wx, gx = W * (0.38 - 0.11 * part), W * (0.62 + 0.11 * part)
            leap = ease_out(clamp((t - SEKIRO_UNARMOUR - 0.15) / 0.4))   # Genichiro: up, calls it, hurls it, lands
            drop = ease_in(clamp((t - SEKIRO_HURL - 0.2) / 0.55))
            gny = gy - 70 * u * leap * (1 - drop)
            if t < SEKIRO_HURL - 0.08:
                gen_st = _mix(SWORD_GUARD, SWORD_RAISE, leap)
            elif t < SEKIRO_REVERSAL:
                gen_st = _mix(_mix(SWORD_RAISE, SWORD_CUT, (t - SEKIRO_HURL + 0.08) / 0.12), SWORD_GUARD, drop)
            else:                                                        # struck by his own lightning
                gen_st = _mix(SWORD_GUARD, KNEEL, ease_in(clamp((t - SEKIRO_REVERSAL - 0.2) / 0.4)))
                gx += math.sin(t * 90) * 5 * u
            up = ease_out(clamp((t - SEKIRO_HURL + 0.25) / 0.5))         # Wolf: up, hangs while time slows, strikes
            land = ease_in(clamp((t - SEKIRO_REVERSAL - 0.15) / 0.4))
            wy = gy - (66 * up + 12 * max(held, 0.0 if t < SEKIRO_REVERSAL else 1.0)) * u * (1 - land)
            if t < SEKIRO_REVERSAL - 0.12:
                wolf_st = _mix(SWORD_GUARD, SWORD_RAISE, up)
            else:
                wolf_st = _mix(_mix(SWORD_RAISE, (SWORD_CUT[0], 88.0), (t - SEKIRO_REVERSAL + 0.04) / 0.1), SWORD_GUARD, land)
            gen_glow = "#ffb43c" if SEKIRO_BOLT <= t < SEKIRO_HURL else None
            wolf_glow = "#ffb43c" if SEKIRO_CATCH <= t < SEKIRO_REVERSAL + 0.1 else None
        else:                                                            # posture broken: the deathblow
            rush = ease_in(clamp((t - _BROKEN - 0.25) / (SEKIRO_DEATHBLOW - _BROKEN - 0.25)))
            gx = W * 0.64
            gen_st = KNEEL
            wx = W * 0.28 + (gx - 78 * uf - W * 0.28) * rush
            wolf_st = _mix(SWORD_GUARD, THRUST, rush * 1.4)

        if SEKIRO_BOLT - 0.04 <= t < SEKIRO_BOLT + 0.5:                  # the column from the sky, behind him
            thin = 1 - 0.7 * clamp((t - SEKIRO_BOLT) / 0.5)
            blaze(c, gx + 104 * u + sx, -20 * u, gx + 64 * u + sx, gy, 25 * u * thin, int(t * 18))
        if held >= 0:                                                    # caught: it bursts out of him, slowly
            burst(c, wx + sx + 6 * u, wy - 62 * uf, (95 + 165 * ease_out(held)) * u, 40 + int(t * 9), 2.2 * u)

        P_gen = draw_fighter(c, gx + sx, gny, uf, gen_st[0], genichiro(armoured), face=-1, shout=not armoured and done < 0)
        gen_tip = katana(c, P_gen, uf, -gen_st[1], glow=gen_glow)
        P_wolf = draw_fighter(c, wx + sx, wy, uf, wolf_st[0], wolf(), face=1, shout=t >= SEKIRO_REVERSAL - 0.1)
        wolf_tip = katana(c, P_wolf, uf, wolf_st[1], glow=wolf_glow)

        if clash is not None:                                            # sparks of a deflect
            k = 1 - (t - clash) / 0.28
            x, y = (wx + gx) / 2 + sx, gy - 68 * uf
            spray = random.Random(int(clash * 100))
            for _ in range(34):
                a, r = spray.uniform(0, 360), spray.uniform(20, 105) * u * (1.15 - k) + 10 * u
                c.create_line(*polar(x, y, r * 0.35, a), *polar(x, y, r, a), fill=spray.choice(("#ffd36a", "#fff2c0", "#ff9a3a")),
                              width=max(1.0, 3 * u * k))
            c.create_polygon(star4(x, y, (12 + 34 * k) * u), fill="#fffbe8", outline="")
        if abs(t - SEKIRO_UNARMOUR) < 0.3:                               # armour flung off
            k = (t - SEKIRO_UNARMOUR + 0.3) / 0.6
            for i in range(14):
                x, y = polar(gx + sx, gy - 55 * uf, (20 + 190 * k) * u, i * 26 + 8)
                s = (9 + i % 3 * 4) * u * (1 - 0.5 * k)
                c.create_polygon(x - s, y - s * 0.4, x + s * 0.6, y - s, x + s, y + s * 0.5, x - s * 0.4, y + s,
                                 fill="#33262a", outline="#a4342a")
        seed = int(t * 20)
        if SEKIRO_BOLT + 0.12 <= t < SEKIRO_HURL:                        # it stretches out along the raised blade
            grow = ease_out(clamp((t - SEKIRO_BOLT - 0.12) / 0.4))
            hx, hy = P_gen["ha_f"]
            reach = 1.0 + 0.45 * grow
            blaze(c, hx, hy, hx + (gen_tip[0] - hx) * reach, hy + (gen_tip[1] - hy) * reach, (5 + 7 * grow) * u, seed)
            crackles(c, gx + sx, gny, uf, "#ffdc7a", t, n=5, seed=3)
        if SEKIRO_HURL <= t < SEKIRO_CATCH:                              # ... and is swung down at Wolf
            go = clamp((t - SEKIRO_HURL) / (SEKIRO_CATCH - SEKIRO_HURL))
            a, b = gen_tip, P_wolf["chest"]
            head = (lerp(a[0], b[0], go), lerp(a[1], b[1], go))
            tail = (lerp(a[0], b[0], go * 0.12), lerp(a[1], b[1], go * 0.12))
            blaze(c, tail[0], tail[1], head[0], head[1], 17 * u, seed)
        if held >= 0:                                                    # held: down through the sky into the blade
            slow = int(t * 9)
            lightning(c, wolf_tip[0] + 36 * u, -10, wolf_tip[0], wolf_tip[1], slow + 3, 4.5 * u, forks=3)
            hx, hy = P_wolf["ha_f"]
            blaze(c, hx, hy, hx + (wolf_tip[0] - hx) * 1.25, hy + (wolf_tip[1] - hy) * 1.25, 6 * u, slow + 8)
            crackles(c, wx + sx, wy, uf, "#fff2c0", t * 0.5, n=9, seed=2)
        if SEKIRO_REVERSAL <= t < SEKIRO_REVERSAL + 0.5:                 # struck before landing: it goes back
            k = (t - SEKIRO_REVERSAL) / 0.5
            reach = ease_out(clamp(k / 0.2))
            target = P_gen["chest"]
            end = (lerp(wolf_tip[0], target[0], reach), lerp(wolf_tip[1], target[1], reach))
            blaze(c, wolf_tip[0], wolf_tip[1], end[0], end[1], (22 - 17 * k) * u, int(t * 24))
            if reach >= 1:
                burst(c, target[0], target[1], (60 + 90 * k) * u, 7 + int(t * 20), 1.8 * u * (1 - 0.5 * k), arms=9)
        if SEKIRO_REVERSAL + 0.12 <= t < SEKIRO_DEATHBLOW:               # shocked, as the game marks it
            crackles(c, gx + sx, gny, uf, "#ffdc7a", t, n=6, seed=6)
            pop = clamp(1 - (t - SEKIRO_REVERSAL - 0.12) / 0.22)
            head = P_gen["head"]
            shock_kanji(c, head[0] + 4 * u, head[1] - 74 * u, (34 + 16 * pop) * u)
        if _BROKEN <= t < SEKIRO_DEATHBLOW:
            mark(c, P_gen["chest"][0] - 6 * u, P_gen["chest"][1], 9 * u, t)

        if done >= 0:                                                    # the spray, then the two characters
            x, y = P_gen["chest"]
            spray = random.Random(11)
            for _ in range(46):
                a, v, life = spray.uniform(25, 165), spray.uniform(60, 260), spray.uniform(0.5, 1.3)
                age = done % 1.7 if done > 1.7 else done
                if age > life:
                    continue
                px, py = polar(x, y, v * u * ease_out(age / life), a)
                py += 190 * u * age * age
                r = spray.uniform(1.8, 5.2) * u * (1 - age / life)
                c.create_oval(px - r, py - r, px + r, py + r, fill=spray.choice(("#c8101a", "#e8202a", "#8a0a12")), outline="")
            if done > 0.12:
                k = ease_out(clamp((done - 0.12) / 0.3))
                self._deathblow_kanji(c, W / 2 + sx, H * 0.37, (190 - 82 * k) * u, lerp_color("#ffffff", "#e8141e", k))
            for i in range(18):                                          # petals of silvergrass on the wind
                ph = (done * 0.22 + i * 0.137) % 1.0
                px = ph * W * 1.2 - W * 0.1
                py = H * (0.22 + 0.62 * ((i * 0.618) % 1.0)) + math.sin(t * 3 + i) * 9 * u
                c.create_line(px, py, px + 9 * u, py + 3 * u, fill="#ded6bc", width=max(1.0, 2 * u), capstyle="round")
        else:
            self._sekiro_hud(c, W, u, t)
            for start, stop, words in _CALLS:
                if start <= t < stop:
                    pop = 1 + 0.35 * clamp(1 - (t - start) / 0.14)
                    big = words.endswith("REVERSAL!")
                    px = self._fit_exact(words, W * 0.8, (31 if big else 24) * u * pop)
                    self._fin_text(c, W / 2, H - 25 * u, words, px, "#ffffff" if big else "#ffe6a0", edge="#4a2600")

    def _sekiro_hud(self, c, W, u, t):
        """Genichiro's name, marks and posture, as the game shows them."""
        levels = [(s, 0.13 * (i + 1)) for i, s in enumerate(SEKIRO_CLASHES)] + [(SEKIRO_REVERSAL, 1.0)]
        posture = max([v for s, v in levels if t >= s], default=0.04)
        left, y = W * 0.18, 56 * u
        c.create_text(left, y - 24 * u, text="Genichiro Ashina", anchor="w", fill="#f0e6cc",
                      font=("Yu Mincho", -max(10, int(19 * u)), "bold"))
        for i in range(2):
            mark(c, left + (8 + i * 22) * u, y - 44 * u, 6.5 * u, t, alive=True)
        half = W * 0.32
        c.create_rectangle(W / 2 - half, y - 5 * u, W / 2 + half, y + 5 * u, fill="#140e0a", outline="#8a744a")
        hot = lerp_color("#e8a634", "#ff3a1c", clamp((posture - 0.5) / 0.5))
        c.create_rectangle(W / 2 - half * posture, y - 4 * u, W / 2 + half * posture, y + 4 * u,
                           fill=hot if posture < 1 or int(t * 10) % 2 else "#ffffff", outline="")
        c.create_polygon(star4(W / 2, y, (11 + (6 if posture >= 1 else 0)) * u), fill="#ffe9b0", outline="")
