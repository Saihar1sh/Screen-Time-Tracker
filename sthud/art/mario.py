"""Super Mario: the sprites and the pieces a level is built from."""
import math

from .pixel import sprite

_TOP = ("...RRRRR....", "..RRRRRRRRR.", "..BBBSSKS...", ".BSBSSSKSSS.", ".BSBBSSSKSSS", ".BBSSSSKKKK.",
        "...SSSSSSS..", "..RRORRR....", ".RRRORRORRR.", "RRRROOOORRRR", "SSROYOOYORSS", "SSSOOOOOOSSS")
STAND = _TOP + ("SSOOOOOOOOSS", "..OOO..OOO..", ".BBB....BBB.", "BBBB....BBBB")
RUN_A = _TOP + ("SS.OOOOOOOSS", "..OOOO.OOOBB", ".BBBO....BBB", ".BBB........")
RUN_B = _TOP + ("..OOOOOOOO..", "...OOOOOO...", "...OOBBB....", "...BBBBB....")
JUMP = ("...RRRRR..SS", "..RRRRRRRRSS", "..BBBSSKS.RR", ".BSBSSSKSSRR", ".BSBBSSSKSSR", ".BBSSSSKKKKR", "...SSSSSSSR.",
        ".RRRRORRRR..", "SRRRRORRORR.", "SSRRROOOORRB", "SS.OYOOYOOBB", "..BOOOOOOOBB", ".BBOOOOOOOBB", ".BBOOOOOO...",
        ".BB.........", "............")
GOOMBA = ("....BBBB....", "..BBBBBBBB..", ".BKKBBBBKKB.", ".BWWKBBKWWB.", "BBWKWBBWKWBB", "BBBBBBBBBBBB", ".BBSSSSSSBB.",
          "...SSSSSS...", "..KKSSSSKK..", ".KKKK..KKKK.")
TOAD = ("....WWWW....", "..WWRRRRWW..", ".WWRRRRRRWW.", "RWWRRRRRRWWR", "RRWWRRRRWWRR", "RRWWWWWWWWRR", "RWWSSSSSSWWR",
        "..SSKSSKSS..", "..SSKSSKSS..", "...SSSSSS...", "..YBSSSSBY..", ".SBBYWWYBBS.", ".S.BWWWWB.S.", "...WWWWWW...",
        "..NNN..NNN..", ".NNNN..NNNN.")

_HERO = {"R": "#e52521", "B": "#6b3e1b", "S": "#f9c392", "K": "#111111", "O": "#2342c8", "Y": "#fbd000"}
_FOE = {"B": "#9c5a28", "K": "#171010", "W": "#ffffff", "S": "#f5cfa0"}
_TOADS = {"W": "#ffffff", "R": "#e02020", "S": "#f9c9a0", "K": "#111111", "B": "#2342c8", "Y": "#fbd000", "N": "#7a4a24"}

SKY = "#5c94fc"


def hero(c, x, base, px, frame=STAND, face=1, tone=None):
    sprite(c, x, base, frame, _HERO, px, face, tone)


def goomba(c, x, base, px, step=0, tone=None, squashed=False):
    rows = GOOMBA[::2] if squashed else GOOMBA
    sprite(c, x, base, rows, _FOE, px, 1 if step % 2 else -1, tone)


def toad(c, x, base, px, face=-1, tone=None):
    sprite(c, x, base, TOAD, _TOADS, px, face, tone)


def _t(tone):
    return tone or (lambda col: col)


def hill(c, x, ground, rx, ry, tone=None):
    t = _t(tone)
    pts = [x - rx, ground, x - rx * 0.62, ground - ry * 0.72, x - rx * 0.26, ground - ry, x + rx * 0.26, ground - ry,
           x + rx * 0.62, ground - ry * 0.72, x + rx, ground]
    c.create_polygon(pts, fill=t("#37a83c"), outline=t("#10501a"), width=1, smooth=True)
    for dx, dy in ((-0.18, 0.62), (0.2, 0.42)):
        c.create_oval(x + dx * rx - 2, ground - dy * ry - 4, x + dx * rx + 2, ground - dy * ry + 4, fill=t("#10501a"), outline="")


def cloud(c, x, y, s, tone=None):
    t = _t(tone)
    for dx, dy, r in ((-1.2, 0.25, 0.75), (0.0, -0.2, 1.1), (1.2, 0.25, 0.75), (0.0, 0.35, 0.9)):
        c.create_oval(x + (dx - r) * s, y + (dy - r * 0.75) * s, x + (dx + r) * s, y + (dy + r * 0.75) * s, fill=t("#ffffff"), outline="")


def ground_bricks(c, x0, x1, y, bottom, offset, size, tone=None):
    """The brick floor, shifted by offset pixels as the level scrolls."""
    t = _t(tone)
    c.create_rectangle(x0, y, x1, bottom, fill=t("#c84c0c"), outline="")
    c.create_line(x0, y, x1, y, fill=t("#fcbcb0"))
    row, top = 0, y
    while top < bottom:
        c.create_line(x0, top + size / 2, x1, top + size / 2, fill=t("#3a1602"))
        x = x0 - (offset % size) + (size / 2 if row % 2 else 0)
        while x < x1:
            c.create_line(x, top, x, min(bottom, top + size / 2), fill=t("#3a1602"))
            x += size
        top += size / 2
        row += 1


def block(c, x, y, s, kind="question", t_=0.0, tone=None):
    """A square block with its top-left at (x, y): question, brick or used."""
    t = _t(tone)
    fill = {"question": "#f8a818" if int(t_ * 3) % 3 else "#fcc84c", "brick": "#c84c0c", "used": "#8a5a30"}[kind]
    c.create_rectangle(x, y, x + s, y + s, fill=t(fill), outline=t("#2a1000"))
    if kind == "question":
        c.create_text(x + s / 2, y + s / 2, text="?", fill=t("#7a3000"), font=("Consolas", -max(7, int(s * 0.85)), "bold"))
    elif kind == "brick":
        c.create_line(x, y + s / 2, x + s, y + s / 2, fill=t("#2a1000"))
        c.create_line(x + s / 2, y, x + s / 2, y + s / 2, fill=t("#2a1000"))


def pipe(c, x, ground, w, h, tone=None):
    t = _t(tone)
    c.create_rectangle(x - w * 0.4, ground - h, x + w * 0.4, ground, fill=t("#1ea81e"), outline=t("#06380a"))
    c.create_rectangle(x - w / 2, ground - h, x + w / 2, ground - h * 0.68, fill=t("#1ea81e"), outline=t("#06380a"))
    c.create_line(x - w * 0.26, ground - h * 0.66, x - w * 0.26, ground, fill=t("#8ef06a"), width=max(1, w * 0.1))
    c.create_line(x - w * 0.34, ground - h * 0.96, x - w * 0.34, ground - h * 0.70, fill=t("#8ef06a"), width=max(1, w * 0.1))


def coin(c, x, y, r, t_, tone=None):
    t = _t(tone)
    k = max(0.2, abs(math.cos(t_ * 7)))
    c.create_oval(x - r * k, y - r, x + r * k, y + r, fill=t("#fbd000"), outline=t("#8a5a00"))


def flagpole(c, x, ground, height, flag_at, tone=None):
    """flag_at: 0 = flag at the top, 1 = lowered to the foot."""
    t = _t(tone)
    top = ground - height
    c.create_rectangle(x - 1.5, top, x + 1.5, ground, fill=t("#b8f088"), outline=t("#2a6a20"))
    r = height * 0.045 + 1.5
    c.create_oval(x - r, top - r, x + r, top + r, fill=t("#fbd000"), outline=t("#6a4a00"))
    y = top + r + flag_at * (height * 0.70)
    s = height * 0.26
    c.create_polygon(x - 1.5, y, x - s, y + s * 0.42, x - 1.5, y + s * 0.84, fill=t("#ffffff"), outline=t("#186a28"))
    c.create_oval(x - s * 0.52, y + s * 0.28, x - s * 0.24, y + s * 0.56, fill=t("#1ea81e"), outline="")
    c.create_rectangle(x - r * 1.6, ground - r * 2.2, x + r * 1.6, ground, fill=t("#c84c0c"), outline=t("#2a1000"))


def castle(c, x, ground, s, tone=None):
    """A little brick castle centred on x; s = width of one merlon.  Returns the door's middle."""
    t = _t(tone)
    brick, line, dark = t("#b8502a"), t("#3a1602"), t("#100604")

    def keep(x0, x1, y0, y1):
        c.create_rectangle(x0, y0, x1, y1, fill=brick, outline=line)
        y = y0 + s * 0.6
        while y < y1:
            c.create_line(x0, y, x1, y, fill=line)
            y += s * 0.6
        m = x0
        while m + s <= x1 + 0.5:
            c.create_rectangle(m, y0 - s * 0.8, m + s * 0.62, y0, fill=brick, outline=line)
            m += s

    keep(x - 3.5 * s, x + 3.5 * s, ground - 3.4 * s, ground)
    keep(x - 2.0 * s, x + 2.0 * s, ground - 5.8 * s, ground - 3.4 * s)
    for wx in (-1.0, 1.0):
        c.create_rectangle(x + wx * s - s * 0.3, ground - 5.0 * s, x + wx * s + s * 0.3, ground - 4.0 * s, fill=dark, outline="")
    c.create_arc(x - s * 0.9, ground - 2.9 * s, x + s * 0.9, ground - 1.1 * s, start=0, extent=180, fill=dark, outline="")
    c.create_rectangle(x - s * 0.9, ground - 2.0 * s, x + s * 0.9, ground, fill=dark, outline="")
    return x, ground
