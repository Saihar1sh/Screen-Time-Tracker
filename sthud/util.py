"""Pure helpers: formatting, ranks, colour maths and geometry."""
import colorsys
import math


#  PART 1 · SHARED HELPERS
#
#  Shared pure helpers for Screen Time HUD (colour maths, geometry, formatting).
# ────────────────────────────────────────────────────────────────────────────

def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))

def lerp(a, b, t):
    """The number a fraction t of the way from a to b."""
    return a + (b - a) * t

def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3

def ease_in(t):
    t = clamp(t)
    return t ** 3

# ── Formatting ──────────────────────────────────────────────────────────────
def hms(s):
    s = max(0, int(s))
    return f"{s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}"

def hms_label(s):
    s = max(0, int(s))
    h, r = divmod(s, 3600)
    m, s = divmod(r, 60)
    parts = []
    if h: parts.append(f"{h}h")
    if m: parts.append(f"{m}m")
    if s or not parts: parts.append(f"{s}s")
    return " ".join(parts)

def fmt_secs(s, fmt="hms", plus=False):
    """Format seconds as HH:MM:SS, HH:MM or '4h 55m'."""
    s = max(0, int(s))
    h, r = divmod(s, 3600)
    m = r // 60
    if fmt == "hm":
        out = f"{h:02d}:{m:02d}"
    elif fmt == "label":
        if h:
            out = f"{h}h {m}m" if m else f"{h}h"
        elif m:
            out = f"{m}m"
        else:
            out = f"{s}s"
    else:
        out = hms(s)
    return ("+" + out) if plus else out

def hm_label(minutes):
    h, m = divmod(int(minutes), 60)
    return f"{h}h {m:02d}m" if m else f"{h}h"

_KAN = "〇一二三四五六七八九"

def kanji_num(n):
    n = max(0, int(n))
    if n < 10:
        return _KAN[n]
    t, o = divmod(n, 10)
    return ("" if t == 1 else _KAN[t % 10]) + "十" + (_KAN[o] if o else "")

# ── Gamification ────────────────────────────────────────────────────────────
RANKS = [(1.00, "SS"), (0.90, "S"), (0.70, "A"), (0.50, "B"), (0.30, "C"), (0.10, "D"), (0.0, "E")]

def rank_for(pct):
    for th, r in RANKS:
        if pct >= th:
            return r
    return "E"

def power_level(el, target):
    """Anime-style power level: 9000 == daily target reached."""
    return int(el / max(1, target) * 9000)

# ── Colour maths ────────────────────────────────────────────────────────────
def _hex_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)

def _rgb_hex(r, g, b):
    return "#%02x%02x%02x" % (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))))

def lerp_color(a, b, t):
    t = max(0.0, min(1.0, t))
    ar, ag, ab = _hex_rgb(a)
    br, bg_, bb = _hex_rgb(b)
    return _rgb_hex(ar + (br - ar) * t, ag + (bg_ - ag) * t, ab + (bb - ab) * t)

def hsv_hex(h, s=0.85, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return _rgb_hex(r * 255, g * 255, b * 255)

# ── Geometry ────────────────────────────────────────────────────────────────
def polar(cx, cy, r, deg):
    """Point at radius r, angle deg measured clockwise from 12 o'clock."""
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)

def rrect_points(x0, y0, x1, y1, r):
    r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    return [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
            x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]

_PETAL = [(0, 0), (0.30, 0.48), (0.72, 0.56), (0.97, 0.20), (0.88, 0.0),
          (0.97, -0.20), (0.72, -0.56), (0.30, -0.48)]

def petal_points(cx, cy, ang_deg, L, W):
    """Notched cherry-blossom petal (use with smooth=True). ang is standard math angle."""
    a = math.radians(ang_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for u, v in _PETAL:
        x, y = u * L, v * W
        pts += [cx + x * ca - y * sa, cy + x * sa + y * ca]
    return pts

def gear_points(cx, cy, r_out, r_in, teeth, rot_deg):
    """Gear outline polygon. Tooth occupies [0, 0.5) of each pitch, gap the rest."""
    step = 360.0 / teeth
    pts = []
    for i in range(teeth):
        for off, r in ((0.0, r_in), (0.10, r_out), (0.40, r_out), (0.50, r_in)):
            a = math.radians(rot_deg + (i + off) * step)
            pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
    return pts

def star4(cx, cy, s):
    k = s * 0.28
    return [cx, cy - s, cx + k, cy - k, cx + s, cy, cx + k, cy + k,
            cx, cy + s, cx - k, cy + k, cx - s, cy, cx - k, cy - k]


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)
