"""Anime clock skin: Saiyan Clash.

Goku and Vegeta close in from both sides.  The day is split into eight equal steps, one form each:
Goku up to Perfect Ultra Instinct, Vegeta (by way of Majin and Blue Evolved) up to Ultra Ego.  When the target is met
their fists collide.
"""
import math
import random

from .registry import ClockSpec
from ..art import sprites
from ..art.effects import aura, crackles, motes
from ..art.fighter import DASH, PUNCH, STANCE, blend, draw_fighter
from ..art.saiyans import GOKU_FORMS, STAGE_COUNT, VEGETA_FORMS, goku, vegeta
from ..util import clamp, ease_out, lerp_color, polar, star4


def saiyan_stage(pct, met=False):
    """Which of the stages a day that is pct (0..1) done has reached."""
    return STAGE_COUNT - 1 if met else min(STAGE_COUNT - 1, max(0, int(pct * STAGE_COUNT)))


CLOCKS = (
    ClockSpec("saiyan", "Saiyan Clash", "👊", (250, 112), "adv",
              "Goku climbs to Ultra Instinct, Vegeta to Ultra Ego, then they punch at your goal", finale="saiyan", order=40.5),
)


class SaiyanClocks:

    def _draw_saiyan(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone

        def toned(color):
            return tone(color, P, 0.55)

        stage = saiyan_stage(pct, met)
        gform, vform = GOKU_FORMS[stage], VEGETA_FORMS[stage]
        st = self._anim_state.setdefault("saiyan", {"stage": stage, "t0": -9.0})
        if st["stage"] != stage:
            st["stage"], st["t0"] = stage, now
        change = clamp(1 - (now - st["t0"]) / 1.3)                       # just transformed

        sky_top = toned("#070a18")
        ground = h - 13
        glows = (gform.aura or "#3d5a8a", vform.aura or "#3d5a8a")
        bottoms = [toned(lerp_color("#141c38", g, 0.26)) for g in glows]
        for j in range(6):                                               # each side glows with its fighter
            sky_bot = lerp_color(bottoms[0], bottoms[1], clamp((j - 1) / 3.0))
            for i in range(8):
                c.create_rectangle(w * j / 6, ground * i / 8, w * (j + 1) / 6 + 1, ground * (i + 1) / 8 + 1,
                                   fill=lerp_color(sky_top, sky_bot, i / 7), outline="")
        c.create_polygon(0, h, 0, ground - 3, w * 0.12, ground - 9, w * 0.2, ground, w * 0.8, ground, w * 0.9, ground - 11,
                         w, ground - 4, w, h, fill=toned("#241c22"), outline="")
        c.create_line(0, ground, w, ground, fill=toned("#4a3a3c"))

        u = h * 0.645 / 118.0
        mid = w / 2
        start, close = 40 * u + 3, mid - 41 * u
        punching = 0.0
        if met:
            beat = (now % 2.4) / 2.4                                     # strike, hold, pull back, strike again
            punching = 1.0 if beat < 0.66 else (1 - ease_out((beat - 0.66) / 0.18) if beat < 0.84 else ease_out((beat - 0.84) / 0.16))
            pose = blend(DASH, PUNCH, punching)
            x = mid - (49 * u) - (1 - punching) * 13 * u
        else:
            pose = blend(STANCE, DASH, clamp((pct - 0.93) / 0.07))
            x = start + (close - start) * clamp(pct)
        floating = (math.sin(t * 2.3) * 1.2 - 1.5) if gform.aura and run else 0.0
        mid_bg = lerp_color(sky_top, lerp_color(bottoms[0], bottoms[1], 0.5), 0.65)
        # hand-drawn fighters, if their pictures are on this computer
        art_h = h * 0.70
        goku_art = f"goku_{'crouch' if met or pct > 0.93 else 'back' if change > 0.15 else 'stance'}_{gform.key}"
        vegeta_art = f"vegeta_guard_{vform.key}"
        art = sprites.available(goku_art, vegeta_art)
        if art and met:                                                  # lunge until fist meets fist
            lunge = (1 - punching) * 13 * u
            x_goku = mid - 0.32 * sprites.size(goku_art, art_h)[0] - 11 - lunge
            x_vegeta = mid + 0.19 * sprites.size(vegeta_art, art_h)[0] + 11 + lunge
        if art:                                                          # both auras first, so neither covers a fighter
            for side, form, fx_ in ((1, gform, x_goku if met else x), (-1, vform, x_vegeta if met else w - x)):
                flames = f"aura_{(form.aura or '#000000')[1:]}_{int(t * 9 + side) % 3}"
                if sprites.available(flames):
                    sprites.draw(c, flames, fx_, ground + 4, art_h * 1.08 * form.swell * (1 + 0.12 * (change > 0.15)),
                                 fade=0.0 if run else 0.55)
        for side, form, make, fx_ in ((1, gform, goku, x), (-1, vform, vegeta, w - x)):
            look = make(form)
            bg_here = lerp_color(sky_top, bottoms[side < 0], 0.65)
            fy = ground + (floating if side > 0 else -floating - 3 if floating else 0)
            if art and met:
                fx_ = x_goku if side > 0 else x_vegeta
            if form.aura and not art:
                aura(c, fx_, fy, u * (1 + 0.18 * change) * form.swell, toned(form.aura), bg_here, t, flame=form.flame, seed=side)
            if art:
                # the crouch reference faces left, so it is mirrored to face his rival
                sprites.draw(c, goku_art if side > 0 else vegeta_art, fx_, fy + 2, art_h,
                             flip=side > 0 and "_crouch_" in goku_art, fade=0.0 if run else 0.55)
            else:
                draw_fighter(c, fx_, fy, u, pose, look, face=side, tone=toned, shout=met or change > 0.15)
            if form.bolts and run:
                crackles(c, fx_, fy, u, toned("#9fe6ff"), now, n=3, seed=side + 2)
            if form.sparks and run:
                motes(c, fx_, fy, u, toned(lerp_color(form.aura, "#ffffff", 0.55)), t, n=6, seed=side)
            if change > 0:
                for k in (0.0, 0.35):
                    r = (12 + 62 * (1 - change) + 40 * k) * u
                    c.create_oval(fx_ - r, fy - 58 * u - r, fx_ + r, fy - 58 * u + r,
                                  outline=lerp_color(bg_here, "#ffffff", change * (1 - k)), width=max(1, 3 * change))

        if met:                                                          # fists meet in the middle
            iy = ground + 2 - 0.58 * art_h if art else ground - 67 * u
            power = punching ** 2
            for k in range(3):
                ph = (now * 1.3 + k / 3.0) % 1.0
                r = (6 + ph * 62) * u * (0.4 + 0.6 * power)
                c.create_oval(mid - r * 0.72, iy - r, mid + r * 0.72, iy + r, outline=lerp_color("#ffffff", mid_bg, ph),
                              width=max(1, 2.6 * (1 - ph)))
            rng = random.Random(int(now * 16))
            for _ in range(int(11 * power) + 3):
                a = rng.uniform(0, 360)
                c.create_line(*polar(mid, iy, 6 * u, a), *polar(mid, iy, rng.uniform(16, 40) * u, a), fill="#ffffff", width=1)
            c.create_polygon(star4(mid, iy, (7 + 12 * power) * u), fill="#ffffff", outline="")

        px = self._fit(S["text"], w * 0.46, h * 0.19)
        self._vy_outlined(c, mid, h * 0.115, S["text"], px, P["fg"] if run or met else P["muted"], P)
        if not met:
            self._vy_outlined(c, w - 19, h * 0.095, f"{int(pct * 100)}%", max(8, h * 0.085), P["muted"], P)
        for form, cx in ((gform, w * 0.255), (vform, w * 0.745)):         # whose form is which
            lpx = self._fit(form.label, w * 0.46, max(8, h * 0.085))
            self._vy_outlined(c, cx, h - 9.5, form.label, lpx, toned(lerp_color(form.aura or "#dfe6ff", "#ffffff", 0.4)), P)
        seg = w / STAGE_COUNT
        for i, (g, v) in enumerate(zip(GOKU_FORMS, VEGETA_FORMS)):       # one pip per stage, half each
            for k, f in enumerate((g, v)):
                fill = toned(f.aura or "#8a86a0") if i <= stage else toned("#2a2a3a")
                c.create_rectangle(i * seg + 1.5 + k * (seg - 3) / 2, h - 2.5, i * seg + 1.5 + (k + 1) * (seg - 3) / 2, h,
                                   fill=fill, outline="")
