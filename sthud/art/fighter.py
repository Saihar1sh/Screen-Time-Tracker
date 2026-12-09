"""A jointed anime fighter, shared by clock skins and celebrations.

A *pose* is a dict of joint positions in body units (feet on y = 0, facing right, about 115 units
tall including hair).  A *Look* says what the fighter wears.  ``draw_fighter`` puts one on a canvas
at any size and in either direction, so a new character is just a new Look, and a new move is just a
new pose.
"""
import math
from dataclasses import dataclass

from ..util import clamp, lerp_color

JOINTS = ("hip", "chest", "head", "sh_f", "el_f", "ha_f", "sh_b", "el_b", "ha_b", "kn_f", "ft_f", "kn_b", "ft_b")


def _pose(*xy):
    assert len(xy) == len(JOINTS)
    return dict(zip(JOINTS, xy))


#              hip        chest      head       front arm: shoulder, elbow, hand     back arm                         front leg           back leg
STANCE = _pose((0, -46), (3, -68), (7, -87), (10, -72), (18, -57), (28, -70), (-6, -73), (-17, -61), (-3, -58), (14, -25), (19, 0), (-13, -24), (-22, 0))
POWER = _pose((0, -44), (0, -66), (2, -86), (11, -72), (23, -60), (20, -43), (-10, -72), (-22, -60), (-19, -43), (15, -23), (21, 0), (-14, -23), (-20, 0))
DASH = _pose((-7, -48), (10, -64), (22, -80), (15, -66), (26, -54), (38, -62), (3, -71), (-17, -74), (-7, -61), (5, -29), (-9, -13), (-24, -37), (-43, -24))
PUNCH = _pose((-3, -45), (11, -65), (17, -85), (16, -69), (32, -68), (49, -68), (3, -71), (-15, -63), (-3, -55), (17, -28), (21, 0), (-19, -22), (-36, 0))
CHARGE = _pose((0, -42), (-1, -64), (5, -83), (6, -68), (-3, -53), (-17, -51), (-7, -69), (-20, -57), (-20, -46), (18, -24), (25, 0), (-16, -22), (-27, 0))
FIRE = _pose((0, -42), (4, -64), (10, -83), (9, -68), (23, -62), (37, -61), (0, -69), (17, -55), (35, -53), (18, -24), (25, 0), (-16, -22), (-27, 0))
GUARD = _pose((0, -44), (5, -66), (9, -85), (10, -71), (24, -62), (33, -68), (-3, -71), (11, -58), (28, -63), (17, -25), (25, 0), (-15, -22), (-27, 0))
RAISE = _pose((0, -45), (1, -67), (3, -87), (9, -73), (15, -87), (8, -103), (-8, -73), (-7, -89), (3, -100), (15, -25), (23, 0), (-14, -23), (-25, 0))


def blend(a, b, k):
    """The pose a fraction k of the way from a to b."""
    k = clamp(k)
    return {j: (a[j][0] + (b[j][0] - a[j][0]) * k, a[j][1] + (b[j][1] - a[j][1]) * k) for j in a}


@dataclass(frozen=True)
class Look:
    hair: tuple                      # outline in head radii, facing right
    hair_col: str
    hair_hi: str
    eye: str = "#17141d"
    mane: tuple = ()                 # long hair that hangs behind the body
    brows: bool = True
    skin: str = "#f4c398"
    top: str = None                  # gi / shirt colour; None = bare chest
    shirt: str = None                # undershirt seen at the collar and shoulder
    sleeves: str = None              # long sleeves / body suit; None = bare arms
    armor: str = None                # chest armour
    pants: str = "#2f3140"
    belt: str = None
    boots: str = "#27408f"
    trim: str = "#e5b33c"
    wrist: str = None                # wrist bands
    glove: str = None
    emblem: bool = False             # round mark on the chest
    haori: tuple = None              # (cloth, check) colours
    scar: bool = False
    earrings: bool = False
    shorts: bool = False             # pants stop above the knee
    skirt: str = None
    number: str = None               # shirt number
    mark: str = None                 # "M" on the forehead
    torn: str = None                 # what is left of broken armour (its colour), plus scuffs
    scarf: str = None                # wound round the neck, the end trailing behind
    prosthetic: str = None           # the far forearm and hand are a wooden, banded arm of this colour
    samurai: str = None              # laced samurai armour: chest, shoulder and thigh plates
    beard: str = None
    height: float = 1.0


FACE = ((-0.78, -0.62), (0.05, -1.00), (0.72, -0.76), (0.93, -0.18), (1.03, 0.30), (0.87, 0.40), (0.86, 0.70),
        (0.52, 1.10), (0.02, 0.98), (-0.62, 0.52), (-0.88, -0.08))


def _capsule(c, p0, p1, r0, r1, fill):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d, dx / d
    c.create_polygon(p0[0] + nx * r0, p0[1] + ny * r0, p1[0] + nx * r1, p1[1] + ny * r1,
                     p1[0] - nx * r1, p1[1] - ny * r1, p0[0] - nx * r0, p0[1] - ny * r0, fill=fill, outline="")
    for (x, y), r in ((p0, r0), (p1, r1)):
        c.create_oval(x - r, y - r, x + r, y + r, fill=fill, outline="")


def limb(c, pts, radii, fills, line, ow):
    """A chain of tapered segments with one clean outline around the whole chain."""
    for i in range(len(pts) - 1):
        _capsule(c, pts[i], pts[i + 1], radii[i] + ow, radii[i + 1] + ow, line)
    for i in range(len(pts) - 1):
        _capsule(c, pts[i], pts[i + 1], radii[i], radii[i + 1], fills[i])


def _mix(a, b, k):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def _inside(poly, x, y):
    hit = False
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i], poly[i - 1]
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            hit = not hit
    return hit


def draw_fighter(c, x, fy, u, pose, look, face=1, tone=None, shout=False):
    """Draw one fighter with the feet at (x, fy); u = pixels per body unit; face 1 = right, -1 = left."""
    tone = tone or (lambda col: col)
    u *= look.height
    line = tone("#0e0b14")
    ow = max(0.7, 0.85 * u)
    thin = max(1.0, 0.7 * u)
    P = {j: (x + pose[j][0] * face * u, fy + pose[j][1] * u) for j in pose}

    def col(c_, back=False):
        c_ = tone(c_)
        return lerp_color(c_, "#05040a", 0.24) if back else c_

    hip, chest, head = P["hip"], P["chest"], P["head"]
    ax, ay = chest[0] - hip[0], chest[1] - hip[1]
    d = math.hypot(ax, ay) or 1.0
    ax, ay = ax / d, ay / d                                   # up the spine
    nx, ny = -ay * face, ax * face                            # out of the chest
    R = 9.4 * u

    def body(up, out, origin=chest):
        return (origin[0] + (ax * up + nx * out) * u, origin[1] + (ay * up + ny * out) * u)

    def hp(q):
        return (head[0] + q[0] * face * R, head[1] + q[1] * R)

    def poly(points, fill, outline=line, width=thin):
        c.create_polygon([v for p in points for v in p], fill=fill, outline=outline, width=width)

    def arm(side, back):
        sh, el, ha = P["sh_" + side], P["el_" + side], P["ha_" + side]
        bare = look.sleeves is None
        upper = col(look.skin if bare else look.sleeves, back)
        limb(c, (sh, el, ha), (5.5 * u, 3.9 * u, 2.9 * u), (upper, upper), line, ow)
        if bare:                                                      # muscle shading
            c.create_line(*_mix(sh, el, 0.25), *_mix(sh, el, 0.85), fill=col("#c98d62", back), width=thin)
        if look.shirt:
            limb(c, (sh, _mix(sh, el, 0.28)), (5.8 * u, 5.0 * u), (col(look.shirt, back),), line, ow * 0.7)
        if look.haori:
            cloth, check = look.haori
            limb(c, (sh, el, _mix(el, ha, 0.55)), (6.6 * u, 6.2 * u, 5.4 * u), (col(cloth, back),) * 2, line, ow)
            for k in (0.3, 0.9, 1.45):
                q = _mix(sh, el, k) if k <= 1 else _mix(el, ha, k - 1)
                s = 2.6 * u
                c.create_rectangle(q[0] - s, q[1] - s, q[0] + s * 0.2, q[1] + s * 0.2, fill=col(check, back), outline="")
                c.create_rectangle(q[0] + s * 0.2, q[1] + s * 0.2, q[0] + s * 1.4, q[1] + s * 1.4, fill=col(check, back), outline="")
        if look.wrist:
            limb(c, (_mix(el, ha, 0.60), _mix(el, ha, 0.86)), (3.9 * u, 3.6 * u), (col(look.wrist, back),), line, ow * 0.7)
        if look.glove:
            limb(c, (_mix(el, ha, 0.52), ha), (3.9 * u, 3.4 * u), (col(look.glove, back),), line, ow * 0.7)
        hand = look.glove or look.skin
        if look.prosthetic and back:
            hand = look.prosthetic
            limb(c, (el, ha), (4.4 * u, 3.4 * u), (col(look.prosthetic),), line, ow)
            for k in (0.22, 0.5, 0.78):                               # iron bands
                q0, q1 = _mix(el, ha, k - 0.05), _mix(el, ha, k + 0.05)
                limb(c, (q0, q1), (4.4 * u, 4.2 * u), (col("#4a3a28"),), line, ow * 0.5)
        if look.samurai:                                              # shoulder plate
            limb(c, (sh, _mix(sh, el, 0.62)), (7.6 * u, 6.8 * u), (col(look.samurai, back),), line, ow)
            for k in (0.12, 0.34, 0.56):
                q = _mix(sh, el, k)
                c.create_line(q[0] - 6 * u, q[1] + 1.5 * u, q[0] + 6 * u, q[1] - 1.5 * u, fill=col(look.trim, back), width=thin)
        r = 4.5 * u
        c.create_oval(ha[0] - r, ha[1] - r, ha[0] + r, ha[1] + r, fill=col(hand, back), outline=line, width=thin)
        dx, dy = ha[0] - el[0], ha[1] - el[1]
        m = math.hypot(dx, dy) or 1.0
        dx, dy = dx / m, dy / m
        for k in (-0.35, 0.3):                                        # knuckles
            px, py = ha[0] - dy * r * k * 1.4, ha[1] + dx * r * k * 1.4
            c.create_line(px + dx * r * 0.15, py + dy * r * 0.15, px + dx * r * 0.8, py + dy * r * 0.8, fill=line)

    def leg(side, back):
        kn, ft = P["kn_" + side], P["ft_" + side]
        top = (hip[0] + (3.2 if side == "f" else -3.2) * face * u, hip[1])
        ankle = (ft[0], ft[1] - 3.5 * u)
        pants = col(look.pants, back)
        if look.shorts or look.skirt:                                 # bare legs under them
            skin = col(look.skin, back)
            limb(c, (top, kn, ankle), (6.0 * u, 4.4 * u, 3.0 * u), (skin, skin), line, ow)
            if look.shorts:
                limb(c, (top, _mix(top, kn, 0.78)), (7.8 * u, 6.2 * u), (pants,), line, ow)
        else:
            limb(c, (top, kn, ankle), (7.6 * u, 6.0 * u, 3.8 * u), (pants, pants), line, ow)
            c.create_line(*_mix(top, kn, 0.7), *_mix(kn, ankle, 0.25), fill=col(lerp_color(look.pants, "#000000", 0.35), back), width=thin)
        boot = col(look.boots, back)
        start = _mix(kn, ankle, 0.48)
        limb(c, (start, ankle), (5.0 * u, 3.9 * u), (boot,), line, ow * 0.8)

        def f(dx, dy):
            return (ft[0] + dx * face * u, ft[1] + dy * u)

        poly((f(-4.5, -6), f(3.5, -6), f(11.5, -2.6), f(11.5, 0.9), f(-4.8, 0.9)), boot)
        if look.trim:
            dx, dy = ankle[0] - start[0], ankle[1] - start[1]
            m = math.hypot(dx, dy) or 1.0
            c.create_line(start[0] - dy / m * 5 * u, start[1] + dx / m * 5 * u, start[0] + dy / m * 5 * u, start[1] - dx / m * 5 * u,
                          fill=col(look.trim, back), width=max(1.0, 1.8 * u))
            if look.glove:                                            # armoured toe cap
                poly((f(6.5, -4.4), f(11.5, -2.6), f(11.5, 0.9), f(6.5, 0.9)), col(look.trim, back), outline="")

    # ── long hair behind everything ─────────────────────────────────────────
    if look.mane:
        mane = lerp_color(col(look.hair_col), "#7a3d00", 0.12)
        poly([hp(q) for q in look.mane], mane, width=max(1.2, ow * 1.4))
        for i in range(3, len(look.mane) - 2, 2):                     # locks running down the back
            tip = look.mane[i]
            c.create_line(*hp((-0.8, -0.5)), *hp((tip[0] * 0.62, tip[1] * 0.45)), *hp(_mix((-0.8, -0.5), tip, 0.86)),
                          fill=col(look.hair_hi), width=thin, smooth=True)

    arm("b", True)
    leg("b", True)
    leg("f", False)

    # ── torso ───────────────────────────────────────────────────────────────
    outline = (body(0, -7.5, hip), body(0, 7.0, hip), body(0.5, 10.5), body(8.5, 10.5), body(12.5, 3.5), body(12.5, -4.0),
               body(8.0, -12.0), body(-1.0, -11.0))
    base = look.top or look.sleeves or look.skin
    poly(outline, col(base), width=max(1.0, ow))
    if look.top is None and look.armor is None and look.sleeves is None:      # bare chest
        shade = col("#c4875d")
        c.create_line(*body(4.5, -7), *body(1.5, 0), *body(3.5, 9.5), fill=shade, width=thin, smooth=True)
        c.create_line(*body(1.0, 1.0), *body(1.5, 0.5, hip), fill=shade, width=thin)
        for k in (-4.5, -9.5):
            c.create_line(*body(k, -3.5), *body(k - 0.8, 6.0), fill=shade, width=thin)
    elif look.shirt:
        poly((body(12.5, -3.0), body(12.5, 4.5), body(2.0, 5.5)), col(look.shirt), width=thin)
        c.create_line(*body(10.0, -9.5), *body(0.5, 5.0), *body(1.0, 8.0, hip), fill=col(lerp_color(base, "#000000", 0.3)), width=thin)
    if look.emblem and look.top:
        q = body(2.5, -4.5)
        r = 3.0 * u
        c.create_oval(q[0] - r, q[1] - r, q[0] + r, q[1] + r, fill=col("#f6f3ea"), outline=line)
        c.create_line(q[0] - r * 0.5, q[1], q[0] + r * 0.5, q[1], fill=line)
        c.create_line(q[0], q[1] - r * 0.55, q[0], q[1] + r * 0.55, fill=line)
    if look.armor:
        poly((body(2.0, -6.5, hip), body(2.0, 6.0, hip), body(0.0, 9.8), body(8.0, 10.2), body(11.0, 4.0), body(7.0, 0.5),
              body(11.0, -4.0), body(7.5, -10.8), body(-1.0, -10.0)), col(look.armor), width=thin)
        for k, w_ in ((-6.0, 6.0), (-10.0, 5.0)):
            c.create_line(*body(k, -w_), *body(k - 1.0, 0.5), *body(k, w_), fill=col(look.trim), width=max(1.0, 1.4 * u))
        for out in (-7.5, 7.5):                                       # shoulder straps
            limb(c, (body(11.5, out * 0.55), body(7.0, out * 1.45)), (2.8 * u, 3.4 * u), (col(look.trim),), line, ow * 0.7)
    if look.samurai:
        for off in (-7.5, 0.0, 7.5):                                  # thigh plates
            poly((body(1.5, off - 3.8, hip), body(1.5, off + 3.8, hip), body(-12.5, off * 1.35 + 4.0, hip), body(-12.5, off * 1.35 - 4.0, hip)),
                 col(look.samurai), width=thin)
            c.create_line(*body(-8.0, off * 1.24 - 3.6, hip), *body(-8.0, off * 1.24 + 3.6, hip), fill=col(look.trim), width=thin)
        poly((body(1.0, -8.2, hip), body(1.0, 7.8, hip), body(0.5, 11.0), body(9.5, 10.4), body(11.8, 3.0), body(11.2, -5.0),
              body(7.5, -11.8), body(-1.0, -11.0)), col(look.samurai), width=thin)
        for k, reach in ((6.5, 9.8), (1.5, 9.8), (-3.5, 9.0), (-8.5, 8.2)):
            c.create_line(*body(k, -reach), *body(k - 0.8, reach * 0.95), fill=col(look.trim), width=max(1.0, 1.1 * u))
    if look.torn:                                                    # one strap and a shard still hang on
        poly((body(12.2, -8.5), body(11.5, -1.5), body(6.0, -3.5), body(7.5, -6.0), body(-1.0, -2.0), body(-2.5, -6.0), body(-9.5, -3.0),
              body(-8.5, -10.0), body(0.0, -11.5), body(8.0, -12.0)), col(look.torn), width=thin)
        c.create_line(*body(6.5, -11.0), *body(3.0, -7.5), *body(4.0, -5.5), *body(0.0, -4.0), fill=line, width=thin)
        c.create_line(*body(-5.0, -10.5), *body(-4.5, -6.0), fill=col(look.trim), width=max(1.0, 1.4 * u))
        limb(c, (body(11.8, -4.5), body(7.0, -11.0)), (2.4 * u, 2.9 * u), (col(look.trim),), line, ow * 0.7)
        for a, b in (((3.0, 3.0), (-0.5, 8.0)), ((-7.0, -6.0), (-10.0, -1.0)), ((7.5, 6.5), (6.0, 9.5))):
            c.create_line(*body(*a), *body(*b), fill=col("#9c3a34"), width=thin)
    if look.haori:
        cloth, check = look.haori
        for coat in((body(-10.0, -13.0, hip), body(-8.0, -2.0, hip), body(1.0, -1.0), body(12.5, -3.5), body(8.5, -13.0), body(-2.0, -12.5)),
                     (body(-9.0, 6.0, hip), body(-10.0, 11.0, hip), body(0.0, 11.5), body(10.0, 10.0), body(12.5, 4.5), body(1.0, 6.0))):
            poly(coat, col(cloth), width=max(1.0, ow * 0.9))
            s = 4.2 * u
            xs, ys = [p[0] for p in coat], [p[1] for p in coat]
            for i in range(int((max(xs) - min(xs)) / s) + 1):
                for j in range(int((max(ys) - min(ys)) / s) + 1):
                    qx, qy = min(xs) + (i + 0.5) * s, min(ys) + (j + 0.5) * s
                    if (i + j) % 2 == 0 and _inside(coat, qx, qy):
                        c.create_rectangle(qx - s / 2, qy - s / 2, qx + s / 2, qy + s / 2, fill=col(check), outline="")
    if look.skirt:
        hem = hip[1] + 15 * u
        pts = [body(2.0, -7.5, hip), body(2.0, 7.0, hip), (hip[0] + 15 * face * u, hem - 2 * u), (hip[0] + 6 * face * u, hem + u),
               (hip[0] - 4 * face * u, hem - u), (hip[0] - 16 * face * u, hem - 2 * u)]
        poly(pts, col(look.skirt), width=max(1.0, ow))
        for k in (-8.0, 0.0, 8.0):
            c.create_line(*body(1.0, k * 0.4, hip), hip[0] + k * face * u, hem - 2 * u, fill=col(lerp_color(look.skirt, "#000000", 0.3)), width=thin)
    if look.number:
        c.create_text(*body(3.0, -1.0), text=look.number, fill=tone("#ffffff"), font=("Segoe UI", -max(6, int(9.5 * u)), "bold"))
    if look.belt:
        limb(c, (body(0.8, -7.6, hip), body(0.8, 7.2, hip)), (2.7 * u, 2.7 * u), (col(look.belt),), line, ow * 0.7)
        knot = body(0.5, 6.0, hip)
        for dx, dy in ((5.0, 10.0), (0.5, 12.0)):
            c.create_line(*knot, knot[0] + dx * face * u, knot[1] + dy * u, fill=col(look.belt), width=max(1.5, 3.0 * u), capstyle="round")

    # ── neck, head, face, hair ──────────────────────────────────────────────
    limb(c, (body(9.0, 0.0), _mix(body(9.0, 0.0), head, 0.75)), (4.0 * u, 3.6 * u), (col(look.skin),), line, ow * 0.7)
    if look.scarf:                                                    # the loose end streams behind
        poly((body(11.0, -3.0), body(13.0, -15.0), body(8.0, -27.0), body(9.5, -33.0), body(2.5, -26.0), body(4.5, -15.0), body(7.0, -6.0)),
             col(look.scarf, True), width=thin)
    poly([hp(q) for q in FACE], col(look.skin), width=max(1.0, ow))
    poly([hp(q) for q in ((-0.55, 0.50), (0.05, 0.94), (0.50, 1.06), (0.02, 0.62))], col("#dba076"), outline="")
    if look.beard:
        poly([hp(q) for q in ((-0.52, 0.30), (-0.12, 0.62), (0.38, 0.46), (0.94, 0.46), (0.90, 0.80), (0.60, 1.26), (0.04, 1.16),
                              (-0.58, 0.66))], col(look.beard), width=thin)
    ex, ey = hp((-0.42, 0.16))
    c.create_oval(ex - R * 0.22, ey - R * 0.26, ex + R * 0.22, ey + R * 0.26, fill=col(look.skin), outline=line)
    poly([hp(q) for q in ((0.30, -0.02), (0.88, 0.07), (0.78, 0.29), (0.42, 0.24))], tone("#ffffff"), width=max(1.0, thin * 0.7))
    poly([hp(q) for q in ((0.57, 0.04), (0.80, 0.09), (0.76, 0.26), (0.59, 0.24))], tone(look.eye), outline="")
    if look.brows:
        c.create_line(*hp((0.16, -0.27)), *hp((0.94, 0.04)), fill=tone(lerp_color(look.hair_col, "#000000", 0.35)), width=max(1.2, R * 0.19))
    else:                                                             # Super Saiyan 3: bare, heavy brow ridge
        c.create_line(*hp((0.18, -0.20)), *hp((0.60, -0.14)), *hp((0.93, 0.03)), fill=col("#b9794f"), width=max(1.0, R * 0.12))
    c.create_line(*hp((0.97, 0.12)), *hp((1.02, 0.30)), *hp((0.88, 0.37)), fill=col("#a9714e"), width=thin)
    if shout:
        poly([hp(q) for q in ((0.40, 0.54), (0.88, 0.50), (0.74, 0.86), (0.48, 0.82))], tone("#5c1420"), width=thin)
        c.create_line(*hp((0.46, 0.57)), *hp((0.84, 0.54)), fill=tone("#ffffff"), width=max(1.0, R * 0.1))
    else:
        c.create_line(*hp((0.50, 0.68)), *hp((0.86, 0.62)), fill=line, width=thin)
    poly([hp(q) for q in look.hair], col(look.hair_col), width=max(1.0, ow))
    tips = sorted(range(len(look.hair)), key=lambda i: -math.hypot(look.hair[i][0], look.hair[i][1] + 0.5))[:5]
    for i in tips:                                                    # shine along the longest spikes
        c.create_line(*hp(_mix((-0.15, -0.75), look.hair[i], 0.36)), *hp(_mix((-0.15, -0.75), look.hair[i], 0.78)),
                      fill=col(look.hair_hi), width=thin)
    if look.mark:                                                    # Babidi's "M"
        m = ((0.36, -0.16), (0.42, -0.58), (0.58, -0.33), (0.74, -0.52), (0.82, -0.08))
        pts = [v for q in m for v in hp(q)]
        c.create_line(*pts, fill=tone("#17090c"), width=max(1.0, R * 0.17), capstyle="round", joinstyle="round")
    if look.scar:
        poly([hp(q) for q in ((0.40, -0.56), (0.66, -0.70), (0.84, -0.48), (0.64, -0.50), (0.58, -0.32))], tone("#a5301f"), outline="")
    if look.earrings:
        a, b = hp((-0.56, 0.42)), hp((-0.28, 1.22))
        c.create_rectangle(min(a[0], b[0]), a[1], max(a[0], b[0]), b[1], fill=tone("#f4efe2"), outline=line)
        mx, my, r = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, abs(b[0] - a[0]) * 0.32
        c.create_oval(mx - r, my - r, mx + r, my + r, fill=tone("#c5232b"), outline="")

    if look.scarf:
        limb(c, (body(10.0, -6.5), body(8.8, 0.5), body(11.0, 5.5)), (3.8 * u, 4.0 * u, 3.2 * u), (col(look.scarf),) * 2, line, ow * 0.7)
    arm("f", False)
    return P
