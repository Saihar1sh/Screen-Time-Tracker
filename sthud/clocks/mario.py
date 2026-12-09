"""Game clock skin: Super Mario.

Mario runs the level while time counts: question blocks, goombas and pipes.  Near the target the
flagpole and castle scroll in, and at the target he rides the flag down.
"""
import math

from .registry import ClockSpec
from ..art import mario
from ..util import clamp, ease_out, lerp, lerp_color

FINISH = 0.94                      # the share of the target at which the flag comes into view


CLOCKS = (
    ClockSpec("mario", "Super Mario", "🍄", (250, 112), "game",
              "Mario runs the level all day and rides the flag down at your goal", finale="mario", order=40.7),
)


class MarioClocks:

    def _draw_mario(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone

        def toned(color):
            return tone(color, P, 0.55)

        k = h / 112.0
        px = 1.75 * k                                                  # one sprite pixel
        ground = h - 17 * k
        end = clamp((pct - FINISH) / (1 - FINISH))                     # 0 until the flag appears
        running_level = not met and pct < FINISH
        flag_x = lerp(w + 30 * k, w * 0.70, 1.0 if met else end)
        scroll = t * 36 * k if running_level else -flag_x

        c.create_rectangle(0, 0, w, ground, fill=toned(mario.SKY), outline="")
        span = w + 90 * k
        for i, (base, y, s) in enumerate(((0.12, 0.34, 7.0), (0.60, 0.43, 5.5))):
            mario.cloud(c, (base * span - scroll * 0.18) % span - 45 * k, h * y, s * k, toned)
        mario.hill(c, (w * 0.75 - scroll * 0.35) % span - 45 * k, ground, 40 * k, 25 * k, toned)

        x = w * 0.28
        lift = 0.0
        if running_level:
            period = 330 * k
            for spot, kind in ((70, "question"), (180, "goomba"), (265, "pipe")):
                ox = (spot * k - scroll) % period - 30 * k
                while ox < w + 30 * k:
                    d = (ox - x) / k                                   # distance ahead of Mario
                    if kind == "question":
                        hit = -16 < d < 12
                        bump = math.sin(clamp((12 - d) / 14) * math.pi) * 4 * k if d < 12 else 0.0
                        y = ground - 62 * k - bump
                        mario.block(c, ox - 6 * k, y, 12 * k, "used" if d < 2 else "question", t, toned)
                        mario.block(c, ox - 18 * k, ground - 62 * k, 12 * k, "brick", t, toned)
                        mario.block(c, ox + 6 * k, ground - 62 * k, 12 * k, "brick", t, toned)
                        if hit and d < 2:
                            mario.coin(c, ox, y - (4 + (2 - d)) * k, 4.5 * k, t, toned)
                        if -24 < d < 22:
                            lift = max(lift, math.sin(clamp((22 - d) / 46) * math.pi) * 22 * k)
                    elif kind == "goomba":
                        mario.goomba(c, ox, ground, 1.35 * k, int(t * 5), toned, squashed=d < -4)
                        if -18 < d < 36:
                            lift = max(lift, math.sin(clamp((36 - d) / 54) * math.pi) * 30 * k)
                    else:
                        mario.pipe(c, ox, ground, 18 * k, 19 * k, toned)
                        if -24 < d < 34:
                            lift = max(lift, math.sin(clamp((34 - d) / 58) * math.pi) * 32 * k)
                    ox += period
        else:
            mario.castle(c, flag_x + 40 * k, ground, 6.4 * k, toned)
        mario.ground_bricks(c, 0, w, ground, h - 5 * k, scroll, 12 * k, toned)

        if met:
            since = now - self._anim_state.setdefault("mario_met", now)
            slide = ease_out(clamp(since / 1.8))
            mario.flagpole(c, flag_x, ground, 60 * k, slide, toned)
            if slide < 1:
                mario.hero(c, flag_x - 8 * k, lerp(ground - 32 * k, ground - 5 * k, slide), px, mario.JUMP, 1, toned)
            else:
                hop = abs(math.sin(t * 5)) * 7 * k if run else 0.0
                mario.hero(c, flag_x - 24 * k, ground - hop, px, mario.JUMP if hop > 2 else mario.STAND, 1, toned)
            for i in range(3):                                         # fireworks over the castle
                ph = (now * 0.7 + i / 3.0) % 1.0
                fx, fy = w * (0.13 + 0.17 * i), h * (0.42 + 0.07 * (i % 2))
                col = ("#ffe45c", "#ff6a5a", "#8cff9c")[i]
                for j in range(8):
                    a = j * math.tau / 8
                    c.create_line(fx + math.cos(a) * 9 * ph * k, fy + math.sin(a) * 9 * ph * k, fx + math.cos(a) * 15 * ph * k,
                                  fy + math.sin(a) * 15 * ph * k, fill=toned(lerp_color(col, mario.SKY, ph)), width=max(1, 2 * k))
        else:
            self._anim_state.pop("mario_met", None)
            if end > 0:
                mario.flagpole(c, flag_x, ground, 60 * k, 0.0, toned)
                x = lerp(x, flag_x - 18 * k, end ** 2)
            if lift > 2:
                frame = mario.JUMP
            elif run:
                frame = (mario.RUN_A, mario.STAND, mario.RUN_B, mario.STAND)[int(t * 11) % 4]
            else:
                frame = mario.STAND
            mario.hero(c, x, ground - lift, px, frame, 1, toned)

        px_time = self._fit(S["text"], w * 0.46, h * 0.19)
        self._vy_outlined(c, w / 2, h * 0.125, S["text"], px_time, "#ffffff" if run or met else "#c8ccd8", P)
        small = max(8, h * 0.085)
        self._vy_outlined(c, 31 * k, h * 0.095, f"WORLD {now_day()}-1", small, "#ffffff", P)
        coins = int(S["el"] // 60)                                     # a coin for every minute worked
        mario.coin(c, w - 34 * k, h * 0.095, 4.5 * k, 0.0, toned)
        self._vy_outlined(c, w - 17 * k, h * 0.095, f"×{coins}", small, "#ffffff", P)
        if met:
            self._vy_outlined(c, w * 0.36, h * 0.30, "COURSE CLEAR!", self._fit("COURSE CLEAR!", w * 0.55, h * 0.13), "#ffe45c", P)

        c.create_rectangle(0, h - 5 * k, w, h, fill=toned("#1a1020"), outline="")
        c.create_rectangle(2, h - 4 * k, 2 + (w - 14 * k) * clamp(pct), h - k, fill=toned("#fbd000" if met else "#e52521"), outline="")
        c.create_polygon(w - 8 * k, h - 5 * k, w - k, h - 3.5 * k, w - 8 * k, h - 2 * k, fill=toned("#ffffff"), outline="")


def now_day():
    """The world number: Monday is world 1."""
    from ..storage import ist_now
    return ist_now().weekday() + 1
