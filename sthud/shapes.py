"""Window silhouettes and fitting the clock inside them."""
import math


# ── Geometry primitives ─────────────────────────────────────────────────────

def _arc(cx, cy, rx, ry, a0, a1, n=10):
    """Points on an ellipse arc (degrees, screen coords: y grows downward)."""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        out.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return out


def _rrect(W, H, r, n=9):
    r = max(0.0, min(r, W / 2, H / 2))
    pts = []
    pts += _arc(W - r, r, r, r, -90, 0, n)
    pts += _arc(W - r, H - r, r, r, 0, 90, n)
    pts += _arc(r, H - r, r, r, 90, 180, n)
    pts += _arc(r, r, r, r, 180, 270, n)
    return pts


def _ray_ellipse_far(ox, oy, dx, dy, e):
    cx, cy, rx, ry = e
    ax, ay = dx / rx, dy / ry
    bx, by = (ox - cx) / rx, (oy - cy) / ry
    A = ax * ax + ay * ay
    B = 2 * (ax * bx + ay * by)
    C = bx * bx + by * by - 1
    disc = B * B - 4 * A * C
    if disc < 0:
        return 0.0
    t = (-B + math.sqrt(disc)) / (2 * A)
    return t if t > 0 else 0.0


def _ray_poly_far(ox, oy, dx, dy, poly):
    best = 0.0
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        ex, ey = x2 - x1, y2 - y1
        D = -dx * ey + ex * dy
        if abs(D) < 1e-12:
            continue
        t = (-(x1 - ox) * ey + ex * (y1 - oy)) / D
        u = (dx * (y1 - oy) - dy * (x1 - ox)) / D
        if t > 0 and -1e-9 <= u <= 1 + 1e-9 and t > best:
            best = t
    return best


def _radial_union(center, ellipses=(), polys=(), n=540):
    """Outline of a union of ellipses/polygons, sampled by rays from a point inside the union."""
    ox, oy = center
    pts = []
    for i in range(n):
        a = math.tau * i / n
        dx, dy = math.cos(a), math.sin(a)
        r = 0.0
        for e in ellipses:
            r = max(r, _ray_ellipse_far(ox, oy, dx, dy, e))
        for p in polys:
            r = max(r, _ray_poly_far(ox, oy, dx, dy, p))
        pts.append((ox + dx * r, oy + dy * r))
    return pts


def _radial_fn(center, fn, n=240):
    ox, oy = center
    return [(ox + fn(math.tau * i / n) * math.cos(math.tau * i / n),
             oy + fn(math.tau * i / n) * math.sin(math.tau * i / n)) for i in range(n)]


class _Unit:
    """A fixed-aspect silhouette: points normalised to the unit box + natural aspect ratio."""

    def __init__(self, pts, center, anchor_y=None):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        bw, bh = x1 - x0, y1 - y0
        self.ar = bw / bh
        self.pts = [((x - x0) / bw, (y - y0) / bh) for x, y in pts]
        self.anchor = ((center[0] - x0) / bw, (center[1] - y0) / bh)
        if anchor_y is not None:
            self.anchor = (self.anchor[0], anchor_y)

    def poly(self, W, H):
        return [(x * W, y * H) for x, y in self.pts]


# ── Silhouettes ─────────────────────────────────────────────────────────────

def _star(n, ro, ri, rot=-90, c=(0, 0)):
    pts = []
    for i in range(n * 2):
        r = ro if i % 2 == 0 else ri
        a = math.radians(rot + i * 180 / n)
        pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
    return pts


def _heart_unit():
    pts = []
    for i in range(160):
        t = math.tau * i / 160
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((x, y))
    return _Unit(pts, (0, -3.2), anchor_y=0.47)


def _cat_unit():
    head = (0, 0.15, 1.0, 0.80)
    ears = [[(-0.88, -0.02), (-0.66, -1.08), (-0.14, -0.66)],
            [(0.88, -0.02), (0.66, -1.08), (0.14, -0.66)]]
    return _Unit(_radial_union((0, 0.15), [head], ears), (0, 0.15))


def _fox_unit():
    head = (0, 0.10, 0.92, 0.70)
    ears = [[(-0.88, -0.05), (-0.80, -1.16), (-0.10, -0.60)],
            [(0.88, -0.05), (0.80, -1.16), (0.10, -0.60)]]
    cheeks = [[(-0.80, 0.18), (-1.26, 0.50), (-0.52, 0.62)],
              [(0.80, 0.18), (1.26, 0.50), (0.52, 0.62)]]
    return _Unit(_radial_union((0, 0.10), [head], ears + cheeks), (0, 0.10))


def _bunny_unit():
    head = (0, 0.55, 1.0, 0.72)
    ears = [(-0.46, -0.45, 0.20, 0.82), (0.46, -0.45, 0.20, 0.82)]
    return _Unit(_radial_union((0, 0.55), [head] + ears), (0, 0.55))


def _cloud_unit():
    ell = [(0, 0.12, 1.00, 0.52), (-0.46, -0.10, 0.40, 0.42), (0.18, -0.30, 0.50, 0.52),
           (0.62, 0.00, 0.34, 0.36), (-0.78, 0.18, 0.26, 0.30)]
    return _Unit(_radial_union((0, 0.10), ell), (0.0, 0.10))


def _bubble_unit():
    body = (0, 0, 1.0, 0.72)
    tail = [(-0.58, 0.40), (-0.78, 1.00), (-0.12, 0.62)]
    return _Unit(_radial_union((0, 0), [body], [tail]), (0, 0))


def _droplet_unit():
    pts = []
    for i in range(120):
        t = math.tau * i / 120
        pts.append((math.sin(t) * math.sin(t / 2) ** 1.35, -math.cos(t)))
    return _Unit(pts, (0, 0.32))


def _sakura_unit():
    def r(a):
        return 0.74 + 0.26 * abs(math.cos(2.5 * (a + math.pi / 2)))
    return _Unit(_radial_fn((0, 0), r), (0, 0))


def _flower_unit():
    def r(a):
        return 0.66 + 0.34 * abs(math.cos(3 * a))
    return _Unit(_radial_fn((0, 0), r), (0, 0))


def _star_unit():
    return _Unit(_star(5, 1.0, 0.56, -90), (0, 0.06))


def _gear_unit():
    teeth, pts = 12, []
    for i in range(teeth):
        for off, r in ((-0.20, 0.82), (-0.10, 1.0), (0.10, 1.0), (0.20, 0.82)):
            a = math.tau * (i + off) / teeth
            pts.append((r * math.cos(a), r * math.sin(a)))
    return _Unit(pts, (0, 0))


_UNITS = {}

def _unit(key, builder):
    u = _UNITS.get(key)
    if u is None:
        u = _UNITS[key] = builder()
    return u


# ── free-aspect polygons (pixel space) ──────────────────────────────────────

def _p_rounded(W, H):   return _rrect(W, H, min(W, H) * 0.30)
def _p_pill(W, H):      return _rrect(W, H, H / 2, 14)
def _p_ellipse(W, H):   return _arc(W / 2, H / 2, W / 2, H / 2, 0, 360, 96)[:-1]

def _p_hexagon(W, H):
    i = H * 0.40
    return [(i, 0), (W - i, 0), (W, H / 2), (W - i, H), (i, H), (0, H / 2)]

def _p_octagon(W, H):
    c = min(W, H) * 0.30
    return [(c, 0), (W - c, 0), (W, c), (W, H - c), (W - c, H), (c, H), (0, H - c), (0, c)]

def _p_chamfer(W, H):
    c = H * 0.34
    return [(c, 0), (W, 0), (W, H - c), (W - c, H), (0, H), (0, c)]

def _p_mecha(W, H):
    c, d = H * 0.30, H * 0.16
    return [(c, 0), (W * 0.36, 0), (W * 0.41, d), (W * 0.59, d), (W * 0.64, 0), (W - c * 0.6, 0),
            (W, c * 0.6), (W, H - c), (W - c, H), (W * 0.64, H), (W * 0.59, H - d), (W * 0.41, H - d),
            (W * 0.36, H), (c * 0.6, H), (0, H - c * 0.6), (0, c)]

def _p_slant(W, H):
    s = H * 0.36
    return [(s, 0), (W, 0), (W - s, H), (0, H)]

def _p_tag(W, H):
    p = H * 0.46
    return [(0, 0), (W - p, 0), (W, H / 2), (W - p, H), (0, H)]

def _p_ticket(W, H):
    r, k = H * 0.17, H * 0.14
    pts = [(k, 0), (W - k, 0), (W, k)]
    pts += [(W - r * math.cos(math.radians(t)), H / 2 + r * math.sin(math.radians(t))) for t in range(-90, 91, 15)]
    pts += [(W, H - k), (W - k, H), (k, H), (0, H - k)]
    pts += [(r * math.cos(math.radians(t)), H / 2 - r * math.sin(math.radians(t))) for t in range(-90, 91, 15)]
    pts += [(0, k)]
    return pts

def _p_shield(W, H):
    def bez(p0, p1, p2, n=14):
        return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                 (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in [i / n for i in range(n + 1)]]
    pts = [(0, 0), (W * 0.5, H * 0.06), (W, 0), (W, H * 0.52)]
    pts += bez((W, H * 0.52), (W * 0.94, H * 0.86), (W * 0.5, H))[1:]
    pts += bez((W * 0.5, H), (W * 0.06, H * 0.86), (0, H * 0.52))[1:]
    return pts

def _p_torii(W, H):
    pts = []
    for i in range(0, 25):
        x = i / 24
        pts.append((x * W, (0.15 * (1 - (2 * x - 1) ** 2)) * H))
    pts += [(W, 0), (W * 0.985, H * 0.12), (W * 0.935, H * 0.25), (W * 0.915, H * 0.25), (W * 0.915, H),
            (W * 0.085, H), (W * 0.085, H * 0.25), (W * 0.065, H * 0.25), (W * 0.015, H * 0.12)]
    return pts

def _p_scroll(W, H):
    cap = max(5.0, W * 0.035)
    ins = H * 0.09
    pts = []
    pts += _arc(W - cap, cap, cap, cap, -90, 0, 6)                 # right roll
    pts += _arc(W - cap, H - cap, cap, cap, 0, 90, 6)
    pts += [(W - cap * 2.1, H - ins), (cap * 2.1, H - ins)]        # bottom paper edge
    pts += _arc(cap, H - cap, cap, cap, 90, 180, 6)                # left roll
    pts += _arc(cap, cap, cap, cap, 180, 270, 6)
    pts += [(cap * 2.1, ins), (W - cap * 2.1, ins)]                # top paper edge
    return pts

def _p_badge(W, H):
    pts = []
    for i in range(160):
        a = math.tau * i / 160
        r = 0.94 + 0.06 * math.cos(14 * a)
        pts.append((W / 2 + math.cos(a) * r * W / 2, H / 2 + math.sin(a) * r * H / 2))
    return pts

def _p_burst(W, H):
    n, pts = 22, []
    for i in range(n * 2):
        a = math.tau * i / (n * 2)
        r = 1.0 if i % 2 == 0 else 0.84
        if i % 2 == 0:
            r = 0.93 + 0.07 * ((i * 7) % 5) / 4
        pts.append((W / 2 + math.cos(a) * r * W / 2, H / 2 + math.sin(a) * r * H / 2))
    return pts


# (key, display name, icon, group, builder)  builder = ("free", fn, anchor) | ("unit", factory, anchor_offset)
SHAPE_DEFS = [
    ("rect",      "Classic",       "▭",  "BASIC", None),
    ("rounded",   "Soft Rounded",  "▢",  "BASIC", ("free", _p_rounded, (0.5, 0.5))),
    ("pill",      "Capsule",       "💊", "BASIC", ("free", _p_pill, (0.5, 0.5))),
    ("ellipse",   "Oval",          "⬭",  "BASIC", ("free", _p_ellipse, (0.5, 0.5))),
    ("circle",    "Orb",           "⚪", "BASIC", ("circle", None, (0.5, 0.5))),
    ("hexagon",   "Hexagon",       "⬡",  "TECH",  ("free", _p_hexagon, (0.5, 0.5))),
    ("octagon",   "Octagon",       "🛑", "TECH",  ("free", _p_octagon, (0.5, 0.5))),
    ("chamfer",   "Cyber Panel",   "◣",  "TECH",  ("free", _p_chamfer, (0.5, 0.5))),
    ("mecha",     "Mecha Plate",   "🤖", "TECH",  ("free", _p_mecha, (0.5, 0.5))),
    ("slant",     "Speed Slant",   "▰",  "TECH",  ("free", _p_slant, (0.5, 0.5))),
    ("tag",       "Arrow Tag",     "🏷", "TECH",  ("free", _p_tag, (0.46, 0.5))),
    ("ticket",    "Ticket Stub",   "🎫", "TECH",  ("free", _p_ticket, (0.5, 0.5))),
    ("shield",    "Shield Crest",  "🛡", "TECH",  ("free", _p_shield, (0.5, 0.42))),
    ("gear",      "Cog",           "⚙",  "TECH",  ("unit", _gear_unit, None)),
    ("heart",     "Kawaii Heart",  "💖", "CUTE",  ("unit", _heart_unit, None)),
    ("star",      "Chubby Star",   "⭐", "CUTE",  ("unit", _star_unit, None)),
    ("flower",    "Flower",        "🌼", "CUTE",  ("unit", _flower_unit, None)),
    ("cloud",     "Fluffy Cloud",  "☁",  "CUTE",  ("unit", _cloud_unit, None)),
    ("droplet",   "Dewdrop",       "💧", "CUTE",  ("unit", _droplet_unit, None)),
    ("badge",     "Scallop Badge", "🏵", "CUTE",  ("free", _p_badge, (0.5, 0.5))),
    ("cat",       "Neko Head",     "🐱", "ANIME", ("unit", _cat_unit, None)),
    ("fox",       "Kitsune",       "🦊", "ANIME", ("unit", _fox_unit, None)),
    ("bunny",     "Usagi",         "🐰", "ANIME", ("unit", _bunny_unit, None)),
    ("sakura",    "Sakura Bloom",  "🌸", "ANIME", ("unit", _sakura_unit, None)),
    ("bubble",    "Manga Bubble",  "💬", "ANIME", ("unit", _bubble_unit, None)),
    ("burst",     "Shout Burst",   "💥", "ANIME", ("free", _p_burst, (0.5, 0.5))),
    ("torii",     "Torii Sign",    "⛩",  "ANIME", ("free", _p_torii, (0.5, 0.60))),
    ("scroll",    "Ninja Scroll",  "📜", "ANIME", ("free", _p_scroll, (0.5, 0.5))),
]
SHAPE_NAMES = {k: n for k, n, _i, _g, _b in SHAPE_DEFS}
SHAPE_ICONS = {k: i for k, _n, i, _g, _b in SHAPE_DEFS}
SHAPE_GROUPS = []                                   # [(group, [keys...]), ...] in display order
_gi = {}
for _k, _n, _i, _g, _b in SHAPE_DEFS:
    if _g not in _gi:
        _gi[_g] = []
        SHAPE_GROUPS.append((_g, _gi[_g]))
    _gi[_g].append(_k)
SHAPE_KEYS = [d[0] for d in SHAPE_DEFS]
_DEF = {d[0]: d for d in SHAPE_DEFS}
# how far a fixed silhouette may be stretched (ratio range = natural aspect / g ... natural aspect * g)
_STRETCH = {"heart": 1.55, "star": 1.45, "flower": 1.35, "cloud": 1.35, "droplet": 1.35,
            "cat": 1.25, "fox": 1.25, "bunny": 1.2, "sakura": 1.35, "bubble": 1.4, "gear": 1.35}


def shape_poly(key, W, H):
    """Silhouette polygon (pixel coords) for a window of W x H.  None for the plain rectangle."""
    d = _DEF.get(key)
    if d is None or d[4] is None:
        return None
    kind, fn, extra = d[4]
    if kind == "free":
        return fn(W, H)
    if kind == "circle":
        return _p_ellipse(W, H)
    return _unit(key, fn).poly(W, H)


# ── Fit the clock into a silhouette ─────────────────────────────────────────

def _inside(poly, x, y):
    c, n = False, len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            c = not c
        j = i
    return c


def _rect_inside(poly, x0, y0, x1, y1, samples=14):
    for i in range(samples + 1):
        t = i / samples
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        if not (_inside(poly, x, y0) and _inside(poly, x, y1) and _inside(poly, x0, y) and _inside(poly, x1, y)):
            return False
    return True


_FIT_CACHE = {}

def _fits_at(key, cw, ch, W, H, ax, ay, m=0.5):
    poly = shape_poly(key, W, H)
    cx, cy = ax * W, ay * H
    return _rect_inside(poly, cx - cw / 2 - m, cy - ch / 2 - m, cx + cw / 2 + m, cy + ch / 2 + m, 10)


def _min_scale(key, cw, ch, rho, ax, ay):
    """Smallest W (with H = W / rho; or rho=None -> proportional to the clock) that holds the clock."""
    def dims(k):
        if rho:
            W = max(cw, ch * rho) * k
            return W, W / rho
        return cw * k, ch * k
    hi = 1.0
    for _ in range(14):
        if _fits_at(key, cw, ch, *dims(hi), ax, ay):
            break
        hi *= 1.6
    else:
        return None
    lo = hi / 1.6 if hi > 1.0 else 0.5
    for _ in range(11):                                 # bisect
        mid = (lo + hi) / 2
        if _fits_at(key, cw, ch, *dims(mid), ax, ay):
            hi = mid
        else:
            lo = mid
    return dims(hi)


def fit_shape(key, cw, ch):
    """
    Smallest window of the chosen silhouette that fully contains a cw x ch clock.
    Returns (W, H, (padL, padT, padR, padB)) - the pads centre the clock inside the shape.
    The plain rectangle returns (cw, ch, (0, 0, 0, 0)).
    """
    cw, ch = int(cw), int(ch)
    d = _DEF.get(key)
    if d is None or d[4] is None:
        return cw, ch, (0, 0, 0, 0)
    ck = (key, cw, ch)
    hit = _FIT_CACHE.get(ck)
    if hit:
        return hit
    kind, fn, extra = d[4]
    unit = _unit(key, fn) if kind == "unit" else None
    ax, ay = (unit.anchor if unit else extra)
    if kind == "circle":
        cands = [1.0]
    elif unit:                                          # try several stretches, keep the smallest window
        g = _STRETCH.get(key, 1.3)
        cands = [unit.ar * g ** (i / 3.0) for i in range(-3, 4)]
    else:                                               # free shapes: also search for the tightest aspect
        base = cw / ch
        cands = [base * f for f in (0.55, 0.65, 0.75, 0.85, 0.95, 1.0, 1.1, 1.25, 1.45)]
    best = None
    for rho in cands:
        dm = _min_scale(key, cw, ch, rho, ax, ay)
        if dm and (best is None or dm[0] * dm[1] < best[0] * best[1]):
            best = dm
    W, H = best if best else (cw * 4, ch * 4)
    W, H = int(math.ceil(W)), int(math.ceil(H))
    cx, cy = ax * W, ay * H
    L = max(0, int(round(cx - cw / 2)))
    T = max(0, int(round(cy - ch / 2)))
    R = max(0, W - cw - L)
    B = max(0, H - ch - T)
    out = (cw + L + R, ch + T + B, (L, T, R, B))
    _FIT_CACHE[ck] = out
    return out
