"""Mario scene: the flag, the castle, and Toad with the news that the princess went home."""
import math

from .registry import FinaleSpec
from ..art import mario
from ..sound import MARIO_DOWN, MARIO_GRAB, MARIO_HOME, MARIO_LINES, MARIO_TOAD
from ..util import clamp, ease_out, lerp


SCENES = (
    FinaleSpec('mario', 'GO HOME!', 'the princess is already there: target met', appear=MARIO_HOME, sound="course"),
)


class MarioScenes:

    def _fin_mario(self, c, W, H, u, t, P, info):
        c.create_rectangle(0, 0, W, H, fill=mario.SKY, outline="")
        ground = H * 0.84
        for fx, fy, s in ((0.14, 0.30, 24), (0.52, 0.40, 30), (0.90, 0.34, 20)):
            mario.cloud(c, (W * fx + t * 9 * u) % (W + 140 * u) - 70 * u, H * fy, s * u)
        mario.hill(c, W * 0.12, ground, 140 * u, 88 * u)
        mario.hill(c, W * 0.60, ground, 96 * u, 54 * u)
        flag_x, castle_x = W * 0.40, W * 0.80
        mario.castle(c, castle_x, ground, 27 * u)
        mario.ground_bricks(c, 0, W, ground, H, 0.0, 36 * u)
        for i in range(4):                                             # the staircase before the flag
            for j in range(i + 1):
                mario.block(c, W * 0.06 + i * 27 * u, ground - (j + 1) * 27 * u, 27 * u, "brick")

        px = 5.4 * u
        pole = 232 * u
        flag_at = clamp((t - MARIO_GRAB) / (MARIO_DOWN - MARIO_GRAB))
        mario.flagpole(c, flag_x, ground, pole, flag_at)
        frames = (mario.RUN_A, mario.STAND, mario.RUN_B, mario.STAND)
        step = frames[int(t * 11) % 4]
        stair_x, stair_y = W * 0.06 + 3 * 27 * u + 14 * u, ground - 4 * 27 * u
        door = castle_x - 78 * u
        if t < 0.9:                                                    # up the stairs
            k = t / 0.9
            x = lerp(-40 * u, stair_x, k)
            steps = int(clamp((x - W * 0.06 + 12 * u) / (27 * u) + 1, 0, 4))    # blocks under his leading foot
            mario.hero(c, x, ground - steps * 27 * u, px, step)
        elif t < MARIO_GRAB:                                           # the leap
            k = (t - 0.9) / (MARIO_GRAB - 0.9)
            mario.hero(c, lerp(stair_x, flag_x - 24 * u, k), lerp(stair_y, ground - pole * 0.66, k) - math.sin(k * math.pi) * 70 * u,
                       px, mario.JUMP)
        elif t < MARIO_DOWN:                                           # down the pole
            mario.hero(c, flag_x - 24 * u, lerp(ground - pole * 0.66, ground, flag_at), px, mario.JUMP)
        elif t < MARIO_TOAD:                                           # to the castle door
            k = clamp((t - MARIO_DOWN - 0.25) / (MARIO_TOAD - MARIO_DOWN - 0.35))
            mario.hero(c, lerp(flag_x - 24 * u, door, k), ground, px, step if 0 < k < 1 else mario.STAND)
        elif t < MARIO_HOME + 0.7:                                     # the news
            hop = math.sin(clamp((t - MARIO_HOME) / 0.5) * math.pi) * 62 * u if t >= MARIO_HOME else 0.0
            mario.hero(c, door, ground - hop, px, mario.JUMP if hop > 4 else mario.STAND)
        else:                                                          # off home, the other way
            k = clamp((t - MARIO_HOME - 0.7) / 1.9)
            mario.hero(c, lerp(door, -60 * u, k), ground, px, step, face=-1)
            for i in range(3):
                x = lerp(door, -60 * u, k) + (50 + i * 26) * u
                if x < door:
                    r = (11 - i * 3) * u
                    c.create_oval(x - r, ground - r * 1.6, x + r, ground, fill="#fde8d0", outline="")
        if t >= MARIO_TOAD:
            rise = ease_out(clamp((t - MARIO_TOAD) / 0.3))
            mario.toad(c, castle_x - 6 * u, ground + (1 - rise) * 40 * u, 4.6 * u * (0.5 + 0.5 * rise))
        if MARIO_DOWN - 0.6 <= t < MARIO_TOAD - 0.2:
            self._fin_text(c, W / 2, 56 * u, "COURSE CLEAR!", 44 * u, "#ffffff")
        if MARIO_DOWN <= t:
            self._fin_fireworks(c, W, H * 0.9, u, t, ("#ffe45c", "#ff6a5a", "#8cff9c", "#ffffff"), n=8, seed=12, start=MARIO_DOWN + 0.2)

        for start, stop, lines in ((MARIO_LINES[0], MARIO_LINES[1], ("THANK YOU, MARIO!",)),
                                   (MARIO_LINES[1], MARIO_HOME, ("BUT THE PRINCESS IS", "ALREADY AT HOME."))):
            if start <= t < stop:
                self._fin_bubble(c, W * 0.55, H * 0.40, W * 0.24, (40 + 16 * (len(lines) - 1)) * u, (castle_x - 28 * u, ground - 80 * u),
                                 lines, 25 * u, clamp((t - start) / 0.22), u)
