"""Game clock skin: Sekiro Duel.

Wolf fights Genichiro Ashina in the silvergrass.  The day is three deathblow marks: Genichiro's
posture bar fills through each third, and in the last one the armour comes off and the lightning
starts.  At the target the final deathblow lands.
"""
import math
import random

from .registry import ClockSpec
from ..art.effects import crackles
from ..art.fighter import blend, draw_fighter
from ..art.shinobi import KNEEL, THRUST, genichiro, katana, lightning, mark, silvergrass, wolf
from ..art.slayers import SWORD_CUT, SWORD_GUARD, SWORD_RAISE
from ..util import clamp, lerp_color, polar, star4

PHASES = 3


def sekiro_phase(pct, met=False):
    """(deathblow marks already taken, posture 0..1 of the mark being fought)."""
    if met:
        return PHASES, 1.0
    scaled = clamp(pct) * PHASES
    taken = min(PHASES - 1, int(scaled))
    return taken, min(1.0, scaled - taken)


CLOCKS = (
    ClockSpec("sekiro", "Sekiro Duel", "🗡", (250, 112), "game",
              "Wolf breaks Genichiro's posture through three deathblows; the last lands at your goal", finale="sekiro", order=40.6),
)


class SekiroClocks:

    def _draw_sekiro(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone

        def toned(color):
            return tone(color, P, 0.55)

        taken, posture = sekiro_phase(pct, met)
        last = taken >= PHASES - 1
        st = self._anim_state.setdefault("sekiro", {"taken": taken, "t0": -9.0})
        if st["taken"] != taken:
            st["taken"], st["t0"] = taken, now
        struck = clamp(1 - (now - st["t0"]) / 1.6)                        # a mark was just taken

        ground = h - 13
        sky_top = toned("#0a0c18" if not last else "#0b0a14")
        sky_bot = toned("#5a2c26" if met else ("#2c2c4a" if last else "#324461"))
        for i in range(8):
            c.create_rectangle(0, ground * i / 8, w, ground * (i + 1) / 8 + 1, fill=lerp_color(sky_top, sky_bot, i / 7), outline="")
        mx, my, mr = w * 0.5, h * 0.50, h * 0.21
        c.create_oval(mx - mr * 1.2, my - mr * 1.2, mx + mr * 1.2, my + mr * 1.2, fill=lerp_color(sky_bot, "#cfd8e8", 0.16), outline="")
        c.create_oval(mx - mr, my - mr, mx + mr, my + mr, fill=toned("#c8574a" if met else "#cfd3c8"), outline="")
        c.create_polygon(0, ground, 0, ground - 16, w * 0.10, ground - 23, w * 0.17, ground - 12, w * 0.33, ground - 17,
                         w * 0.5, ground - 7, w * 0.68, ground - 15, w * 0.83, ground - 10, w, ground - 21, w, ground,
                         fill=toned("#141726"), outline="")
        silvergrass(c, 0, w, ground, h * 0.17, t, 26, toned("#3c3b34"), toned("#8d8977"), seed=4)
        c.create_rectangle(0, ground, w, h, fill=toned("#17140f"), outline="")
        if last and not met and run and int(now * 1.4) % 4 == 0:          # the sky answers Genichiro
            lightning(c, w * 0.84, -3, w * 0.74, ground - 50, int(now * 11), h * 0.017, tone=toned)

        u = h * 0.645 / 118.0
        left, right = w * 0.31, w * 0.69
        cycle = now % 2.4
        wolf_turn = int(now / 2.4) % 2 == 0
        swing = clamp((cycle - 0.55) / 0.35)                              # raise, then cut
        cut = clamp((cycle - 0.95) / 0.14)
        away = clamp((cycle - 1.35) / 0.5)
        if met:
            wolf_pose, wolf_blade = THRUST
            gen_pose, gen_blade = KNEEL
            left = right - 66 * u
        else:
            def attack():
                if cycle < 0.95:
                    return (blend(SWORD_GUARD[0], SWORD_RAISE[0], swing),
                            SWORD_GUARD[1] + (SWORD_RAISE[1] - SWORD_GUARD[1]) * swing)
                pose = blend(blend(SWORD_RAISE[0], SWORD_CUT[0], cut), SWORD_GUARD[0], away)
                angle = SWORD_RAISE[1] + (74 - SWORD_RAISE[1]) * cut
                return pose, angle + (SWORD_GUARD[1] - angle) * away
            parry = (SWORD_GUARD[0], 24.0 if 0.95 < cycle < 1.35 else SWORD_GUARD[1])
            moving = attack() if run else SWORD_GUARD
            wolf_pose, wolf_blade = moving if wolf_turn else parry
            gen_pose, gen_blade = parry if wolf_turn else moving
            recoil = clamp(1 - abs(cycle - 1.12) / 0.2) * 4 * u if run else 0.0
            left -= recoil
            right += recoil

        foe = genichiro(armoured=not last)
        P_gen = draw_fighter(c, right, ground, u, gen_pose, foe, face=-1, tone=toned, shout=last and not met)
        katana(c, P_gen, u, -gen_blade, glow=toned("#ffb43c") if last and not met and run else None)
        if last and not met and run:
            crackles(c, right, ground, u, toned("#ffdc7a"), now, n=3, seed=9)
        P_wolf = draw_fighter(c, left, ground, u, wolf_pose, wolf(), face=1, tone=toned, shout=met)
        katana(c, P_wolf, u, wolf_blade)

        if run and not met and 1.06 < cycle < 1.36:                       # steel on steel
            k = 1 - (cycle - 1.06) / 0.3
            sx, sy = w * 0.5, ground - 66 * u
            rng = random.Random(int(now / 2.4))
            for _ in range(13):
                a, r = rng.uniform(0, 360), rng.uniform(8, 25) * k + 3
                c.create_line(*polar(sx, sy, 2, a), *polar(sx, sy, r, a), fill=rng.choice(("#ffd36a", "#fff2c0", "#ff9a3a")), width=1)
            c.create_polygon(star4(sx, sy, 3 + 8 * k), fill="#fffbe8", outline="")
        if met:
            chest = P_gen["chest"]
            for i in range(10):                                           # a spray from the deathblow
                ph = (now * 0.9 + i * 0.1) % 1.0
                a = 40 + i * 11
                x, y = polar(chest[0], chest[1], 5 + 26 * ph, a)
                r = max(0.6, 2.4 * (1 - ph))
                c.create_oval(x - r, y + 16 * ph * ph - r, x + r, y + 16 * ph * ph + r, fill="#d0141e", outline="")
        if met:
            self._deathblow_kanji(c, w * 0.17, h * 0.55, h * 0.25, toned("#e01a22"))
        elif struck > 0:
            self._deathblow_kanji(c, w * 0.5, h * 0.52, h * (0.30 + 0.12 * struck), toned("#e01a22"))

        px = self._fit(S["text"], w * 0.46, h * 0.19)
        self._vy_outlined(c, w / 2, h * 0.115, S["text"], px, P["fg"] if run or met else P["muted"], P)
        for i in range(PHASES):
            mark(c, 11 + i * 13, h * 0.095, 4.0, t, alive=i >= taken)
        if not met:
            self._vy_outlined(c, w - 19, h * 0.095, f"{int(pct * 100)}%", max(8, h * 0.085), P["muted"], P)
        bw, by = w * 0.34, h * 0.250                                      # posture fills from the middle out
        c.create_rectangle(w / 2 - bw, by - 2, w / 2 + bw, by + 2, fill=toned("#15100c"), outline=toned("#6a5a3c"))
        fill = bw * posture
        hot = lerp_color("#e8a634", "#ff4a22", clamp((posture - 0.55) / 0.45))
        if fill > 0.5:
            c.create_rectangle(w / 2 - fill, by - 2, w / 2 + fill, by + 2, fill=toned(hot), outline="")
        c.create_polygon(star4(w / 2, by, 4.5 + (2.5 * abs(math.sin(t * 9)) if posture > 0.85 else 0)), fill=toned("#ffe9b0"), outline="")

        label = "SHINOBI EXECUTION" if met else ("GENICHIRO · WAY OF TOMOE" if last else "GENICHIRO ASHINA")
        lpx = self._fit(label, w * 0.84, max(8, h * 0.085))
        self._vy_outlined(c, w / 2, h - 7, label, lpx, toned("#ff8a7a" if met else ("#ffdc7a" if last else "#e8dcc0")), P)

    @staticmethod
    def _deathblow_kanji(c, x, y, size, color):
        """The two red characters of a deathblow."""
        font = ("Yu Mincho", -max(10, int(size)), "bold")
        d = max(1, int(size / 18))
        for dx, dy in ((-d, 0), (d, 0), (0, -d), (0, d), (-d, -d), (d, d), (d, -d), (-d, d)):
            c.create_text(x + dx, y + dy, text="忍殺", fill="#12040a", font=font)
        c.create_text(x, y, text="忍殺", fill=color, font=font)
