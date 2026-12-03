"""
Screen Time HUD - "Anime Edition + Logbook"   (single-file build, self-updating)
=============================================================================
An always-on-top floor-time tracker with 39 clock skins (14 classic + 25 anime), 28 window
shapes, 4 sound packs and particle effects. It lives in the system tray only: no
taskbar button and no Alt+Tab entry.

HOW IT TRACKS
  - Counting starts at 09:00 IST and pauses on lock (Win+L), logoff and sleep.
  - EOD rule: a PC shutdown at or after 18:00 resets a same-day reboot. Quitting the
    HUD yourself (tray > Quit, or re-running the .bat) always resumes where you left off.
  - Crash-safe: the open segment is checkpointed every 30 s and recovered on next start.
  - Thread-safe segments; data is saved to disk on every segment stop.
  - Stats tab shows floor time, remaining, PC-on time and PC lock (Win+L) time.
  - DAILY LOGBOOK: every day records when you logged on to Windows, every lock / sleep /
    sign-out / power-off period (from - till), when the day ended, and your WORK SCREEN
    TIME. Open it from HUD Studio > Log, or read logs/daily_log.txt / daily_log.xlsx
    (rebuilt on every lock, unlock, shutdown and every 5 minutes). Power cuts are safe:
    a 30 s heartbeat lets the next start close the day at the last moment it was alive.
  - ONE PIECE VOYAGE clock: at your first login a random island from the manga's canon
    route is picked, plus a destination 2-4 islands further on. The ship sails the route
    as your work time fills the target and docks (LAND HO!) when the day is done.
  - Single-instance guard: a second launch exits silently; "--restart" (used by
    run_screen_time_hud.bat) asks the running HUD to save and quit, then takes over.
  - DAYS OFF: mark any day as Leave / Holiday / Weekend (HUD Studio > Days, or tray >
    Mark Today). A day off always takes priority: the timer never starts by itself,
    there is no target, no celebration, and it never breaks your streak.
  - LOCK SCREEN: Goal tab > "Count lock-screen time as floor time" keeps the timer
    running through Win+L. Every lock is logged either way.

TIPS
  Right-click the HUD ........ open HUD Studio (settings)
  Mouse wheel ................ resize        Ctrl + wheel ... cycle clock style
  Middle-click ............... next style    Double-click ... cheer + sparkle burst
  Drag ....................... move (snaps to screen edges, any monitor)
  Days tab > right-click a date .. quick menu: Leave / Holiday / Weekend / Working

FILES (in the data folder: next to the script, or %APPDATA%/ScreenTimeHUD for the packaged .exe)
  prefs.json                              settings (position, theme, scale, ...)
  logs/session_data.json                  live data for the current month
  logs/days_off.json                      days marked as leave / holiday / weekend
  logs/<month-year>.json                  auto-archived past months
  logs/<month-year>/                      per-month folder, refreshed on every save:
      <month-year>.json                   raw day data
      <month-year>.csv                    one row per day
      <month-year>_detailed_summary.csv   full per-day + month summary
  logs/daily_log.txt                      daily logbook, newest day first (always written)
  logs/daily_log.xlsx                     Excel logbook: Daily, Lock log, Weekly, Monthly sheets
  logs/error.log                          runtime errors
  logs/quit.signal                        short-lived restart request (--restart)
  logs/updater.log                        update checks / downloads
  sfx/                                    generated sound effects

CODE LAYOUT
  Part 1  Shared helpers          formatting, colour maths, geometry, ranks
  Part 2  Window helpers          shapes, fitting, Win32 regions, monitors
  Part 3  Sound engine            procedural SFX packs
  Part 4  Visual effects          particles, ambient layers, toasts, celebrations
  Part 5  Anime clock skins       25 anime skins (two mixins; "voyage" = One Piece canon route)
  Part 5b Daily logbook engine    summaries + txt / xlsx / csv writers, Windows logon time
  Part 6  Application             config, storage, session watcher, HUD, entry point
"""

import calendar
import colorsys
import copy
import csv
import ctypes
import hashlib
import json
import math
import os
import queue
import random
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
import traceback
import types
import wave
import tkinter as tk
import tkinter.font as tkfont
from ctypes import wintypes
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tkinter import colorchooser, messagebox, simpledialog

try:                                    # Windows-only sound playback
    import winsound
except ImportError:
    winsound = None

try:                                    # optional system-tray support
    import pystray
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except ImportError:
    HAS_TRAY = False


# ────────────────────────────────────────────────────────────────────────────
#  PART 1 · SHARED HELPERS
#
#  Shared pure helpers for Screen Time HUD (colour maths, geometry, formatting).
# ────────────────────────────────────────────────────────────────────────────

def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))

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


# ────────────────────────────────────────────────────────────────────────────
#  PART 2 · WINDOW HELPERS
#
#  Window-level helpers for Screen Time HUD:
#    * SHAPES        - 28 window silhouettes (basic / tech / cute / anime)
#    * fit_shape()   - works out how big a shape must be to hold the clock, and where the clock sits in it
#    * apply_region  - clips a Win32 window (or child frame) to a polygon with SetWindowRgn
#    * get_monitors  - every connected monitor (virtual-desktop coordinates, primary first)
#  Pure maths + ctypes; no Tk imports, so it can be tested anywhere.
# ────────────────────────────────────────────────────────────────────────────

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


# ── Win32: window regions & monitors ────────────────────────────────────────

def apply_region(hwnd, poly):
    """Clip a window to polygon `poly` (list of (x, y) in the window's own pixels). poly=None clears it."""
    if sys.platform != "win32" or not hwnd:
        return False
    try:
        user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
        user32.SetWindowRgn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        gdi32.CreatePolygonRgn.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        gdi32.CreatePolygonRgn.restype = ctypes.c_void_p
        if not poly:
            user32.SetWindowRgn(hwnd, None, True)
            return True

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        arr = (POINT * len(poly))(*[POINT(int(round(x)), int(round(y))) for x, y in poly])
        rgn = gdi32.CreatePolygonRgn(arr, len(poly), 2)          # 2 = WINDING
        if not rgn:
            return False
        user32.SetWindowRgn(hwnd, rgn, True)                     # the OS now owns the region
        return True
    except Exception:
        return False


def get_monitors(fallback=None):
    """
    All monitors as dicts {l, t, r, b, primary} in virtual-desktop coordinates (negative values
    are normal for monitors left of / above the primary).  Primary first, then left-to-right.
    """
    mons = []
    if sys.platform == "win32":
        try:
            user32 = ctypes.windll.user32

            class RECT(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                            ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

            class MONITORINFO(ctypes.Structure):
                _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", RECT), ("rcWork", RECT),
                            ("dwFlags", ctypes.c_ulong)]
            PROC = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p,
                                      ctypes.POINTER(RECT), ctypes.c_ssize_t)
            user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
            user32.EnumDisplayMonitors.argtypes = [ctypes.c_void_p, ctypes.c_void_p, PROC, ctypes.c_ssize_t]

            def cb(hmon, hdc, lprc, lparam):
                mi = MONITORINFO()
                mi.cbSize = ctypes.sizeof(MONITORINFO)
                if user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                    r = mi.rcMonitor
                    mons.append({"l": r.left, "t": r.top, "r": r.right, "b": r.bottom,
                                 "primary": bool(mi.dwFlags & 1)})
                return 1
            user32.EnumDisplayMonitors(None, None, PROC(cb), 0)
        except Exception:
            mons = []
    if not mons:
        mons = [dict(fallback or {"l": 0, "t": 0, "r": 1920, "b": 1080}, primary=True)]
    mons.sort(key=lambda m: (not m["primary"], m["l"], m["t"]))
    return mons


def monitor_for_point(mons, x, y):
    """Monitor containing (x, y), or the nearest one."""
    best, bd = mons[0], 1e18
    for m in mons:
        dx = max(m["l"] - x, 0, x - (m["r"] - 1))
        dy = max(m["t"] - y, 0, y - (m["b"] - 1))
        d = dx * dx + dy * dy
        if d < bd:
            best, bd = m, d
    return best


def clamp_to_desktop(mons, x, y, w, h):
    """
    Keep a w x h window on the virtual desktop.  It may straddle two monitors, but its centre must
    sit on a real monitor (so it can never be lost in a dead zone or on an unplugged screen).
    """
    L = min(m["l"] for m in mons)
    T = min(m["t"] for m in mons)
    R = max(m["r"] for m in mons)
    B = max(m["b"] for m in mons)
    x = max(L, min(x, R - w))
    y = max(T, min(y, B - h))
    cx, cy = x + w / 2, y + h / 2
    m = monitor_for_point(mons, cx, cy)
    ncx = max(m["l"], min(cx, m["r"] - 1))
    ncy = max(m["t"], min(cy, m["b"] - 1))
    return int(x + (ncx - cx)), int(y + (ncy - cy))


# ────────────────────────────────────────────────────────────────────────────
#  PART 3 · SOUND ENGINE
#
#  Procedural sound-effects engine for Screen Time HUD.
#  No audio assets needed: every effect is synthesised with the standard library,
#  written once to  sfx/<pack>_<name>_<vol>.wav  and played via winsound (Windows).
# ────────────────────────────────────────────────────────────────────────────

SR = 22050
PACKS = {"anime": "Anime", "retro": "Retro", "soft": "Soft", "scifi": "Sci-Fi"}

SOUND_NAMES = ["click", "tab", "ripple", "style", "theme", "pause", "resume", "dice",
               "hour", "notify", "warn", "win", "boot", "error"]
UI_SOUNDS = {"click", "tab", "ripple"}
PRIORITY = {"win": 3, "hour": 2, "notify": 2, "warn": 2, "boot": 1}

N = {"C5": 523.25, "D5": 587.33, "E5": 659.25, "G5": 783.99, "A5": 880.0, "B5": 987.77,
     "C6": 1046.5, "D6": 1174.66, "E6": 1318.5, "G6": 1568.0, "A6": 1760.0, "C7": 2093.0,
     "E7": 2637.0, "G4": 392.0, "A4": 440.0, "E4": 329.63}

_sin = math.sin
_exp = math.exp
_tau = math.tau


def _voice(pack, f, dur, vol=1.0):
    n = int(SR * dur)
    out = [0.0] * n
    if pack == "retro":                                   # chiptune square
        k = 6.0 / dur
        for i in range(n):
            t = i / SR
            ph = (f * t) % 1.0
            out[i] = vol * (1.0 if ph < 0.5 else -1.0) * 0.45 * _exp(-t * k) * min(1.0, t * 400)
    elif pack == "soft":                                  # round sine pop
        k = 4.5 / dur
        for i in range(n):
            t = i / SR
            out[i] = vol * (_sin(_tau * f * t) + 0.25 * _sin(_tau * 2 * f * t)) * 0.6 \
                * _exp(-t * k) * min(1.0, t * 120)
    elif pack == "scifi":                                 # FM blips
        k = 5.0 / dur
        for i in range(n):
            t = i / SR
            mod = 2.2 * _exp(-t * 9) * _sin(_tau * f * 2.01 * t)
            out[i] = vol * 0.6 * _sin(_tau * f * t + mod) * _exp(-t * k) * min(1.0, t * 300)
    else:                                                 # "anime": glassy bell
        parts = ((1.0, 1.0, 1.0), (2.756, 0.38, 1.7), (5.404, 0.16, 2.6), (8.93, 0.07, 3.6))
        k = 6.0 / dur
        for i in range(n):
            t = i / SR
            s = 0.0
            for r, a, dm in parts:
                s += a * _sin(_tau * f * r * t) * _exp(-t * k * dm)
            out[i] = vol * 0.5 * s * min(1.0, t * 400)
    return out


def _sweep(pack, f0, f1, dur, vol=1.0):
    n = int(SR * dur)
    out = [0.0] * n
    ph = 0.0
    for i in range(n):
        u = i / max(1, n - 1)
        f = f0 + (f1 - f0) * u
        ph += f / SR
        env = _sin(math.pi * u) ** 0.8
        if pack == "retro":
            w = 1.0 if (ph % 1.0) < 0.5 else -1.0
        else:
            w = _sin(_tau * ph)
        out[i] = vol * 0.4 * w * env
    return out


def _noise(dur, vol, rng, lo=0.05, hi=0.5):
    n = int(SR * dur)
    out = [0.0] * n
    y = 0.0
    for i in range(n):
        u = i / max(1, n - 1)
        a = lo + (hi - lo) * u
        y += a * (rng.uniform(-1, 1) - y)
        out[i] = vol * y * 1.6 * _sin(math.pi * u)
    return out


def _add(buf, start, samples):
    s = int(start * SR)
    need = s + len(samples)
    if len(buf) < need:
        buf.extend([0.0] * (need - len(buf)))
    for i, v in enumerate(samples):
        buf[s + i] += v


def _recipe(name, pack):
    rng = random.Random(name + pack)
    buf = []

    def note(t, f, d, v=1.0):
        _add(buf, t, _voice(pack, f, d, v))

    if name == "click":
        note(0, 1200 if pack != "retro" else 880, 0.05, 0.6)
    elif name == "tab":
        note(0, 880, 0.05, 0.5); note(0.04, 1320, 0.07, 0.5)
    elif name == "ripple":
        note(0, N["A6"], 0.09, 0.35)
    elif name == "style":
        _add(buf, 0, _noise(0.26, 0.5, rng)); _add(buf, 0, _sweep(pack, 300, 1500, 0.24, 0.8))
        note(0.2, N["G6"], 0.16, 0.6)
    elif name == "theme":
        for i in range(5):
            note(i * 0.045, rng.choice([N["E6"], N["G6"], N["A6"], N["C7"], N["E7"]]), 0.25, 0.45)
    elif name == "pause":
        note(0, 660, 0.09); note(0.08, 440, 0.15)
    elif name == "resume":
        note(0, 440, 0.09); note(0.08, 660, 0.15)
    elif name == "dice":
        for i in range(6):
            _add(buf, i * 0.05, _noise(0.03, 0.7, rng, 0.3, 0.9))
        note(0.34, N["C7"], 0.3, 0.5); note(0.40, N["E6"], 0.35, 0.5)
    elif name == "hour":
        note(0, N["E5"], 0.9, 0.9); note(0.26, N["A5"], 1.0, 0.9); note(0.5, N["C6"], 1.1, 0.6)
    elif name == "notify":
        note(0, N["B5"], 0.18, 0.7); note(0.12, N["E6"], 0.3, 0.7)
    elif name == "warn":
        for i in range(3):
            note(i * 0.14, 1400 + i * 120, 0.12, 0.7)
    elif name == "win":
        for i, f in enumerate((N["C5"], N["E5"], N["G5"], N["C6"])):
            note(i * 0.11, f, 0.5, 0.8)
        for f in (N["C6"], N["E6"], N["G6"]):
            note(0.5, f, 1.1, 0.7)
        for i in range(8):
            note(0.65 + i * 0.07, rng.choice([N["E7"], N["C7"], N["A6"], N["G6"]]), 0.3, 0.3)
    elif name == "boot":
        for i, f in enumerate((N["G4"], N["C5"], N["E5"], N["G5"])):
            note(i * 0.09, f, 0.35, 0.7)
    elif name == "error":
        note(0, 220, 0.2); note(0.12, 165, 0.3)
    peak = max((abs(v) for v in buf), default=1.0) or 1.0
    return buf, peak


def _write_wav(path, buf, peak, level):
    gain = min(0.95, 0.15 + 0.80 * level) / max(peak, 0.9)
    data = struct.pack("<%dh" % len(buf),
                       *[max(-32767, min(32767, int(v * gain * 32767))) for v in buf])
    tmp = str(path) + ".tmp"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(data)
    os.replace(tmp, path)


class Sfx:
    def __init__(self, folder, get_prefs):
        self.dir = Path(folder)
        self.get = get_prefs
        self._lock = threading.Lock()
        self._busy_until = 0.0
        self._busy_prio = 0
        try:
            self.dir.mkdir(exist_ok=True)
        except Exception:
            pass

    def _key(self):
        p = self.get()
        pack = p.get("sfx_pack", "anime")
        if pack not in PACKS:
            pack = "anime"
        level = max(1, min(10, int(round(float(p.get("sfx_volume", 0.6)) * 10))))
        return pack, level

    def _path(self, name, pack, level):
        return self.dir / f"{pack}_{name}_{level}.wav"

    def ensure(self, name):
        pack, level = self._key()
        path = self._path(name, pack, level)
        if not path.exists():
            with self._lock:
                if not path.exists():
                    buf, peak = _recipe(name, pack)
                    _write_wav(path, buf, peak, level / 10.0)
        return path

    def pregen(self):
        """Generate every effect for the current pack/volume in the background."""
        def run():
            try:
                pack, level = self._key()
                for f in self.dir.glob("*.wav"):          # drop stale volume/pack files
                    if not f.name.startswith(f"{pack}_") or not f.name.endswith(f"_{level}.wav"):
                        try: f.unlink()
                        except Exception: pass
                for n in SOUND_NAMES:
                    self.ensure(n)
            except Exception:
                pass
        threading.Thread(target=run, daemon=True).start()

    def play(self, name):
        p = self.get()
        if winsound is None or not p.get("sfx", True):
            return
        if name in UI_SOUNDS and not p.get("sfx_ui", True):
            return
        threading.Thread(target=self._play, args=(name,), daemon=True).start()

    def _play(self, name):
        try:
            path = self.ensure(name)
            prio = PRIORITY.get(name, 0)
            now = time.time()
            with self._lock:
                if now < self._busy_until and prio < self._busy_prio:
                    return
                with wave.open(str(path), "rb") as w:
                    dur = w.getnframes() / float(w.getframerate())
                self._busy_until, self._busy_prio = now + dur, prio
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except Exception:
            pass


# ────────────────────────────────────────────────────────────────────────────
#  PART 4 · VISUAL EFFECTS
#
#  VFX engine for Screen Time HUD (mixin for ScreenTimeHUD).
#    * particles: confetti, sparks, petals, rings, rockets (fireworks), stars, speed lines
#    * ambient layers: sparkles, sakura, snow, embers, bubbles, fireflies, matrix, focus lines
#    * anime "toast" banners that slash across the clock
#    * glitch bars, window shake, click ripples, style-switch transitions
# ────────────────────────────────────────────────────────────────────────────

AMBIENT_MODES = [("none", "Off", "⛔"), ("sparkles", "Sparkles", "✨"), ("sakura", "Sakura", "🌸"),
                 ("snow", "Snow", "❄"), ("embers", "Embers", "🔥"), ("bubbles", "Bubbles", "🫧"),
                 ("fireflies", "Fireflies", "🟡"), ("matrix", "Matrix", "01"), ("focus", "Focus lines", "⚡")]
CELEBRATIONS = [("random", "Random"), ("confetti", "Confetti"), ("fireworks", "Fireworks"),
                ("sakura", "Sakura"), ("burst", "Burst")]
CHEERS = ["Ganbatte!", "Keep the momentum!", "Level up!", "Focus mode: ON", "You got this!",
          "Power rising!", "Nakama energy!", "One more push!", "Stay sharp!", "Into the zone!"]
AMB_COUNT = {"sparkles": 9, "sakura": 7, "snow": 14, "embers": 10, "bubbles": 7, "fireflies": 8, "matrix": 12}
PINKS = ["#ffb7d5", "#ff8fc0", "#ffd6e8", "#ff9ecb"]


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
        self._snd("win")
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


# ────────────────────────────────────────────────────────────────────────────
#  PART 5 · ANIME CLOCK SKINS
#
#  25 anime skins: 13 newer ones in AnimeMoreMixin, 12 originals in AnimeClocksMixin.
#
#  13 more anime-inspired clock skins for Screen Time HUD (mixin, merged into AnimeClocksMixin).
#
#  All of these are original designs built on classic shonen / slice-of-life anime *ideas*:
#  charge-up-and-fire energy beams, spinning energy spheres, crashing wave slashes, hand-seal chains,
#  domain barriers, grand-line voyages, ninja scrolls, hex force-fields, sports-anime shots, idol stages,
#  magical-girl wands, RPG slimes and night trains in space.
#
#  Every skin reads:  S = state dict (pct, text, t = running-only animation clock, now, met, ...)
#                     P = resolved palette for this frame
# ────────────────────────────────────────────────────────────────────────────

MORE_STYLES = {
    "beam":      {"name": "Energy Beam",   "icon": "☄"},
    "vortex":    {"name": "Spiral Orb",    "icon": "🌀"},
    "wave":      {"name": "Wave Slash",    "icon": "🌊"},
    "seals":     {"name": "Seal Chain",    "icon": "🔗"},
    "dome":      {"name": "Barrier Dome",  "icon": "🌐"},
    "voyage":    {"name": "One Piece Voyage", "icon": "⛵"},
    "ninja":     {"name": "Ninja Scroll",  "icon": "📜"},
    "hexshield": {"name": "Hex Shield",    "icon": "⬢"},
    "court":     {"name": "Court Shot",    "icon": "🏀"},
    "idol":      {"name": "Idol Stage",    "icon": "🎤"},
    "wand":      {"name": "Star Wand",     "icon": "🪄"},
    "slime":     {"name": "Slime Hop",     "icon": "🟢"},
    "train":     {"name": "Sky Train",     "icon": "🚂"},
}
MORE_DIMS = {
    "beam": (172, 62), "vortex": (172, 66), "wave": (172, 54), "seals": (172, 52), "dome": (172, 62),
    "voyage": (212, 80), "ninja": (172, 52), "hexshield": (172, 60), "court": (172, 62), "idol": (172, 58),
    "wand": (172, 66), "slime": (172, 58), "train": (172, 56),
}
SEAL_GLYPHS = "子丑寅卯辰巳午未申酉戌亥"


class AnimeMoreMixin:

    # ── shared helpers ──────────────────────────────────────────────────────
    def _halo(self, c, cx, cy, r, col, P, steps=4, strength=0.40):
        """Soft glow made of stacked translucent-looking discs (colour blended towards the backdrop)."""
        for k in range(steps, 0, -1):
            rr = r * (1 + 0.55 * k)
            a = strength * (1 - k / (steps + 1)) ** 1.3
            c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill=lerp_color(P["bg"], col, a), outline="")

    def _spark_burst(self, c, x, y, rmin, rmax, n, seed, cols, width=1):
        rng = random.Random(seed)
        for _ in range(n):
            a = rng.uniform(0, math.tau)
            r0, r1 = rng.uniform(rmin, rmax * 0.5), rng.uniform(rmax * 0.6, rmax)
            c.create_line(x + math.cos(a) * r0, y + math.sin(a) * r0, x + math.cos(a) * r1, y + math.sin(a) * r1,
                          fill=rng.choice(cols), width=width)

    def _hour_ticks_line(self, c, x0, x1, y, hh, P):
        n = int(self._target() // 3600)
        for k in range(1, n + 1):
            x = x0 + (x1 - x0) * k * 3600 / self._target()
            if x0 < x < x1 - 1:
                c.create_line(x, y - hh, x, y + hh, fill=P["dim"])

    # ═════════════════════════════════════════════════════════════════
    # 1. Energy Beam - a charge orb fires a beam that creeps to the far end
    # ═════════════════════════════════════════════════════════════════
    def _draw_beam(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        u = max(0.8, h / 60)
        col, col2 = P["fg"], P["fg2"]
        px = self._fit(S["text"], w * 0.62, h * 0.36)
        self._text(c, w / 2, h * 0.24, S["text"], px, col, P)
        by, x0, x1 = h * 0.73, w * 0.085, w - 9
        c.create_line(x0, by, x1, by, fill=P["track"], width=max(2, 3 * u), dash=(3, 4))
        self._hour_ticks_line(c, x0, x1, by, 3 * u, P)
        L = (x1 - x0) * pct
        tip = x0 + L
        th = h * (0.095 + 0.045 * pct)
        orr = h * 0.15 * (1 + 0.14 * math.sin(t * 7.5))           # charge orb at the emitter
        hr = th * 1.45 * (1 + 0.15 * math.sin(t * 18))
        self._halo(c, x0, by, orr, col2, P, 3, 0.45)              # halos first so they never hide the beam
        if pct > 0.004:
            self._halo(c, tip, by, hr, col, P, 2, 0.40)
            N = max(6, int(L / 5))
            layers = ((1.0, lerp_color(P["bg"], col, 0.40)), (0.66, lerp_color(col, col2, 0.45)), (0.30, "#ffffff"))
            for li, (k, colr) in enumerate(layers):
                top, bot = [], []
                for i in range(N + 1):
                    s = i / N
                    wob = 1 + (0.14 * math.sin(t * 22 - i * 0.9 + li) if run else 0)
                    hh = th * k * wob * (0.45 + 0.55 * min(1.0, s * 5))
                    top.append((x0 + L * s, by - hh))
                    bot.append((x0 + L * s, by + hh))
                c.create_polygon([v for p in top + bot[::-1] for v in p], fill=colr, outline="")
            if run:                                              # energy pulses racing to the tip
                for j in range(3):
                    xx = x0 + L * ((t * 0.9 + j / 3) % 1.0)
                    c.create_oval(xx - 3 * u, by - th * 0.45, xx + 3 * u, by + th * 0.45,
                                  fill=lerp_color(col, "#ffffff", 0.7), outline="")
            c.create_oval(tip - hr, by - hr, tip + hr, by + hr, fill=lerp_color(col, "#ffffff", 0.45), outline="")
            c.create_oval(tip - hr * 0.55, by - hr * 0.55, tip + hr * 0.55, by + hr * 0.55, fill="#ffffff", outline="")
            if run:
                self._spark_burst(c, tip, by, hr, hr * 2.2, 6, int(now * 14), ["#ffffff", col, col2])
        c.create_oval(x0 - orr, by - orr, x0 + orr, by + orr, fill=lerp_color(col2, "#ffffff", 0.5), outline=col)
        c.create_oval(x0 - orr * 0.5, by - orr * 0.5, x0 + orr * 0.5, by + orr * 0.5, fill="#ffffff", outline="")
        if run:                                                    # particles being sucked into the orb
            for j in range(6):
                ph = (t * 1.3 + j / 6) % 1.0
                a = j * 1.05 + 0.4
                rr = orr * (3.2 - 2.6 * ph)
                xx, yy = x0 + math.cos(a) * rr, by + math.sin(a) * rr * 0.8
                c.create_oval(xx - 1, yy - 1, xx + 1, yy + 1, fill=lerp_color(P["bg"], "#ffffff", 0.3 + 0.6 * ph), outline="")
        if S["met"]:                                               # the blast hits the far end
            ph = (now * 1.6) % 1.0
            for k in range(2):
                rr = (ph + k * 0.5) % 1.0 * h * 0.62
                c.create_oval(x1 - rr, by - rr, x1 + rr, by + rr,
                              outline=lerp_color("#ffd700", P["bg"], ((ph + k * 0.5) % 1.0) ** 1.5), width=2)
            self._halo(c, x1, by, h * 0.12, "#ffd700", P, 3, 0.6)

    # ═════════════════════════════════════════════════════════════════
    # 2. Spiral Orb - a spinning energy sphere that swells as the day fills
    # ═════════════════════════════════════════════════════════════════
    def _draw_vortex(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        d, R, cx, cy = self._icon_geom(w, h)
        u = max(0.8, h / 66)
        col, col2 = P["fg"], P["fg2"]
        self._arc_progress(c, cx, cy, R - 1.5, pct, P, max(2, R * 0.07))
        rr = R * 0.80 * (0.42 + 0.58 * pct) * (1 + (0.03 * math.sin(t * 9) if run else 0))
        self._halo(c, cx, cy, rr, col, P, 4, 0.5)
        c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill=lerp_color(P["bg"], col, 0.30), outline=lerp_color(col, "#ffffff", 0.4))
        arms = 5
        for a in range(arms):
            pts = []
            for i in range(0, 25):
                s = i / 24
                ang = a * 360 / arms + t * 150 * (1.25 - s) + s * 250
                x, y = polar(cx, cy, rr * 0.96 * s, ang)
                pts += [x, y]
            c.create_line(*pts, smooth=True, fill=lerp_color(col, col2, 0.5), width=max(2, 4 * u))
            c.create_line(*pts, smooth=True, fill=lerp_color(col2, "#ffffff", 0.75), width=max(1, 1.4 * u))
        core = rr * 0.30
        self._halo(c, cx, cy, core, "#ffffff", P, 2, 0.5)
        c.create_oval(cx - core, cy - core, cx + core, cy + core, fill="#ffffff", outline="")
        if run:                                                    # orbiting sparks
            for k in range(5):
                x, y = polar(cx, cy, min(R - 3, rr * 1.18 + 3), t * 70 + k * 72)
                c.create_polygon(star4(x, y, 2.4 * u), fill=lerp_color(col2, "#ffffff", 0.6), outline="")
        if S["met"]:
            for k in range(10):
                x0, y0 = polar(cx, cy, R * 0.95, k * 36 + t * 50)
                x1, y1 = polar(cx, cy, R * 1.12, k * 36 + t * 50)
                c.create_line(x0, y0, x1, y1, fill="#ffd700", width=2)
        self._side_text(c, d + 14, w, h, S, P)

    # ═════════════════════════════════════════════════════════════════
    # 3. Wave Slash - traditional wave scales light up behind a crescent slash
    # ═════════════════════════════════════════════════════════════════
    def _draw_wave(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        rs = max(7.0, h * 0.21)
        rows = int(h / (rs * 0.5)) + 3
        cols = int(w / (2 * rs)) + 3
        head = w * pct
        for r in range(rows):
            y = r * rs * 0.5 + rs * 0.1
            depth = r / max(1, rows - 1)
            off = rs if r % 2 else 0
            for k in range(-1, cols):
                x = off + k * 2 * rs
                lit = x <= head
                if lit:
                    ph = (0.5 + 0.5 * math.sin(t * 2.4 + x * 0.07 + r * 0.9)) if run else 0.5
                    base = lerp_color(bg, lerp_color(col2, col, ph), 0.28 + 0.50 * depth)
                else:
                    base = lerp_color(bg, P["dim"], 0.55 + 0.35 * depth)
                edge = lerp_color(base, bg, 0.55)
                for j, f in enumerate((1.0, 0.68, 0.36)):
                    fc = base if j % 2 == 0 else lerp_color(base, "#ffffff", 0.22 if lit else 0.06)
                    c.create_oval(x - rs * f, y - rs * f, x + rs * f, y + rs * f, fill=fc, outline=edge)
        if pct > 0.01:                                             # the slash itself
            hx = clamp(head, rs, w - 3)
            ar = h * 0.62
            outer, inner = [], []
            for i in range(13):
                a = math.radians(-62 + 124 * i / 12)
                outer.append((hx + math.cos(a) * ar - ar * 0.55, h / 2 + math.sin(a) * ar))
            for i in range(12, -1, -1):
                a = math.radians(-62 + 124 * i / 12)
                inner.append((hx + math.cos(a) * ar * 0.86 - ar * 0.55 - ar * 0.10 * math.cos(a), h / 2 + math.sin(a) * ar * 0.98))
            pts = [v for p in outer + inner for v in p]
            c.create_polygon(pts, fill=lerp_color(col, "#ffffff", 0.8), outline=lerp_color(col, bg, 0.2))
            if run:                                                # spray
                rng = random.Random(int(now * 9))
                for _ in range(5):
                    c.create_oval(hx + rng.uniform(-4, 9), h / 2 + rng.uniform(-ar * 0.7, ar * 0.7),
                                  hx + rng.uniform(5, 12), h / 2 + rng.uniform(-ar * 0.7, ar * 0.7) + 2, fill="#ffffff", outline="")
        px = self._fit(S["text"], w * 0.62, h * 0.52)
        self._outlined(c, w / 2, h / 2, S["text"], px, "#ffffff" if run else P["fg"], lerp_color(bg, "#000000", 0.7))

    # ═════════════════════════════════════════════════════════════════
    # 4. Seal Chain - twelve glyph seals ignite one after another
    # ═════════════════════════════════════════════════════════════════
    def _draw_seals(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        px = self._fit(S["text"], w * 0.60, h * 0.40)
        self._text(c, w / 2, h * 0.27, S["text"], px, col, P)
        n = 12
        slot = (w - 8) / n
        rad = min(slot * 0.46, h * 0.20)
        y = h * 0.75
        fam = self._cjk_family()
        chain_y = y
        c.create_line(4 + slot / 2, chain_y, w - 4 - slot / 2, chain_y, fill=P["dim"], width=2)
        lit_end = 4 + slot / 2 + (w - 8 - slot) * clamp(pct * n / (n - 1) if n > 1 else pct)
        if pct > 0.01:
            c.create_line(4 + slot / 2, chain_y, min(lit_end, w - 4 - slot / 2), chain_y, fill=col2, width=2)
        for i in range(n):
            f = clamp(pct * n - i)
            x = 4 + slot * (i + 0.5)
            cur = (f > 0 and f < 1)
            pulse = 0.5 + 0.5 * math.sin(t * 7 + i) if run else 0.5
            if f >= 1 or S["met"]:
                body = lerp_color(bg, col, 0.55)
                edge = lerp_color(col, "#ffffff", 0.45)
                self._halo(c, x, y, rad, col, P, 2, 0.35)
                ink = "#ffffff"
            elif cur:
                body = lerp_color(bg, col2, 0.20 + 0.35 * pulse)
                edge = col2
                self._halo(c, x, y, rad, col2, P, 2, 0.25 * pulse)
                ink = lerp_color(col2, "#ffffff", 0.6)
            else:
                body, edge, ink = P["ghost"], P["dim"], P["dim"]
            c.create_oval(x - rad, y - rad, x + rad, y + rad, fill=body, outline=edge)
            c.create_text(x, y, text=SEAL_GLYPHS[i], fill=ink, font=(fam, -max(7, int(rad * 1.25)), "bold"))
        if S["met"] and int(now * 3) % 2 == 0:
            for i in range(n):
                x = 4 + slot * (i + 0.5)
                c.create_polygon(star4(x, y - rad - 2, 2.6), fill="#fff3b0", outline="")

    # ═════════════════════════════════════════════════════════════════
    # 5. Barrier Dome - a dark domain swells outward until it fills the frame
    # ═════════════════════════════════════════════════════════════════
    def _draw_dome(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        cx, cy = w / 2, h / 2
        for x in range(6, int(w), 14):                              # the world outside the barrier
            for y in range(6, int(h), 14):
                c.create_rectangle(x, y, x + 1, y + 1, fill=P["dim"], outline="")
        ex, ey = (w / 2 - 3) * (0.10 + 0.90 * ease_out(pct)), (h / 2 - 2) * (0.16 + 0.84 * ease_out(pct))
        dark = lerp_color(bg, "#000000", 0.62)
        c.create_oval(cx - ex, cy - ey, cx + ex, cy + ey, fill=dark, outline="")
        rng = random.Random(11)
        for i in range(26):                                         # drifting energy motes inside
            ang = rng.uniform(0, math.tau)
            rr = rng.uniform(0.1, 0.92)
            sp = rng.uniform(0.15, 0.45)
            a2 = ang + (t * sp if run else 0)
            x, y = cx + math.cos(a2) * ex * rr, cy + math.sin(a2) * ey * rr
            b = 0.25 + 0.55 * (0.5 + 0.5 * math.sin(now * 2 + i))
            c.create_oval(x - 0.9, y - 0.9, x + 0.9, y + 0.9, fill=lerp_color(dark, col2, b), outline="")
        for k, wd in ((0, 3), (1, 1)):                              # glowing shell
            e = 1 + 0.03 * k
            c.create_oval(cx - ex * e, cy - ey * e, cx + ex * e, cy + ey * e,
                          outline=lerp_color(col if k == 0 else col2, "#ffffff", 0.2 + 0.5 * k), width=wd)
        n = 22                                                      # rotating glyph ticks on the shell
        for i in range(n):
            a = math.radians(i * 360 / n + (t * 24 if run else 0))
            r0, r1 = 0.88, 0.96 if i % 2 else 0.99
            c.create_line(cx + math.cos(a) * ex * r0, cy + math.sin(a) * ey * r0,
                          cx + math.cos(a) * ex * r1, cy + math.sin(a) * ey * r1, fill=col)
        px = self._fit(S["text"], max(30, ex * 1.25), h * 0.42)
        self._outlined(c, cx, cy - 2, S["text"], px, "#ffffff" if not S["met"] else "#fff3b0", dark)
        if S["met"]:
            ph = (now * 1.2) % 1.0
            c.create_oval(cx - ex * (1 + ph * 0.5), cy - ey * (1 + ph * 0.5), cx + ex * (1 + ph * 0.5), cy + ey * (1 + ph * 0.5),
                          outline=lerp_color("#ffd700", bg, ph), width=2)

    # ═════════════════════════════════════════════════════════════════
    # 6. One Piece Voyage - a Straw Hat ship sails the CANON route between islands
    #    (random start island + destination picked at first login, stored in today's log entry)
    # ═════════════════════════════════════════════════════════════════
    def _vy_tone(self, col, P, amount=0.72):
        """Fixed brand colours go grey while the HUD is paused / waiting."""
        return col if P["running"] else lerp_color(col, "#6b7280", amount)

    def _vy_outlined(self, c, x, y, text, px, fill, P, anchor="center", bold=True, edge=None):
        """Text with a hard 1px outline - stays readable on any background."""
        font = self._f(px, bold)
        edge = edge or lerp_color(P["bg"], "#000000", 0.55)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            c.create_text(x + dx, y + dy, text=text, fill=edge, font=font, anchor=anchor)
        c.create_text(x, y, text=text, fill=fill, font=font, anchor=anchor)

    def _vy_sky(self, c, x0, y0, x1, y1, pct, P, n=8):
        """Time-of-day sky gradient (dawn -> day -> sunset). Returns (top, bottom)."""
        top = self._vy_tone(mix_multi(_SKY_TOP, pct), P, 0.55)
        bot = self._vy_tone(mix_multi(_SKY_BOT, pct), P, 0.55)
        for i in range(n):
            ya = y0 + (y1 - y0) * i / n
            yb = y0 + (y1 - y0) * (i + 1) / n
            c.create_rectangle(x0, ya, x1, yb + 1, fill=lerp_color(top, bot, (i + 0.5) / n), outline="")
        return top, bot

    def _vy_sun(self, c, x, y, r, pct, P):
        col = self._vy_tone(mix_multi(_SUN_COL, pct), P, 0.6)
        c.create_oval(x - r * 1.9, y - r * 1.9, x + r * 1.9, y + r * 1.9,
                      fill=lerp_color(col, mix_multi(_SKY_BOT, pct), 0.78), outline="")
        c.create_oval(x - r * 1.35, y - r * 1.35, x + r * 1.35, y + r * 1.35,
                      fill=lerp_color(col, mix_multi(_SKY_BOT, pct), 0.55), outline="")
        c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="")

    # ═════════════════════════════════════════════════════════════════════
    #  ONE PIECE  -  VOYAGE
    # ═════════════════════════════════════════════════════════════════════

    def _ensure_voyage(self, force=False):
        """Today's voyage: picked once at first login, then stored in the day entry."""
        day = self._day
        if force or not valid_voyage(day.get("voyage")):
            day["voyage"] = new_voyage()
            return True
        return False

    def _voyage_info(self, pct):
        self._ensure_voyage()
        return voyage_progress(self._day["voyage"], pct)

    def _vy_island(self, c, idx, x, y, u, P, dest=False, now=0.0, lit=True):
        """A small island silhouette sitting on the horizon at (x, y)."""
        name = ROUTE[idx][0]
        rng = random.Random(idx * 7919 + 17)
        base = self._vy_tone(_ISLAND_TINT.get(name, "#3f9a5d"), P, 0.5)
        dark = lerp_color(base, "#10261c", 0.38)
        wd = (17 + rng.random() * 8) * u
        ht = (6 + rng.random() * 5) * u
        # two overlapping humps = a tiny island with a hill
        for off, k, col in ((-0.20, 0.78, dark), (0.10, 1.0, base)):
            pts = [x + off * wd - wd * 0.42 * k, y + 1]
            for i in range(1, 8):
                t = i / 8
                pts += [x + off * wd - wd * 0.42 * k + wd * 0.84 * k * t,
                        y + 1 - ht * k * (math.sin(math.pi * t) ** 0.85) * (0.88 + 0.12 * rng.random())]
            pts += [x + off * wd + wd * 0.42 * k, y + 1]
            c.create_polygon(pts, fill=col, outline="")
        # a palm / hut on top
        tx = x - wd * 0.05
        c.create_line(tx, y - ht * 0.85, tx, y - ht * 1.5, fill=self._vy_tone("#6b4a2a", P), width=1)
        c.create_oval(tx - 2.2 * u, y - ht * 1.75, tx + 2.2 * u, y - ht * 1.35,
                      fill=self._vy_tone("#2e8b57", P), outline="")
        if dest:       # destination flag
            fx = x + wd * 0.38
            c.create_line(fx, y - ht * 0.9, fx, y - ht * 2.4, fill="#d9d9d9", width=1)
            wave = math.sin(now * 5) * 1.2 * u
            c.create_polygon(fx, y - ht * 2.4, fx + 6 * u, y - ht * 2.15 + wave, fx, y - ht * 1.9,
                             fill=self._vy_tone("#ff4d4d", P), outline="")

    def _vy_ship(self, c, x, y, u, kind, P, now):
        """Going Merry (kind='merry') or Thousand Sunny (kind='sunny'), facing right.
        (x, y) = waterline centre; u = scale."""
        def pt(*pairs):
            out = []
            for px_, py_ in zip(pairs[0::2], pairs[1::2]):
                out += [x + px_ * u, y + py_ * u]
            return out
        t = self._vy_tone
        wood, wood_d = t("#8a5a2b", P), t("#4b2f14", P)
        sail, sail_e = t("#fff6e2", P), t("#c9b78c", P)
        skull = t("#1c1c1c", P)
        if kind == "sunny":
            hull, hull_d = t("#e8a33d", P), t("#7a4a12", P)
            c.create_polygon(pt(-13, -1, -11, -6.5, 10, -6.5, 15, -8.5, 13.5, -3, 10, 1, -10, 1),
                             fill=hull, outline=hull_d)
            c.create_line(pt(-11, -6.5, 10, -6.5), fill=sail, width=1)
            for mx, mh in ((-3.5, 25), (6.5, 19)):
                c.create_line(pt(mx, -6.5, mx, -mh), fill=wood_d, width=2)
            c.create_polygon(pt(-4.5, -23, 4.8, -22, 5.5, -13.5, 4.8, -8, -4.5, -7.5), fill=sail, outline=sail_e)
            c.create_polygon(pt(7, -18, 12.5, -16.5, 13, -11, 12, -8, 7, -8), fill=sail, outline=sail_e)
            sx, sy = -0.2, -15.0
            # lion figurehead
            c.create_oval(*pt(12.8, -11.8, 19.6, -5.2), fill=t("#e0831f", P), outline="")
            c.create_oval(*pt(14.0, -10.6, 18.4, -6.4), fill=t("#ffd23f", P), outline="")
            flag_x, flag_top = -3.5, -25
        else:
            hull, hull_d = t("#8a5a2b", P), t("#4b2f14", P)
            c.create_polygon(pt(-12.5, -1, -10.5, -6.5, 8, -6.5, 14, -9.5, 12.5, -4, 9, 1, -9, 1),
                             fill=hull, outline=hull_d)
            c.create_line(pt(-10.5, -6.5, 8, -6.5), fill=t("#c79a5b", P), width=1)
            c.create_line(pt(0, -6.5, 0, -25), fill=wood_d, width=2)
            c.create_polygon(pt(-1.2, -24, 9.8, -22.6, 11, -14.5, 9.8, -8, -1.2, -7.4), fill=sail, outline=sail_e)
            sx, sy = 4.9, -15.4
            # sheep figurehead
            c.create_oval(*pt(11.8, -13.0, 17.6, -7.4), fill=t("#fff1c9", P), outline=t("#8a6b3f", P))
            c.create_oval(*pt(12.2, -13.4, 14.2, -11.6), fill=t("#fff1c9", P), outline=t("#8a6b3f", P))
            flag_x, flag_top = 0, -25
        # Straw Hat jolly roger on the main sail
        c.create_oval(*pt(sx - 3.0, sy - 2.6, sx + 3.0, sy + 3.4), fill=skull, outline="")
        c.create_oval(*pt(sx - 1.8, sy - 0.6, sx - 0.4, sy + 0.8), fill="#ffffff", outline="")
        c.create_oval(*pt(sx + 0.4, sy - 0.6, sx + 1.8, sy + 0.8), fill="#ffffff", outline="")
        c.create_oval(*pt(sx - 4.4, sy - 5.4, sx + 4.4, sy - 2.4), fill=t("#ffd54f", P), outline=t("#b98900", P))
        c.create_line(pt(sx - 3.2, sy - 3.2, sx + 3.2, sy - 3.2), fill=t("#d62828", P), width=max(1, int(u * 1.2)))
        # pennant
        c.create_polygon(pt(flag_x, flag_top, flag_x, flag_top - 4, flag_x + 6, flag_top - 2), fill=skull, outline="")

    def _draw_voyage(self, c, w, h, S, P):
        pct, now = S["pct"], S["now"]
        info = self._voyage_info(pct)
        u = h / 80.0
        start, dest, legs = info["start"], info["dest"], info["legs"]
        strip = max(18, int(h * 0.30))                    # text strip on top
        x0, x1, y0, y1 = 2, w - 2, strip, h - 2           # scene box
        hor = y0 + (y1 - y0) * 0.46                        # horizon line

        # sky + sun + clouds
        top, bot = self._vy_sky(c, x0, y0, x1, hor, pct, P)
        sun_r = max(3.0, 4.2 * u)
        sx = x0 + 18 + (x1 - x0 - 36) * pct
        sy = hor + sun_r * 0.6 - math.sin(math.pi * pct) * (hor - y0 - sun_r * 1.2)
        self._vy_sun(c, sx, sy, sun_r, pct, P)
        cloud = self._vy_tone(lerp_color("#ffffff", bot, 0.25), P)
        for k, (spd, cy_f, sz) in enumerate(((3.0, 0.30, 1.0), (2.0, 0.58, 0.75))):
            cx_ = ((now * spd + k * 97) % (w + 50)) - 25
            cy_ = y0 + (hor - y0) * cy_f
            for dx, dy, rr in ((0, 0, 5), (5, -1.5, 4), (-5, 0.5, 3.5), (10, 1, 3)):
                c.create_oval(cx_ + (dx - rr) * sz * u * 1.2, cy_ + (dy - rr * 0.55) * sz * u * 1.2,
                              cx_ + (dx + rr) * sz * u * 1.2, cy_ + (dy + rr * 0.55) * sz * u * 1.2,
                              fill=cloud, outline="")

        # clouds drift in from outside the frame - mask the margins
        c.create_rectangle(0, y0 - 1, x0, y1 + 2, fill=P["bg"], outline="")
        c.create_rectangle(x1, y0 - 1, w, y1 + 2, fill=P["bg"], outline="")

        # sea (drawn over the sun's lower half)
        sea_top = self._vy_tone(lerp_color(bot, "#1f7fbf", 0.62), P, 0.55)
        sea_bot = self._vy_tone("#0a2f55", P, 0.55)
        n = 5
        for i in range(n):
            ya = hor + (y1 - hor) * i / n
            yb = hor + (y1 - hor) * (i + 1) / n
            c.create_rectangle(x0, ya, x1, yb + 1, fill=lerp_color(sea_top, sea_bot, (i + 0.5) / n), outline="")
        wave_col = lerp_color(sea_top, "#ffffff", 0.35)
        for r in range(3):
            wy = hor + (y1 - hor) * (0.22 + 0.27 * r)
            pts = []
            for xx in range(int(x0), int(x1) + 1, 6):
                pts += [xx, wy + math.sin(xx * 0.28 + now * (1.6 + r * 0.4) + r * 2) * 1.3 * u]
            c.create_line(pts, fill=lerp_color(sea_top, wave_col, 0.5 + 0.2 * r), smooth=True)

        # route: islands + dotted course
        xl, xr = x0 + 22 * u + 8, x1 - 22 * u - 8
        lane = hor + (y1 - hor) * 0.36
        for k in range(legs + 1):
            ix = xl + (xr - xl) * k / legs
            self._vy_island(c, start + k, ix, hor, u * 1.05, P, dest=(k == legs), now=now)
        ship_x = xl + (xr - xl) * pct
        c.create_line(xl, lane + 6 * u, xr, lane + 6 * u, fill=lerp_color(sea_top, "#ffffff", 0.35), dash=(2, 4))
        if ship_x > xl + 1:
            c.create_line(xl, lane + 6 * u, ship_x, lane + 6 * u, fill=self._vy_tone("#ffe27a", P), dash=(2, 3))

        # ship (+ wake)
        bob = math.sin(now * 2.1) * 1.3 * u if P["running"] else 0.0
        ship_y = lane + 4 * u + bob
        if P["running"] and not info["arrived"]:
            for i in range(4):
                fx = ship_x - (14 + i * 6) * u
                c.create_line(fx, ship_y + 2 * u, fx - 5 * u, ship_y + 2 * u,
                              fill=lerp_color(sea_top, "#ffffff", 0.75 - i * 0.16))
        self._vy_ship(c, ship_x, ship_y, u * 1.08, info["ship"], P, now)

        # scene frame + island labels
        c.create_rectangle(x0, y0, x1, y1, outline=lerp_color(P["bg"], P["fg"], 0.30))
        lpx = max(7, int(h * 0.105))
        a, b = ROUTE[start][1], ROUTE[dest][1]
        self._vy_outlined(c, x0 + 4, y1 - lpx * 0.85, a, lpx, "#eef6ff", P, anchor="w", bold=False)
        self._vy_outlined(c, x1 - 4, y1 - lpx * 0.85, b, lpx, "#fff2b8", P, anchor="e", bold=False)

        # top strip: time (left) + where we're headed (right)
        px = self._fit(S["text"], w * 0.44, strip * 0.82)
        self._text(c, 4, strip / 2, S["text"], px, P["fg"], P, anchor="w")
        if info["arrived"]:
            l1, l2, col = "LAND HO!", f"Arrived: {ROUTE[dest][1]}", "#ffd700"
        else:
            l1 = f"→ {ROUTE[info['nxt']][1]}"
            l2 = f"{int(pct * 100)}% · island {info['leg'] + 1}/{legs}"
            col = P["fg2"] if P["running"] else P["muted"]
        p1 = self._fit(l1, w * 0.48, strip * 0.46)
        p2 = self._fit(l2, w * 0.48, strip * 0.38, bold=False)
        c.create_text(w - 5, strip * 0.30, text=l1, fill=col, font=self._f(p1), anchor="e")
        c.create_text(w - 5, strip * 0.76, text=l2, fill=P["bar"] if P["running"] else P["muted"],
                      font=self._f(p2, False), anchor="e")

    # ═════════════════════════════════════════════════════════════════
    # 7. Ninja Scroll - the scroll unrolls, a throwing star rides the edge
    # ═════════════════════════════════════════════════════════════════
    def _draw_ninja(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        u = max(0.8, h / 52)
        rollw = 10.0 * u
        top, bot = h * 0.16, h * 0.84
        x_left, x_full = 4 + rollw, w - 4 - rollw
        xe = x_left + (x_full - x_left) * pct
        paper_dim = lerp_color(bg, P["dim"], 0.55)
        c.create_rectangle(x_left, top + 3, x_full, bot - 3, fill=lerp_color(bg, "#000000", 0.2), outline=P["dim"], dash=(2, 3))
        if pct > 0.004:
            paper = lerp_color("#e8d6a8", col, 0.10) if run else lerp_color("#cfc7b0", P["muted"], 0.3)
            ink = lerp_color("#2b1a10", bg, 0.15)
            c.create_rectangle(x_left, top + 3, xe, bot - 3, fill=paper, outline=lerp_color(paper, "#6b4a2a", 0.5))
            c.create_line(x_left, top + 6, xe, top + 6, fill=lerp_color(paper, "#8d5a2b", 0.55))
            c.create_line(x_left, bot - 6, xe, bot - 6, fill=lerp_color(paper, "#8d5a2b", 0.55))
            rng = random.Random(5)
            for i in range(9):                                      # brush strokes on the paper
                xx = x_left + (x_full - x_left) * (i + 0.5) / 9
                if xx < xe - 4:
                    yy = rng.uniform(top + 9, bot - 9)
                    c.create_line(xx - 4, yy, xx + 4, yy + rng.uniform(-3, 3), fill=lerp_color(paper, ink, 0.35), width=2)
        def roll(x, lit):
            c.create_rectangle(x - rollw / 2, top, x + rollw / 2, bot, fill=lerp_color("#c9a16a", bg, 0.15 if lit else 0.5), outline=lerp_color("#6b4a2a", bg, 0.1))
            c.create_rectangle(x - rollw / 2 + 2, top, x - rollw / 2 + 4, bot, fill=lerp_color("#f0d9a8", bg, 0.1 if lit else 0.5), outline="")
            c.create_oval(x - rollw / 2 - 1, top - 3, x + rollw / 2 + 1, top + 3, fill=lerp_color("#8d5a2b", bg, 0.1), outline="")
            c.create_oval(x - rollw / 2 - 1, bot - 3, x + rollw / 2 + 1, bot + 3, fill=lerp_color("#8d5a2b", bg, 0.1), outline="")
        roll(4 + rollw / 2, True)
        roll(max(xe, x_left) + rollw / 2 if pct > 0.004 else x_left + rollw / 2, True)
        px = self._fit(S["text"], w * 0.52, h * 0.44)
        self._outlined(c, w / 2, h / 2, S["text"], px, "#ffffff" if run else P["fg"], lerp_color(bg, "#000000", 0.8))
        sxr = clamp(max(xe, x_left) + rollw / 2, x_left, w - 8)           # spinning throwing star on the edge
        sr = h * 0.15
        pts = []
        for i in range(4):
            a = math.radians((t * 380 if run else 0) + i * 90)
            pts += [sxr + math.cos(a) * sr, h / 2 + math.sin(a) * sr]
            a2 = a + math.radians(45)
            pts += [sxr + math.cos(a2) * sr * 0.38, h / 2 + math.sin(a2) * sr * 0.38]
        c.create_polygon(pts, fill=lerp_color("#cfd8dc", col, 0.2), outline="#37474f")
        c.create_oval(sxr - 1.6, h / 2 - 1.6, sxr + 1.6, h / 2 + 1.6, fill="#37474f", outline="")
        if S["met"]:                                                # red hanko seal
            st = self._anim_state.setdefault("ninja", {"t0": now})
            k = clamp((now - st["t0"]) / 0.3)
            sc = 1 + 0.35 * math.sin(math.pi * k) if k < 1 else 1.0
            s0 = h * 0.22 * sc
            hx, hy = w - 30 * u, h / 2
            c.create_rectangle(hx - s0, hy - s0, hx + s0, hy + s0, fill="#d62839", outline="#ffd0d0")
            c.create_text(hx, hy, text="完", fill="#fff5f5", font=(self._cjk_family(), -int(s0 * 1.5), "bold"), angle=-6)

    # ═════════════════════════════════════════════════════════════════
    # 8. Hex Shield - a honeycomb force-field powers up from left to right
    # ═════════════════════════════════════════════════════════════════
    def _draw_hexshield(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        r = max(7.0, h * 0.165)
        dx, dy = r * 1.5, r * math.sqrt(3) / 2
        ncol = int(w / dx) + 2
        nrow = int(h / (dy * 2)) + 2
        head = w * pct
        for ci in range(-1, ncol):
            for ri in range(-1, nrow):
                x = ci * dx + r
                y = ri * dy * 2 + (dy if ci % 2 else 0) + dy * 0.4
                pts = [(x + (r - 1) * math.cos(math.radians(60 * k)), y + (r - 1) * math.sin(math.radians(60 * k))) for k in range(6)]
                lit = x <= head
                if lit:
                    edge_d = head - x
                    glow = clamp(1 - edge_d / (w * 0.18))
                    flick = (0.5 + 0.5 * math.sin(t * 3 + ci * 1.7 + ri * 2.3)) if run else 0.4
                    f = lerp_color(bg, lerp_color(col2, col, x / max(w, 1)), 0.18 + 0.20 * flick + 0.45 * glow)
                    o = lerp_color(col, "#ffffff", 0.25 * glow)
                else:
                    f, o = P["ghost"], lerp_color(bg, P["dim"], 0.8)
                c.create_polygon([v for p in pts for v in p], fill=f, outline=o)
        if pct > 0.01 and run:                                        # scan line at the front
            c.create_line(head, 0, head, h, fill=lerp_color(col, "#ffffff", 0.7), width=2)
        px = self._fit(S["text"], w * 0.58, h * 0.44)
        tw = self._font_obj(px, True).measure(S["text"])
        c.create_polygon(rrect_points(w / 2 - tw / 2 - 8, h / 2 - px * 0.62, w / 2 + tw / 2 + 8, h / 2 + px * 0.62, 5), smooth=True,
                         fill=lerp_color(bg, "#000000", 0.55), outline=lerp_color(bg, col, 0.45))
        self._text(c, w / 2, h / 2, S["text"], px, col, P)
        if S["met"] and int(now * 5) % 2 == 0:
            c.create_rectangle(1, 1, w - 2, h - 2, outline="#ffd700", width=2)

    # ═════════════════════════════════════════════════════════════════
    # 9. Court Shot - the ball flies its arc towards the hoop
    # ═════════════════════════════════════════════════════════════════
    def _draw_court(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        u = max(0.8, h / 62)
        sx, sy = 16.0 * u, h * 0.74
        hx, hy = w - 24.0 * u, h * 0.40
        apex = h * 0.06

        def path(k):
            x = sx + (hx - sx) * k
            y = (1 - k) * (1 - k) * sy + 2 * (1 - k) * k * (apex - h * 0.30) + k * k * hy
            return x, y
        c.create_line(0, h - 2, w, h - 2, fill=P["dim"])                 # floor
        for i in range(0, 27):                                            # dotted trajectory
            k = i / 26
            x, y = path(k)
            c.create_oval(x - u, y - u, x + u, y + u, fill=P["dim"] if k > pct else lerp_color(col2, bg, 0.2), outline="")
        wc = lerp_color(P["dim"], "#ffffff", 0.3)
        c.create_rectangle(hx + 8 * u, hy - 15 * u, hx + 11 * u, hy + 8 * u, fill=wc, outline="")           # backboard
        c.create_rectangle(hx + 3 * u, hy - 9 * u, hx + 8 * u, hy - 2 * u, outline=wc)
        sway = math.sin(now * 12) * 2.5 * u if S["met"] else 0
        for k in range(6):                                                # net
            xa = hx - 8 * u + k * 3.2 * u
            c.create_line(xa, hy, hx - 5 * u + k * 2.0 * u + sway, hy + 12 * u, fill=lerp_color(bg, "#ffffff", 0.55))
        c.create_line(hx - 6 * u + sway * 0.5, hy + 6 * u, hx + 8 * u + sway * 0.5, hy + 6 * u, fill=lerp_color(bg, "#ffffff", 0.35))
        c.create_line(hx - 9 * u, hy, hx + 8 * u, hy, fill="#ff6a2b", width=max(2, 2 * u))                  # rim
        bxp, byp = path(clamp(pct))
        if S["met"]:
            bxp, byp = hx - u, hy + 6 * u + (now * 20 * u % (7 * u))
        bob = abs(math.sin(t * 6)) * 1.5 * u if (run and not S["met"]) else 0
        byp -= bob
        br = h * 0.10
        c.create_oval(bxp - br, byp - br, bxp + br, byp + br, fill="#ff8a3d", outline="#7a3410", width=1.4)
        a = (t * 400 if run else 0)
        for k in range(2):
            ang = math.radians(a + k * 90)
            c.create_line(bxp - math.cos(ang) * br, byp - math.sin(ang) * br, bxp + math.cos(ang) * br, byp + math.sin(ang) * br, fill="#7a3410")
        px = self._fit(S["text"], w * 0.40, h * 0.32)
        self._outlined(c, w * 0.46, h * 0.83, S["text"], px, "#ffffff" if run else P["fg"], lerp_color(bg, "#000000", 0.7))
        if S["met"]:
            if int(now * 6) % 2 == 0:
                self._outlined(c, w * 0.5, h * 0.16, "SWISH!", max(8, int(h * 0.20)), "#fff3b0", lerp_color(bg, "#000000", 0.7))
            for k in range(5):
                a2 = (now * 3 + k * 1.3)
                c.create_polygon(star4(hx + math.cos(a2) * 14 * u, hy + math.sin(a2) * 10 * u, 2.2 * u), fill="#fff3b0", outline="")

    # ═════════════════════════════════════════════════════════════════
    # 10. Idol Stage - spotlights sweep while an equalizer climbs
    # ═════════════════════════════════════════════════════════════════
    def _draw_idol(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        dark = lerp_color(bg, "#000000", 0.35)
        c.create_rectangle(0, 0, w, h, fill=dark, outline="")
        for k, (bx_, ccol) in enumerate(((0.2, col), (0.5, col2), (0.8, col))):      # stage spotlights
            sway = math.sin(t * 0.9 + k * 2.1) * w * 0.12 if run else 0
            ax = w * bx_
            tx = ax + sway + (k - 1) * w * 0.10
            c.create_polygon(ax - 3, 0, ax + 3, 0, tx + w * 0.12, h * 0.78, tx - w * 0.12, h * 0.78,
                             fill=lerp_color(dark, ccol, 0.13), outline="")
            c.create_oval(ax - 3, -2, ax + 3, 4, fill=lerp_color(ccol, "#ffffff", 0.6), outline="")
        n = 26
        slot = (w - 8) / n
        base = h - 4
        for i in range(n):
            x = 4 + slot * i
            lit = (i + 0.5) / n <= pct
            beat = 0.5 + 0.5 * math.sin(t * 5.3 + i * 0.9) * math.sin(t * 2.1 + i * 0.37) if run else 0.35
            top = base - (h * 0.18 + h * 0.34 * beat) * (1.0 if lit else 0.55)
            if lit:
                colr = lerp_color(col2, col, i / n)
                c.create_rectangle(x + 1, top, x + slot - 1, base, fill=colr, outline="")
                c.create_rectangle(x + 1, top, x + slot - 1, top + 2, fill=lerp_color(colr, "#ffffff", 0.6), outline="")
            else:
                c.create_rectangle(x + 1, top, x + slot - 1, base, fill=P["ghost"], outline="")
        px = self._fit(S["text"], w * 0.62, h * 0.40)
        self._outlined(c, w / 2, h * 0.30, S["text"], px, "#ffffff" if run else P["fg"], dark)
        if S["met"]:
            rng = random.Random(int(now * 8))
            for _ in range(10):
                c.create_polygon(star4(rng.uniform(4, w - 4), rng.uniform(3, h * 0.7), rng.uniform(1.6, 3.2)),
                                 fill=rng.choice(["#fff3b0", "#ffb7d5", "#aef2ff"]), outline="")

    # ═════════════════════════════════════════════════════════════════
    # 11. Star Wand - five star points charge up, ribbons swirl around the wand
    # ═════════════════════════════════════════════════════════════════
    def _draw_wand(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        d, R, cx, cy = self._icon_geom(w, h)
        sc = R * 0.92
        sway = math.sin(t * 2.0) * 5 if run else 0
        hx, hy = cx + sc * 0.62, cy + sc * 0.78                          # handle end
        c.create_line(cx, cy + sc * 0.1, hx, hy, fill=lerp_color("#f5d6a8", bg, 0.15), width=max(3, R * 0.14), capstyle="round")
        c.create_oval(hx - 3, hy - 3, hx + 3, hy + 3, fill=col2, outline="")
        for ri in range(2):                                              # ribbons
            pts = []
            for i in range(0, 17):
                s = i / 16
                ang = math.radians(135 + ri * 160 + sway * 3)
                x = cx + math.cos(ang) * s * R * 1.25 + math.sin(s * 6 + t * 3 + ri * 2) * 4 * s
                y = cy + math.sin(ang) * s * R * 0.9 + math.cos(s * 6 + t * 3 + ri * 2) * 3 * s
                pts += [x, y]
            c.create_line(*pts, smooth=True, fill=lerp_color(col2 if ri else col, bg, 0.25), width=2)
        self._halo(c, cx, cy, sc * 0.55, col, P, 3, 0.35 * (0.3 + pct))
        for i in range(5):                                               # five spikes light one by one
            f = clamp(pct * 5 - i)
            a0 = -90 + i * 72
            tip = polar(cx, cy, sc, a0)
            l1 = polar(cx, cy, sc * 0.42, a0 - 36)
            l2 = polar(cx, cy, sc * 0.42, a0 + 36)
            fill = lerp_color(P["ghost"], lerp_color(col2, col, i / 4), f) if f > 0 else P["ghost"]
            c.create_polygon(cx, cy, *l1, *tip, *l2, fill=fill, outline=lerp_color(P["dim"], "#ffffff", 0.5 * f))
        c.create_oval(cx - sc * 0.17, cy - sc * 0.17, cx + sc * 0.17, cy + sc * 0.17, fill=lerp_color(col, "#ffffff", 0.7), outline=col2)
        if run:
            for k in range(4):
                a = t * 90 + k * 90
                x, y = polar(cx, cy, sc * (1.12 + 0.1 * math.sin(t * 5 + k)), a)
                c.create_polygon(star4(x, y, 2.4), fill=lerp_color(col2, "#ffffff", 0.7), outline="")
        if S["met"]:
            self._spark_burst(c, cx, cy, sc, sc * 1.4, 8, int(now * 7), ["#fff3b0", "#ffffff", col2])
        self._side_text(c, d + 14, w, h, S, P)

    # ═════════════════════════════════════════════════════════════════
    # 12. Slime Hop - a squishy slime hops towards the treasure chest
    # ═════════════════════════════════════════════════════════════════
    def _draw_slime(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        u = max(0.8, h / 58)
        gy = h * 0.86
        c.create_rectangle(0, gy, w, h, fill=lerp_color(bg, "#2e7d32", 0.25), outline="")
        for i in range(0, int(w), int(9 * u)):                           # grass tufts
            hh = (2 + (i * 7 % 4)) * u
            c.create_line(i, gy, i - u, gy - hh, fill=lerp_color(bg, "#66bb6a", 0.55))
        x0, x1 = 20.0 * u, w - 40 * u
        px_ = x0 + (x1 - x0) * pct
        hop = abs(math.sin(t * 4.0)) if run else 0.0
        sqx, sqy = 1 + 0.18 * (1 - hop), 1 - 0.18 * (1 - hop)
        base = h * 0.16 * (0.75 + 0.25 * pct)
        rx, ry = base * 1.15 * sqx, base * sqy
        cy = gy - ry - hop * h * 0.20
        body = lerp_color(col, "#ffffff", 0.18) if run else lerp_color(col, bg, 0.3)
        edge = lerp_color(body, "#000000", 0.4)
        c.create_oval(px_ - rx * (0.7 + 0.3 * (1 - hop)), gy - 2, px_ + rx * (0.7 + 0.3 * (1 - hop)), gy + 2, fill=lerp_color(bg, "#000000", 0.5), outline="")
        c.create_polygon(px_ - rx, cy + ry * 0.5, px_ - rx * 0.6, cy - ry * 0.4, px_, cy - ry * 1.55, px_ + rx * 0.6, cy - ry * 0.4,
                         px_ + rx, cy + ry * 0.5, px_ + rx * 0.7, cy + ry, px_ - rx * 0.7, cy + ry, fill=body, outline=edge, smooth=True)
        c.create_oval(px_ - rx * 0.55, cy - ry * 0.55, px_ - rx * 0.15, cy - ry * 0.15, fill=lerp_color(body, "#ffffff", 0.7), outline="")
        ink = lerp_color(bg, "#000000", 0.8)
        er = max(2.0, rx * 0.17)
        for sgn in (-1, 1):
            ex = px_ + sgn * rx * 0.34
            if not run or (now % 3.7) < 0.12:
                c.create_line(ex - er, cy + ry * 0.08, ex + er, cy + ry * 0.08, fill=ink, width=2)
            else:
                c.create_oval(ex - er, cy - ry * 0.15, ex + er, cy + ry * 0.35, fill=ink, outline="")
                c.create_oval(ex - er * 0.6, cy - ry * 0.10, ex - er * 0.1, cy + ry * 0.08, fill="#ffffff", outline="")
        c.create_arc(px_ - er * 1.4, cy + ry * 0.18, px_ + er * 1.4, cy + ry * 0.62, start=200, extent=140, style="arc", outline=ink, width=1.5)
        if S["met"]:                                                     # crown
            q = rx * 0.45
            c.create_polygon(px_ - q, cy - ry * 1.45, px_ - q, cy - ry * 1.9, px_ - q * 0.5, cy - ry * 1.65, px_, cy - ry * 2.0,
                             px_ + q * 0.5, cy - ry * 1.65, px_ + q, cy - ry * 1.9, px_ + q, cy - ry * 1.45, fill="#ffd700", outline="#b8860b")
        chx, chy = w - 19 * u, gy                                        # treasure chest
        c.create_rectangle(chx - 10 * u, chy - 9 * u, chx + 10 * u, chy, fill="#8d5a2b", outline="#4e2f12")
        c.create_line(chx - 10 * u, chy - 5 * u, chx + 10 * u, chy - 5 * u, fill="#4e2f12")
        c.create_rectangle(chx - 2 * u, chy - 6 * u, chx + 2 * u, chy - 2 * u, fill="#ffd700", outline="")
        if S["met"]:
            c.create_polygon(chx - 10 * u, chy - 9 * u, chx + 10 * u, chy - 9 * u, chx + 8 * u, chy - 18 * u, chx - 8 * u, chy - 18 * u,
                             fill="#a1672f", outline="#4e2f12")
            self._halo(c, chx, chy - 11 * u, 6 * u, "#ffd700", P, 3, 0.6)
            rng = random.Random(int(now * 7))
            for _ in range(4):
                c.create_polygon(star4(chx + rng.uniform(-9, 9) * u, chy - rng.uniform(12, 28) * u, rng.uniform(1.6, 3) * u), fill="#fff3b0", outline="")
        else:
            c.create_arc(chx - 10 * u, chy - 15 * u, chx + 10 * u, chy - 3 * u, start=0, extent=180, fill="#a1672f", outline="#4e2f12")
        px = self._fit(S["text"], w * 0.50, h * 0.30)
        self._outlined(c, w * 0.5, h * 0.17, S["text"], px, "#ffffff" if run else P["fg"], lerp_color(bg, "#000000", 0.7))

    # ═════════════════════════════════════════════════════════════════
    # 13. Sky Train - a night train races across the stars; the headlight shows progress
    # ═════════════════════════════════════════════════════════════════
    def _draw_train(self, c, w, h, S, P):
        t, pct, now, run = S["t"], S["pct"], S["now"], P["running"]
        col, col2, bg = P["fg"], P["fg2"], P["bg"]
        night = lerp_color(bg, "#000000", 0.3)
        c.create_rectangle(0, 0, w, h, fill=night, outline="")
        rng = random.Random(3)
        for i in range(22):                                              # parallax stars
            sx = (rng.uniform(0, w) - t * (6 + 9 * rng.random())) % w if run else rng.uniform(0, w)
            sy = rng.uniform(2, h * 0.62)
            b = 0.3 + 0.6 * (0.5 + 0.5 * math.sin(now * 1.5 + i))
            c.create_oval(sx - 0.8, sy - 0.8, sx + 0.8, sy + 0.8, fill=lerp_color(night, "#ffffff", b), outline="")
        mx, my = w * 0.82, h * 0.26                                       # moon
        c.create_oval(mx - 7, my - 7, mx + 7, my + 7, fill=lerp_color(night, "#fff3c4", 0.8), outline="")
        c.create_oval(mx - 3, my - 8, mx + 10, my + 5, fill=night, outline="")
        ry = h * 0.84
        c.create_line(0, ry, w, ry, fill=lerp_color(P["dim"], "#ffffff", 0.25), width=2)
        off = (t * 40) % 8 if run else 0
        for x in range(-8, int(w) + 8, 8):                                 # sleepers
            c.create_line(x - off, ry + 1, x - off - 2, ry + 5, fill=P["dim"])
        n_car = 3
        car_w, car_h = h * 0.30, h * 0.20
        front = 14 + car_w * (n_car + 1) + (w - 24 - car_w * (n_car + 1)) * pct
        engine_x1 = front
        bump = math.sin(t * 17) * 0.5 if run else 0
        yb = ry - car_h - 1 + bump
        for k in range(n_car):                                            # carriages (rear to front)
            x1 = front - car_w * 1.15 * (k + 1) - 2
            x0 = x1 - car_w
            c.create_polygon(rrect_points(x0, yb, x1, yb + car_h, 3), smooth=True, fill=lerp_color(night, col2, 0.55), outline=lerp_color(col2, "#ffffff", 0.3))
            for wi in range(3):
                wx = x0 + 3 + wi * (car_w - 6) / 3
                lit = lerp_color(night, "#ffe9a0", 0.55 + 0.35 * math.sin(now * 2 + k + wi) * 0.3)
                c.create_rectangle(wx, yb + 3, wx + (car_w - 6) / 3 - 2, yb + car_h * 0.55, fill=lit, outline="")
            c.create_line(x1, yb + car_h * 0.7, x1 + car_w * 0.15, yb + car_h * 0.7, fill=P["dim"], width=2)
            for wx in (x0 + 4, x1 - 4):
                c.create_oval(wx - 1.8, yb + car_h - 1, wx + 1.8, yb + car_h + 2.4, fill=P["dim"], outline="")
        ex0 = engine_x1 - car_w * 1.1
        c.create_polygon(rrect_points(ex0, yb - 2, engine_x1, yb + car_h, 3), smooth=True, fill=lerp_color(night, col, 0.65), outline=lerp_color(col, "#ffffff", 0.35))
        c.create_rectangle(ex0 + 2, yb - 6, ex0 + car_w * 0.35, yb - 2, fill=lerp_color(night, col, 0.55), outline="")      # cab
        c.create_rectangle(engine_x1 - car_w * 0.38, yb - 6, engine_x1 - car_w * 0.28, yb - 2, fill="#37474f", outline="")  # chimney
        for wx in (ex0 + 4, ex0 + car_w * 0.55, engine_x1 - 4):
            c.create_oval(wx - 2.4, yb + car_h - 2, wx + 2.4, yb + car_h + 2.8, fill=P["dim"], outline="")
        if run:                                                           # steam
            for k in range(4):
                ph = (t * 0.9 + k / 4) % 1.0
                sx2 = engine_x1 - car_w * 0.33 - ph * 18
                sy2 = yb - 7 - ph * 12
                rr = 1.5 + ph * 3
                c.create_oval(sx2 - rr, sy2 - rr, sx2 + rr, sy2 + rr, fill=lerp_color(night, "#ffffff", 0.45 * (1 - ph)), outline="")
        c.create_polygon(engine_x1, yb + 2, w, yb - 3 + 0, w, yb + car_h + 3, engine_x1, yb + car_h - 2,       # headlight beam
                         fill=lerp_color(night, "#fff3b0", 0.16), outline="")
        c.create_oval(engine_x1 - 2, yb + 2, engine_x1 + 2, yb + 6, fill="#fff3b0", outline="")
        px = self._fit(S["text"], w * 0.52, h * 0.30)
        self._outlined(c, w * 0.42, h * 0.20, S["text"], px, "#ffffff" if run else P["fg"], night)
        if S["met"]:
            for k in range(6):
                c.create_polygon(star4((now * 40 + k * 31) % w, (k * 13) % (h * 0.6) + 4, 2.4), fill="#fff3b0", outline="")


# ────────────────────────────────────────────────────────────────────────────
#  5 more anime skins (mixin, merged into AnimeClocksMixin)
#
#    haikyuu      Haikyuu Rally  - receive -> set -> spike: the ball is passed on as your day fills
#    dragonballs  Dragon Balls   - collect all seven by the end of your day
#    logpose      Log Pose       - compass needle points at the next island of today's voyage
#    gotcha       Gotcha Ball    - a capture ball charges up and shakes until it is caught
#    ramen        Ramen Break    - a bowl fills, steam rises, toppings pile on, chopsticks at the end
# ────────────────────────────────────────────────────────────────────────────

NEW_STYLES = {
    "haikyuu":     {"name": "Haikyuu Rally", "icon": "🏐"},
    "hqmatch":     {"name": "Haikyuu Match", "icon": "🏆"},
    "dragonballs": {"name": "Dragon Balls",  "icon": "🐉"},
    "logpose":     {"name": "Log Pose",      "icon": "🧭"},
    "gotcha":      {"name": "Gotcha Ball",   "icon": "🔴"},
    "ramen":       {"name": "Ramen Break",   "icon": "🍜"},
}
NEW_DIMS = {"haikyuu": (216, 86), "hqmatch": (240, 104), "dragonballs": (200, 58), "logpose": (176, 66),
            "gotcha": (172, 66), "ramen": (172, 66)}

_BALL_STARS = {   # star dots inside each Dragon Ball (unit-circle offsets)
    1: [(0, 0)],
    2: [(-.30, 0), (.30, 0)],
    3: [(0, -.32), (-.30, .26), (.30, .26)],
    4: [(-.28, -.28), (.28, -.28), (-.28, .28), (.28, .28)],
    5: [(-.30, -.30), (.30, -.30), (-.30, .30), (.30, .30), (0, 0)],
    6: [(.36 * math.sin(math.radians(a)), -.36 * math.cos(math.radians(a))) for a in range(0, 360, 60)],
    7: [(.40 * math.sin(math.radians(a)), -.40 * math.cos(math.radians(a))) for a in range(0, 360, 60)] + [(0, 0)],
}


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class AnimeExtraMixin:

    # ── shared helpers ──────────────────────────────────────────────────────
    def _cap_side(self, c, x0, w, h, S, P, caption, cap_col=None):
        """Time (big) + one caption line, left-aligned from x0 - for icon-left styles."""
        avail = max(24, w - x0 - 4)
        px = self._fit(S["text"], avail, h * 0.30)
        self._text(c, x0, h / 2 - px * 0.55, S["text"], px, P["fg"], P, anchor="w")
        cpx = self._fit(caption, avail, max(8, px * 0.62), bold=False)
        c.create_text(x0, h / 2 + px * 0.75, text=caption,
                      fill=cap_col or (P["bar"] if P["running"] else P["muted"]),
                      font=self._f(cpx, False), anchor="w")

    # ═════════════════════════════════════════════════════════════════
    # HAIKYUU RALLY - receive -> set -> spike
    #   0-33 %   the libero RECEIVES: bump after bump keeps the ball alive
    #   33-67 %  the ball is passed to the setter, who SETS it up again and again
    #   67-100 % the setter sets, the ace SPIKES it over the net (full rally, looping)
    #   100 %    the last spike lands: POINT!
    # ═════════════════════════════════════════════════════════════════
    def _hq_ball(self, c, x, y, r, spin, P):
        tone = self._vy_tone
        c.create_oval(x - r, y - r, x + r, y + r, fill=tone("#fbfbf4", P), outline=tone("#3b3b4a", P))
        blue, gold = tone("#2f6fd6", P), tone("#ffc928", P)
        for k, col in enumerate((blue, gold, blue)):                  # the classic three-colour panels
            a = spin + k * 120
            c.create_arc(x - r * 0.95, y - r * 0.95, x + r * 0.95, y + r * 0.95, start=a, extent=58,
                         style="arc", outline=col, width=max(1.0, r * 0.38))

    def _hq_figure(self, c, x, fy, u, P, jersey, num, hair, crouch=0.0, lean=0.0, jump=0.0,
                   front=(3.0, -13.0), back=(0.5, -13.0), elbow_f=None, elbow_b=None, face=1):
        """One player in side view, facing right.  Units are 'u' pixels, feet at (x, fy).
        hand/elbow positions are relative to the feet of a standing player; 'jump' lifts everything."""
        tone = self._vy_tone
        skin, skin_d = tone("#f1c59a", P), tone("#c99466", P)
        shorts, shoe = tone("#15151d", P), tone("#f4f4f4", P)
        jersey, hair = tone(jersey, P), tone(hair, P)
        outline = tone("#0b0b12", P, 0.4)

        def pt(px_, py_):
            return (x + px_ * face * u, fy + (py_ - jump) * u)

        hip = (lean * 0.8, -12.5 + 5.0 * crouch)
        sh = (hip[0] + lean * 4.2 + 0.4, hip[1] - 9.5 + 1.0 * crouch)
        head = (sh[0] + 0.7 + lean * 0.9, sh[1] - 4.6)
        # legs (back leg first)
        ff, fb = (2.9, 0.0), (-2.7, 0.0)
        if jump > 1.0:                                              # tuck the legs in the air
            ff, fb = (2.2, -2.5), (-2.0, -1.5)
        for foot, col in ((fb, skin_d), (ff, skin)):
            knee = (hip[0] + (1.6 + 3.2 * crouch) * (1 if foot is ff else 0.4), (hip[1] + foot[1]) * 0.5)
            c.create_line(*pt(hip[0] + (0.8 if foot is ff else -0.8), hip[1]), *pt(*knee), *pt(*foot),
                          fill=col, width=max(2.0, 2.7 * u), capstyle="round", joinstyle="round")
            c.create_oval(*pt(foot[0] - 1.9, foot[1] - 0.9), *pt(foot[0] + 2.4, foot[1] + 0.9), fill=shoe, outline=outline)

        def arm(hand, elbow, col):
            e = elbow or ((sh[0] + 0.3 + hand[0]) / 2, (sh[1] + 1.0 + hand[1]) / 2 + 1.2)
            c.create_line(*pt(sh[0] + 0.3, sh[1] + 1.0), *pt(*e), *pt(*hand),
                          fill=col, width=max(2.0, 2.5 * u), capstyle="round", joinstyle="round")
            c.create_oval(*pt(hand[0] - 1.1, hand[1] - 1.1), *pt(hand[0] + 1.1, hand[1] + 1.1), fill=col, outline="")

        arm(back, elbow_b, skin_d)                                  # far arm
        c.create_polygon(*pt(hip[0] - 3.2, hip[1] - 0.6), *pt(hip[0] + 3.2, hip[1] - 0.6),
                         *pt(hip[0] + 3.6, hip[1] + 3.4), *pt(hip[0] - 3.6, hip[1] + 3.4),
                         fill=shorts, outline="")
        c.create_polygon(*pt(sh[0] - 3.5, sh[1]), *pt(sh[0] + 3.5, sh[1]), *pt(hip[0] + 3.2, hip[1]),
                         *pt(hip[0] - 3.2, hip[1]), fill=jersey, outline=outline)
        nx_, ny_ = pt((sh[0] + hip[0]) / 2, (sh[1] + hip[1]) / 2)
        if u >= 0.9:
            c.create_text(nx_, ny_, text=num, fill=tone("#ffffff", P), font=self._f(max(6, int(5.0 * u))))
        # head + spiky hair
        hx, hy = pt(*head)
        hr = 3.5 * u
        c.create_oval(hx - hr, hy - hr, hx + hr, hy + hr, fill=skin, outline="")
        c.create_arc(hx - hr - 0.4, hy - hr - 0.8, hx + hr + 0.4, hy + hr * 0.5, start=18 if face > 0 else 0,
                     extent=162, style="chord", fill=hair, outline="")
        for k in range(3):
            sx_ = hx + (k - 1) * hr * 0.75
            c.create_polygon(sx_ - hr * 0.35, hy - hr * 0.7, sx_, hy - hr * 1.45 - (k == 1) * u * 0.8,
                             sx_ + hr * 0.35, hy - hr * 0.7, fill=hair, outline="")
        c.create_oval(hx + hr * 0.30 * face - 0.8, hy - 0.4, hx + hr * 0.30 * face + 0.8, hy + 1.2, fill=outline, outline="")
        arm(front, elbow_f, skin)                                   # near arm

    def _draw_haikyuu(self, c, w, h, S, P):
        t, pct, now, run, met = S["t"], S["pct"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        strip = max(17, int(h * 0.27))
        y0, y1 = strip, h - 1
        fy = y1 - (y1 - y0) * 0.17                                  # feet line
        u = (fy - y0) / 47.5
        edge = lerp_color(P["bg"], P["fg"], 0.30)

        # arena: dark hall with spotlights, wooden floor, court line
        for i in range(6):
            col = lerp_color(tone("#1a2347", P, 0.5), tone("#0b0f22", P, 0.5), i / 5)
            c.create_rectangle(0, y0 + (fy - y0) * i / 6, w, y0 + (fy - y0) * (i + 1) / 6 + 1, fill=col, outline="")
        rng = random.Random(11)
        for k in range(26):                                         # crowd lights
            c.create_oval(*(lambda xx, yy: (xx, yy, xx + 1.6, yy + 1.6))(rng.random() * w, y0 + 2 + rng.random() * (fy - y0) * 0.35),
                          fill=lerp_color(P["bg"], rng.choice((P["fg"], P["fg2"], "#ffffff")), 0.20 + 0.3 * rng.random()),
                          outline="")
        for i in range(4):
            c.create_rectangle(0, fy + (y1 - fy) * i / 4, w, fy + (y1 - fy) * (i + 1) / 4 + 1,
                               fill=lerp_color(tone("#c98a4b", P, 0.5), tone("#7a4a22", P, 0.5), i / 3), outline="")
        for xx in range(-8, int(w) + 14, 17):
            c.create_line(xx, fy, xx - 5, y1, fill=lerp_color(tone("#7a4a22", P, 0.5), "#000000", 0.25))
        c.create_line(0, fy + (y1 - fy) * 0.55, w, fy + (y1 - fy) * 0.55, fill=tone("#f2f2f2", P, 0.4))

        # net
        nx_ = w * 0.875
        net_top = fy - 33.5 * u
        c.create_line(nx_, net_top, nx_, fy, fill=tone("#9aa0ad", P), width=max(2, 1.6 * u))
        c.create_rectangle(nx_ - 2.2 * u, net_top + 1.6 * u, nx_ + 2.2 * u, net_top + 11 * u,
                           fill=tone("#10131c", P), outline="")
        for k in range(1, 5):
            yy = net_top + 1.6 * u + k * 2.0 * u
            c.create_line(nx_ - 2.2 * u, yy, nx_ + 2.2 * u, yy, fill=tone("#cfd4de", P, 0.5))
        c.create_rectangle(nx_ - 2.6 * u, net_top, nx_ + 2.6 * u, net_top + 1.7 * u, fill=tone("#f6f6f6", P), outline="")
        c.create_line(nx_ + 2.2 * u, net_top - 4 * u, nx_ + 2.2 * u, net_top + 1 * u, fill=tone("#e63946", P), width=max(1, 1.2 * u))

        # who has the ball?
        stage = 3 if met else (0 if pct < 1 / 3 else 1 if pct < 2 / 3 else 2)
        st = self._anim_state.setdefault("haikyuu", {"stage": stage, "t0": t, "prev": None})
        if st["stage"] != stage:
            st["prev"], st["stage"], st["t0"] = st["stage"], stage, t
        tt = t - st["t0"]
        rx, sx, kx = w * 0.125, w * 0.43, w * 0.665
        R_c = (rx + 7.4 * u, fy - 14.5 * u)
        S_c = (sx + 3.0 * u, fy - 37.5 * u)
        L = (w * 0.945, fy - 2.0 * u)
        br = max(2.8, 3.9 * u)

        recv = dict(crouch=0.55, lean=0.55, front=(7.0, -10.0), back=(6.0, -10.5))
        setr = dict(crouch=0.15, lean=0.1, front=(3.4, -17.0), back=(0.8, -17.5))
        spk = dict(crouch=0.25, lean=0.35, front=(-2.0, -12.0), back=(-4.0, -11.0))
        spk_x = kx - 10 * u
        ball = None                                                  # (x, y) of the ball, None = hidden
        spin = t * 140
        fx = []                                                      # (extra draw calls after the figures)

        if stage == 0:                                               # RECEIVE - bump, bump, bump
            ph = (tt % 1.8) / 1.8
            push = max(0.0, 1 - min(ph, 1 - ph) * 9)
            recv = dict(crouch=0.65 - 0.38 * push, lean=0.55 - 0.15 * push,
                        front=(7.0, -10.0 - 4.5 * push), back=(6.0, -10.5 - 4.5 * push))
            ball = (R_c[0], R_c[1] - 22 * u * 4 * ph * (1 - ph))
        elif stage == 1:                                             # pass to the setter, then SET
            if tt < 1.25:
                p = tt / 1.25
                ball = (R_c[0] + (S_c[0] - R_c[0]) * p, R_c[1] + (S_c[1] - R_c[1]) * p - 15 * u * 4 * p * (1 - p))
                recv = dict(crouch=0.30, lean=0.3, front=(7.0, -14.0), back=(6.0, -14.5))
                setr = dict(crouch=0.10 + 0.1 * (1 - p), lean=0.0, front=(3.6, -33.0), back=(0.6, -33.4))
            else:
                ph = ((tt - 1.25) % 1.5) / 1.5
                push = max(0.0, 1 - min(ph, 1 - ph) * 9)
                setr = dict(crouch=0.12 - 0.1 * push, lean=-0.05, front=(3.6, -33.0 - 2.6 * push),
                            back=(0.6, -33.4 - 2.6 * push))
                ball = (S_c[0], S_c[1] - 13 * u * 4 * ph * (1 - ph))
        elif stage == 2:                                             # SET -> SPIKE rally (loops)
            T = 2.8
            ph = (tt % T) / T
            up = 1.0 if ph < 0.15 else (max(0.0, 1 - (ph - 0.15) / 0.3) if ph < 0.45 else max(0.0, (ph - 0.80) / 0.2))
            setr = dict(crouch=0.1, lean=0.0, front=(3.6, -17.0 - 16.0 * up), back=(0.6, -17.5 - 16.0 * up))
            # spiker: run-up, jump, swing
            q = (ph - 0.12) / 0.62
            jump = 12.0 * 4 * q * (1 - q) if 0 <= q <= 1 else 0.0
            spk_x = kx - 10 * u * (1 - _smooth(ph / 0.14)) + (2.0 * u * max(0.0, min(1.0, q)))
            if ph < 0.12:
                spk = dict(crouch=0.55, lean=0.45, front=(-5.0, -11.0), back=(-6.0, -10.0))
            elif ph < 0.40:
                p = (ph - 0.12) / 0.28
                spk = dict(crouch=0.0, lean=-0.1, jump=jump, front=(-3.5 - p, -27.0 - 4 * p), elbow_f=(-5.5, -23.0),
                           back=(4.0 + p, -27.0 - 5 * p))
            elif ph < 0.50:
                p = _smooth((ph - 0.40) / 0.10)
                spk = dict(crouch=0.0, lean=0.2 * p, jump=jump, front=(-4.5 + 10.0 * p, -31.0 + 0.0 * p),
                           elbow_f=(-5.5 + 8.0 * p, -26.0 - 1 * p), back=(5.0 - 3 * p, -32.0 + 5 * p))
            elif ph < 0.66:
                p = (ph - 0.50) / 0.16
                spk = dict(crouch=0.1, lean=0.5, jump=jump, front=(5.5 + 0.5 * p, -31.0 + 6 * p),
                           back=(1.0, -22.0))
            else:
                p = _smooth((ph - 0.66) / 0.14)
                spk = dict(crouch=0.5 * (1 - p) + 0.25, lean=0.4, front=(5.0, -22.0 + 9 * p), back=(1.5, -20.0 + 8 * p))
            K = (spk_x + 7.0 * u + 0, fy - (12.0 + 31.0) * u)        # contact point, high above the net line
            if ph < 0.43:
                p = ph / 0.43
                bx = S_c[0] + (K[0] - S_c[0]) * p
                by = S_c[1] + (K[1] - S_c[1]) * p - 8 * u * 4 * p * (1 - p)
                ball = (bx, by)
            elif ph < 0.62:
                p = (ph - 0.43) / 0.19
                C = (w * 0.93, fy - 50 * u)
                bx = (1 - p) ** 2 * K[0] + 2 * (1 - p) * p * C[0] + p * p * L[0]
                by = (1 - p) ** 2 * K[1] + 2 * (1 - p) * p * C[1] + p * p * L[1]
                ball = (bx, by)
                for k in range(1, 4):                                # speed lines
                    pk = max(0.0, p - k * 0.05)
                    fx.append((bx - (bx - ((1 - pk) ** 2 * K[0] + 2 * (1 - pk) * pk * C[0] + pk * pk * L[0])) * 0.9,
                               by - (by - ((1 - pk) ** 2 * K[1] + 2 * (1 - pk) * pk * C[1] + pk * pk * L[1])) * 0.9, bx, by))
            elif ph < 0.82:
                q2 = (ph - 0.62) / 0.20
                ball = (L[0] + 5 * u * q2, L[1] - 8 * u * abs(math.sin(q2 * math.pi * 1.7)) * (1 - q2))
        else:                                                        # POINT! - the last spike has landed
            ball = (L[0], L[1])
            ex = 2.5 * u * (0.5 + 0.5 * math.sin(now * 9))
            recv = dict(crouch=0.0, lean=0.0, jump=max(0.0, 2.5 * math.sin(now * 6)), front=(5.0, -30.0 - ex / u),
                        back=(-1.5, -30.0), )
            setr = dict(crouch=0.0, lean=0.0, jump=max(0.0, 2.5 * math.sin(now * 6 + 1)), front=(4.0, -31.0),
                        back=(0.0, -31.0))
            spk = dict(crouch=0.0, lean=0.0, jump=max(0.0, 3 * math.sin(now * 6 + 2)), front=(5.0, -32.0 - ex / u),
                       back=(-2.0, -22.0))

        # players: libero (receiver, pale yellow), setter + ace (team orange)
        self._hq_figure(c, rx, fy, u, P, "#e9d84a", "L", "#2a1d12", **recv)
        self._hq_figure(c, sx, fy, u, P, "#ff7a1a", "2", "#1c1410", **setr)
        self._hq_figure(c, spk_x, fy, u, P, "#ff7a1a", "10", "#3b2616", **spk)
        for (xa, ya, xb, yb) in fx:
            c.create_line(xa, ya, xb, yb, fill=tone("#ffffff", P, 0.5), width=max(1, u))
        if ball is not None:
            bx, by = ball
            by = max(by, y0 + br + 1)
            c.create_oval(bx - br * 0.9, fy + 1.2 * u - 1, bx + br * 0.9, fy + 1.2 * u + 1,        # soft shadow
                          fill=lerp_color(tone("#7a4a22", P, 0.5), "#000000", 0.3), outline="") if by < fy - 4 * u else None
            self._hq_ball(c, bx, by, br, spin, P)
        if met:                                                      # POINT! sparkles
            rng = random.Random(int(now * 4))
            for _ in range(6):
                c.create_polygon(star4(rng.uniform(w * 0.55, w * 0.99), rng.uniform(y0 + 3, fy - 6 * u), rng.uniform(1.6, 3.2)),
                                 fill="#fff3b0", outline="")
        c.create_rectangle(0, y0, w - 1, y1, outline=edge)

        # top strip: time on the left, the three roles on the right (current one lit)
        px = self._fit(S["text"], w * 0.40, strip * 0.84)
        self._text(c, 4, strip / 2, S["text"], px, P["fg"], P, anchor="w")
        if met:
            fl = "#ffd700" if int(now * 3) % 2 == 0 else "#fff3b0"
            c.create_text(w - 6, strip / 2, text="POINT!", fill=fl, font=self._f(max(8, strip * 0.62)), anchor="e")
        else:
            names = ("RECEIVE", "SET", "SPIKE")
            cell = w * 0.145
            spx = self._fit("RECEIVE", cell - 1, strip * 0.46)
            for i, nm in enumerate(names):
                xr = w - 4 - (2 - i) * cell
                on = i == stage
                col = (P["fg2"] if run else P["muted"]) if on else lerp_color(P["bg"], P["muted"], 0.55)
                c.create_text(xr, strip * 0.42, text=nm, fill=col, font=self._f(spx, on), anchor="e")
                if on:
                    c.create_line(xr - cell * 0.86, strip * 0.78, xr, strip * 0.78, fill=col, width=2)

    # ═════════════════════════════════════════════════════════════════
    # DRAGON BALLS - seven balls charge up one after another
    # ═════════════════════════════════════════════════════════════════
    def _dragon_ball(self, c, cx, cy, r, stars, fill, P):
        """fill 0..1 = how much of the ball has been collected (charges from the bottom)."""
        t = self._vy_tone
        dim, dim_e = t("#3b2a14", P, 0.4), t("#6b4a1e", P, 0.4)
        orange, orange_hi = t("#ff9d00", P), t("#ffd35c", P)
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=dim, outline=dim_e)
        if fill >= 0.995:
            c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=orange, outline=t("#ffcf5a", P))
            c.create_oval(cx - r * 0.72, cy - r * 0.72, cx + r * 0.05, cy + r * 0.05, fill=orange_hi, outline="")
            c.create_oval(cx - r * 0.55, cy - r * 0.62, cx - r * 0.18, cy - r * 0.28, fill="#fff6d6", outline="")
        elif fill > 0.01:
            dy = 1 - 2 * fill
            psi = math.degrees(math.asin(max(-1.0, min(1.0, -dy))))
            c.create_arc(cx - r, cy - r, cx + r, cy + r, start=180 - psi, extent=180 + 2 * psi,
                         style="chord", fill=orange, outline="")
        star_col = t("#c1121f", P) if fill >= 0.995 else lerp_color(dim, "#c1121f", 0.45 + 0.4 * fill)
        sr = max(1.1, r * 0.17)
        for ox, oy in _BALL_STARS[stars]:
            sx_, sy_ = cx + ox * r, cy + oy * r
            c.create_oval(sx_ - sr, sy_ - sr, sx_ + sr, sy_ + sr, fill=star_col, outline="")

    def _draw_dragonballs(self, c, w, h, S, P):
        pct, now = S["pct"], S["now"]
        pad = 8
        slot = (w - 2 * pad) / 7.0
        r = min(slot * 0.44, h * 0.27)
        cy = r + 4
        done = pct * 7
        for k in range(7):
            cx = pad + slot * (k + 0.5)
            frac = max(0.0, min(1.0, done - k))
            bob = math.sin(now * 3 + k) * 1.0 if (P["running"] and 0 < frac < 1) else 0.0
            self._dragon_ball(c, cx, cy + bob, r, k + 1, frac, P)
        if S["met"]:
            for k in range(7):
                cx = pad + slot * (k + 0.5)
                c.create_oval(cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2,
                              outline=lerp_color(P["bg"], "#ffd700", 0.5 + 0.5 * math.sin(now * 4 + k)), width=1)
        px = self._fit(S["text"], w * 0.54, (h - 2 * r - 8) * 0.95)
        ty = h - px * 0.62 - 3
        self._text(c, w * 0.38, ty, S["text"], px, P["fg"], P)
        if S["met"]:
            c.create_text(w - 4, ty, text="SHENRON!", fill="#ffd700", font=self._f(max(7, px * 0.40)), anchor="e")
        else:
            c.create_text(w - 4, ty, text=f"{min(7, int(done))}/7", fill=P["bar"] if P["running"] else P["muted"],
                          font=self._f(max(7, px * 0.5)), anchor="e")

    # ═════════════════════════════════════════════════════════════════
    # LOG POSE - the needle points at the next island of today's One Piece voyage
    # ═════════════════════════════════════════════════════════════════
    def _draw_logpose(self, c, w, h, S, P):
        pct, now = S["pct"], S["now"]
        info = self._voyage_info(pct)
        tone = self._vy_tone
        d = min(h - 6, w * 0.42)
        r = d / 2
        cx, cy = r + 5, h / 2
        rim, rim_hi = tone("#7a5a1e", P), tone("#e0b850", P)
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=rim, outline=rim_hi, width=2)
        g = r - 3.5
        glass_edge, glass_mid = tone("#0c2438", P), tone("#1d6b9a", P)
        for i in range(6):
            rr = g * (1 - i / 6.0)
            c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill=lerp_color(glass_edge, glass_mid, i / 5.0), outline="")
        for k in range(12):
            a = k * 30
            x_a, y_a = polar(cx, cy, g - 0.5, a)
            x_b, y_b = polar(cx, cy, g - (4 if k % 3 == 0 else 2.5), a)
            c.create_line(x_a, y_a, x_b, y_b, fill=tone("#9fd3f0", P, 0.6))
        target = (info["nxt"] * 137.508) % 360
        st = self._anim_state.setdefault("logpose", {"ang": target})
        diff = ((target - st["ang"] + 540) % 360) - 180
        st["ang"] += diff * 0.12
        ang = st["ang"] + (math.sin(now * 1.9) * 3.5 if P["running"] else 0)
        if info["arrived"]:
            ang = (now * 90) % 360
        tip = polar(cx, cy, g * 0.80, ang)
        tail = polar(cx, cy, g * 0.58, ang + 180)
        lf = polar(cx, cy, g * 0.16, ang - 90)
        rt = polar(cx, cy, g * 0.16, ang + 90)
        c.create_polygon(*tip, *lf, *rt, fill=tone("#ff3b3b", P), outline="")
        c.create_polygon(*tail, *lf, *rt, fill=tone("#f4f4f4", P), outline="")
        c.create_oval(cx - 2.6, cy - 2.6, cx + 2.6, cy + 2.6, fill=rim_hi, outline=rim)
        c.create_arc(cx - g * 0.8, cy - g * 0.8, cx + g * 0.8, cy + g * 0.8, start=105, extent=50,
                     style="arc", outline=tone("#bfe8ff", P, 0.5), width=2)
        cap = "⚓ Arrived!" if info["arrived"] else f"→ {ROUTE[info['nxt']][1]}"
        self._cap_side(c, d + 16, w, h, S, P, cap, cap_col=P["fg2"] if P["running"] else None)

    # ═════════════════════════════════════════════════════════════════
    # GOTCHA BALL - a capture ball charges up and wiggles until the catch
    # ═════════════════════════════════════════════════════════════════
    def _draw_gotcha(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        d = min(h - 18, w * 0.40)
        R = d / 2
        cx, cy = R + 11, h / 2
        # a wiggle burst (three rocks) every few seconds, harder as the day fills
        cyc = (t % 6.0) if run else 0.0
        wig = 0.0
        if cyc < 1.5:
            wig = math.sin(cyc / 1.5 * math.pi * 6) * math.sin(cyc / 1.5 * math.pi) * (10 + 14 * pct)
        if met:
            wig = 0.0
        th = math.radians(wig)
        self._arc_progress(c, cx, cy, R + 4.5, pct, P, max(2.0, R * 0.12))
        bbox = (cx - R, cy - R, cx + R, cy + R)
        red = tone("#e63946", P)
        c.create_oval(*bbox, fill=tone("#f6f6f6", P), outline="")
        c.create_arc(*bbox, start=wig, extent=180, style="chord", fill=red, outline="")
        c.create_arc(cx - R * 0.78, cy - R * 0.78, cx + R * 0.78, cy + R * 0.78, start=wig + 112, extent=34,
                     style="arc", outline=tone("#ff9aa2", P), width=max(1, R * 0.12))       # gloss
        for sgn in (-1, 1):                                          # black belt (rotates with the wiggle)
            xa, ya = cx + sgn * R * math.cos(th), cy - sgn * R * math.sin(th)
            c.create_line(cx, cy, xa, ya, fill=tone("#1c1c24", P), width=max(2, R * 0.13))
        c.create_oval(*bbox, outline=tone("#1c1c24", P), width=max(1.5, R * 0.08))
        br_ = R * 0.30
        glow = tone(lerp_color("#ffffff", "#ffd700", min(1.0, pct * 1.2)), P)
        if met:
            for k in range(3):
                rr = br_ * (1.6 + k * 0.6) * (1 + 0.1 * math.sin(now * 6 + k))
                c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=lerp_color(P["bg"], "#ffd700", 0.7 - k * 0.2))
        c.create_oval(cx - br_, cy - br_, cx + br_, cy + br_, fill=glow, outline=tone("#1c1c24", P), width=max(1.5, R * 0.09))
        c.create_oval(cx - br_ * 0.5, cy - br_ * 0.5, cx + br_ * 0.5, cy + br_ * 0.5,
                      fill=lerp_color(glow, "#ffffff", 0.6 if (run and int(now * 2) % 2) else 0.2), outline="")
        if met:
            rng = random.Random(int(now * 5))
            for _ in range(5):
                c.create_polygon(star4(cx + rng.uniform(-R * 1.4, R * 1.4), cy + rng.uniform(-R * 1.1, R * 1.1),
                                       rng.uniform(1.8, 3.4)), fill="#fff3b0", outline="")
        cap = "GOTCHA!" if met else self._caption_text(S)
        self._cap_side(c, d + 28, w, h, S, P, cap, cap_col="#ffd700" if met else None)

    # ═════════════════════════════════════════════════════════════════
    # RAMEN BREAK - the bowl fills, toppings pile on, steam rises
    # ═════════════════════════════════════════════════════════════════
    def _draw_ramen(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        d = min(h - 16, w * 0.46)
        R = d / 2
        cx, cy = R + 7, h - R * 1.08 - 3
        rim_y = cy - R * 0.18
        # steam (more of it the fuller the bowl)
        for k in range(3):
            ph = (t * 0.55 + k * 0.33) % 1.0 if run else 0.2 + k * 0.2
            alpha = (1 - ph) * (0.15 + 0.55 * pct)
            sx0 = cx + (k - 1) * R * 0.55
            pts = []
            for j in range(9):
                yy = rim_y - 4 - ph * R * 0.55 - j * R * 0.06
                pts += [sx0 + math.sin(j * 0.9 + t * 2.0 + k * 2) * R * 0.10, yy]
            c.create_line(*pts, fill=lerp_color(P["bg"], "#ffffff", alpha), width=max(1.2, R * 0.07), smooth=True)
        # bowl body
        bowl = tone("#c1272d", P)
        c.create_arc(cx - R, cy - R, cx + R, cy + R, start=180, extent=180, style="chord",
                     fill=bowl, outline=tone("#7a1218", P), width=1)
        c.create_arc(cx - R * 0.62, cy - R * 0.62, cx + R * 0.62, cy + R * 0.62, start=200, extent=140, style="arc",
                     outline=tone("#f4d35e", P), width=max(1, R * 0.07))                     # bowl pattern
        c.create_rectangle(cx - R * 0.32, cy + R * 0.93, cx + R * 0.32, cy + R * 1.04, fill=tone("#7a1218", P), outline="")
        # broth: rises from the bottom of the bowl towards the rim
        lvl = max(0.0, min(1.0, pct))
        inner = R * 0.90
        broth = tone("#d98a2b", P)
        if lvl > 0.01:
            wl = cy + inner * (1 - lvl)
            for yy in range(int(wl), int(cy + inner) + 1):
                dy = max(0.0, yy - cy)
                half = math.sqrt(max(0.0, inner * inner - dy * dy))
                c.create_line(cx - half, yy, cx + half, yy, fill=broth)
            c.create_line(cx - inner * 0.9, wl, cx + inner * 0.9, wl, fill=tone("#f2b85a", P))
        top_y = rim_y
        if pct > 0.18:                                                # noodles heaped above the rim
            n = int(2 + pct * 5)
            for k in range(n):
                pts = []
                for j in range(14):
                    xx = cx - R * 0.78 + (R * 1.56) * j / 13
                    hump = math.sin(math.pi * j / 13) * R * (0.10 + 0.05 * k)
                    pts += [xx, top_y - hump + math.sin(j * 1.7 + k * 2.1) * 1.3]
                c.create_line(*pts, fill=tone("#f6e3a1", P), width=max(1.2, R * 0.06), smooth=True)
        if pct > 0.40:                                                # naruto slice
            nx_, ny_, nr = cx - R * 0.36, top_y - R * 0.10, R * 0.20
            c.create_oval(nx_ - nr, ny_ - nr * 0.75, nx_ + nr, ny_ + nr * 0.75, fill=tone("#fbfbf6", P), outline=tone("#d99aa8", P))
            c.create_arc(nx_ - nr * 0.6, ny_ - nr * 0.45, nx_ + nr * 0.6, ny_ + nr * 0.45, start=20, extent=250,
                         style="arc", outline=tone("#ee6f95", P), width=max(1, R * 0.06))
        if pct > 0.62:                                                # soft-boiled egg
            ex_, ey_ = cx + R * 0.34, top_y - R * 0.08
            c.create_oval(ex_ - R * 0.22, ey_ - R * 0.17, ex_ + R * 0.22, ey_ + R * 0.17, fill=tone("#fff7e0", P), outline=tone("#d8c7a0", P))
            c.create_oval(ex_ - R * 0.10, ey_ - R * 0.08, ex_ + R * 0.10, ey_ + R * 0.08, fill=tone("#ffb300", P), outline="")
        if pct > 0.80:                                                # green onion
            rng = random.Random(3)
            for _ in range(9):
                gx, gy = cx + rng.uniform(-R * 0.6, R * 0.6), top_y - rng.uniform(0.0, R * 0.20)
                c.create_oval(gx - 1.4, gy - 1.0, gx + 1.4, gy + 1.0, fill=tone("#5cc16a", P), outline="")
        c.create_oval(cx - R, rim_y - R * 0.16, cx + R, rim_y + R * 0.16, outline=tone("#f3d9a4", P), width=max(1.5, R * 0.07))
        if met:                                                       # chopsticks rest on the bowl
            for off in (0, 1):
                c.create_line(cx - R * 1.05, rim_y - R * (0.55 - off * 0.10), cx + R * 0.55, rim_y - R * (0.05 - off * 0.10),
                              fill=tone("#c8964f", P), width=max(1.5, R * 0.07))
        cap = "Itadakimasu!" if met else self._caption_text(S)
        self._cap_side(c, d + 20, w, h, S, P, cap, cap_col="#ffd700" if met else None)



# ────────────────────────────────────────────────────────────────────────────
#  HAIKYUU MATCH  -  two anime teams play a whole best-of-3 match while your day fills up.
#
#  * Every day a different pair of teams / tournament / winner is drawn (stored in today's log entry).
#  * The score follows your progress: the final point is scored exactly when the day target is met,
#    and the team that was drawn as winner takes it.
#  * The rally on screen is random every time (who receives, how it is set, which spiker hits,
#    block touches, dinks ...) and keeps going until the next point is due.
#  * Now and then the game cuts to a cinematic close-up of a RECEIVE, a SET or a SPIKE.
# ────────────────────────────────────────────────────────────────────────────
from bisect import bisect_right as _bisect_right

# R = libero / receiver, T = setter, A = attackers   (name, jersey number, hair colour); None = unnamed
HQ_TEAMS = {
    "karasuno": dict(name="Karasuno", short="KAR", jersey="#3a4055", trim="#f97316",
                     R=("Nishinoya", 4, "#34343c"), T=("Kageyama", 9, "#15151d"),
                     A=[("Hinata", 10, "#e8731a"), ("Asahi", 3, "#6b4a2b"), ("Tanaka", 5, "#202028"),
                        ("Tsukishima", 11, "#e6d27a")]),
    "nekoma": dict(name="Nekoma", short="NEK", jersey="#d03030", trim="#111111",
                   R=("Yaku", 2, "#7a5a36"), T=("Kenma", 5, "#d9b36a"),
                   A=[("Kuroo", 1, "#16161c"), ("Lev", 10, "#cfd2d8"), ("Kai", 3, "#2a2a30")]),
    "aoba": dict(name="Aoba Johsai", short="AOB", jersey="#2cb8b0", trim="#ffffff",
                 R=("Watari", 6, "#6b4a2b"), T=("Oikawa", 1, "#6b4a2b"),
                 A=[("Iwaizumi", 4, "#1c1c24"), ("Kindaichi", 2, "#1c1c24"), ("Hanamaki", 5, "#d6a07a"),
                    ("Matsukawa", 3, "#2a2a30")]),
    "shiratorizawa": dict(name="Shiratorizawa", short="SHI", jersey="#7b3fd1", trim="#f5f5f5",
                          R=("Yamagata", 16, "#4a3b2a"), T=("Shirabu", 5, "#7a5a3a"),
                          A=[("Ushijima", 1, "#6b3f1f"), ("Tendo", 7, "#c0392b"), ("Goshiki", 12, "#2a2a30"),
                             ("Semi", 2, "#8a8a92")]),
    "fukurodani": dict(name="Fukurodani", short="FUK", jersey="#e7e7ef", trim="#111111",
                       R=("Komi", 2, "#4a3b2a"), T=("Akaashi", 5, "#17171f"),
                       A=[("Bokuto", 4, "#d6d6de"), ("Konoha", 3, "#2a2a30"), ("Washio", 7, "#17171f")]),
    "inarizaki": dict(name="Inarizaki", short="INA", jersey="#4b4b58", trim="#ffffff",
                      R=("Osamu", 6, "#8c8c95"), T=("Atsumu", 5, "#e5d27d"),
                      A=[("Suna", 10, "#2a2a30"), ("Kita", 1, "#17171f"), ("Omimi", 7, "#2a2a30"),
                         ("Aran", 3, "#2a2a30")]),
    "itachiyama": dict(name="Itachiyama", short="ITA", jersey="#2f6fd6", trim="#ffffff",
                       R=("Komori", 2, "#2a2a30"), T=(None, 3, "#2a2a30"),
                       A=[("Sakusa", 11, "#17171f"), (None, 7, "#3a2a1a")]),
    "datekou": dict(name="Date Tech", short="DAT", jersey="#238a5c", trim="#facc15",
                    R=(None, 6, "#2a2a30"), T=("Moniwa", 2, "#6b4a2b"),
                    A=[("Aone", 4, "#17171f"), ("Futakuchi", 3, "#8a6a3a"), ("Kamasaki", 5, "#2a2a30")]),
    "johzenji": dict(name="Johzenji", short="JOH", jersey="#f2b705", trim="#111111",
                     R=(None, 5, "#2a2a30"), T=(None, 2, "#3a2a1a"),
                     A=[("Terushima", 4, "#e8d36a"), (None, 7, "#2a2a30")]),
    "kamomedai": dict(name="Kamomedai", short="KAM", jersey="#3a9ad5", trim="#ffffff",
                      R=(None, 4, "#2a2a30"), T=(None, 2, "#3a2a1a"),
                      A=[("Hoshiumi", 1, "#e9e9ef"), (None, 5, "#2a2a30")]),
}
HQ_TOURS = ["Inter-High Prelims", "Miyagi Prefectural", "Spring High Qualifiers", "Inter-High Nationals",
            "Spring High Nationals", "Tokyo Training Camp", "Kanto Invitational", "Golden Week Cup"]
HQ_ROUNDS = ["Round of 16", "Quarter-final", "Semi-final", "Final", "Group stage"]
# pose window per kind: seconds before / after the ball contact
HQ_WIN = {"serve": (0.9, 0.9), "receive": (0.55, 0.55), "set": (0.55, 0.55), "spike": (1.0, 1.0), "block": (0.55, 0.55)}


def valid_hq_match(m):
    return (isinstance(m, dict) and m.get("a") in HQ_TEAMS and m.get("b") in HQ_TEAMS and m["a"] != m["b"]
            and m.get("winner") in (0, 1) and isinstance(m.get("seed"), int) and isinstance(m.get("tour"), str)
            and m.get("first") in (0, 1))


def new_hq_match(last=None):
    """Draw today's fixture: two teams, a tournament, a round and (secretly) the winner."""
    last = last or {}
    rng = random.Random()
    a, b = rng.sample(list(HQ_TEAMS), 2)
    tours = [t for t in HQ_TOURS if t != last.get("tour")] or HQ_TOURS
    tour = rng.choice(tours)
    rnd = "Practice match" if "Camp" in tour else rng.choice(HQ_ROUNDS)
    win = rng.randrange(2)
    if (a, b)[win] == last.get("winner"):                     # a different champion than the last match
        win = 1 - win
    return {"a": a, "b": b, "tour": tour, "round": rnd, "winner": win, "seed": rng.getrandbits(31),
            "first": rng.randrange(2)}


def _hq_run(rng, nw, nl):
    """Order of nw winner points and nl loser points, with streaks.  True = winner's point."""
    out, last = [], None
    while nw > 0 and nl > 0:
        p = nw / (nw + nl)
        if last is not None:
            p += 0.18 if last else -0.18
        x = rng.random() < min(0.92, max(0.08, p))
        out.append(x)
        last = x
        if x:
            nw -= 1
        else:
            nl -= 1
    return out + [True] * nw + [False] * nl


def _hq_set(rng, T):
    """One set to T points (win by 2): the point-by-point list, True = the set winner scores."""
    if rng.random() < 0.16:                                   # deuce
        seq = _hq_run(rng, T - 1, T - 1)
        for _ in range(rng.randint(0, 2)):
            seq += [True, False]
        return seq + [True, True]
    lo = max(6, int(T * 0.40))
    lose = int(rng.triangular(lo, T - 2, T - 5))
    return _hq_run(rng, T - 1, max(0, min(T - 2, lose))) + [True]


def build_hq_script(m):
    """The whole match, point by point, and the progress (0..1) at which each point is scored.
    Returns {pts[i] = side who wins point i, states[i] = score after i points, thr[i], total}.
    states[i] = (sets_a, sets_b, pts_a, pts_b, set_index, set_just_finished)"""
    rng = random.Random(m["seed"])
    win = m["winner"]
    if rng.random() < 0.55:
        sets = [(win, 25), (win, 25)]
    else:
        sets = [(win, 25), (1 - win, 25), (win, 15)] if rng.random() < 0.5 else [(1 - win, 25), (win, 25), (win, 15)]
    pts, states, brk = [], [(0, 0, 0, 0, 0, False)], []
    sa = sb = 0
    for si, (sw, T) in enumerate(sets):
        pa = pb = 0
        seq = _hq_set(rng, T)
        for k, x in enumerate(seq):
            s = sw if x else 1 - sw
            pts.append(s)
            if s == 0:
                pa += 1
            else:
                pb += 1
            last = k == len(seq) - 1
            if last:
                if sw == 0:
                    sa += 1
                else:
                    sb += 1
            states.append((sa, sb, pa, pb, si, last))
            brk.append(last)
    gaps = [0.45 + rng.random() ** 2 * 1.7 + (1.2 if b else 0.0) for b in brk]
    tot, acc, thr = sum(gaps), 0.0, []
    for g in gaps:
        acc += g
        thr.append(acc / tot)
    thr[-1] = 1.0
    return {"pts": pts, "states": states, "thr": thr, "total": len(pts)}


def _hq_ray(cx, cy, dx, dy, x0, y0, x1, y1):
    """How far a ray from (cx, cy) along (dx, dy) runs before it leaves the rectangle."""
    s = 1e9
    if dx > 1e-9:
        s = min(s, (x1 - cx) / dx)
    elif dx < -1e-9:
        s = min(s, (x0 - cx) / dx)
    if dy > 1e-9:
        s = min(s, (y1 - cy) / dy)
    elif dy < -1e-9:
        s = min(s, (y0 - cy) / dy)
    return max(0.0, s)


def _hq_mix(a, b, k):
    """Blend two pose dicts (numbers and (x, y) tuples)."""
    out = {}
    for key in set(a) | set(b):
        va, vb = a.get(key), b.get(key)
        if va is None or vb is None:
            out[key] = vb if vb is not None else va
        elif isinstance(va, tuple):
            out[key] = (va[0] + (vb[0] - va[0]) * k, va[1] + (vb[1] - va[1]) * k)
        else:
            out[key] = va + (vb - va) * k
    return out


def _hqc(kind, side, role, T, xb):
    lead, tail = HQ_WIN[kind]
    return {"kind": kind, "side": side, "role": role, "T": T, "xb": xb, "lead": lead, "tail": tail, "fl": None}


def _hq_par(p0, p1, T0, T1, ap):
    return {"k": "par", "x0": p0[0], "y0": p0[1], "x1": p1[0], "y1": p1[1], "T0": T0, "T1": T1, "ap": ap}


def _hq_bez(p0, p1, ctrl, T0, T1):
    return {"k": "bez", "x0": p0[0], "y0": p0[1], "x1": p1[0], "y1": p1[1], "cx": ctrl[0], "cy": ctrl[1],
            "T0": T0, "T1": T1}


def _hq_drop(p0, p1, T0, T1):
    return {"k": "drop", "x0": p0[0], "y0": p0[1], "x1": p1[0], "y1": p1[1], "T0": T0, "T1": T1}


def _hq_eval(fl, t):
    s = max(0.0, min(1.0, (t - fl["T0"]) / max(1e-6, fl["T1"] - fl["T0"])))
    if fl["k"] == "bez":
        a = (1 - s) ** 2
        b = 2 * (1 - s) * s
        c2 = s * s
        return a * fl["x0"] + b * fl["cx"] + c2 * fl["x1"], a * fl["y0"] + b * fl["cy"] + c2 * fl["y1"]
    if fl["k"] == "drop":
        return fl["x0"] + (fl["x1"] - fl["x0"]) * s, fl["y0"] + (fl["y1"] - fl["y0"]) * s * s
    return (fl["x0"] + (fl["x1"] - fl["x0"]) * s,
            fl["y0"] + (fl["y1"] - fl["y0"]) * s - fl["ap"] * 4 * s * (1 - s))


class AnimeMatchMixin:

    # ── today's fixture ─────────────────────────────────────────────────────
    def _ensure_hq_match(self, force=False):
        """Today's Haikyuu match: drawn once per day, stored in the day entry."""
        day = self._day
        if force or not valid_hq_match(day.get("hq_match")):
            m = new_hq_match(self.prefs.get("hq_last"))
            day["hq_match"] = m
            self.prefs["hq_last"] = {"tour": m["tour"], "winner": (m["a"], m["b"])[m["winner"]]}
            try:
                save_prefs(self.prefs)
            except Exception:
                pass
            return True
        return False

    def _hq_data(self):
        self._ensure_hq_match()
        m = self._day["hq_match"]
        key = (m["seed"], m["winner"], m["a"], m["b"])
        cache = getattr(self, "_hq_cache", None)
        if cache is None or cache[0] != key:
            cache = self._hq_cache = (key, build_hq_script(m))
        return m, cache[1]

    def reroll_hq_match(self):
        with self._lock:
            self._ensure_hq_match(force=True)
            self._anim_state.pop("hqm", None)
            self._log_event("match_reroll")
            self._persist()
        self._render_tab()

    def _hq_colors(self, m):
        ja, jb = HQ_TEAMS[m["a"]]["jersey"], HQ_TEAMS[m["b"]]["jersey"]
        ra = _hex_rgb(ja)
        if sum(abs(x - y) for x, y in zip(ra, _hex_rgb(jb))) < 150:        # too alike: B plays in its trim colour
            jb = HQ_TEAMS[m["b"]]["trim"]
            if sum(abs(x - y) for x, y in zip(ra, _hex_rgb(jb))) < 150:
                jb = "#e5e7eb" if sum(ra) < 380 else "#1f2937"
        return ja, jb

    # ── geometry ────────────────────────────────────────────────────────────
    @staticmethod
    def _hqm_geo(w, h):
        strip = max(18, int(h * 0.26))
        y0, y1 = strip, h - 1
        fy = y1 - (y1 - y0) * 0.17
        u = (fy - y0) / 47.5
        return {"w": w, "h": h, "strip": strip, "y0": y0, "y1": y1, "fy": fy, "u": u, "net": w * 0.5,
                "br": max(2.8, 3.9 * u)}

    @staticmethod
    def _hqm_dir(side):
        return 1 if side == 0 else -1

    def _hqm_home(self, G, side, role):
        off = {"T": 0.115, "A": 0.245, "R": 0.40}[role]
        return G["net"] - self._hqm_dir(side) * off * G["w"]

    def _hqm_cpt(self, G, kind, side, xb):
        """Where the ball is when a player of that kind touches it (body at xb)."""
        d, u, fy = self._hqm_dir(side), G["u"], G["fy"]
        if kind == "receive":
            return xb + d * 7.0 * u, fy - 14.5 * u
        if kind == "set":
            return xb + d * 3.0 * u, fy - 37.5 * u
        if kind == "spike":
            return xb + d * 7.0 * u, fy - 43.0 * u
        if kind == "serve":
            return xb + d * 4.5 * u, fy - 37.0 * u
        return G["net"] - d * 1.0 * u, fy - 37.0 * u                       # block

    # ── the rally engine ────────────────────────────────────────────────────
    def _hqm_start(self, st, G, t):
        rng = st["rng"]
        side = st["server"]
        st["scored"], st["win_side"] = False, None
        st["att"] = {s: rng.randrange(len(HQ_TEAMS[st["tk"][s]]["A"])) for s in (0, 1)}
        xs = G["net"] - self._hqm_dir(side) * 0.47 * G["w"]
        st["cs"] = [_hqc("serve", side, "R", t + 2.0, xs)]

    def _hqm_extend(self, st, G, M, scr, tgt):
        """Plan the next ball contact (random!) - or the point that ends the rally."""
        cs, rng = st["cs"], st["rng"]
        last = cs[-1]
        u, fy, w, net = G["u"], G["fy"], G["w"], G["net"]
        kind, Y = last["kind"], last["side"]
        X = 1 - Y
        dY, dX = self._hqm_dir(Y), self._hqm_dir(X)
        pending = st["shown"] < tgt
        wside = scr["pts"][st["shown"]] if pending else None
        T = last["T"]
        P0 = self._hqm_cpt(G, kind, Y, last["xb"])
        floor = fy + 1.2 * u

        if kind == "serve":
            T1 = T + rng.uniform(1.05, 1.25)
            if pending and wside == Y and rng.random() < 0.2:                  # service ace
                land = (net - dX * rng.uniform(0.18, 0.42) * w, floor)
                last["fl"] = _hq_par(P0, land, T, T1, 22 * u)
                last["term"] = {"winner": Y, "T": T1, "p": land}
                return
            xb = net - dX * rng.uniform(0.37, 0.45) * w
            last["fl"] = _hq_par(P0, self._hqm_cpt(G, "receive", X, xb), T, T1, rng.uniform(20, 28) * u)
            cs.append(_hqc("receive", X, "R", T1, xb))
        elif kind == "receive":
            T1 = T + rng.uniform(0.85, 1.1)
            xb = self._hqm_home(G, Y, "T")
            last["fl"] = _hq_par(P0, self._hqm_cpt(G, "set", Y, xb), T, T1, rng.uniform(10, 16) * u)
            cs.append(_hqc("set", Y, "T", T1, xb))
        elif kind == "set":
            quick = rng.random() < 0.3
            T1 = T + (0.6 if quick else rng.uniform(0.8, 0.95))
            xb = net - dY * rng.uniform(0.20, 0.29) * w + dY * 1.1 * u
            last["fl"] = _hq_par(P0, self._hqm_cpt(G, "spike", Y, xb), T, T1, (4 if quick else rng.uniform(5, 10)) * u)
            cs.append(_hqc("spike", Y, "A", T1, xb))
        elif kind == "spike":
            blk_x = net - dX * 6.0 * u
            Bk = self._hqm_cpt(G, "block", X, blk_x)
            if pending and wside == Y:                                          # a clean kill
                L = (net - dX * rng.uniform(0.10, 0.42) * w, floor)
                T1 = T + rng.uniform(0.38, 0.48)
                last["fl"] = _hq_bez(P0, L, ((P0[0] + L[0]) / 2, P0[1] - 9 * u), T, T1)
                last["term"] = {"winner": Y, "T": T1, "p": L}
            elif pending and wside == X:                                        # stuffed at the net
                last["fl"] = _hq_par(P0, Bk, T, T + 0.2, 0)
                blk = _hqc("block", X, "T", T + 0.2, blk_x)
                L = (net - dY * 0.07 * w, floor)
                blk["fl"] = _hq_drop(Bk, L, T + 0.2, T + 0.52)
                blk["term"] = {"winner": X, "T": T + 0.52, "p": L}
                cs.append(blk)
            else:
                r = rng.random()
                if r < 0.22:                                                    # block touch -> cover
                    last["fl"] = _hq_par(P0, Bk, T, T + 0.2, 0)
                    blk = _hqc("block", X, "T", T + 0.2, blk_x)
                    xbc = net - dY * rng.uniform(0.37, 0.44) * w
                    T2 = T + 0.2 + rng.uniform(0.85, 1.0)
                    blk["fl"] = _hq_par(Bk, self._hqm_cpt(G, "receive", Y, xbc), T + 0.2, T2, rng.uniform(14, 22) * u)
                    cs.append(blk)
                    cs.append(_hqc("receive", Y, "R", T2, xbc))
                else:
                    dink = r > 0.86
                    xbd = net - dX * (rng.uniform(0.14, 0.19) if dink else rng.uniform(0.37, 0.46)) * w
                    Cd = self._hqm_cpt(G, "receive", X, xbd)
                    if dink:
                        T1 = T + rng.uniform(0.8, 0.95)
                        last["fl"] = _hq_par(P0, Cd, T, T1, 12 * u)
                    else:
                        T1 = T + rng.uniform(0.42, 0.58)
                        last["fl"] = _hq_bez(P0, Cd, ((P0[0] + Cd[0]) / 2, P0[1] - 9 * u), T, T1)
                    cs.append(_hqc("receive", X, "R", T1, xbd))
        else:                                                                   # a block with a planned follow-up
            return

    def _hqm_init(self, key, M, scr, tgt, t):
        rng = random.Random()
        shown = tgt
        total = scr["total"]
        server = scr["pts"][shown - 1] if 0 < shown <= total else M["first"]
        return {"key": key, "rng": rng, "shown": shown, "scored": False, "cs": [], "server": server,
                "T_next": t, "final": shown >= total, "flash": None, "banner": None, "cine": None,
                "cine_next": t + rng.uniform(8, 18), "att": {0: 0, 1: 0}, "win_side": None,
                "tk": (M["a"], M["b"]), "rest": None}

    def _hqm_step(self, st, G, M, scr, tgt, t):
        total = scr["total"]
        if st["shown"] > tgt:                                  # progress went backwards (reset day / new match)
            st.update(shown=tgt, cs=[], scored=False, final=tgt >= total, T_next=t, cine=None)
        if st["shown"] >= total:
            st["final"] = True
            return
        if tgt - st["shown"] > 3:                              # far behind (e.g. after sleep): skip ahead
            st.update(shown=tgt - 1, cs=[], scored=False, T_next=t)
        cs = st["cs"]
        if not cs or (st["scored"] and t >= st["T_next"]):
            self._hqm_start(st, G, t)
            cs = st["cs"]
        guard = 0
        while not cs[-1].get("term") and cs[-1]["T"] < t + 3.4 and guard < 14:
            self._hqm_extend(st, G, M, scr, tgt)
            guard += 1
        term = cs[-1].get("term")
        if term and not st["scored"] and t >= term["T"]:      # the ball has landed: the scoreboard moves
            win = scr["pts"][st["shown"]]
            st["scored"], st["shown"], st["server"], st["win_side"] = True, st["shown"] + 1, win, win
            st["flash"] = (t, win)
            st["T_land"] = term["T"]
            st["rest"] = term["p"]
            state = scr["states"][st["shown"]]
            st["T_next"] = term["T"] + (3.6 if state[5] else 2.0)
            if st["shown"] >= total:
                st["final"] = True
            elif state[5]:
                st["banner"] = (t, f"SET {state[4] + 1}  ·  {HQ_TEAMS[st['tk'][win]]['short']}")

    # ── ball and poses ──────────────────────────────────────────────────────
    def _hqm_ball_pos(self, st, G, t):
        cs, u, fy = st["cs"], G["u"], G["fy"]
        floor = fy + 1.2 * u
        if st["final"] and (not cs or not cs[-1].get("term")):
            rest = st.get("rest") or (G["net"] - self._hqm_dir(1 - (st["win_side"] or 0)) * 0.2 * G["w"], floor)
            return rest
        if not cs:
            return None
        first = cs[0]
        if first["kind"] == "serve" and t < first["T"]:
            d = self._hqm_dir(first["side"])
            hand = (first["xb"] + d * 3.0 * u, fy - 26.0 * u)
            if t < first["T"] - 0.85:
                return hand[0], hand[1] + 1.0 * u * math.sin(t * 3)
            s = (t - (first["T"] - 0.85)) / 0.85
            cp = self._hqm_cpt(G, "serve", first["side"], first["xb"])
            return hand[0] + (cp[0] - hand[0]) * s, hand[1] + (cp[1] - hand[1]) * s - 18 * u * 4 * s * (1 - s)
        for c in cs:
            fl = c.get("fl")
            if fl and fl["T0"] <= t <= fl["T1"]:
                return _hq_eval(fl, t)
        term = cs[-1].get("term")
        if term and t > term["T"]:                              # bounce, then rest
            tl = t - term["T"]
            lx, ly = term["p"]
            sg = 1 if cs[-1]["fl"]["x1"] >= cs[-1]["fl"]["x0"] else -1
            s = min(1.0, tl / 0.9)
            return lx + sg * 6 * u * s, ly - 8 * u * abs(math.sin(math.pi * 1.7 * s)) * (1 - s)
        last = cs[-1]
        return self._hqm_cpt(G, last["kind"], last["side"], last["xb"])

    def _hqm_pose(self, kind, p, t, ph):
        """(pose kwargs for _hq_figure, body shift in units) for an action at progress p (contact at p = 0.5)."""
        if kind == "receive":
            push = max(0.0, 1 - abs(p - 0.5) * 6.0)
            return dict(crouch=0.65 - 0.38 * push, lean=0.55 - 0.15 * push,
                        front=(7.0, -10.0 - 4.5 * push), back=(6.0, -10.5 - 4.5 * push)), 0.0
        if kind == "set":
            push = max(0.0, 1 - abs(p - 0.5) * 6.0)
            return dict(crouch=0.12 - 0.1 * push, lean=-0.05, front=(3.6, -33.0 - 2.6 * push),
                        back=(0.6, -33.4 - 2.6 * push)), 0.0
        if kind == "block":
            q = max(0.0, min(1.0, (p - 0.1) / 0.8))
            return dict(crouch=0.1, lean=0.2, jump=7.0 * 4 * q * (1 - q), front=(5.5, -35.0), back=(3.5, -36.0)), 0.0
        if kind == "serve":
            if p < 0.35:
                return dict(crouch=0.15, lean=-0.1, front=(-3.0, -27.0), back=(3.0, -29.0 - 4 * p / 0.35)), 0.0
            if p < 0.5:
                k = _smooth((p - 0.35) / 0.15)
                return dict(crouch=0.1, lean=0.1 * k, jump=1.5 * k, front=(-3.0 + 7.5 * k, -27.0 - 8.5 * k),
                            back=(3.0 - 2.0 * k, -33.0 + 7.0 * k)), 0.0
            k = _smooth((p - 0.5) / 0.5)
            return dict(crouch=0.1, lean=0.2, front=(4.5 + 0.5 * k, -35.5 + 19.5 * k), back=(1.0 - 0.5 * k, -26.0 + 12 * k)), 0.0
        # spike: run-up, jump, swing, land
        q = (p - 0.12) / 0.62
        jump = 12.0 * 4 * q * (1 - q) if 0 <= q <= 1 else 0.0
        dx = -10.0 * (1 - _smooth(p / 0.14)) + 2.0 * max(0.0, min(1.0, q))
        if p < 0.12:
            kw = dict(crouch=0.55, lean=0.45, front=(-5.0, -11.0), back=(-6.0, -10.0))
        elif p < 0.40:
            k = (p - 0.12) / 0.28
            kw = dict(crouch=0.0, lean=-0.1, jump=jump, front=(-3.5 - k, -27.0 - 4 * k), elbow_f=(-5.5, -23.0),
                      back=(4.0 + k, -27.0 - 5 * k))
        elif p < 0.50:
            k = _smooth((p - 0.40) / 0.10)
            kw = dict(crouch=0.0, lean=0.2 * k, jump=jump, front=(-4.5 + 10.0 * k, -31.0),
                      elbow_f=(-5.5 + 8.0 * k, -26.0 - 1 * k), back=(5.0 - 3 * k, -32.0 + 5 * k))
        elif p < 0.66:
            kw = dict(crouch=0.1, lean=0.5, jump=jump, front=(5.5 + 0.5 * (p - 0.5) / 0.16, -31.0 + 6 * (p - 0.5) / 0.16),
                      back=(1.0, -22.0))
        else:
            k = _smooth((p - 0.66) / 0.14)
            kw = dict(crouch=0.5 * (1 - k) + 0.25, lean=0.4, front=(5.0, -22.0 + 9 * k), back=(1.5, -20.0 + 8 * k))
        return kw, dx

    def _hqm_idle(self, role, t, ph):
        b = math.sin(t * 3.2 + ph)
        if role == "T":
            return dict(crouch=0.18 + 0.04 * b, lean=0.05, front=(3.4, -17.0), back=(0.8, -17.5))
        if role == "A":
            return dict(crouch=0.28 + 0.05 * b, lean=0.3, front=(-2.0, -12.0), back=(-4.0, -11.0))
        return dict(crouch=0.40 + 0.07 * b, lean=0.35, front=(5.5, -11.5), back=(4.5, -12.0))

    # ── drawing ─────────────────────────────────────────────────────────────
    def _hqm_arena(self, c, G, P):
        tone, w, y0, y1, fy, u, net = self._vy_tone, G["w"], G["y0"], G["y1"], G["fy"], G["u"], G["net"]
        for i in range(6):
            col = lerp_color(tone("#1a2347", P, 0.5), tone("#0b0f22", P, 0.5), i / 5)
            c.create_rectangle(0, y0 + (fy - y0) * i / 6, w, y0 + (fy - y0) * (i + 1) / 6 + 1, fill=col, outline="")
        rng = random.Random(11)
        for _ in range(34):                                                 # crowd lights
            xx, yy = rng.random() * w, y0 + 2 + rng.random() * (fy - y0) * 0.35
            c.create_oval(xx, yy, xx + 1.6, yy + 1.6, outline="",
                          fill=lerp_color(P["bg"], rng.choice((P["fg"], P["fg2"], "#ffffff")), 0.20 + 0.3 * rng.random()))
        for i in range(4):
            c.create_rectangle(0, fy + (y1 - fy) * i / 4, w, fy + (y1 - fy) * (i + 1) / 4 + 1,
                               fill=lerp_color(tone("#c98a4b", P, 0.5), tone("#7a4a22", P, 0.5), i / 3), outline="")
        for xx in range(-8, int(w) + 14, 17):
            c.create_line(xx, fy, xx - 5, y1, fill=lerp_color(tone("#7a4a22", P, 0.5), "#000000", 0.25))
        c.create_line(0, fy + (y1 - fy) * 0.55, w, fy + (y1 - fy) * 0.55, fill=tone("#f2f2f2", P, 0.4))
        for sx in (net - 0.245 * w, net + 0.245 * w):                       # attack lines
            c.create_line(sx, fy + 1, sx, fy + (y1 - fy) * 0.55, fill=tone("#f2f2f2", P, 0.55))
        net_top = fy - 33.5 * u
        c.create_line(net, net_top, net, fy, fill=tone("#9aa0ad", P), width=max(2, 1.6 * u))
        c.create_rectangle(net - 2.2 * u, net_top + 1.6 * u, net + 2.2 * u, net_top + 11 * u,
                           fill=tone("#10131c", P), outline="")
        for k in range(1, 5):
            yy = net_top + 1.6 * u + k * 2.0 * u
            c.create_line(net - 2.2 * u, yy, net + 2.2 * u, yy, fill=tone("#cfd4de", P, 0.5))
        c.create_rectangle(net - 2.6 * u, net_top, net + 2.6 * u, net_top + 1.7 * u, fill=tone("#f6f6f6", P), outline="")

    def _hqm_otext(self, c, x, y, text, px, fill, edge, anchor="center", angle=0):
        font = self._f(px, True)
        for dx, dy in ((-1.2, 0), (1.2, 0), (0, -1.2), (0, 1.2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            c.create_text(x + dx, y + dy, text=text, fill=edge, font=font, anchor=anchor, angle=angle)
        c.create_text(x, y, text=text, fill=fill, font=font, anchor=anchor, angle=angle)

    def _draw_hqmatch(self, c, w, h, S, P):
        t, now, run = S["t"], S["now"], P["running"]
        tone = self._vy_tone
        M, scr = self._hq_data()
        teams = (HQ_TEAMS[M["a"]], HQ_TEAMS[M["b"]])
        jers = self._hq_colors(M)
        G = self._hqm_geo(w, h)
        u, fy, net, y0, y1, br = G["u"], G["fy"], G["net"], G["y0"], G["y1"], G["br"]
        pct = max(0.0, min(1.0, S["pct"]))
        tgt = scr["total"] if S["met"] else _bisect_right(scr["thr"], pct + 1e-9)
        key = (M["seed"], M["winner"], w, h)
        st = self._anim_state.get("hqm")
        if st is None or st["key"] != key:
            st = self._anim_state["hqm"] = self._hqm_init(key, M, scr, tgt, t)
        self._hqm_step(st, G, M, scr, tgt, t)
        cs, final = st["cs"], st["final"]
        state = scr["states"][min(st["shown"], scr["total"])]

        self._hqm_arena(c, G, P)

        # ── players ──
        win_side = M["winner"] if final else st["win_side"]
        celebrate = win_side is not None and (final or t > st.get("T_land", 0) + 0.3)
        order = [(s, r) for s in (1, 0) for r in ("R", "T", "A")]
        for side, role in order:
            team, d = teams[side], self._hqm_dir(side)
            roster = team["A"][st["att"][side]] if role == "A" else team[role]
            name, num, hair = roster
            home = self._hqm_home(G, side, role)
            ph = side * 1.7 + {"R": 0.0, "T": 1.1, "A": 2.3}[role]
            if final and not cs:
                best = None
            else:
                best = None
                bd = 9.0
                for ct in cs:
                    if ct["side"] == side and ct["role"] == role and ct["T"] - 1.3 <= t <= ct["T"] + 1.4:
                        if abs(t - ct["T"]) < bd:
                            best, bd = ct, abs(t - ct["T"])
            bx = home
            if best is not None:
                T = best["T"]
                bx = home + (best["xb"] - home) * _smooth((t - (T - 1.25)) / 0.95) * (1 - _smooth((t - (T + 0.3)) / 1.0))
            kw = self._hqm_idle(role, t, ph)
            dx = 0.0
            if celebrate:
                if side == win_side:
                    ex = 2.5 * (0.5 + 0.5 * math.sin(now * 9 + ph))
                    kw = dict(crouch=0.0, lean=0.0, jump=max(0.0, 2.5 * math.sin(now * 6 + ph)),
                              front=(5.0, -30.0 - ex), back=(-1.5, -30.0))
                else:
                    kw = dict(crouch=0.35, lean=0.5, front=(1.0, -8.0), back=(0.0, -8.5))
            elif best is not None:
                lead, tail = best["lead"], best["tail"]
                p = (t - (best["T"] - lead)) / (lead + tail)
                if 0.0 <= p <= 1.0:
                    act, dx = self._hqm_pose(best["kind"], p, t, ph)
                    if best["kind"] == "spike":
                        wgt = _smooth(p / 0.10) * (1 - _smooth((p - 0.88) / 0.12))
                    else:
                        wgt = _smooth(p / 0.30) * (1 - _smooth((p - 0.70) / 0.30))
                    kw = _hq_mix(kw, act, wgt)
                    dx *= wgt
            self._hq_figure(c, bx + d * dx * u, fy, u, P, jers[side], str(num), hair, face=d, **kw)

        # ── ball ──
        bp = self._hqm_ball_pos(st, G, t)
        if bp is not None:
            bxx, byy = bp
            byy = max(byy, y0 + br + 1)
            if byy < fy - 4 * u:
                c.create_oval(bxx - br * 0.9, fy + 1.2 * u - 1, bxx + br * 0.9, fy + 1.2 * u + 1,
                              fill=lerp_color(tone("#7a4a22", P, 0.5), "#000000", 0.3), outline="")
            self._hq_ball(c, bxx, byy, br, t * 140, P)
        c.create_rectangle(0, y0, w - 1, y1, outline=lerp_color(P["bg"], P["fg"], 0.30))

        # ── court captions ──
        spx = self._fit("SPRING HIGH NATIONALS · SEMI-FINAL", w * 0.66, max(6, G["strip"] * 0.34), bold=False)
        self._vy_outlined(c, 4, y0 + spx * 0.8, f"{M['tour']} · {M['round']}".upper(), spx,
                          lerp_color(P["bg"], "#ffffff", 0.7) if run else P["muted"], P, anchor="w", bold=False)
        hits = sum(1 for ct in cs if ct["T"] <= t)
        if hits >= 5 and not st["scored"] and not final:
            self._vy_outlined(c, w - 5, y0 + spx * 0.8, f"RALLY {hits}", spx, "#ffd23f" if run else P["muted"], P,
                              anchor="e", bold=False)
        if st["banner"] and t - st["banner"][0] < 2.6 and not final:
            self._vy_outlined(c, w / 2, (y0 + y1) / 2 - 4, st["banner"][1], max(9, int((y1 - y0) * 0.22)),
                              "#ffd23f" if run else P["muted"], P)
        if final:
            tm = teams[M["winner"]]
            fl = "#ffd700" if int(now * 3) % 2 == 0 else "#fff3b0"
            self._vy_outlined(c, w / 2, (y0 + y1) / 2 - 2, f"{tm['name'].upper()} WINS!", self._fit(f"{tm['name'].upper()} WINS!",
                              w * 0.84, (y1 - y0) * 0.28), fl if run else P["muted"], P)
            rng = random.Random(int(now * 4))
            for _ in range(6):
                c.create_polygon(star4(rng.uniform(w * 0.05, w * 0.95), rng.uniform(y0 + 3, fy - 6 * u), rng.uniform(1.6, 3.2)),
                                 fill="#fff3b0", outline="")

        # ── cinematic moments ──
        cine = st["cine"]
        if cine is None and not final and run and t >= st["cine_next"]:
            rng = st["rng"]
            kind = rng.choice(("receive", "set", "spike"))
            side = rng.randrange(2)
            tm = teams[side]
            role = {"receive": "R", "set": "T", "spike": "A"}[kind]
            who = rng.choice(tm["A"]) if role == "A" else tm[role]
            cine = st["cine"] = {"kind": kind, "side": side, "t0": t, "dur": 3.8, "who": who, "team": tm,
                                 "jersey": jers[side]}
        if cine is not None:
            if t - cine["t0"] > cine["dur"]:
                st["cine"] = None
                st["cine_next"] = t + st["rng"].uniform(28, 65)
            else:
                self._hqm_cine(c, G, P, cine, t)

        self._hqm_strip(c, G, S, P, M, teams, jers, state, st, final)

    def _hqm_strip(self, c, G, S, P, M, teams, jers, state, st, final):
        w, strip, run = G["w"], G["strip"], P["running"]
        now = S["now"]
        px = self._fit(S["text"], w * 0.36, strip * 0.80)
        self._text(c, 4, strip / 2, S["text"], px, P["fg"], P, anchor="w")
        x_start = 4 + self._font_obj(px).measure(S["text"]) + 8
        region = w - 4 - x_start
        sa, sb, pa, pb, setno, done = state
        npx = strip * 0.74
        cpx = strip * 0.50
        for _ in range(8):                                                  # shrink until the scoreboard fits
            fn, fc = self._font_obj(npx), self._font_obj(cpx)
            wp = fn.measure("00")
            wc = max(fc.measure(tm["short"]) for tm in teams) + 6
            total = 2 * (wc + wp) + 22
            if total <= region or npx <= 7:
                break
            npx, cpx = npx * 0.9, cpx * 0.9
        cx = x_start + region / 2
        cy = strip / 2 - 1
        ink = "#ffffff" if run else P["muted"]
        for side in (0, 1):
            sgn = -1 if side == 0 else 1
            xcode_in = cx + sgn * (4 + wp + 5)                              # inner edge of the code chip
            x0c, x1c = (xcode_in - wc, xcode_in) if side == 0 else (xcode_in, xcode_in + wc)
            c.create_rectangle(x0c, cy - cpx * 0.78, x1c, cy + cpx * 0.78, fill=self._vy_tone(jers[side], P), outline="")
            lum = sum(_hex_rgb(jers[side]))
            c.create_text((x0c + x1c) / 2, cy, text=teams[side]["short"], fill="#10131c" if lum > 420 else "#ffffff",
                          font=self._f(cpx))
            sets = (sa, sb)[side]
            for k in range(2):                                              # sets won
                c.create_oval(x0c + 3 + k * 5, strip - 4.5, x0c + 6 + k * 5, strip - 1.5,
                              fill=("#ffd23f" if k < sets else lerp_color(P["bg"], P["muted"], 0.5)) if run else P["muted"], outline="")
            pts = (pa, pb)[side]
            c.create_text(cx + sgn * 4, cy, text=str(pts), fill=ink, font=self._f(npx), anchor="e" if side == 0 else "w")
        c.create_text(cx, cy - 1, text=":", fill=P["fg2"] if run else P["muted"], font=self._f(npx))
        if not final:                                                        # who serves
            ss = st["server"]
            xx = cx + (-1 if ss == 0 else 1) * (4 + wp / 2)
            c.create_oval(xx - 2.2, strip - 4.4, xx + 2.2, strip - 0.2, fill="#ffd23f" if run else P["muted"], outline="")

    def _hqm_cine(self, c, G, P, cine, t):
        """Cut-in: a manga-style close-up of one receive / set / spike."""
        tone = self._vy_tone
        w, y0, y1 = G["w"], G["y0"], G["y1"]
        ch = y1 - y0
        p = (t - cine["t0"]) / cine["dur"]
        kind, side = cine["kind"], cine["side"]
        face = 1 if side == 0 else -1
        acc = cine["jersey"] if sum(_hex_rgb(cine["jersey"])) > 250 else cine["team"]["trim"]
        n0 = max(c.find_all() or (0,))
        base = lerp_color("#080a16", acc, 0.20)
        c.create_rectangle(0, y0, w, y1, fill=tone(base, P, 0.5), outline="")
        # focus lines
        fcx, fcy = w * (0.5 - face * 0.02), y0 + ch * 0.50
        rng = random.Random(int(t * 14))
        for i in range(30):
            ang = i / 30 * math.tau + rng.uniform(-0.06, 0.06)
            ca, sa_ = math.cos(ang), math.sin(ang)
            r1 = ch * rng.uniform(0.28, 0.5)
            r2 = min(w * rng.uniform(0.7, 1.2), _hq_ray(fcx, fcy, ca, sa_, 0, y0, w, y1))
            if r2 > r1:
                c.create_line(fcx + ca * r1, fcy + sa_ * r1, fcx + ca * r2, fcy + sa_ * r2,
                              fill=lerp_color(tone(base, P, 0.5), tone(acc, P), rng.uniform(0.25, 0.8)),
                              width=rng.choice((1, 1, 2)))
        # timeline: approach -> hit-stop at the contact -> follow-through
        q = max(0.0, min(1.0, (p - 0.06) / 0.84))
        pc = 0.5
        if q < 0.45:
            pp = pc * q / 0.45
        elif q < 0.55:
            pp = pc
        else:
            pp = pc + (1 - pc) * (q - 0.55) / 0.45
        ext = {"receive": 27.0, "set": 40.0, "spike": 46.0}[kind]
        cap = {"receive": 3.3, "set": 2.7, "spike": 2.3}[kind]
        feet_y = y1 + 12
        U = min(cap, (feet_y - y0 - 3) / ext)
        xf = w * (0.5 + face * 0.08)
        act, dx = self._hqm_pose(kind, pp, t, 0.0)
        xfeet = xf + face * dx * U
        name, num, hair = cine["who"]
        self._hq_figure(c, xfeet, feet_y, U, P, cine["jersey"], str(num), hair, face=face, **act)
        # the ball: in -> contact -> out
        jmp = act.get("jump", 0.0)
        off = {"receive": (7.4, -17.5), "set": (2.8, -40.0), "spike": (7.0, -43.9)}[kind]
        cxp = xfeet + face * off[0] * U
        cyp = feet_y + off[1] * U + (0 if kind == "spike" else -jmp * U)
        if kind == "spike":
            cyp = feet_y + (-43.9) * U
        if kind == "receive":
            s0, e0 = (cxp + face * w * 0.55, y0 - 6), (cxp + face * w * 0.42, y0 + 6)
        elif kind == "set":
            s0, e0 = (cxp - face * w * 0.45, cyp + ch * 0.5), (cxp + face * w * 0.55, cyp - 4)
        else:
            s0, e0 = (cxp + face * w * 0.38, cyp + 14), (cxp + face * w * 0.62, y1 + 8)
        brc = max(4.0, 3.9 * U)

        def path(qq):
            if qq <= 0.45:                                                   # incoming
                s = qq / 0.45
                x = s0[0] + (cxp - s0[0]) * s
                y = s0[1] + (cyp - s0[1]) * s
                if kind in ("set", "spike"):
                    y -= (ch * 0.35 if kind == "set" else ch * 0.18) * 4 * s * (1 - s)
                return x, y
            if qq <= 0.55:
                return cxp, cyp
            s = (qq - 0.55) / 0.45
            x = cxp + (e0[0] - cxp) * s
            y = cyp + (e0[1] - cyp) * s
            if kind == "receive":
                y -= ch * 0.55 * 4 * s * (1 - s)
            elif kind == "set":
                y -= ch * 0.25 * 4 * s * (1 - s)
            return x, y
        bxp, byp = path(q)
        if q > 0.55 or q < 0.40:                                             # motion streak
            pts = [path(max(0.0, min(1.0, q - k * 0.025))) for k in range(6, -1, -1)]
            flat = [v for pt in pts for v in (max(1.0, min(w - 1.0, pt[0])), max(y0 + 1.0, min(y1, pt[1])))]
            c.create_line(*flat, fill=tone("#ffffff", P, 0.4), width=max(1.5, brc * 0.5), capstyle="round")
        byp = max(byp, y0 + brc + 1)
        self._hq_ball(c, bxp, byp, brc, t * 200, P)
        # impact
        if 0.45 <= q <= 0.75:
            k = (q - 0.45) / 0.30
            c.create_polygon(star4(cxp, cyp, ch * (0.55 - 0.35 * k) * (1.0 if kind == "spike" else 0.7)),
                             fill=lerp_color("#ffffff", tone(acc, P), k), outline="")
            c.create_oval(cxp - ch * 0.6 * k, cyp - ch * 0.6 * k, cxp + ch * 0.6 * k, cyp + ch * 0.6 * k,
                          outline=lerp_color("#ffffff", tone(acc, P), k), width=2)
            sfx = {"receive": "BUMP!", "set": "TOSS!", "spike": "BAAM!"}[kind]
            self._hqm_otext(c, cxp + face * w * 0.12, cyp - ch * 0.22, sfx, max(8, int(ch * 0.22)), "#ffffff",
                            tone(acc, P), angle=-8 * face)
        # banner
        if 0.10 < p < 0.92:
            word = {"receive": "RECEIVE!", "set": "SET!", "spike": "SPIKE!"}[kind]
            slide = (1 - _smooth((p - 0.10) / 0.10)) * w * 0.4
            bxx = (6 - slide) if face > 0 else (w - 6 + slide)
            anch = "sw" if face > 0 else "se"
            wpx = self._fit(word, w * 0.5, ch * 0.34)
            self._hqm_otext(c, bxx, y1 - ch * 0.14, word, wpx, "#fde047" if P["running"] else P["muted"], "#0b0b12", anchor=anch)
            sub = f"{name or {'receive': 'Libero', 'set': 'Setter', 'spike': 'Ace'}[kind]} · {cine['team']['name']}"
            self._hqm_otext(c, bxx, y1 - 3, sub, self._fit(sub, w * 0.55, ch * 0.15, bold=False), "#ffffff", "#0b0b12",
                            anchor=anch)
        # flash in / fade out + a little shake right after the contact
        if p < 0.08:
            c.create_rectangle(0, y0, w, y1, fill="#ffffff", stipple="gray50" if p < 0.04 else "gray25", outline="")
        elif p > 0.93:
            c.create_rectangle(0, y0, w, y1, fill="#000000", stipple="gray50", outline="")
        c.create_rectangle(0, y0, w - 1, y1, outline=tone(acc, P), width=2)
        if 0.45 <= q <= 0.62:
            amp = 3.0 * (1 - (q - 0.45) / 0.17)
            sx, sy = rng.uniform(-amp, amp), rng.uniform(-amp, amp)
            for iid in c.find_all():
                if iid > n0:
                    c.move(iid, sx, sy)

SAGA_STYLES = {
    "titan":   {"name": "Titan Wall",      "icon": "🧱"},
    "blade":   {"name": "Breathing Blade", "icon": "🌊"},
    "purple":  {"name": "Hollow Purple",   "icon": "🟣"},
    "striker": {"name": "Ego Striker",     "icon": "⚽"},
    "quest":   {"name": "System Quest",    "icon": "🗡"},
    "busstop": {"name": "Rainy Bus Stop",  "icon": "☔"},
}
SAGA_DIMS = {"titan": (200, 78), "blade": (212, 62), "purple": (200, 68), "striker": (220, 70),
             "quest": (190, 74), "busstop": (188, 74)}


class AnimeSagaMixin:

    # ═════════════════════════════════════════════════════════════════
    # TITAN WALL - a colossal head rises behind the wall as the day fills
    # ═════════════════════════════════════════════════════════════════
    def _draw_titan(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        self._vy_sky(c, 0, 0, w, h, pct, P, n=7)
        top = h * 0.60                                                  # top edge of the wall
        R = h * 0.27
        hx = w * 0.76
        hy = top + R * 0.62 - R * 1.55 * pct + math.sin(t * 1.3) * 0.8
        if not met:
            flesh, flesh_d, bone = tone("#b4493b", P), tone("#7e2c25", P), tone("#efe3c8", P)
            c.create_polygon(hx - R * 1.35, top + 3, hx - R * 0.55, hy + R * 0.5, hx + R * 0.55, hy + R * 0.5,
                             hx + R * 1.35, top + 3, fill=flesh_d, outline="")                    # neck and shoulders
            c.create_oval(hx - R * 0.86, hy - R, hx + R * 0.86, hy + R, fill=flesh, outline=flesh_d)
            for k in (-0.62, -0.31, 0.0, 0.31, 0.62):                   # muscle fibres
                c.create_line(hx + R * k * 0.5, hy - R * 0.97, hx + R * k, hy - R * 0.45,
                              hx + R * k * 0.9, hy + R * 0.1, smooth=True, fill=flesh_d, width=max(1, R * 0.07))
            glow = tone("#ffe066" if int(now * 2) % 7 else "#fff7c2", P)
            for s in (-1, 1):                                           # sunken glowing eyes
                ex, ey = hx + s * R * 0.34, hy - R * 0.14
                c.create_oval(ex - R * 0.25, ey - R * 0.17, ex + R * 0.25, ey + R * 0.17, fill=tone("#2a0d0b", P), outline="")
                c.create_oval(ex - R * 0.09, ey - R * 0.08, ex + R * 0.09, ey + R * 0.08, fill=glow, outline="")
            my = hy + R * 0.40                                          # bared teeth
            c.create_rectangle(hx - R * 0.52, my - R * 0.14, hx + R * 0.52, my + R * 0.20, fill=bone, outline=flesh_d)
            for k in range(-4, 5):
                c.create_line(hx + k * R * 0.115, my - R * 0.14, hx + k * R * 0.115, my + R * 0.20, fill=flesh_d)
            c.create_line(hx - R * 0.52, my + R * 0.03, hx + R * 0.52, my + R * 0.03, fill=flesh_d)
        # steam
        for i in range(7):
            ph = (t * (0.22 + 0.03 * (i % 3)) + i / 7.0) % 1.0
            sx = hx + (i - 3) * R * 0.42 + math.sin(t * 1.5 + i) * 3
            sy = top - ph * top * (0.9 if met else 0.45 + 0.4 * pct)
            rr = 1.5 + ph * (R * (0.55 if met else 0.28))
            c.create_oval(sx - rr, sy - rr, sx + rr, sy + rr, outline="",
                          fill=lerp_color(tone("#f4f1ea", P, 0.4), P["bg"], 0.15 + 0.55 * ph), stipple="gray50")
        # the wall
        stone, mortar = tone("#a39a88", P, 0.5), tone("#5f584b", P, 0.5)
        c.create_rectangle(0, top, w, h, fill=stone, outline="")
        c.create_rectangle(0, top, w, top + 3, fill=tone("#cfc6b2", P, 0.5), outline="")
        rows, bw = 3, max(14.0, w / 11)
        rh = (h - top - 3) / rows
        for r in range(rows):
            y = top + 3 + r * rh
            c.create_line(0, y, w, y, fill=mortar)
            x = (r % 2) * bw / 2
            while x < w:
                c.create_line(x, y, x, y + rh, fill=mortar)
                x += bw
        if not met and pct > 0.42:                                      # fingers grip the top of the wall
            grip = min(1.0, (pct - 0.42) * 6)
            for s in (-1, 1):
                gx = hx + s * R * 1.38
                for k in range(4):
                    fx = gx + (k - 1.5) * R * 0.17
                    c.create_line(fx, top - R * 0.18 * grip, fx, top + R * 0.30 * grip, fill=tone("#b4493b", P),
                                  width=max(2, R * 0.13), capstyle="round")
        # two scouts swinging on their wires
        if run or met:
            for i, off in enumerate((0.0, 0.5)):
                ph = (t * 0.17 + off) % 1.0
                x = w * 0.50 + (w * 0.46) * ph
                y = top - h * 0.12 - math.sin(ph * math.pi) * h * (0.22 + 0.08 * i)
                ax = x + w * 0.09
                c.create_line(x, y, min(w, ax), top + 2, fill=lerp_color(tone("#20242c", P), "#ffffff", 0.35))
                c.create_polygon(x - 5, y - 1, x - 1, y - 5, x + 1, y, fill=tone("#2f6b3f", P), outline="")   # cape
                c.create_oval(x - 1.8, y - 4.4, x + 1.8, y - 0.8, fill=tone("#f1c59a", P), outline="")
                c.create_line(x, y - 1, x + 1.5, y + 4, fill=tone("#4a3524", P), width=2)
        if met:                                                         # green signal flare: the wall held
            fx = w * 0.60
            for k in range(8):
                yy = top - k * top / 9
                rr = 2 + k * 0.7 + math.sin(now * 5 + k) * 0.6
                c.create_oval(fx - rr + k * 1.4, yy - rr, fx + rr + k * 1.4, yy + rr, fill=tone("#35d16f", P), outline="")
        px = self._fit(S["text"], w * 0.50, h * 0.31)
        self._vy_outlined(c, 6, h * 0.20, S["text"], px, P["fg"], P, anchor="w")
        cap = "THE WALL HELD!" if met else self._caption_text(S)
        cpx = self._fit(cap, w * 0.50, max(8, px * 0.52), bold=False)
        self._vy_outlined(c, 6, h * 0.20 + px * 0.82, cap, cpx, "#ffffff" if run or met else P["muted"], P,
                          anchor="w", bold=False)
        c.create_text(w - 5, h - 8, text=f"{int(pct * 60)}m" if not met else "60m", anchor="e",
                      fill=tone("#2d2922", P, 0.4), font=self._f(max(7, h * 0.12)))

    # ═════════════════════════════════════════════════════════════════
    # BREATHING BLADE - water coils along a katana, then ignites at the goal
    # ═════════════════════════════════════════════════════════════════
    def _draw_blade(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        y = h * 0.70
        th = max(3.0, h * 0.09)                                         # half blade width
        x0, x1 = w * 0.215, w * 0.96
        main = tone("#ff7a1a" if met else "#1f8fe0", P)
        light = tone("#ffd35c" if met else "#8fe3ff", P)
        foam = tone("#fff6d6" if met else "#f2fdff", P)
        # handle with diamond wrap, pommel and guard
        c.create_rectangle(w * 0.035, y - th * 0.85, w * 0.195, y + th * 0.85, fill=tone("#1b1b24", P), outline="")
        step = (w * 0.16) / 5
        for k in range(5):
            mx = w * 0.035 + step * (k + 0.5)
            c.create_polygon(mx - step * 0.34, y, mx, y - th * 0.7, mx + step * 0.34, y, mx, y + th * 0.7,
                             fill=tone("#2e7d6a", P), outline="")
        c.create_oval(w * 0.020, y - th, w * 0.048, y + th, fill=tone("#caa648", P), outline="")
        c.create_oval(w * 0.193, y - th * 2.1, x0 + 1, y + th * 2.1, fill=tone("#2a2a33", P), outline=tone("#caa648", P), width=2)
        # blade: dark steel, coloured up to the progress point
        blade = [x0, y - th, x1 - th * 3.2, y - th, x1, y - th * 1.25, x1 - th * 2.2, y + th, x0, y + th]
        c.create_polygon(*blade, fill=tone("#2b303c", P, 0.4), outline=tone("#8c95a6", P, 0.5))
        xp = x0 + (x1 - x0) * pct
        if pct > 0.005:
            xe = min(xp, x1 - th * 3.2)
            pts = [x0, y - th, xe, y - th]
            if xp > x1 - th * 3.2:
                pts += [xp, y - th * (1 + 0.25 * (xp - (x1 - th * 3.2)) / (th * 3.2)), min(xp, x1 - th * 2.2), y + th]
            else:
                pts += [xe, y + th]
            pts += [x0, y + th]
            c.create_polygon(*pts, fill=main, outline="")
            c.create_line(x0 + 2, y - th * 0.45, xe, y - th * 0.45, fill=light)
        # the breathing technique: a wave coiling around the lit part of the blade
        span = max(0.0, xp - x0)
        if span > 6:
            for strand, (col, wd, off) in enumerate(((main, max(2.0, th * 0.75), 0.0), (light, max(1.0, th * 0.38), 1.9))):
                pts = []
                n = max(6, int(span / 5))
                for i in range(n + 1):
                    x = x0 + span * i / n
                    amp = th * (1.2 + 1.5 * (i / n)) * (1.35 if met else 1.0)
                    pts += [x, y + math.sin(x * 0.085 - t * 4.2 + off) * amp]
                c.create_line(*pts, fill=col, width=wd, smooth=True, capstyle="round")
            for i in range(int(span / 20) + 1):                         # curling crests / flames
                x = x0 + (i * 20 + t * 14) % max(1.0, span)
                a = x * 0.085 - t * 4.2
                yy = y + math.sin(a) * th * 2.2
                rr = th * (0.55 + 0.25 * math.sin(i * 2.4 + t * 3))
                if met:
                    c.create_polygon(x - rr, yy, x, yy - rr * 2.8, x + rr, yy, fill=light, outline="", smooth=True)
                else:
                    c.create_arc(x - rr * 1.5, yy - rr * 1.5, x + rr * 1.5, yy + rr * 1.5, start=20, extent=200,
                                 style="arc", outline=foam, width=max(1, th * 0.3))
        if (run or met) and pct > 0.01:                                 # spray at the leading edge
            rng = random.Random(int(now * 9))
            for _ in range(7):
                dx, dy = rng.uniform(-th * 2, th * 3), rng.uniform(-th * 3.4, th * 2.4)
                rr = rng.uniform(0.7, 1.8)
                c.create_oval(xp + dx - rr, y + dy - rr, xp + dx + rr, y + dy + rr, fill=foam, outline="")
        px = self._fit(S["text"], w * 0.52, h * 0.40)
        self._vy_outlined(c, 5, h * 0.23, S["text"], px, P["fg"], P, anchor="w")
        cap = "SUN BREATHING!" if met else self._caption_text(S)
        cpx = self._fit(cap, w * 0.44, max(8, px * 0.50), bold=False)
        c.create_text(w - 5, h * 0.23, text=cap, anchor="e", font=self._f(cpx, met),
                      fill=light if met else (P["bar"] if run else P["muted"]))

    # ═════════════════════════════════════════════════════════════════
    # HOLLOW PURPLE - blue and red drift together and fuse at the goal
    # ═════════════════════════════════════════════════════════════════
    def _energy_orb(self, c, x, y, r, col, t, P, inward):
        tone = self._vy_tone
        col = tone(col, P)
        for k in range(4, 0, -1):
            rr = r * (1 + k * 0.22 + 0.05 * math.sin(t * 5 + k))
            c.create_oval(x - rr, y - rr, x + rr, y + rr, fill=lerp_color(P["bg"], col, 0.10 + 0.09 * (4 - k)), outline="")
        c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline=lerp_color(col, "#ffffff", 0.5))
        c.create_oval(x - r * 0.48, y - r * 0.52, x + r * 0.22, y + r * 0.14, fill=lerp_color(col, "#ffffff", 0.65), outline="")
        for i in range(9):                                              # sparks pulled in (blue) / thrown out (red)
            ph = (t * 0.85 + i / 9.0) % 1.0
            if inward:
                ph = 1 - ph
            a = i * 40 + (t * 90 if inward else -t * 60)
            x0, y0 = polar(x, y, r * (1.15 + ph * 0.95), a)
            x1, y1 = polar(x, y, r * (1.15 + ph * 0.95) + 3, a + (8 if inward else 0))
            c.create_line(x0, y0, x1, y1, fill=lerp_color(col, "#ffffff", 0.35), width=1)

    def _draw_purple(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        for i in range(5):
            c.create_rectangle(0, h * i / 5, w, h * (i + 1) / 5 + 1,
                               fill=lerp_color(tone("#07061a", P, 0.5), tone("#1a1033", P, 0.5), i / 4), outline="")
        rng = random.Random(5)
        for i in range(22):
            x, y = rng.random() * w, rng.random() * h
            c.create_oval(x, y, x + 1.3, y + 1.3, fill=lerp_color("#0b0a20", "#ffffff", 0.25 + 0.5 * rng.random()), outline="")
        cy = h * 0.68
        r = h * 0.17
        mid = w / 2
        if not met:
            e = pct ** 1.15
            bx = w * 0.13 + (mid - r * 0.85 - w * 0.13) * e
            rx = w * 0.87 - (w * 0.87 - (mid + r * 0.85)) * e
            bob = math.sin(t * 2.4) * 2.0
            if pct > 0.55 and run:                                      # lightning between the two
                z = random.Random(int(now * 14))
                for _ in range(1 + int(pct * 3)):
                    pts = [bx, cy + bob]
                    for k in range(1, 6):
                        pts += [bx + (rx - bx) * k / 6, cy + z.uniform(-r, r)]
                    pts += [rx, cy - bob]
                    c.create_line(*pts, fill=tone("#d9b3ff", P), width=1)
            self._energy_orb(c, bx, cy + bob, r, "#2f7bff", t, P, True)
            self._energy_orb(c, rx, cy - bob, r, "#ff3355", t, P, False)
        else:
            for k in range(4):                                          # shockwaves
                ph = (now * 0.6 + k / 4.0) % 1.0
                rr = r * 1.4 + ph * w * 0.5
                c.create_oval(mid - rr, cy - rr * 0.42, mid + rr, cy + rr * 0.42,
                              outline=lerp_color(tone("#b05cff", P), tone("#120b28", P), ph), width=max(1, 3 * (1 - ph)))
            self._energy_orb(c, mid, cy, r * 1.35 * (1 + 0.06 * math.sin(now * 9)), "#9b3dff", t * 1.8, P, True)
        px = self._fit(S["text"], w * 0.62, h * 0.34)
        self._vy_outlined(c, mid, h * 0.20, S["text"], px, "#f4eeff" if run or met else P["muted"], P)
        cpx = max(7, int(h * 0.12))
        if met:
            self._vy_outlined(c, w - 5, h * 0.92, "HOLLOW PURPLE", cpx, "#e2bcff", P, anchor="e")
        else:
            c.create_text(5, h * 0.92, text="BLUE", anchor="w", fill=tone("#7fb0ff", P), font=self._f(cpx))
            c.create_text(w - 5, h * 0.92, text="RED", anchor="e", fill=tone("#ff8a9c", P), font=self._f(cpx))
            self._vy_outlined(c, mid, h * 0.92, f"{int(pct * 100)}%", cpx, tone("#e6d6ff", P), P)

    # ═════════════════════════════════════════════════════════════════
    # EGO STRIKER - dribble past three defenders; the shot goes in at the goal
    # ═════════════════════════════════════════════════════════════════
    def _runner(self, c, x, fy, u, P, shirt, hair, phase, fallen=False, aura=None):
        tone = self._vy_tone
        skin, shorts = tone("#f1c59a", P), tone("#12141c", P)
        if fallen:                                                      # a beaten defender on the turf
            c.create_line(x - 7 * u, fy - 2 * u, x + 2 * u, fy - 2.5 * u, fill=tone(shirt, P), width=max(3, 4 * u), capstyle="round")
            c.create_line(x + 2 * u, fy - 2.5 * u, x + 8 * u, fy - 1 * u, fill=skin, width=max(2, 2 * u), capstyle="round")
            c.create_oval(x - 12 * u, fy - 5.5 * u, x - 6 * u, fy + 0.5 * u, fill=skin, outline="")
            c.create_arc(x - 12 * u, fy - 5.5 * u, x - 6 * u, fy + 0.5 * u, start=70, extent=180, style="chord", fill=tone(hair, P), outline="")
            return
        sw = math.sin(phase)
        hip = (x, fy - 11 * u)
        sh = (x + 2.2 * u, fy - 20 * u)
        if aura:
            for k in range(3):
                rr = (13 + k * 3.5 + math.sin(phase * 0.7 + k) * 1.2) * u
                c.create_oval(x - rr * 0.7, fy - 13 * u - rr, x + rr * 0.7, fy - 13 * u + rr, outline=tone(aura, P), width=1)
        for s in (-1, 1):                                               # legs
            foot = (x + s * sw * 6.5 * u, fy - max(0.0, s * math.cos(phase)) * 3.5 * u)
            knee = ((hip[0] + foot[0]) / 2 + 2.2 * u, (hip[1] + foot[1]) / 2)
            c.create_line(*hip, *knee, *foot, fill=skin, width=max(2, 2.4 * u), capstyle="round", joinstyle="round")
            c.create_line(foot[0] - 0.5 * u, foot[1], foot[0] + 2.4 * u, foot[1], fill=tone("#f4f4f4", P), width=max(2, 1.8 * u))
        c.create_line(*sh, sh[0] - sw * 5 * u, sh[1] + 7 * u, fill=skin, width=max(1.5, 1.8 * u), capstyle="round")
        c.create_line(*hip, *sh, fill=tone(shirt, P), width=max(4, 5.6 * u), capstyle="round")
        c.create_oval(hip[0] - 2.8 * u, hip[1] - 1.5 * u, hip[0] + 2.8 * u, hip[1] + 2.5 * u, fill=shorts, outline="")
        c.create_line(*sh, sh[0] + sw * 5 * u, sh[1] + 7 * u, fill=skin, width=max(1.5, 1.8 * u), capstyle="round")
        hx, hy, hr = sh[0] + 1.0 * u, sh[1] - 4.6 * u, 3.4 * u
        c.create_oval(hx - hr, hy - hr, hx + hr, hy + hr, fill=skin, outline="")
        c.create_polygon(hx - hr * 1.5, hy - hr * 0.1, hx - hr * 0.9, hy - hr * 1.1, hx - hr * 0.2, hy - hr * 1.55,
                         hx + hr * 0.4, hy - hr * 1.0, hx + hr * 1.15, hy - hr * 0.35, hx, hy - hr * 0.45,
                         fill=tone(hair, P), outline="")

    def _soccer_ball(self, c, x, y, r, spin, P):
        tone = self._vy_tone
        c.create_oval(x - r, y - r, x + r, y + r, fill=tone("#f8f8f8", P), outline=tone("#20232c", P))
        c.create_oval(x - r * 0.32, y - r * 0.32, x + r * 0.32, y + r * 0.32, fill=tone("#20232c", P), outline="")
        for k in range(4):
            px_, py_ = polar(x, y, r * 0.72, spin + k * 90)
            c.create_oval(px_ - r * 0.17, py_ - r * 0.17, px_ + r * 0.17, py_ + r * 0.17, fill=tone("#20232c", P), outline="")

    def _draw_striker(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        strip = max(17, int(h * 0.28))
        fy = h * 0.90
        u = (fy - strip) / 31.0
        c.create_rectangle(0, strip, w, h, fill=tone("#0c1530", P, 0.5), outline="")
        for i in range(24):                                             # stadium lights
            x = (i + 0.5) * w / 24
            c.create_oval(x - 1, strip + 4 + (i % 3) * 3, x + 1, strip + 6 + (i % 3) * 3,
                          fill=lerp_color(tone("#0c1530", P), "#9fd0ff", 0.25 + 0.4 * ((i * 7 + int(t * 2)) % 5) / 4), outline="")
        turf_top = fy - 9 * u
        n = 9
        for i in range(n):
            c.create_rectangle(w * i / n, turf_top, w * (i + 1) / n + 1, h,
                               fill=tone("#2e9447" if i % 2 else "#27813d", P, 0.55), outline="")
        c.create_line(0, turf_top, w, turf_top, fill=tone("#dff5e3", P, 0.5))
        # goal
        gx, gy, bulge = w * 0.885, fy - 21 * u, (4 * u if met else 0)
        for k in range(1, 5):
            yy = gy + (fy - gy) * k / 5
            c.create_line(gx, yy, w - 3 + bulge * math.sin(k / 5 * math.pi), yy, fill=tone("#b9c4d6", P, 0.5))
        for k in range(1, 4):
            xx = gx + (w - 3 - gx) * k / 4
            c.create_line(xx, gy, xx + bulge * 0.5, fy, fill=tone("#b9c4d6", P, 0.5))
        c.create_line(gx, fy, gx, gy, w - 3, gy, w - 3, fy, fill=tone("#ffffff", P), width=2)
        # striker and defenders
        x_start, x_end = w * 0.07, w * 0.69
        sx = x_start + (x_end - x_start) * pct
        beaten = 0
        for i, frac in enumerate((0.26, 0.54, 0.82)):
            dx = x_start + (x_end - x_start) * frac + 9 * u
            down = met or sx > dx - 5 * u
            beaten += 1 if down else 0
            self._runner(c, dx, fy, u * 0.92, P, "#c23b4b", "#3a2312",
                         t * 3 + i * 2 if not down else 0, fallen=down)
        phase = t * 9 if (run and not met) else (math.pi / 2 if met else 0.6)
        jump = abs(math.sin(now * 5)) * 4 * u if met else 0.0
        self._runner(c, sx, fy - jump, u, P, "#2f6fe0", "#141821", phase,
                     aura="#5ee6ff" if (met or (run and pct > 0.75)) else None)
        br = max(2.4, 3.0 * u)
        if met:
            bx, by = w * 0.945, fy - 10 * u
        else:
            kick = abs(math.sin(t * 4.5)) if run else 0.2
            bx, by = sx + (8 + 4 * kick) * u, fy - br - kick * 2.5 * u
        self._soccer_ball(c, bx, by, br, t * 300, P)
        # scoreboard strip
        c.create_rectangle(0, 0, w, strip, fill=lerp_color(P["bg"], "#000000", 0.25), outline="")
        px = self._fit(S["text"], w * 0.46, strip * 0.84)
        self._text(c, 4, strip / 2, S["text"], px, P["fg"], P, anchor="w")
        if met:
            fl = "#ffd700" if int(now * 3) % 2 == 0 else "#fff3b0"
            c.create_text(w - 6, strip / 2, text="GOAL!!", fill=fl, font=self._f(max(8, strip * 0.64)), anchor="e")
        else:
            lab = f"BEATEN {beaten}/3  ·  {int(pct * 100)}%"
            c.create_text(w - 5, strip / 2, text=lab, anchor="e", fill=P["bar"] if run else P["muted"],
                          font=self._f(self._fit(lab, w * 0.48, strip * 0.50, bold=False), False))

    # ═════════════════════════════════════════════════════════════════
    # SYSTEM QUEST - a hunter status window: rank climbs from E to S
    # ═════════════════════════════════════════════════════════════════
    def _draw_quest(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        edge = tone("#ffd24a" if met else "#4fc3ff", P)
        panel = tone("#0a1830", P, 0.5)
        c.create_rectangle(1, 1, w - 2, h - 2, fill=panel, outline=lerp_color(panel, edge, 0.45))
        for yy in range(4, int(h) - 3, 4):                              # scan lines
            c.create_line(3, yy, w - 3, yy, fill=lerp_color(panel, edge, 0.07))
        sweep = (t * 22) % (h + 12) - 6
        if 2 < sweep < h - 3:
            c.create_line(3, sweep, w - 3, sweep, fill=lerp_color(panel, edge, 0.35))
        L = min(14.0, w * 0.09)
        for xa, ya, sx, sy in ((1, 1, 1, 1), (w - 2, 1, -1, 1), (1, h - 2, 1, -1), (w - 2, h - 2, -1, -1)):
            c.create_line(xa + sx * L, ya, xa, ya, xa, ya + sy * L, fill=edge, width=2)
        for i in range(int(3 + pct * 11)):                              # shadows rise as the hunter levels up
            ph = (t * (0.13 + 0.02 * (i % 4)) + i * 0.173) % 1.0
            x = 8 + (i * 47.3) % max(1.0, w - 16)
            y = h - 4 - ph * (h * 0.8)
            c.create_polygon(star4(x, y, 1.4 + 1.6 * (1 - ph)), fill=lerp_color(tone("#9a6bff", P), panel, ph), outline="")
        head = h * 0.20
        title = "QUEST COMPLETE" if met else "! DAILY QUEST"
        tpx = self._fit(title, w * 0.62, head * 0.70)
        c.create_text(8, head * 0.72, text=title, anchor="w", fill=edge, font=self._f(tpx))
        rank = "S" if met else "EDCBA"[min(4, int(pct * 5))]
        bx, by, br = w - h * 0.27, h * 0.40, h * 0.22
        pts = []
        for k in range(6):
            pts += list(polar(bx, by, br * (1 + (0.07 * math.sin(now * 5) if met else 0)), k * 60 + (t * 12 if met else 0)))
        c.create_polygon(*pts, fill=lerp_color(panel, edge, 0.22), outline=edge, width=2)
        self._vy_outlined(c, bx, by, rank, max(9, int(br * 1.25)), "#ffffff" if run or met else P["muted"], P)
        avail = w - h * 0.58 - 10
        px = self._fit(S["text"], avail, h * 0.30)
        self._vy_outlined(c, 8, h * 0.45, S["text"], px, "#eaf7ff" if run or met else P["muted"], P, anchor="w")
        ex0, ex1, ey, eh = 8, w - 8, h * 0.66, max(4.0, h * 0.10)
        c.create_rectangle(ex0, ey, ex1, ey + eh, fill=tone("#050b18", P), outline=lerp_color(panel, edge, 0.6))
        if pct > 0:
            xf = ex0 + (ex1 - ex0) * pct
            c.create_rectangle(ex0 + 1, ey + 1, max(ex0 + 1, xf - 1), ey + eh - 1, fill=edge, outline="")
            if run and not met:
                gx = ex0 + ((t * 40) % max(1.0, xf - ex0))
                c.create_line(gx, ey + 1, gx - 3, ey + eh - 1, fill="#ffffff", width=2)
        for k in range(1, 10):
            x = ex0 + (ex1 - ex0) * k / 10
            c.create_line(x, ey + 1, x, ey + eh - 1, fill=panel)
        sub = self._caption_text(S)
        exp = f"EXP {int(pct * 100)}%"
        if sub.startswith(f"{int(pct * 100)}%"):
            exp, sub = "EXP", sub
        cap = "LEVEL UP!  ·  rank S" if met else (f"{exp} {sub}" if exp == "EXP" else f"{exp}  ·  {sub}")
        cpx = self._fit(cap, w - 16, h * 0.125, bold=False)
        c.create_text(w / 2, h * 0.88, text=cap, fill=tone("#bfe6ff", P, 0.5), font=self._f(cpx, False))

    # ═════════════════════════════════════════════════════════════════
    # RAINY BUS STOP - a round forest spirit waits; the night bus gets closer
    # ═════════════════════════════════════════════════════════════════
    def _draw_busstop(self, c, w, h, S, P):
        pct, t, now, run, met = S["pct"], S["t"], S["now"], P["running"], S["met"]
        tone = self._vy_tone
        ground = h * 0.86
        for i in range(6):
            c.create_rectangle(0, ground * i / 6, w, ground * (i + 1) / 6 + 1,
                               fill=lerp_color(tone("#0b1b2e", P, 0.5), tone("#1f4650", P, 0.5), i / 5), outline="")
        rng = random.Random(23)
        for i in range(12):                                             # dark tree line
            x = i * w / 11 + rng.uniform(-6, 6)
            top = h * rng.uniform(0.30, 0.56)
            c.create_polygon(x - 12, ground, x, top, x + 12, ground, fill=tone("#0c2423", P, 0.5), outline="")
        c.create_rectangle(0, ground, w, h, fill=tone("#273238", P, 0.5), outline="")
        # the bus approaches from the right, headlights first
        bw, bh = w * 0.30, h * 0.34
        bx = w + 4 - (w + 4 - w * 0.55) * (1.0 if met else pct ** 1.6)
        by = ground - bh - 3 + (math.sin(t * 10) * 0.7 if run and not met else 0)
        if bx < w - 1:
            c.create_polygon(bx, by + bh * 0.62, bx - w * 0.16, by + bh * 0.30, bx - w * 0.16, by + bh * 1.05,
                             fill=lerp_color(tone("#1f4650", P), "#ffe9a0", 0.35), outline="", stipple="gray50")
            c.create_polygon(rrect_points(bx, by, bx + bw, by + bh, 9), smooth=True, fill=tone("#c9852f", P), outline=tone("#4a2f10", P))
            for k in range(3):
                x = bx + bw * (0.12 + 0.28 * k)
                c.create_rectangle(x, by + bh * 0.18, x + bw * 0.20, by + bh * 0.55, fill=tone("#ffe9a0", P), outline=tone("#4a2f10", P))
            c.create_oval(bx - 2, by + bh * 0.62, bx + 6, by + bh * 0.88, fill=tone("#fff6c8", P), outline="")
            for k in range(5):                                          # many little legs / wheels
                x = bx + bw * (0.10 + 0.19 * k)
                lift = math.sin(t * 9 + k * 1.4) * 1.6 if run and not met else 0
                c.create_oval(x - 3.5, ground - 6 + lift, x + 3.5, ground + 1 + lift, fill=tone("#5a3a16", P), outline="")
        # bus stop sign and lamp
        px_ = w * 0.085
        c.create_line(px_, ground, px_, h * 0.48, fill=tone("#8d9aa5", P), width=2)
        c.create_oval(px_ - 7, h * 0.40, px_ + 7, h * 0.40 + 14, fill=tone("#e8e2c8", P), outline=tone("#7a3b2e", P), width=2)
        c.create_line(px_ - 4, h * 0.40 + 7, px_ + 4, h * 0.40 + 7, fill=tone("#2b2b2b", P), width=2)
        # the spirit, holding an umbrella
        cx = w * 0.30
        R = h * 0.20
        breathe = math.sin(t * 2.0) * 0.8
        body, belly = tone("#7d8a8f", P), tone("#e6e0cc", P)
        top = ground - R * 2.35 - breathe
        for s in (-1, 1):
            c.create_polygon(cx + s * R * 0.62, top + R * 0.55, cx + s * R * 0.50, top - R * 0.38,
                             cx + s * R * 0.18, top + R * 0.30, fill=body, outline="", smooth=False)
        c.create_oval(cx - R, top, cx + R, ground + 1, fill=body, outline="")
        c.create_oval(cx - R * 0.72, top + R * 1.00, cx + R * 0.72, ground, fill=belly, outline="")
        for k, dx in enumerate((-0.32, 0.0, 0.32)):
            yy = top + R * (1.25 + 0.04 * (k % 2))
            c.create_line(cx + R * (dx - 0.11), yy + 3, cx + R * dx, yy, cx + R * (dx + 0.11), yy + 3, fill=body, width=max(1, R * 0.09))
        blink = (now % 4.3) < 0.14
        for s in (-1, 1):
            ex, ey = cx + s * R * 0.40, top + R * 0.52
            if blink:
                c.create_line(ex - R * 0.13, ey, ex + R * 0.13, ey, fill=tone("#101418", P), width=1)
            else:
                c.create_oval(ex - R * 0.15, ey - R * 0.15, ex + R * 0.15, ey + R * 0.15, fill="#ffffff", outline="")
                c.create_oval(ex - R * 0.06, ey - R * 0.06, ex + R * 0.08, ey + R * 0.08, fill=tone("#101418", P), outline="")
            for k in range(3):                                          # whiskers
                c.create_line(cx + s * R * 0.55, top + R * (0.68 + k * 0.10), cx + s * R * 1.18, top + R * (0.56 + k * 0.18),
                              fill=tone("#dfe6e8", P, 0.5))
        if met:                                                         # a huge grin when the bus arrives
            c.create_arc(cx - R * 0.55, top + R * 0.35, cx + R * 0.55, top + R * 0.98, start=200, extent=140,
                         style="chord", fill="#ffffff", outline=tone("#101418", P))
        else:
            c.create_oval(cx - R * 0.09, top + R * 0.62, cx + R * 0.09, top + R * 0.74, fill=tone("#101418", P), outline="")
        uy = top - R * 0.62
        c.create_line(cx + R * 0.78, ground - R * 0.9, cx + R * 0.30, uy, fill=tone("#c9b28a", P), width=2)
        c.create_arc(cx - R * 0.95, uy - R * 0.55, cx + R * 1.55, uy + R * 0.75, start=0, extent=180, style="chord",
                     fill=tone("#b3342f", P), outline=tone("#5c1712", P))
        c.create_oval(cx + R * 0.72, ground - R * 1.04, cx + R * 1.00, ground - R * 0.76, fill=body, outline="")
        # rain and ripples
        drop = lerp_color(tone("#1f4650", P), "#bfe4ff", 0.55)
        for i in range(30):
            x = (i * 37.7 + t * 9) % (w + 10) - 5
            y = (i * 23.9 + t * (95 + (i % 5) * 9)) % (ground + 8) - 8
            if cx - R * 0.95 < x < cx + R * 1.55 and y > uy - R * 0.4:     # kept dry under the umbrella
                continue
            c.create_line(x, y, x - 1.6, y + 6, fill=drop)
        for i in range(4):
            ph = (t * 0.9 + i * 0.27) % 1.0
            x = (i * 61.0 + 18) % w
            c.create_oval(x - ph * 7, ground + 4 - ph * 2, x + ph * 7, ground + 4 + ph * 2,
                          outline=lerp_color(drop, tone("#273238", P), ph))
        px = self._fit(S["text"], w * 0.50, h * 0.30)
        self._vy_outlined(c, w - 6, h * 0.19, S["text"], px, P["fg"], P, anchor="e")
        cap = "The bus is here!" if met else self._caption_text(S)
        cpx = self._fit(cap, w * 0.50, max(8, px * 0.55), bold=False)
        self._vy_outlined(c, w - 6, h * 0.19 + px * 0.82, cap, cpx, "#ffffff" if run or met else P["muted"], P,
                          anchor="e", bold=False)


ANIME_STYLES = {
    "sakura":   {"name": "Sakura Bloom",   "icon": "🌸"},
    "magic":    {"name": "Magic Circle",   "icon": "🔮"},
    "tomoe":    {"name": "Tomoe Eye",      "icon": "👁"},
    "gears":    {"name": "Clockwork",      "icon": "⚙"},
    "moon":     {"name": "Moonlit Night",  "icon": "🌙"},
    "aura":     {"name": "Power Aura",     "icon": "🔥"},
    "mecha":    {"name": "Mecha Sync",     "icon": "🤖"},
    "kawaii":   {"name": "Neko Blob",      "icon": "🐱"},
    "torii":    {"name": "Torii Dawn",     "icon": "⛩"},
    "lantern":  {"name": "Lantern Fest",   "icon": "🏮"},
    "slash":    {"name": "Blade Slash",    "icon": "⚔"},
    "kanji":    {"name": "Kanji Hanko",    "icon": "印"},
}
ANIME_DIMS = {
    "sakura": (172, 66), "magic": (172, 66), "tomoe": (172, 66), "gears": (172, 66),
    "moon": (172, 60), "aura": (170, 46), "mecha": (172, 60), "kawaii": (172, 66),
    "torii": (172, 66), "lantern": (170, 52), "slash": (170, 38), "kanji": (172, 52),
}
ANIME_STYLES.update(MORE_STYLES)
ANIME_DIMS.update(MORE_DIMS)
ANIME_STYLES.update(NEW_STYLES)
ANIME_DIMS.update(NEW_DIMS)
ANIME_STYLES.update(SAGA_STYLES)
ANIME_DIMS.update(SAGA_DIMS)
_STAR_RNG = random.Random(7)
STARS = [(_STAR_RNG.random(), _STAR_RNG.random(), _STAR_RNG.random() * 6.3) for _ in range(18)]


class AnimeClocksMixin(AnimeMoreMixin, AnimeExtraMixin, AnimeMatchMixin, AnimeSagaMixin):

    # ── shared helpers ──────────────────────────────────────────────────────
    def _icon_geom(self, w, h):
        d = min(h - 4, w * 0.5)
        R = d / 2
        return d, R, R + 4, h / 2

    def _outlined(self, c, x, y, text, px, fill, outline, anchor="center", bold=True):
        font = self._f(px, bold)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            c.create_text(x + dx, y + dy, text=text, fill=outline, font=font, anchor=anchor)
        c.create_text(x, y, text=text, fill=fill, font=font, anchor=anchor)

    def _cjk_family(self):
        fam = getattr(self, "_cjk_fam", None)
        if fam is None:
            have = set(tkfont.families())
            fam = next((f for f in ("Yu Mincho", "Yu Gothic UI", "Yu Gothic", "Meiryo UI", "Meiryo",
                                    "MS Mincho", "MS Gothic", "Noto Sans CJK JP") if f in have),
                       self.prefs.get("font", "Consolas"))
            self._cjk_fam = fam
        return fam

    # ── 1. Sakura Bloom ─────────────────────────────────────────────────────
    def _draw_sakura(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        d, R, cx, cy = self._icon_geom(w, h)
        pink = lerp_color(P["fg"], "#ffffff", 0.35)
        pink2 = lerp_color(P["fg2"], "#ffffff", 0.45)
        for i in range(6):                                           # drifting petals behind everything
            sp = 8 + (i * 5) % 7
            x = ((i * 53.7 + t * sp) % (w + 24)) - 12 + math.sin(t * 1.7 + i) * 4
            y = ((i * 31.1 + t * (7 + i % 3 * 3)) % (h + 14)) - 7
            c.create_polygon(petal_points(x, y, t * 40 + i * 50, 5, 3.4), smooth=True,
                             fill=lerp_color(P["bg"], pink, 0.35), outline="")
        spin = t * 6
        for i in range(5):                                           # 5 petals fill as the day fills
            f = clamp(pct * 5 - i)
            ang = -90 + i * 72 + spin
            L, W = R * 0.95, R * 0.66
            c.create_polygon(petal_points(cx, cy, ang, L, W), smooth=True, fill=P["ghost"], outline=P["dim"])
            if f > 0.02:
                c.create_polygon(petal_points(cx, cy, ang, L * (0.35 + 0.65 * f), W * (0.35 + 0.65 * f)), smooth=True,
                                 fill=lerp_color(pink2, pink, i / 4), outline=lerp_color(pink, "#ffffff", 0.5))
        gold = "#ffd700" if S["met"] else lerp_color(P["fg2"], "#ffe27a", 0.6)
        for i in range(6):
            x, y = polar(cx, cy, R * 0.2, i * 60 + spin * 2)
            c.create_line(cx, cy, x, y, fill=gold)
            c.create_oval(x - 1.3, y - 1.3, x + 1.3, y + 1.3, fill=gold, outline="")
        c.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=gold, outline="")
        self._side_text(c, d + 14, w, h, S, P)

    # ── 2. Magic Circle ─────────────────────────────────────────────────────
    def _rune(self, c, cx, cy, ra, rb, a, i, col):
        x0, y0 = polar(cx, cy, ra, a); x1, y1 = polar(cx, cy, rb, a)
        c.create_line(x0, y0, x1, y1, fill=col)
        v = (i * 5 + 2) % 4
        rm = ra + (rb - ra) * (0.35 + 0.15 * (i % 3))
        mx, my = polar(cx, cy, rm, a)
        if v in (0, 2):
            bx, by = polar(cx, cy, rb, a + 9); c.create_line(mx, my, bx, by, fill=col)
        if v in (1, 2):
            bx, by = polar(cx, cy, rb, a - 9); c.create_line(mx, my, bx, by, fill=col)
        if v == 3:
            c.create_oval(mx - 1.2, my - 1.2, mx + 1.2, my + 1.2, fill=col, outline="")

    def _draw_magic(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        d, R, cx, cy = self._icon_geom(w, h)
        col, col2 = P["fg"], P["fg2"]
        pulse = 0.5 + 0.5 * math.sin(t * 2.2)
        c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=lerp_color(P["bg"], col, 0.05 + 0.05 * pulse), outline="")
        self._arc_progress(c, cx, cy, R - 1.5, pct, P, max(2, R * 0.07))
        r2 = R * 0.82
        c.create_oval(cx - r2, cy - r2, cx + r2, cy + r2, outline=P["dim"])
        r2b = R * 0.60
        c.create_oval(cx - r2b, cy - r2b, cx + r2b, cy + r2b, outline=P["dim"])
        n = 14
        for i in range(n):
            self._rune(c, cx, cy, R * 0.63, R * 0.78, t * 9 + i * 360 / n, i, lerp_color(col, col2, i / n))
        for rot, colr, rad in ((-t * 16, col, R * 0.74), (-t * 16 + 60, col2, R * 0.74), (t * 22, col, R * 0.40)):
            pts = []
            for j in range(3):
                pts += list(polar(cx, cy, rad, rot + j * 120))
            c.create_polygon(pts, fill="", outline=colr, width=1.3)
        r3 = R * 0.30
        c.create_oval(cx - r3, cy - r3, cx + r3, cy + r3, outline=col2)
        mx, my = polar(cx, cy, r3, (S["shown"] % 60) * 6)
        c.create_oval(mx - 2, my - 2, mx + 2, my + 2, fill="#ffffff", outline="")
        sr = R * 0.10 * (1 + 0.3 * pulse)
        c.create_oval(cx - sr, cy - sr, cx + sr, cy + sr, fill=lerp_color(col2, "#ffffff", 0.6), outline="")
        if S["met"]:
            for k in range(8):
                x0, y0 = polar(cx, cy, R * 0.9, k * 45 + t * 40); x1, y1 = polar(cx, cy, R * 1.1, k * 45 + t * 40)
                c.create_line(x0, y0, x1, y1, fill="#ffd700", width=2)
        self._side_text(c, d + 14, w, h, S, P)

    # ── 3. Tomoe Eye ────────────────────────────────────────────────────────
    def _tomoe_shape(self, c, cx, cy, rr, rh, ang, col):
        hx, hy = polar(cx, cy, rr, ang)
        c.create_oval(hx - rh, hy - rh, hx + rh, hy + rh, fill=col, outline="")
        outer, inner = [], []
        for k in range(11):
            s = k / 10
            th = rh * 0.92 * (1 - s) ** 0.9
            a = ang - s * 80
            outer += list(polar(cx, cy, rr + th, a)); inner = list(polar(cx, cy, rr - th, a)) + inner
        c.create_polygon(outer + inner, fill=col, outline="", smooth=True)

    def _draw_tomoe(self, c, w, h, S, P):
        t, pct, now = S["t"], S["pct"], S["now"]
        d, R, cx, cy = self._icon_geom(w, h)
        iris = lerp_color(P["fg"], P["bg"], 0.30)
        ink = lerp_color(P["bg"], "#000000", 0.85)
        c.create_oval(cx - R - 1, cy - R - 1, cx + R + 1, cy + R + 1, fill=lerp_color(P["bg"], P["fg"], 0.10), outline="")
        c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=iris, outline=P["accent"], width=2)
        rr = R * 0.56
        c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=ink)
        pr = R * 0.17
        spin = t * 55
        if S["met"]:                                                 # pattern evolves at 100%
            for k in range(3):
                a = spin * 1.4 + k * 120
                pts = [polar(cx, cy, R * 0.82, a + s * 70) for s in (0, .25, .5, .75, 1)]
                pts += [polar(cx, cy, R * 0.26, a + 55 - s * 60) for s in (0, .33, .66, 1)]
                c.create_polygon([v for p in pts for v in p], smooth=True, fill=ink, outline="")
        else:
            n = 1 if pct < 0.34 else (2 if pct < 0.67 else 3)
            for k in range(n):
                self._tomoe_shape(c, cx, cy, rr, R * 0.15, spin + k * 360 / n, ink)
        c.create_oval(cx - pr, cy - pr, cx + pr, cy + pr, fill=ink, outline="")
        c.create_oval(cx - R * 0.42, cy - R * 0.62, cx - R * 0.2, cy - R * 0.4, fill=lerp_color(iris, "#ffffff", 0.75), outline="")
        ph = now % 6.5                                               # blink
        if ph < 0.22:
            cl = math.sin(math.pi * ph / 0.22)
            y = cy - R - 2 + cl * (R + 2)
            c.create_rectangle(cx - R - 3, cy - R - 3, cx + R + 3, y, fill=P["bg"], outline="")
            c.create_rectangle(cx - R - 3, 2 * cy - y, cx + R + 3, cy + R + 3, fill=P["bg"], outline="")
            c.create_line(cx - R, y, cx + R, y, fill=P["fg"], width=2)
            c.create_line(cx - R, 2 * cy - y, cx + R, 2 * cy - y, fill=P["fg"], width=2)
        self._side_text(c, d + 14, w, h, S, P)

    # ── 4. Clockwork gears ──────────────────────────────────────────────────
    def _draw_gears(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        d, R, cx, cy = self._icon_geom(w, h)
        u = R * 0.80
        m = u * 2 * 0.72 / 14                                        # tooth module
        specs = [(14, 0.0), (9, 0.0), (7, 0.0)]
        r1p = 14 * m / 2; r2p = 9 * m / 2; r3p = 7 * m / 2
        th12 = -35.0
        g1 = (cx, cy)
        g2 = (cx + math.cos(math.radians(th12)) * (r1p + r2p), cy + math.sin(math.radians(th12)) * (r1p + r2p))
        th23 = 60.0
        g3 = (g2[0] + math.cos(math.radians(th23)) * (r2p + r3p), g2[1] + math.sin(math.radians(th23)) * (r2p + r3p))
        rot1 = t * 38
        s1, s2, s3 = 360 / 14, 360 / 9, 360 / 7
        u1 = ((th12 - rot1) / s1) % 1.0
        rot2 = th12 + 180 - s2 * ((u1 + 0.5) % 1.0)
        u2 = ((th23 - rot2) / s2) % 1.0
        rot3 = th23 + 180 - s3 * ((u2 + 0.5) % 1.0)
        body = lerp_color(P["bg"], P["fg"], 0.22)
        for (gx, gy), teeth, rp, rot, col, lit in ((g1, 14, r1p, rot1, P["fg"], True), (g2, 9, r2p, rot2, P["fg2"], False),
                                                    (g3, 7, r3p, rot3, P["bar"], False)):
            c.create_polygon(gear_points(gx, gy, rp + m * 0.55, rp - m * 0.55, teeth, rot),
                             fill=body if lit else lerp_color(P["bg"], col, 0.2), outline=col)
            hub = rp * 0.55
            c.create_oval(gx - hub, gy - hub, gx + hub, gy + hub, fill=P["bg"], outline=col)
            for k in range(4):
                a = math.radians(rot + k * 90)
                c.create_line(gx, gy, gx + math.cos(a) * hub, gy + math.sin(a) * hub, fill=col)
        self._arc_progress(c, g1[0], g1[1], r1p * 0.42, pct, P, max(2, R * 0.08))
        if P["running"] and int(t * 3) % 2 == 0:                     # steam puff
            c.create_oval(g3[0] + 3, g3[1] - r3p - 4, g3[0] + 6, g3[1] - r3p - 1, fill=lerp_color(P["bg"], "#ffffff", 0.2), outline="")
        x_text = max(g2[0] + r2p + m, g3[0] + r3p + m) + 10
        self._side_text(c, x_text, w, h, S, P)

    # ── 5. Moonlit Night ────────────────────────────────────────────────────
    def _draw_moon(self, c, w, h, S, P):
        t, pct, now = S["t"], S["pct"], S["now"]
        d, R, cx, cy = self._icon_geom(w, h)
        for sx, sy, ph in STARS:
            x, y = sx * w, sy * h
            if x < d + 6 and (x - cx) ** 2 + (y - cy) ** 2 < (R * 1.1) ** 2:
                continue
            b = 0.25 + 0.55 * (0.5 + 0.5 * math.sin(now * 1.6 + ph))
            c.create_polygon(star4(x, y, 1.6 + b), fill=lerp_color(P["bg"], "#ffffff", b * 0.8), outline="")
        mr = R * 0.82
        for k, a in ((1.6, 0.05), (1.3, 0.10)):
            if pct > 0.2:
                c.create_oval(cx - mr * k, cy - mr * k, cx + mr * k, cy + mr * k, fill=lerp_color(P["bg"], P["fg"], a * pct), outline="")
        c.create_oval(cx - mr, cy - mr, cx + mr, cy + mr, fill=lerp_color(P["bg"], P["fg"], 0.12), outline=P["dim"])
        lit = lerp_color(P["fg"], "#ffffff", 0.72)
        if pct >= 0.985:
            c.create_oval(cx - mr, cy - mr, cx + mr, cy + mr, fill=lit, outline="")
        elif pct > 0.03:
            kf = math.cos(math.pi * pct)
            pts = []
            for i in range(0, 25):
                th = math.pi * i / 24
                pts += [cx + mr * math.sin(th), cy - mr * math.cos(th)]
            for i in range(24, -1, -1):
                th = math.pi * i / 24
                pts += [cx + kf * mr * math.sin(th), cy - mr * math.cos(th)]
            c.create_polygon(pts, fill=lit, outline="")
        if pct > 0.6:
            for dx, dy, r in ((0.25, -0.2, 0.16), (-0.1, 0.3, 0.11), (0.42, 0.25, 0.08)):
                x, y = cx + dx * mr, cy + dy * mr
                c.create_oval(x - mr * r, y - mr * r, x + mr * r, y + mr * r, fill=lerp_color(lit, P["bg"], 0.22), outline="")
        s = (now % 11.0) / 0.9                                       # shooting star
        if s < 1:
            hx, hy = w * 0.97 - s * w * 0.55, 3 + s * h * 0.55
            for k in range(6):
                tx, ty = hx + k * 7, hy - k * 3.8
                c.create_line(tx, ty, tx + 7, ty - 3.8, fill=lerp_color(P["bg"], "#ffffff", 0.9 - k * 0.14), width=max(1, 3 - k * 0.4))
        self._side_text(c, d + 14, w, h, S, P)

    # ── 6. Power Aura ───────────────────────────────────────────────────────
    def _draw_aura(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        yb = h * 0.80
        n = 34
        x0, x1 = w * 0.06, w * 0.94
        cols = (lerp_color(P["bg"], P["fg"], 0.30), lerp_color(P["bg"], P["fg2"], 0.52), lerp_color(P["bg"], lerp_color(P["fg"], "#ffffff", 0.5), 0.45))
        for layer in range(3):
            amp = h * 0.86 * (0.30 + 0.70 * pct) * (1 - 0.26 * layer)
            pts = [x0, yb]
            for i in range(n + 1):
                u = i / n
                win = math.sin(math.pi * u) ** 0.7
                tip = 0.35 + 0.65 * abs(math.sin(i * 0.95 + t * (7 + layer * 2) + layer * 2.1))
                pts += [x0 + (x1 - x0) * u, yb - amp * win * tip]
            pts += [x1, yb]
            c.create_polygon(pts, fill=cols[layer], outline="")
        if P["running"]:
            rng = random.Random(int(S["now"] * 14))
            for _ in range(5):
                y = rng.uniform(4, h * 0.7); ln = rng.uniform(6, 18)
                for sx, dr in ((x0 - 4, -1), (x1 + 4, 1)):
                    c.create_line(sx, y, sx + dr * ln, y, fill=lerp_color(P["bg"], P["fg"], rng.uniform(0.2, 0.5)))
        px = self._fit(S["text"], w * 0.66, h * 0.46)
        self._outlined(c, w / 2, h * 0.47, S["text"], px, "#ffffff" if not S["met"] else "#fff3b0", lerp_color(P["bg"], "#000000", 0.55))
        pl = power_level(S["el"], self._target())
        cap = "POWER OVER 9000!" if pl > 9000 else f"POWER {pl:,}"
        cpx = self._fit(cap, w * 0.8, 9, bold=True)
        if S["met"] and int(S["now"] * 8) % 2 == 0:
            c.create_text(w / 2, h - 7, text=cap, fill="#ffffff", font=self._f(cpx))
        else:
            c.create_text(w / 2, h - 7, text=cap, fill=P["bar"] if P["running"] else P["muted"], font=self._f(cpx))
        if S["met"] and int(S["now"] * 6) % 2 == 0:                  # lightning
            rng = random.Random(int(S["now"] * 6))
            for side in (0.08, 0.92):
                x, y = w * side, 2
                for _ in range(5):
                    nx, ny = x + rng.uniform(-8, 8), y + h / 5
                    c.create_line(x, y, nx, ny, fill="#ffe94d", width=2); x, y = nx, ny

    # ── 7. Mecha Sync ───────────────────────────────────────────────────────
    def _draw_mecha(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        d, R, cx, cy = self._icon_geom(w, h)
        hexr = R - 2
        verts = [polar(cx, cy, hexr, k * 60) for k in range(6)]
        for k in range(6):
            (xa, ya), (xb, yb) = verts[k], verts[(k + 1) % 6]
            c.create_line(xa, ya, xb, yb, fill=P["track"], width=4)
        total = pct * 6
        for k in range(6):
            f = clamp(total - k)
            if f <= 0:
                continue
            (xa, ya), (xb, yb) = verts[k], verts[(k + 1) % 6]
            col = lerp_color(P["bar"], P["bar2"], k / 5)
            c.create_line(xa, ya, xa + (xb - xa) * f, ya + (yb - ya) * f, fill=col, width=4)
        inner = [v for p in (polar(cx, cy, hexr * 0.68, k * 60 + t * 12) for k in range(6)) for v in p]
        c.create_polygon(inner, fill="", outline=P["dim"])
        px = self._fit(f"{int(pct * 100)}%", hexr * 1.1, R * 0.5)
        self._text(c, cx, cy + 3, f"{int(pct * 100)}%", px, P["fg"], P)
        c.create_text(cx, cy - R * 0.42, text="SYNC", fill=P["fg2"], font=self._f(max(7, R * 0.22)))
        x0 = d + 16
        avail = w - x0 - 4
        tpx = self._fit(S["text"], avail, h * 0.34)
        self._text(c, x0, h * 0.36, S["text"], tpx, P["fg"], P, anchor="w")
        blink = (int(S["now"] * 1.5) % 2 == 0) or not P["running"]
        state = "STANDBY" if not P["running"] else ("DONE" if S["met"] else "ACTIVE")
        c.create_oval(x0, h * 0.62 - 2.5, x0 + 5, h * 0.62 + 2.5, fill=(P["accent"] if blink else P["ghost"]), outline="")
        cap = f"RANK {rank_for(pct)} · {state}"
        cpx = self._fit(cap, avail - 12, max(7, h * 0.15), bold=False)
        c.create_text(x0 + 9, h * 0.62, text=cap, fill=P["bar"] if P["running"] else P["muted"],
                      font=self._f(cpx, False), anchor="w")
        sy0, sy1 = h - 6, h - 2                                      # scrolling hazard stripes
        off = (t * 14) % 10
        c.create_rectangle(x0, sy0, w - 4, sy1, fill=P["ghost"], outline="")
        xx = x0 - 10 + off
        while xx < w - 4:
            a, b = max(x0, xx), min(w - 4, xx + 5)
            if b > a:
                c.create_polygon(a, sy1, b, sy1, min(w - 4, b + 3), sy0, min(w - 4, a + 3), sy0, fill=P["accent"], outline="")
            xx += 10
        for (bx, by, sx, sy) in ((2, 2, 1, 1), (w - 2, 2, -1, 1), (2, h - 2, 1, -1), (w - 2, h - 2, -1, -1)):
            c.create_line(bx, by, bx + 7 * sx, by, fill=P["accent"]); c.create_line(bx, by, bx, by + 7 * sy, fill=P["accent"])

    # ── 8. Neko Blob ────────────────────────────────────────────────────────
    def _heart(self, c, x, y, s, col):
        c.create_oval(x - s, y - s * 0.9, x, y + s * 0.2, fill=col, outline="")
        c.create_oval(x, y - s * 0.9, x + s, y + s * 0.2, fill=col, outline="")
        c.create_polygon(x - s * 0.95, y - s * 0.15, x + s * 0.95, y - s * 0.15, x, y + s * 1.05, fill=col, outline="")

    def _draw_kawaii(self, c, w, h, S, P):
        t, pct, now = S["t"], S["pct"], S["now"]
        d, R, cx, cy0 = self._icon_geom(w, h)
        running = P["running"]
        ph = abs(math.sin(t * 3.2)) if running else 0.0
        cy = cy0 + R * 0.05 - ph * R * 0.22
        sx, sy = 1 + 0.10 * (1 - ph), 1 - 0.10 * (1 - ph)
        rx, ry = R * 0.86 * sx, R * 0.74 * sy
        gy = cy0 + R * 0.86
        c.create_oval(cx - rx * (0.7 + 0.3 * (1 - ph)), gy - 2, cx + rx * (0.7 + 0.3 * (1 - ph)), gy + 2,
                      fill=lerp_color(P["bg"], "#000000", 0.5), outline="")
        body = lerp_color(P["fg"], "#ffffff", 0.45) if running else lerp_color(P["fg"], P["bg"], 0.35)
        edge = lerp_color(body, "#000000", 0.35)
        for sgn in (-1, 1):                                          # cat ears
            ex = cx + sgn * rx * 0.62
            c.create_polygon(ex - sgn * rx * 0.34, cy - ry * 0.62, ex + sgn * rx * 0.16, cy - ry * 1.28,
                             ex + sgn * rx * 0.30, cy - ry * 0.55, fill=body, outline=edge)
            c.create_polygon(ex - sgn * rx * 0.20, cy - ry * 0.68, ex + sgn * rx * 0.12, cy - ry * 1.08,
                             ex + sgn * rx * 0.22, cy - ry * 0.62, fill=lerp_color(body, "#ff8fc0", 0.6), outline="")
        c.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, fill=body, outline=edge, width=1.5)
        c.create_oval(cx - rx * 0.62, cy - ry * 0.82, cx - rx * 0.2, cy - ry * 0.5, fill=lerp_color(body, "#ffffff", 0.7), outline="")
        ex_off, ey = rx * 0.42, cy - ry * 0.08
        ink = lerp_color(P["bg"], "#000000", 0.7)
        asleep = (not running)
        blink = (now % 4.3) < 0.14
        for sgn in (-1, 1):
            ex = cx + sgn * ex_off
            if asleep or blink:
                c.create_line(ex - 3.2, ey, ex + 3.2, ey, fill=ink, width=2, capstyle="round")
            elif S["met"]:                                           # ^ ^
                c.create_line(ex - 3.4, ey + 2, ex, ey - 2.4, ex + 3.4, ey + 2, fill=ink, width=2, capstyle="round")
            else:
                c.create_oval(ex - 2.8, ey - 3.6, ex + 2.8, ey + 3.6, fill=ink, outline="")
                c.create_oval(ex - 1.8, ey - 2.6, ex - 0.2, ey - 1.0, fill="#ffffff", outline="")
            bl = clamp(pct * 1.6)
            c.create_oval(ex - 4 + sgn * 1.5, ey + 4.2, ex + 4 + sgn * 1.5, ey + 7.2,
                          fill=lerp_color(body, "#ff6fa8", 0.25 + 0.55 * bl), outline="")
        my = cy + ry * 0.36
        if asleep:
            c.create_oval(cx - 1.5, my - 1, cx + 1.5, my + 2, fill=ink, outline="")
            for i, (dx, dy, s) in enumerate(((12, -8, 8), (20, -17, 10))):
                c.create_text(cx + rx * 0.4 + dx * 0.6, cy - ry * 0.5 + dy * 0.6 - (now * 6 + i * 4) % 6, text="z", fill=P["muted"],
                              font=self._f(s))
        elif S["met"] or pct >= 0.9:
            c.create_arc(cx - 4.5, my - 4, cx + 4.5, my + 5, start=180, extent=180, fill=ink, outline=ink, style="chord")
        elif pct >= 0.4:
            c.create_arc(cx - 3.5, my - 3.5, cx + 3.5, my + 3, start=200, extent=140, style="arc", outline=ink, width=2)
        else:
            c.create_arc(cx - 3, my - 2, cx, my + 2, start=180, extent=180, style="arc", outline=ink, width=1.5)
            c.create_arc(cx, my - 2, cx + 3, my + 2, start=180, extent=180, style="arc", outline=ink, width=1.5)
        if S["met"]:
            for i in range(3):
                u = ((t * 0.6 + i / 3) % 1.0)
                self._heart(c, cx - rx + i * rx, cy - ry * 1.2 - u * 14, 2.6 + i % 2, lerp_color("#ff5d8f", P["bg"], u ** 2))
        self._side_text(c, d + 14, w, h, S, P)

    # ── 9. Torii Dawn ───────────────────────────────────────────────────────
    def _draw_torii(self, c, w, h, S, P):
        t, pct, now = S["t"], S["pct"], S["now"]
        d, R, cx0, cy = self._icon_geom(w, h)
        aw = d * 1.12
        x0, y0, x1, y1 = 4, 3, 4 + aw, h - 3
        hor = y0 + (y1 - y0) * 0.66
        night_top = lerp_color(P["bg"], "#000000", 0.4)
        night_hor = lerp_color(P["bg"], P["fg2"], 0.30)
        day_top = lerp_color(P["bg"], P["fg2"], 0.55)
        day_hor = lerp_color(P["fg"], "#ffd9a0", 0.35)
        top_c, hor_c = lerp_color(night_top, day_top, pct), lerp_color(night_hor, day_hor, pct)
        bands = 10
        for i in range(bands):
            ya, yb = y0 + (hor - y0) * i / bands, y0 + (hor - y0) * (i + 1) / bands
            c.create_rectangle(x0, ya, x1, yb + 1, fill=lerp_color(top_c, hor_c, i / (bands - 1)), outline="")
        for sx, sy, ph in STARS[:10]:
            a = (1 - pct) * (0.4 + 0.5 * math.sin(now * 1.7 + ph))
            if a > 0.05:
                x, y = x0 + sx * aw, y0 + sy * (hor - y0) * 0.8
                c.create_oval(x - 0.8, y - 0.8, x + 0.8, y + 0.8, fill=lerp_color(top_c, "#ffffff", a), outline="")
        sun_r = R * 0.34
        sun_cx = x0 + aw * 0.5
        sun_y = (hor + sun_r * 0.9) + ((y0 + sun_r + 5) - (hor + sun_r * 0.9)) * ease_out(pct)
        sun = lerp_color(P["fg"], "#ffffff", 0.35 if not S["met"] else 0.1)
        for k, a in ((2.2, 0.10), (1.6, 0.20)):
            c.create_oval(sun_cx - sun_r * k, sun_y - sun_r * k, sun_cx + sun_r * k, sun_y + sun_r * k,
                          fill=lerp_color(hor_c, sun, a), outline="")
        c.create_oval(sun_cx - sun_r, sun_y - sun_r, sun_cx + sun_r, sun_y + sun_r, fill=sun, outline="")
        water = lerp_color(P["bg"], "#000000", 0.3)
        c.create_rectangle(x0, hor, x1, y1, fill=lerp_color(water, hor_c, 0.18), outline="")
        for i in range(5):                                           # shimmering reflection
            yy = hor + 3 + i * (y1 - hor - 4) / 5
            wd = (sun_r * (1.6 - i * 0.2)) * (0.6 + 0.4 * math.sin(t * 2.5 + i * 1.3))
            c.create_line(sun_cx - wd, yy, sun_cx + wd, yy, fill=lerp_color(water, sun, 0.5 - i * 0.08))
        sil = lerp_color(P["bg"], "#000000", 0.6)
        px1, px2 = x0 + aw * 0.34, x0 + aw * 0.66
        ty = y0 + (hor - y0) * 0.28
        pw = max(2.5, aw * 0.045)
        c.create_polygon(x0 + aw * 0.12, ty - 3, x1 - aw * 0.12, ty - 3, x1 - aw * 0.06, ty - 7, x0 + aw * 0.06, ty - 7,
                         x0 + aw * 0.12, ty - 3, fill=sil, outline="")                       # kasagi
        c.create_polygon(x0 + aw * 0.06, ty - 7, x1 - aw * 0.06, ty - 7, x1 - aw * 0.12, ty - 1, x0 + aw * 0.12, ty - 1, fill=sil, outline="")
        c.create_rectangle(x0 + aw * 0.20, ty + 5, x1 - aw * 0.20, ty + 5 + pw * 0.9, fill=sil, outline="")  # nuki
        for px in (px1, px2):
            c.create_polygon(px - pw / 2, ty, px + pw / 2, ty, px + pw / 2 + 1, hor + 2, px - pw / 2 - 1, hor + 2, fill=sil, outline="")
            c.create_line(px, hor + 2, px, y1 - 3, fill=lerp_color(water, sil, 0.5))
        c.create_rectangle(x0, y0, x1, y1, outline=P["dim"])
        self._side_text(c, x1 + 12, w, h, S, P)

    # ── 10. Lantern Festival ────────────────────────────────────────────────
    def _draw_lantern(self, c, w, h, S, P):
        t, pct = S["t"], S["pct"]
        n = max(1, min(10, int(math.ceil(self._target() / 3600.0))))
        px = self._fit(S["text"], w * 0.60, h * 0.40)
        self._text(c, w / 2, h * 0.27, S["text"], px, P["fg"], P)
        slot = (w - 12) / n
        bw = min(slot * 0.72, h * 0.30)
        bh = bw * 1.22
        base_y = h * 0.74
        warm = lerp_color(P["fg2"], "#ffb347", 0.35)
        for i in range(n):
            f = clamp(pct * n - i)
            x = 6 + slot * (i + 0.5)
            y = base_y + (math.sin(t * 1.4 + i * 0.8) * 2.2 if P["running"] else 0)
            flick = 0.85 + 0.15 * math.sin(t * 7 + i * 1.9)
            c.create_line(x, y - bh / 2 - 6, x, y - bh / 2, fill=P["dim"])
            if f > 0.02:
                g = f * flick
                c.create_oval(x - bw * 1.1, y - bh * 0.9, x + bw * 1.1, y + bh * 0.9, fill=lerp_color(P["bg"], warm, 0.12 * g), outline="")
                body = lerp_color(P["bg"], lerp_color(warm, P["fg"], i / max(1, n - 1)), 0.25 + 0.7 * g)
                oc = lerp_color(body, "#ffffff", 0.3)
            else:
                body, oc = P["ghost"], P["dim"]
            c.create_oval(x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2, fill=body, outline=oc)
            c.create_oval(x - bw * 0.18, y - bh / 2, x + bw * 0.18, y + bh / 2, outline=lerp_color(body, "#000000", 0.35))
            cap = lerp_color(P["bg"], "#000000", 0.5)
            c.create_rectangle(x - bw * 0.3, y - bh / 2 - 1.5, x + bw * 0.3, y - bh / 2 + 1, fill=cap, outline="")
            c.create_rectangle(x - bw * 0.3, y + bh / 2 - 1, x + bw * 0.3, y + bh / 2 + 1.5, fill=cap, outline="")
            c.create_line(x, y + bh / 2 + 1.5, x, y + bh / 2 + 5, fill=oc)
            if f > 0.3 and P["running"]:
                u = (t * 0.5 + i * 0.37) % 1.0
                ex = x + math.sin(t * 2 + i) * 3
                c.create_oval(ex - 0.9, y - bh / 2 - u * 12 - 2, ex + 0.9, y - bh / 2 - u * 12, fill=lerp_color(warm, P["bg"], u), outline="")

    # ── 11. Blade Slash ─────────────────────────────────────────────────────
    def _draw_slash(self, c, w, h, S, P):
        t, pct, now = S["t"], S["pct"], S["now"]
        xa, ya, xb, yb = 8, h - 5, w - 8, 5
        c.create_line(xa, ya, xb, yb, fill=P["track"], width=2)
        dx, dy = xb - xa, yb - ya
        ln = math.hypot(dx, dy)
        nx, ny = -dy / ln, dx / ln

        def blade(p0, p1, wid, col, steps=14):
            up, dn = [], []
            for i in range(steps + 1):
                s = i / steps
                x, y = xa + dx * (p0 + (p1 - p0) * s), ya + dy * (p0 + (p1 - p0) * s)
                wd = wid * (math.sin(math.pi * (0.1 + 0.9 * s)) ** 0.8)
                up.append((x + nx * wd, y + ny * wd)); dn.append((x - nx * wd, y - ny * wd))
            c.create_polygon([v for p in up + dn[::-1] for v in p], fill=col, outline="")

        if pct > 0.01:
            blade(0, pct, h * 0.30, lerp_color(P["bg"], P["fg"], 0.22))
            blade(0, pct, h * 0.17, lerp_color(P["fg"], P["fg2"], 0.4))
            blade(0, pct, h * 0.06, "#ffffff")
            if P["running"]:
                g = (t * 0.7) % 1.3 * pct
                if g < pct:
                    gx, gy = xa + dx * g, ya + dy * g
                    c.create_polygon(star4(gx, gy, 5), fill="#ffffff", outline="")
            tipx, tipy = xa + dx * pct, ya + dy * pct
            if P["running"]:
                for _ in range(6):
                    a = random.uniform(0, math.tau); ln2 = random.uniform(3, 10)
                    c.create_line(tipx, tipy, tipx + math.cos(a) * ln2, tipy + math.sin(a) * ln2,
                                  fill=random.choice(["#ffffff", P["fg"], P["fg2"]]))
        if S["met"] and int(now * 7) % 2 == 0:
            c.create_line(xa, yb, xb, ya, fill="#ffd700", width=3)
            c.create_line(xa, yb, xb, ya, fill="#ffffff", width=1)
        px = self._fit(S["text"], w * 0.62, h * 0.66)
        self._outlined(c, w / 2, h / 2, S["text"], px, "#ffffff" if P["running"] else P["fg"], lerp_color(P["bg"], "#000000", 0.6))

    # ── 12. Kanji Hanko ─────────────────────────────────────────────────────
    def _draw_kanji(self, c, w, h, S, P):
        t, now = S["t"], S["now"]
        st = self._anim_state.setdefault("kanji", {"m": -1, "t0": -9.0})
        if st["m"] != S["m"]:
            st["m"], st["t0"] = S["m"], now
        bounce = clamp((now - st["t0"]) / 0.35)
        sc = 1 + 0.25 * math.sin(math.pi * bounce) if bounce < 1 else 1.0
        d = min(h * 0.80, w * 0.27)
        sx, sy = d / 2 + 6, h / 2
        half = d / 2 * sc
        red = "#d62839" if P["running"] else lerp_color(P["muted"], P["bg"], 0.3)
        c.create_polygon(rrect_points(sx - half, sy - half, sx + half, sy + half, 4), smooth=True, fill=red, outline=lerp_color(red, "#ffffff", 0.35))
        c.create_polygon(rrect_points(sx - half + 3, sy - half + 3, sx + half - 3, sy + half - 3, 3), smooth=True, fill="", outline=lerp_color(red, "#ffffff", 0.55))
        fam = self._cjk_family()
        gl = "終" if S["met"] else "時"
        c.create_text(sx, sy, text=gl, fill="#fff5f5", font=(fam, -int(d * 0.62 * sc), "bold"), angle=-6)
        x0 = d + 22
        avail = w - x0 - 4
        if S["waiting"]:
            txt = "休み" if S.get("off") else "待機"
        else:
            hh, mm = S["h"], S["m"]
            txt = (("+" if S["over"] else "") + (f"{kanji_num(hh)}時" if hh else "") + f"{kanji_num(mm)}分")
        px = self._fit_exact(txt, avail, h * 0.46, family=fam)
        font = (fam, -px, "bold")
        if P["glowing"]:
            for ddx, ddy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                c.create_text(x0 + ddx, h * 0.38 + ddy, text=txt, fill=lerp_color(P["bg"], P["fg"], 0.30), font=font, anchor="w")
        c.create_text(x0, h * 0.38, text=txt, fill=P["fg"], font=font, anchor="w")
        sub = S["clock"]
        full = sub + f" · {int(S['pct'] * 100)}%"
        spx = self._fit(full, avail, h * 0.24, bold=False)
        c.create_text(x0, h * 0.74, text=full, fill=P["bar"] if P["running"] else P["muted"],
                      font=self._f(spx, False), anchor="w")
        c.create_line(x0, h * 0.60, w - 6, h * 0.60, fill=P["dim"])


# ────────────────────────────────────────────────────────────────────────────
#  PART 5b · DAILY LOGBOOK ENGINE + ONE PIECE VOYAGE DATA
#
#  Turns the raw per-day entries of logs/session_data.json (and the monthly archives)
#  into something readable: logon time, every lock period, day end, WORK SCREEN TIME.
#  Pure Python apart from one ctypes call for the real Windows logon time.
#    logs/daily_log.txt   plain-text report, newest day first (always written)
#    logs/daily_log.xlsx  Excel workbook: Daily Log, Lock Log, Weekly, Monthly
#                         (needs openpyxl; a .csv is written instead without it)
# ────────────────────────────────────────────────────────────────────────────

TS_FMT = "%Y-%m-%d %H:%M:%S IST"
MIN_AWAY_S = 30            # lock blips shorter than this are hidden from reports

KIND_LABEL = {
    "lock": "Locked", "sleep": "Sleep", "logoff": "Signed out",
    "off": "PC off", "paused": "Paused", "away": "Away",
}
LOCKISH = ("lock", "sleep", "logoff", "away")     # counted as "locked / away"

# why-codes of the old (v5) segment log -> away kind of the gap that follows
_LEGACY_KIND = {
    "lock/logoff": "lock", "lock": "lock", "logoff": "logoff", "sleep": "sleep",
    "shutdown": "off", "manual_pause": "paused", "idle_auto_pause": "paused",
    "quit": "off", "app_quit": "off", "exit": "off", "recovered": "off", "power_loss_recovered": "off",
    # not a real gap: the work segment was just split here
    "month_archive": None, "midnight": None, "reset": None,
    "manual_entry_adjustment": None, "manual_entry_backfill": None,
}


# ── Time helpers ─────────────────────────────────────────────────────────────

def parse_ts(s):
    """'2026-11-24 09:00:06 IST' -> naive datetime (IST wall-clock), or None."""
    if not s:
        return None
    try:
        return datetime.strptime(s, TS_FMT)
    except (ValueError, TypeError):
        return None


def fmt_ts(dt):
    return dt.strftime(TS_FMT)


def dur_text(secs):
    """39m 7s / 1h 05m / 45s - compact and human."""
    secs = max(0, int(round(secs or 0)))
    h, r = divmod(secs, 3600)
    m, s = divmod(r, 60)
    if h:
        return f"{h}h {m:02d}m"
    if m:
        return f"{m}m {s:02d}s" if s else f"{m}m"
    return f"{s}s"


def clock(dt, day=None):
    """HH:MM:SS, with ' (+1d)' when dt falls on a later date than `day`."""
    if dt is None:
        return "-"
    out = dt.strftime("%H:%M:%S")
    if day is not None and dt.date() > day:
        out += f" (+{(dt.date() - day).days}d)"
    return out


def session_logon_time_ist():
    """Real Windows logon time of the current session (aware IST datetime) or None."""
    try:
        class WTSINFOW(ctypes.Structure):
            _fields_ = [
                ("State", ctypes.c_int), ("SessionId", wintypes.DWORD),
                ("IncomingBytes", wintypes.DWORD), ("OutgoingBytes", wintypes.DWORD),
                ("IncomingFrames", wintypes.DWORD), ("OutgoingFrames", wintypes.DWORD),
                ("IncomingCompressedBytes", wintypes.DWORD), ("OutgoingCompressedBytes", wintypes.DWORD),
                ("WinStationName", ctypes.c_wchar * 32), ("Domain", ctypes.c_wchar * 17),
                ("UserName", ctypes.c_wchar * 21),
                ("ConnectTime", ctypes.c_int64), ("DisconnectTime", ctypes.c_int64),
                ("LastInputTime", ctypes.c_int64), ("LogonTime", ctypes.c_int64),
                ("CurrentTime", ctypes.c_int64),
            ]
        wts = ctypes.windll.wtsapi32
        buf = ctypes.c_void_p()
        n = wintypes.DWORD()
        # 0xFFFFFFFF = WTS_CURRENT_SESSION, 24 = WTSSessionInfo
        if not wts.WTSQuerySessionInformationW(None, 0xFFFFFFFF, 24, ctypes.byref(buf), ctypes.byref(n)):
            return None
        try:
            info = ctypes.cast(buf, ctypes.POINTER(WTSINFOW)).contents
            ft = info.LogonTime
        finally:
            wts.WTSFreeMemory(buf)
        if not ft:
            return None
        utc = datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=ft // 10)
        return utc.astimezone(IST)
    except Exception:
        return None


# ── Deriving lock periods for days logged by the old version ─────────────────

def derive_away_from_segments(segs):
    """Old data has no lock log: infer it from the gaps between work segments."""
    out = []
    ordered = sorted((s for s in segs if parse_ts(s.get("from")) and parse_ts(s.get("to"))),
                     key=lambda s: parse_ts(s["from"]))
    for a, b in zip(ordered, ordered[1:]):
        t0, t1 = parse_ts(a["to"]), parse_ts(b["from"])
        gap = (t1 - t0).total_seconds()
        if gap < MIN_AWAY_S:
            continue
        kind = _LEGACY_KIND.get(a.get("why"), "away")
        if kind is None:
            continue
        out.append({"kind": kind, "from": fmt_ts(t0), "to": fmt_ts(t1),
                    "duration_s": round(gap, 1), "derived": True})
    return out


def away_from_events(entry):
    """v5.2 days keep lock_events / sleep_events (written on unlock / wake): turn them into away periods."""
    out = []
    for e in entry.get("lock_events") or []:
        if parse_ts(e.get("lock_start")) and parse_ts(e.get("lock_end")):
            rec = {"kind": "lock", "from": e["lock_start"], "to": e["lock_end"],
                   "duration_s": e.get("duration_s", 0), "ended_by": "unlock"}
            if e.get("counted"):
                rec["counted"] = True
            out.append(rec)
    for e in entry.get("sleep_events") or []:
        if parse_ts(e.get("sleep_start")) and parse_ts(e.get("sleep_end")):
            out.append({"kind": "sleep", "from": e["sleep_start"], "to": e["sleep_end"],
                        "duration_s": e.get("duration_s", 0), "ended_by": "wake"})
    return out


def legacy_away(entry):
    """Lock periods of a day that has no 'away' list: recorded events first, else inferred from gaps."""
    return away_from_events(entry) or derive_away_from_segments(
        [s for s in entry.get("segments", []) if isinstance(s, dict)])


# ── Per-day summary ──────────────────────────────────────────────────────────

def summarize_day(key, entry, target_s, live=False, now=None, live_elapsed=None):
    """
    Normalise one day entry into a flat dict used by every report.

    live=True  -> this is today's running entry (end of day is 'now', the open
                  lock period, if any, counts up to `now`).
    """
    try:
        date = datetime.strptime(key, "%Y-%m-%d")
    except ValueError:
        date = None
    now = now or datetime.now(IST).replace(tzinfo=None)
    segs = [s for s in entry.get("segments", []) if isinstance(s, dict)]
    seg_dt = sorted((parse_ts(s.get("from")), parse_ts(s.get("to"))) for s in segs
                    if parse_ts(s.get("from")) and parse_ts(s.get("to")))
    notes = []

    work_s = float(live_elapsed if live_elapsed is not None else entry.get("elapsed", 0.0) or 0.0)
    work_s += float(entry.get("carried_elapsed", 0) or 0)       # worked before an end-of-day reset

    # first login
    first = parse_ts(entry.get("first_login_ist"))
    first_src = entry.get("first_login_src", "")
    if first is None and seg_dt:
        first, first_src = seg_dt[0][0], "estimated: first work segment"

    # lock / away periods
    raw = entry.get("away")
    if raw is None:
        raw = away_from_events(entry)
        if not raw:
            raw = derive_away_from_segments(segs)
            if raw:
                notes.append("lock periods inferred from gaps (older data)")
    away = []
    for a in raw:
        t0, t1 = parse_ts(a.get("from")), parse_ts(a.get("to"))
        if t0 is None or t1 is None:
            continue
        away.append({"kind": a.get("kind", "away"), "from": t0, "to": t1,
                     "secs": max(0.0, (t1 - t0).total_seconds()), "open": False,
                     "ended_by": a.get("ended_by", ""), "counted": bool(a.get("counted"))})
    oa = entry.get("open_away")
    if live and oa and parse_ts(oa.get("from")):
        t0 = parse_ts(oa["from"])
        away.append({"kind": oa.get("kind", "lock"), "from": t0, "to": now,
                     "secs": max(0.0, (now - t0).total_seconds()), "open": True, "ended_by": "",
                     "counted": bool(oa.get("counted"))})
    away.sort(key=lambda a: a["from"])
    shown = [a for a in away if a["secs"] >= MIN_AWAY_S or a["open"]]

    locked_s = sum(a["secs"] for a in shown if a["kind"] in LOCKISH)
    off_s = sum(a["secs"] for a in shown if a["kind"] == "off")
    lock_list = [a for a in shown if a["kind"] in LOCKISH]

    # day end
    end, end_kind = None, "unknown"
    if live:
        if oa:
            end, end_kind = parse_ts(oa.get("from")), "locked"
        else:
            end, end_kind = now, "active"
    else:
        # the day ended at the LATEST of: PC shut down / last time it was in use
        off = parse_ts(entry.get("last_off_ist")) or parse_ts(entry.get("last_shutdown_ist"))
        active = parse_ts(entry.get("last_active_ist"))
        seg_end = max((t1 for _, t1 in seg_dt), default=None)
        if off and (active is None or off >= active):
            end, end_kind = off, ("power loss" if entry.get("ended_by") == "power_loss" else "shutdown")
        elif active:
            end, end_kind = active, "last active"
        elif seg_end:
            end, end_kind = seg_end, "last segment"
    if end is not None and first is not None and end < first:
        end = None

    reason = entry.get("reset_reason")
    if reason:
        notes.append(reason)
    rec = entry.get("recovered")
    if rec == "hud_killed":
        notes.append("HUD was stopped unexpectedly (PC stayed on)")
    elif rec:
        notes.append("recovered after unexpected power-off")
    if any(s.get("why") == "manual_entry_backfill" for s in segs):
        notes.append("arrival time set manually")

    span_s = (end - first).total_seconds() if (end and first) else 0.0
    return {
        "key": key, "date": date.date() if date else None,
        "weekday": date.strftime("%a") if date else "",
        "first_login": first, "first_login_src": first_src,
        "day_end": end, "day_end_kind": end_kind,
        "work_s": work_s, "target_s": target_s,
        "pct": (work_s / target_s) if target_s else 0.0,
        "met": work_s >= target_s, "remaining_s": max(0.0, target_s - work_s),
        "away": shown, "lock_list": lock_list,
        "locked_s": locked_s, "off_s": off_s, "lock_count": len(lock_list),
        "longest_lock_s": max((a["secs"] for a in lock_list), default=0.0),
        "span_s": max(0.0, span_s), "live": live, "notes": notes,
    }


def lock_periods_text(s, sep="\n"):
    parts = []
    for a in s["lock_list"]:
        end = "now" if a["open"] else clock(a["to"], s["date"])
        label = "" if a["kind"] == "lock" else f" {KIND_LABEL.get(a['kind'], a['kind']).lower()}"
        parts.append(f"{a['from'].strftime('%H:%M:%S')} - {end} ({dur_text(a['secs'])}){label}")
    return sep.join(parts)


def status_text(s):
    if s["live"]:
        return "In progress" if s["day_end_kind"] == "active" else "In progress (locked)"
    return "Target met" if s["met"] else "Missed"


def day_end_text(s):
    if s["live"]:
        if s["day_end_kind"] == "locked" and s["day_end"]:
            return f"locked since {s['day_end'].strftime('%H:%M:%S')}"
        return "still on"
    if s["day_end"] is None:
        return "-"
    return f"{clock(s['day_end'], s['date'])} ({s['day_end_kind']})"


# ── Loading everything ───────────────────────────────────────────────────────

_ARCHIVE_RE = re.compile(r"^[a-z]+-\d{4}\.json$")


def load_all_days(log_dir, live_data, session_name="session_data.json"):
    """Merge monthly archives with the live data (live wins). -> {date_key: entry}."""
    days = {}
    for f in sorted(Path(log_dir).glob("*.json")):
        if f.name == session_name or not _ARCHIVE_RE.match(f.name):
            continue
        try:
            arch = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        for k, v in arch.items():
            if isinstance(v, dict):
                days[k] = v
    for k, v in (live_data or {}).items():
        if isinstance(v, dict):
            days[k] = v
    return days


def build_summaries(days, target_s, today_key=None, now=None, live_elapsed=None):
    out = []
    for k in sorted(days, reverse=True):
        live = (k == today_key)
        s = summarize_day(k, days[k], target_s, live=live, now=now,
                          live_elapsed=live_elapsed if live else None)
        if s["date"] is None:
            continue
        # hide empty placeholder days (no work, no events)
        if not live and s["work_s"] < 1 and not s["first_login"] and not s["lock_list"]:
            continue
        out.append(s)
    return out


# ── Plain-text report ────────────────────────────────────────────────────────

_SRC_SHORT = {
    "windows logon": "", "app start": "(HUD start)", "unlock": "(first unlock)", "wake": "(woke up)",
    "set manually": "(manual)", "session continued past midnight": "(from previous day)",
    "estimated: first work segment": "(estimated)",
}


def format_day_text(s):
    """Compact multi-line report for one day (text log + the HUD's detail pane)."""
    d = s["date"]
    lines = [d.strftime("%a %d %b %Y") + ("   [today - in progress]" if s["live"] else "")]
    src = _SRC_SHORT.get(s["first_login_src"], f"({s['first_login_src']})" if s["first_login_src"] else "")
    lines.append(f"  Logged on : {clock(s['first_login'], d)} {src}".rstrip())
    if s["lock_list"]:
        lines.append(f"  Locked    : {s['lock_count']}x, {dur_text(s['locked_s'])} total")
        for a in s["lock_list"]:
            end = "now" if a["open"] else clock(a["to"], d)
            kind = KIND_LABEL.get(a["kind"], a["kind"]).lower()
            if a.get("counted"):
                kind += ", counted as work"
            lines.append(f"     {a['from'].strftime('%H:%M:%S')} -> {end}  ({dur_text(a['secs'])}, {kind})")
    else:
        lines.append("  Locked    : never")
    for a in (x for x in s["away"] if x["kind"] == "off"):
        lines.append(f"  PC off    : {a['from'].strftime('%H:%M:%S')} -> {clock(a['to'], d)}  ({dur_text(a['secs'])})")
    lines.append(f"  Day end   : {day_end_text(s)}")
    lines.append(f"  WORK TIME : {hms(s['work_s'])}  ({int(s['pct'] * 100)}% of {dur_text(s['target_s'])})")
    lines.append(f"              {status_text(s)}")
    for n in s["notes"]:
        lines.append(f"  note      : {n}")
    return "\n".join(lines)


def write_text_log(path, summaries, limit=90):
    head = ("SCREEN TIME HUD - DAILY LOG\n"
            "Work screen time = counted floor time (unlocked, awake, after the daily start hour).\n"
            f"Generated {datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S')} IST\n"
            + "=" * 66 + "\n\n")
    body = "\n\n".join(format_day_text(s) for s in summaries[:limit])
    _atomic_write_text(path, head + body + "\n")


# ── CSV / XLSX ───────────────────────────────────────────────────────────────

DAILY_HEADERS = ["Date", "Logged On", "Day Ended", "Work Screen Time", "% of Target", "Status",
                 "Remaining", "Locked / Away", "Locks", "Longest Lock", "Lock Periods", "Day Span", "Notes"]


def _row(s):
    return [f"{s['date'].isoformat()} ({s['weekday']})", clock(s["first_login"], s["date"]),
            day_end_text(s), s["work_s"], s["pct"], status_text(s), s["remaining_s"],
            s["locked_s"], s["lock_count"], s["longest_lock_s"], lock_periods_text(s),
            s["span_s"], "; ".join(s["notes"])]


def write_csv(path, summaries):
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(DAILY_HEADERS)
        for s in summaries:
            r = _row(s)
            r[3], r[4], r[6], r[7], r[9], r[11] = (hms(r[3]), f"{r[4]:.0%}", hms(r[6]),
                                                    hms(r[7]), hms(r[9]), hms(r[11]))
            r[10] = r[10].replace("\n", " | ")
            w.writerow(r)
    os.replace(tmp, path)


def _group(summaries, keyfn):
    groups = {}
    for s in summaries:
        if s["work_s"] >= 60:
            groups.setdefault(keyfn(s["date"]), []).append(s)
    return sorted(groups.items(), reverse=True)


def write_xlsx(path, summaries):
    """Raises ImportError (no openpyxl) or PermissionError (file open in Excel)."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    head_fill = PatternFill("solid", fgColor="1F2D44")
    head_font = Font(bold=True, color="FFFFFF")
    good = PatternFill("solid", fgColor="D9F2E0")
    bad = PatternFill("solid", fgColor="FBE0DC")
    live_fill = PatternFill("solid", fgColor="E3F0FF")
    thin = Side(style="thin", color="D0D7E2")
    border = Border(top=thin, bottom=thin, left=thin, right=thin)
    DUR = "[h]:mm:ss"

    def style_header(ws, ncols):
        for c in range(1, ncols + 1):
            cell = ws.cell(row=1, column=c)
            cell.fill, cell.font = head_fill, head_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.freeze_panes = "B2"
        ws.row_dimensions[1].height = 30

    def widths(ws, ws_widths):
        for i, wd in enumerate(ws_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = wd

    wb = Workbook()

    # ── Daily Log
    ws = wb.active
    ws.title = "Daily Log"
    ws.append(DAILY_HEADERS)
    style_header(ws, len(DAILY_HEADERS))
    for s in summaries:
        r = _row(s)
        for i in (3, 6, 7, 9, 11):                       # durations -> Excel day fractions
            r[i] = r[i] / 86400.0
        ws.append(r)
        row = ws.max_row
        for c in range(1, len(DAILY_HEADERS) + 1):
            cell = ws.cell(row=row, column=c)
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=(c in (3, 11, 13)))
        for c in (4, 7, 8, 10, 12):
            ws.cell(row=row, column=c).number_format = DUR
        ws.cell(row=row, column=5).number_format = "0%"
        ws.cell(row=row, column=4).font = Font(bold=True)
        ws.cell(row=row, column=6).fill = live_fill if s["live"] else (good if s["met"] else bad)
    widths(ws, [18, 12, 24, 17, 11, 20, 12, 14, 7, 13, 34, 12, 38])

    # ── Lock Log
    ws2 = wb.create_sheet("Lock Log")
    heads = ["Date", "Type", "From", "To", "Duration", "Ended By"]
    ws2.append(heads)
    style_header(ws2, len(heads))
    for s in summaries:
        for a in s["away"]:
            ws2.append([f"{s['date'].isoformat()} ({s['weekday']})", KIND_LABEL.get(a["kind"], a["kind"]),
                        a["from"].strftime("%H:%M:%S"), "now" if a["open"] else clock(a["to"], s["date"]),
                        a["secs"] / 86400.0, a["ended_by"]])
            ws2.cell(row=ws2.max_row, column=5).number_format = DUR
    widths(ws2, [18, 12, 12, 16, 12, 16])

    # ── Weekly / Monthly
    def summary_sheet(title, label, keyfn):
        w = wb.create_sheet(title)
        hs = [label, "Days Tracked", "Total Work Screen Time", "Days Target Met", "Avg Daily Work Time",
              "Avg Logged-On Time", "Avg Locked / Day"]
        w.append(hs)
        style_header(w, len(hs))
        for k, items in _group(summaries, keyfn):
            total = sum(i["work_s"] for i in items)
            logons = [i["first_login"].hour * 3600 + i["first_login"].minute * 60 + i["first_login"].second
                      for i in items if i["first_login"]]
            avg_logon = (sum(logons) / len(logons) / 86400.0) if logons else None
            w.append([k, len(items), total / 86400.0, f"{sum(1 for i in items if i['met'])}/{len(items)}",
                      total / len(items) / 86400.0, avg_logon,
                      sum(i["locked_s"] for i in items) / len(items) / 86400.0])
            r = w.max_row
            for c in (3, 5, 7):
                w.cell(row=r, column=c).number_format = DUR
            w.cell(row=r, column=6).number_format = "hh:mm"
        widths(w, [14, 13, 22, 16, 20, 18, 17])

    summary_sheet("Weekly Summary", "Week", lambda d: f"{d.isocalendar()[0]}-W{d.isocalendar()[1]:02d}")
    summary_sheet("Monthly Summary", "Month", lambda d: d.strftime("%Y-%m"))

    tmp = Path(str(path) + ".tmp")
    wb.save(tmp)
    try:
        os.replace(tmp, path)        # PermissionError here => the workbook is open in Excel
    except PermissionError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def _atomic_write_text(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def export_all(log_dir, live_data, target_s, today_key=None, now=None, live_elapsed=None):
    """Rebuild every daily-log file. Returns {'txt': status, 'xlsx': status, 'count': n}."""
    log_dir = Path(log_dir)
    days = load_all_days(log_dir, live_data)
    summaries = build_summaries(days, target_s, today_key, now, live_elapsed)
    res = {"count": len(summaries), "txt": "ok", "xlsx": "ok"}
    try:
        write_text_log(log_dir / "daily_log.txt", summaries)
    except Exception as e:
        res["txt"] = f"error: {e}"
    try:
        write_xlsx(log_dir / "daily_log.xlsx", summaries)
    except ImportError:
        res["xlsx"] = "openpyxl missing (wrote CSV instead)"
        try:
            write_csv(log_dir / "daily_log.csv", summaries)
        except Exception as e:
            res["xlsx"] += f"; csv error: {e}"
    except PermissionError:
        res["xlsx"] = "locked (close it in Excel; will retry)"
    except Exception as e:
        res["xlsx"] = f"error: {e}"
    return res


# Handy namespace: the HUD code calls  daily_log.parse_ts(...)  etc.
daily_log = types.SimpleNamespace(
    parse_ts=parse_ts, fmt_ts=fmt_ts, MIN_AWAY_S=MIN_AWAY_S, legacy_away=legacy_away,
    derive_away_from_segments=derive_away_from_segments, session_logon_time_ist=session_logon_time_ist,
    summarize_day=summarize_day, load_all_days=load_all_days, build_summaries=build_summaries,
    format_day_text=format_day_text, export_all=export_all, write_csv=write_csv,
)


# ── ONE PIECE VOYAGE DATA ───────────────────────────────────────────────────

def mix_multi(stops, t):
    """Sample a multi-stop gradient. stops = [(pos0, '#hex'), (pos1, '#hex'), ...] sorted by pos."""
    if t <= stops[0][0]:
        return stops[0][1]
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if t <= p1:
            return lerp_color(c0, c1, (t - p0) / max(1e-9, p1 - p0))
    return stops[-1][1]


# ── One Piece canon route (manga order of the Straw Hats' journey) ───────────
# (full name, short label for the tiny HUD text)

ROUTE = [
    ("Foosha Village",      "Foosha"),
    ("Shells Town",         "Shells Town"),
    ("Orange Town",         "Orange Town"),
    ("Syrup Village",       "Syrup Village"),
    ("Baratie",             "Baratie"),
    ("Cocoyasi Village",    "Cocoyasi"),
    ("Loguetown",           "Loguetown"),
    ("Reverse Mountain",    "Reverse Mtn"),
    ("Whisky Peak",         "Whisky Peak"),
    ("Little Garden",       "Little Garden"),
    ("Drum Island",         "Drum Island"),
    ("Alabasta",            "Alabasta"),
    ("Jaya",                "Jaya"),
    ("Skypiea",             "Skypiea"),
    ("Long Ring Long Land", "Long Ring"),
    ("Water 7",             "Water 7"),
    ("Enies Lobby",         "Enies Lobby"),
    ("Thriller Bark",       "Thriller Bark"),
    ("Sabaody Archipelago", "Sabaody"),
    ("Amazon Lily",         "Amazon Lily"),
    ("Impel Down",          "Impel Down"),
    ("Marineford",          "Marineford"),
    ("Fish-Man Island",     "Fish-Man Is."),
    ("Punk Hazard",         "Punk Hazard"),
    ("Dressrosa",           "Dressrosa"),
    ("Zou",                 "Zou"),
    ("Whole Cake Island",   "Whole Cake"),
    ("Wano Country",        "Wano"),
    ("Egghead",             "Egghead"),
    ("Elbaf",               "Elbaf"),
]
SUNNY_FROM = 17          # Thriller Bark: first island reached on the Thousand Sunny
VOYAGE_LEGS = (2, 4)     # destination is 2..4 islands past the start

_ISLAND_TINT = {         # land colour per island (default: lush green)
    "Alabasta": "#d8b46a", "Drum Island": "#e8f1f8", "Skypiea": "#f3f6fb",
    "Impel Down": "#4a4f5c", "Marineford": "#8d96a6", "Punk Hazard": "#b4553f",
    "Whole Cake Island": "#f0a0c0", "Wano Country": "#7ea46a", "Egghead": "#8fd0ff",
    "Fish-Man Island": "#4aa8c8", "Reverse Mountain": "#9a8f78", "Water 7": "#c8a878",
    "Enies Lobby": "#a89c8a", "Thriller Bark": "#5a4a6a", "Jaya": "#b89a5e",
    "Elbaf": "#5f8d4e", "Zou": "#7a9a4a",
}


def new_voyage(rng=None):
    """Random start island + destination further along the canon route."""
    rng = rng or random
    legs = rng.randint(*VOYAGE_LEGS)
    start = rng.randint(0, len(ROUTE) - 1 - legs)
    return {"start": start, "dest": start + legs}


def valid_voyage(v):
    try:
        s, d = int(v["start"]), int(v["dest"])
        return 0 <= s < d < len(ROUTE)
    except Exception:
        return False


def voyage_progress(v, pct):
    """Where is the ship?  -> dict(legs, leg, frac, here, nxt, arrived, ship)."""
    start, dest = int(v["start"]), int(v["dest"])
    legs = dest - start
    pct = max(0.0, min(1.0, pct))
    arrived = pct >= 0.999
    pos = pct * legs
    leg = min(int(pos), legs - 1)
    here = start + leg
    return {"legs": legs, "leg": leg, "frac": pos - leg, "here": here,
            "nxt": min(here + 1, dest), "arrived": arrived, "start": start, "dest": dest,
            "ship": "sunny" if here >= SUNNY_FROM else "merry"}


# ── Colour tables ─────────────────────────────────────────────────────────────

_SKY_TOP = [(0.00, "#27325e"), (0.10, "#ff8a5c"), (0.28, "#4aa3f0"), (0.62, "#3a86e0"),
            (0.86, "#ff7a55"), (1.00, "#2b2158")]
_SKY_BOT = [(0.00, "#ff9a76"), (0.10, "#ffd2a2"), (0.28, "#cfeaff"), (0.62, "#b4defa"),
            (0.86, "#ffc08a"), (1.00, "#ff6f61")]
_SUN_COL = [(0.00, "#ffb36b"), (0.30, "#ffe27a"), (0.70, "#ffe27a"), (1.00, "#ff7a50")]


# ────────────────────────────────────────────────────────────────────────────
#  PART 6 · APPLICATION
#
#  Config, storage, session watcher and the HUD itself.
# ────────────────────────────────────────────────────────────────────────────

# ── Policy & Timezone ───────────────────────────────────────────────────────
TARGET_SECONDS = TARGET = 8 * 3600 + 30 * 60   # default 8 h 30 m (changeable in HUD Studio)
IST_START_HOUR = IST_START = 9                 # no counting before 09:00 IST
IST_EOD_HOUR   = IST_EOD   = 18                # shutdown >= 18:00 resets next boot
IST            = timezone(timedelta(hours=5, minutes=30))
HEARTBEAT_S    = 30                            # crash-safe heartbeat cadence (seconds)
LOG_EXPORT_S   = 300                           # rebuild daily_log.* at least this often
MAX_EVENTS     = 600                           # cap of the per-day event trail

def _set_target(minutes):
    """Update the module-wide daily target (in minutes)."""
    global TARGET_SECONDS
    TARGET_SECONDS = max(1, min(int(minutes), 24 * 60)) * 60

# ── Paths ───────────────────────────────────────────────────────────────────
APP_NAME    = "ScreenTimeHUD"
APP_AUTHOR  = "SHM Tools"
APP_VERSION = "0.7.1"          # bumped by release.ps1; the release build also takes it from the git tag
UPDATE_REPO = "Saihar1sh/Screen-Time-Tracker"   # GitHub "owner/repo" that publishes the releases (env STHUD_REPO overrides)
FROZEN      = bool(getattr(sys, "frozen", False))       # True inside the PyInstaller .exe


def _data_home():
    """Where settings and logs live: next to the script when run from source, %APPDATA%\\ScreenTimeHUD when packaged
    (so the .exe can be replaced by an update without touching your data).  Env STHUD_HOME overrides (tests / portable)."""
    env = os.environ.get("STHUD_HOME")
    if env:
        return Path(env)
    if FROZEN:
        return Path(os.environ.get("APPDATA") or Path.home()) / APP_NAME
    return Path(__file__).parent


SCRIPT_DIR = _data_home()                       # (name kept: it is the data folder)
SCRIPT_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR    = SCRIPT_DIR / "logs"


def _migrate_legacy_data():
    """First run of the packaged app: adopt the data of an older copy that sits next to the .exe (or one level up)."""
    try:
        if not FROZEN or os.environ.get("STHUD_HOME"):
            return
        if (SCRIPT_DIR / "prefs.json").exists() or (LOG_DIR / "session_data.json").exists():
            return
        exe_dir = Path(sys.executable).resolve().parent
        for cand in (exe_dir, exe_dir.parent):
            if (cand / "logs" / "session_data.json").exists():
                shutil.copytree(cand / "logs", LOG_DIR, dirs_exist_ok=True)
                if (cand / "prefs.json").exists():
                    shutil.copy2(cand / "prefs.json", SCRIPT_DIR / "prefs.json")
                return
    except Exception:
        pass


_migrate_legacy_data()
LOG_DIR.mkdir(parents=True, exist_ok=True)

PREFS_FILE = SCRIPT_DIR / "prefs.json"
DATA_FILE  = LOG_DIR / "session_data.json"
ERROR_LOG  = LOG_DIR / "error.log"
SFX_DIR    = SCRIPT_DIR / "sfx"

# ── Preferences ─────────────────────────────────────────────────────────────
DEFAULT_PREFS = {
    # placement / size
    "position":       "top-right",
    "custom_x":       None,
    "custom_y":       None,
    "scale":          1.0,
    "opacity":        0.92,
    "shape":          "rect",        # window silhouette (see hud_window.SHAPE_DEFS)
    "monitor":        0,             # which screen the preset corners refer to (0 = primary)
    # look
    "theme":          "green",
    "clock_style":    "digital",
    "font":           "Consolas",
    "glow":           True,
    "texture":        "none",        # none | grid | scan | dots
    "rainbow":        False,
    "rainbow_speed":  0.08,
    "gradient_bar":   True,
    "border_width":   1,
    "border_pulse":   True,
    "custom_fg":      None,
    "custom_accent":  None,
    "custom_bg":      None,
    "custom_border":  None,
    "slider_color":   None,
    # content
    "show_slider":    True,
    "show_remaining": True,
    "show_percent":   True,
    "show_dot":       True,
    "hour_ticks":     True,
    "display_mode":   "elapsed",     # elapsed | remaining
    "time_format":    "hms",         # hms | hm | label
    # goal & fun
    "target_minutes": 510,
    "celebrate":      True,
    "sound":          False,
    # behaviour
    "idle_fade":      False,
    "idle_opacity":   0.30,
    # v5: VFX
    "ambient":        "sparkles",    # none | sparkles | sakura | snow | embers | bubbles | fireflies | matrix | focus
    "celebrate_style": "random",     # random | confetti | fireworks | sakura | burst
    "glitch":         True,
    "ripple":         True,
    "shake":          True,
    "toasts":         True,
    # v5: SFX
    "sfx":            True,
    "sfx_ui":         True,
    "sfx_pack":       "anime",       # anime | retro | soft | scifi
    "sfx_volume":     0.6,
    # v5: automation
    "hour_chime":     True,
    "almost_alert":   True,
    "break_minutes":  0,             # eye-rest reminder every N tracked minutes (0 = off)
    "auto_cycle_min": 0,             # auto-rotate clock style every N minutes (0 = off)
    # v5.2: days off & lock screen
    "auto_weekend":   False,         # treat every Sat/Sun as a weekend day off
    "count_lock_time": False,        # keep counting floor time while the PC is locked (Win+L)
    "auto_update":    True,          # check GitHub Releases and download new versions automatically
    "update_last_check": 0,          # (internal) epoch seconds of the last update check
    "legacy_startup_migrated": False,  # (internal) replaced the old Startup-folder shortcut once
    "popup_pos":      None,          # where you last dropped the Studio window (None = next to the HUD)
    "hq_last":        {},            # yesterday's Haikyuu match (so today's differs)
    "caption_mode":   "eta",         # line under the time: eta | of | left
    "style_cat":      "all",         # Studio > Clock: which category is listed
    "favs":           [],            # favourite clock styles (right-click a style, or the ☆ button)
    "cycle_favs_only": False,        # rotate / cycle only through the favourites
    "daily_style":    "off",         # new clock style every day: off | random | favs
    "anim_fps":       15,            # animation smoothness: 15 smooth | 10 balanced | 5 eco
}

BASE_W, BASE_H = 142, 50
MARGIN         = 12
SNAP_PX        = 14

# ── Themes (fg → fg2 forms the gradient used by rings, bars, flips, etc.) ───
THEMES = {
    "green":   {"name": "Cyber Emerald", "fg": "#00ff88", "fg2": "#00e5ff", "slider_color": "#00e5ff",
                "bg": "#0a0f0d", "border": "#1b2e24", "accent": "#00e676", "bar_track": "#14241c"},
    "blue":    {"name": "Neon Cyan",     "fg": "#00e5ff", "fg2": "#7c4dff", "slider_color": "#ffb703",
                "bg": "#060d17", "border": "#1b3552", "accent": "#00b0ff", "bar_track": "#0f2338"},
    "amber":   {"name": "Sunset Amber",  "fg": "#ffb703", "fg2": "#ff5e3a", "slider_color": "#00ff88",
                "bg": "#120d04", "border": "#38290f", "accent": "#fb8500", "bar_track": "#291c0a"},
    "purple":  {"name": "Violet Glow",   "fg": "#e056fd", "fg2": "#6c5ce7", "slider_color": "#00e5ff",
                "bg": "#100817", "border": "#351e4d", "accent": "#be2edd", "bar_track": "#251438"},
    "white":   {"name": "Minimal Slate", "fg": "#ffffff", "fg2": "#7dd3fc", "slider_color": "#38bdf8",
                "bg": "#0f172a", "border": "#334155", "accent": "#94a3b8", "bar_track": "#1e293b"},
    "crimson": {"name": "Crimson Dusk",  "fg": "#ff4d6d", "fg2": "#ff9e00", "slider_color": "#ffd166",
                "bg": "#140508", "border": "#42141e", "accent": "#ff0054", "bar_track": "#2b0d14"},
    "lime":    {"name": "Electric Lime", "fg": "#c6ff00", "fg2": "#00ff9d", "slider_color": "#00ff9d",
                "bg": "#0b0f02", "border": "#2f4205", "accent": "#aeea00", "bar_track": "#172106"},
    "magenta": {"name": "Hot Magenta",   "fg": "#ff00c8", "fg2": "#ff7a00", "slider_color": "#ff7a00",
                "bg": "#14000f", "border": "#4a0a3a", "accent": "#ff2bd6", "bar_track": "#2b0522"},
    "aurora":  {"name": "Aurora",        "fg": "#5cffb1", "fg2": "#b46bff", "slider_color": "#38d9ff",
                "bg": "#050b14", "border": "#12304a", "accent": "#5cffb1", "bar_track": "#0b1c2e"},
    "ocean":   {"name": "Deep Ocean",    "fg": "#4fc3ff", "fg2": "#00ffd5", "slider_color": "#00ffd5",
                "bg": "#02101c", "border": "#0b3552", "accent": "#00b8ff", "bar_track": "#062235"},
    "sunset":  {"name": "Miami Sunset",  "fg": "#ff9e3d", "fg2": "#ff2e93", "slider_color": "#ff2e93",
                "bg": "#170810", "border": "#4d1a2e", "accent": "#ff6a3d", "bar_track": "#2d1020"},
    "vapor":   {"name": "Vaporwave",     "fg": "#ff71ce", "fg2": "#01cdfe", "slider_color": "#05ffa1",
                "bg": "#12082a", "border": "#3a1f6b", "accent": "#b967ff", "bar_track": "#231150"},
    "tokyo":   {"name": "Neon Tokyo",    "fg": "#ff3860", "fg2": "#00f0ff", "slider_color": "#fff200",
                "bg": "#07070f", "border": "#2a1f4a", "accent": "#ff3860", "bar_track": "#14142a"},
    "lava":    {"name": "Molten Lava",   "fg": "#ff5a1f", "fg2": "#ffd400", "slider_color": "#ffd400",
                "bg": "#160604", "border": "#4a1a0a", "accent": "#ff3d00", "bar_track": "#2c0f08"},
    "mint":    {"name": "Ice Mint",      "fg": "#7dffe0", "fg2": "#9ad7ff", "slider_color": "#ffffff",
                "bg": "#061412", "border": "#134a42", "accent": "#3dffc8", "bar_track": "#0c2924"},
    "gold":    {"name": "Royal Gold",    "fg": "#ffd86b", "fg2": "#ff9d00", "slider_color": "#fff3b0",
                "bg": "#0f0b02", "border": "#4a3a0a", "accent": "#ffc400", "bar_track": "#231a05"},
    "matrix":  {"name": "Matrix",        "fg": "#39ff14", "fg2": "#0f9d0f", "slider_color": "#b6ff9e",
                "bg": "#000a00", "border": "#0a3a0a", "accent": "#00ff41", "bar_track": "#021a02"},
    "candy":   {"name": "Cotton Candy",  "fg": "#ff9ff3", "fg2": "#54a0ff", "slider_color": "#feca57",
                "bg": "#14102a", "border": "#3b3470", "accent": "#ff6bcb", "bar_track": "#231d4d"},
    # ── v5 anime themes ─────────────────────────────────────────────────────
    "sakura":  {"name": "Sakura Blossom", "fg": "#ff9ccf", "fg2": "#ffd1e6", "slider_color": "#ff6fb1",
                "bg": "#160a12", "border": "#4a2038", "accent": "#ff7fbf", "bar_track": "#2b1423"},
    "moonlit": {"name": "Midnight Moon",  "fg": "#dbe7ff", "fg2": "#8aa4ff", "slider_color": "#b8c9ff",
                "bg": "#070b1c", "border": "#1f2a5a", "accent": "#9db4ff", "bar_track": "#10173a"},
    "kitsune": {"name": "Kitsune Fire",   "fg": "#ff8a3d", "fg2": "#ff3d71", "slider_color": "#ffd166",
                "bg": "#130806", "border": "#4d1f12", "accent": "#ff6a2b", "bar_track": "#2a120c"},
    "mecha":   {"name": "Mecha Unit",     "fg": "#a66bff", "fg2": "#7dff6b", "slider_color": "#ff9d2e",
                "bg": "#0c0716", "border": "#32205a", "accent": "#ff9d2e", "bar_track": "#1b1130"},
    "spirit":  {"name": "Forest Spirit",  "fg": "#8dffb0", "fg2": "#e6ff9a", "slider_color": "#c6ffd8",
                "bg": "#04110a", "border": "#154a2c", "accent": "#5cff98", "bar_track": "#0a2415"},
    "samurai": {"name": "Samurai Ink",    "fg": "#f5f5f5", "fg2": "#e63946", "slider_color": "#e63946",
                "bg": "#0a0a0a", "border": "#3a1015", "accent": "#e63946", "bar_track": "#1c1c1c"},
    "idol":    {"name": "Cyber Idol",     "fg": "#35f2ff", "fg2": "#ff4fd8", "slider_color": "#fff25c",
                "bg": "#0a0720", "border": "#2f1a6b", "accent": "#ff4fd8", "bar_track": "#171046"},
    "starlit": {"name": "Starlight Magic", "fg": "#ffe27a", "fg2": "#c58bff", "slider_color": "#7be0ff",
                "bg": "#0d0a22", "border": "#3a2d73", "accent": "#ffd23d", "bar_track": "#1b1546"},
}
PAUSED_FG     = "#94a3b8"
TARGET_MET_FG = "#ffd700"
TARGET_MET_FG2 = "#ff9d00"
WAIT_TEXT     = "WAIT 9AM"

BAR_COLORS = [
    "#00ff88", "#00e5ff", "#38bdf8", "#7c4dff", "#e056fd", "#ff2a85",
    "#ff4d6d", "#ff6b6b", "#ff9e00", "#ffd400", "#c6ff00", "#ffffff",
]

FONTS = [
    "Consolas", "Cascadia Mono", "Bahnschrift", "Segoe UI",
    "Impact", "Lucida Console", "Courier New", "Arial Black",
]

FONT_LABELS = {"Cascadia Mono": "Cascadia", "Lucida Console": "Lucida", "Courier New": "Courier",
               "Arial Black": "Arial Blk", "Bahnschrift": "Bahn"}

TEXTURES = ["none", "grid", "scan", "dots"]

# ── Clock Styles (visual skins for the time display) ────────────────────────
CLOCK_STYLES = {
    "digital":   {"name": "Digital LCD",    "icon": "⏱"},
    "flip":      {"name": "Flip Clock",     "icon": "🔁"},
    "hourglass": {"name": "Sand Timer",     "icon": "⏳"},
    "ring":      {"name": "Progress Ring",  "icon": "◔"},
    "analog":    {"name": "Analog Dial",    "icon": "🕰"},
    "neon":      {"name": "Neon Sign",      "icon": "💡"},
    "segment":   {"name": "7-Segment",      "icon": "🔢"},
    "binary":    {"name": "Binary LEDs",    "icon": "🔲"},
    "orbit":     {"name": "Orbit",          "icon": "🪐"},
    "gauge":     {"name": "Speedo Gauge",   "icon": "🏎"},
    "liquid":    {"name": "Liquid Orb",     "icon": "💧"},
    "radar":     {"name": "Radar Sweep",    "icon": "📡"},
    "battery":   {"name": "Battery",        "icon": "🔋"},
    "pixels":    {"name": "Pixel Blocks",   "icon": "🟩"},
}

CLASSIC_KEYS = list(CLOCK_STYLES)
CLOCK_STYLES.update(ANIME_STYLES)
ANIME_KEYS = list(ANIME_STYLES)

# Studio catalogue: category + one-line description of every style
STYLE_CATS = [("all", "All"), ("fav", "★ Favourites"), ("sport", "🏐 Sports"), ("adv", "⚔ Adventure"),
              ("magic", "✨ Magic"), ("cute", "🌸 Cute & calm"), ("tech", "🤖 Tech & music"), ("classic", "🕒 Classic")]
STYLE_CAT = {}
for _cat, _keys in (
        ("sport", "haikyuu hqmatch court striker"),
        ("adv", "voyage logpose dragonballs beam aura slash wave ninja tomoe seals gotcha vortex titan blade"),
        ("magic", "magic wand dome kanji moon purple"),
        ("cute", "sakura kawaii slime ramen torii lantern train busstop"),
        ("tech", "mecha gears hexshield idol quest")):
    for _k in _keys.split():
        STYLE_CAT[_k] = _cat
for _k in CLASSIC_KEYS:
    STYLE_CAT[_k] = "classic"
STYLE_DESC = {
    "digital": "Clean LCD digits with a soft glow", "flip": "Split-flap cards that flip every second",
    "hourglass": "Sand drains as the day fills", "ring": "Progress ring with minutes and seconds",
    "analog": "Analog dial wrapped in the progress arc", "neon": "Glowing neon-tube sign",
    "segment": "True 7-segment display, blinking colon", "binary": "Binary LEDs, with H · M · S digits underneath",
    "orbit": "Planets orbit a sun: day · minute · second", "gauge": "Speedometer needle swings to your progress",
    "liquid": "A glass orb filling up with waves", "radar": "Radar sweep, one blip per 30 minutes worked",
    "battery": "A battery charging up to your goal", "pixels": "Pixel blocks light up one by one",
    "sakura": "Petals bloom open as you work", "magic": "A magic circle that completes at your goal",
    "tomoe": "Sharingan tomoe awaken with progress", "gears": "Interlocking clockwork gears",
    "moon": "Moon phases from new moon to full", "aura": "A power aura that rises with your level",
    "mecha": "Mecha sync-rate display", "kawaii": "A neko blob that fills up and cheers",
    "torii": "The sun rises behind a torii gate", "lantern": "Festival lanterns light up one by one",
    "slash": "A blade slash cuts across the strip", "kanji": "A hanko stamp with the time in kanji",
    "beam": "Charge the orb, fire the beam across", "vortex": "A spiral energy sphere",
    "wave": "A crashing wave slash fills the strip", "seals": "A chain of hand seals lights up",
    "dome": "A barrier dome closes around the time", "voyage": "A ship sails today's canon One Piece route",
    "ninja": "A scroll unrolls as the day goes", "hexshield": "A hex force-field charging up",
    "court": "A basketball arcs towards the hoop", "idol": "Idol-stage equalizer lights up",
    "wand": "A star wand, magic burst at the goal", "slime": "A slime hops towards the treasure",
    "train": "A night train through the stars",
    "haikyuu": "Receive → set → spike: the ball is passed on as your day fills",
    "hqmatch": "A full match between two random Haikyuu teams, won exactly when your day target is met",
    "dragonballs": "Seven dragon balls, SHENRON at the goal", "logpose": "A Log Pose pointing at the next island",
    "gotcha": "A capture ball charges, wiggles, then catches", "ramen": "A ramen bowl fills up: steam and toppings",
    "titan": "A colossal titan rises behind the wall while scouts swing past",
    "blade": "Water coils along a katana, then ignites into sun breathing",
    "purple": "Blue and red energy drift together and fuse into purple",
    "striker": "Dribble past three defenders; the shot goes in at your goal",
    "quest": "A hunter status window: rank climbs E to S, then level up",
    "busstop": "A forest spirit waits in the rain as the night bus gets closer",
}

# Base (unscaled) canvas size reserved for each style's artwork.
STYLE_DIMS = {
    "digital":   (120, 22),
    "flip":      (150, 32),
    "hourglass": (168, 46),
    "ring":      (140, 64),
    "analog":    (172, 66),
    "neon":      (150, 30),
    "segment":   (150, 34),
    "binary":    (150, 58),
    "orbit":     (172, 66),
    "gauge":     (150, 68),
    "liquid":    (172, 66),
    "radar":     (172, 66),
    "battery":   (150, 34),
    "pixels":    (150, 42),
}
STYLE_DIMS.update(ANIME_DIMS)

ANIM_INTERVAL_MS = 66      # redraw cadence (~15 fps)
FLIP_ANIM_SECS   = 0.22    # duration of a single flip-card transition

# ── Studio (settings) palette ───────────────────────────────────────────────
UI = {
    "panel": "#0b1120", "card": "#151f33", "line": "#2a3a55",
    "text": "#f1f5f9", "muted": "#8b9bb4", "accent": "#38bdf8",
    "btn": "#1f2d44", "btn_hi": "#2c3e5d", "good": "#22c55e",
    "warn": "#f59e0b", "bad": "#dc2626",
}
POP_W, POP_BODY_H = 388, 428


# ── Helpers ─────────────────────────────────────────────────────────────────

def ist_now():
    return datetime.now(IST)

def today_key():
    return ist_now().strftime("%Y-%m-%d")

def ist_str(dt=None):
    return (dt or ist_now()).strftime("%Y-%m-%d %H:%M:%S IST")

def log_error(text):
    try:
        with open(ERROR_LOG, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat()}] {text}\n")
    except Exception:
        pass

# ── Prefs I/O ───────────────────────────────────────────────────────────────

def load_prefs():
    merged = dict(DEFAULT_PREFS)
    try:
        if PREFS_FILE.exists():
            merged.update(json.loads(PREFS_FILE.read_text(encoding="utf-8")))
    except Exception:
        pass
    return merged

def save_prefs(p):
    try:
        PREFS_FILE.write_text(json.dumps(p, indent=2), encoding="utf-8")
    except Exception:
        log_error("save_prefs:\n" + traceback.format_exc())


# ── Days off (leave / holiday / weekend) ────────────────────────────────────
# Stored separately from the session data so marks survive month archiving and
# can be set for future dates.  A day off always wins: the timer never starts
# by itself, there is no target, no celebration and it never breaks a streak.

DAYS_OFF_FILE = LOG_DIR / "days_off.json"
DAY_TYPES = {                       # key: (label, short, colour)
    "leave":   ("Leave",   "L", "#f82617"),
    "holiday": ("Holiday", "H", "#72f478"),
    "weekend": ("Weekend", "W", "#450cf0"),
}
_DAYS_OFF     = {}                  # {"YYYY-MM-DD": "leave" | "holiday" | "weekend" | "work"}
_AUTO_WEEKEND = False               # treat every Sat/Sun as a weekend day off

def load_days_off():
    _DAYS_OFF.clear()
    try:
        if DAYS_OFF_FILE.exists():
            raw = json.loads(DAYS_OFF_FILE.read_text(encoding="utf-8"))
            for k, t in raw.items():
                if t in DAY_TYPES or t == "work":
                    _DAYS_OFF[k] = t
    except Exception:
        log_error("load_days_off:\n" + traceback.format_exc())

def save_days_off():
    try:
        tmp = DAYS_OFF_FILE.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(dict(sorted(_DAYS_OFF.items())), indent=2), encoding="utf-8")
        tmp.replace(DAYS_OFF_FILE)
    except Exception:
        log_error("save_days_off:\n" + traceback.format_exc())

def set_auto_weekend(on):
    global _AUTO_WEEKEND
    _AUTO_WEEKEND = bool(on)

def _is_weekend_key(key):
    try:
        return datetime(int(key[0:4]), int(key[5:7]), int(key[8:10])).weekday() >= 5
    except ValueError:
        return False

def day_type(key):
    """'leave' | 'holiday' | 'weekend' for a day off, None for a normal working day."""
    t = _DAYS_OFF.get(key)
    if t in DAY_TYPES:
        return t
    if t == "work":                  # explicitly a working day (overrides the auto weekend)
        return None
    return "weekend" if _AUTO_WEEKEND and _is_weekend_key(key) else None

def set_day_type(key, t):
    """Mark a day as leave/holiday/weekend, or (t = None) make it a normal working day."""
    if t in DAY_TYPES:
        _DAYS_OFF[key] = t
    elif _AUTO_WEEKEND and _is_weekend_key(key):
        _DAYS_OFF[key] = "work"      # keep it working even though weekends are automatic
    else:
        _DAYS_OFF.pop(key, None)

# ── Session data I/O ────────────────────────────────────────────────────────

def write_json_atomic(path, obj):
    """Write JSON via a temp file + replace, so a crash can never leave half a file."""
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2), encoding="utf-8")
    tmp.replace(path)

def load_data():
    """Load the live data file.  A corrupt file is moved aside (never silently reset)."""
    try:
        if DATA_FILE.exists():
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        try:
            bad = DATA_FILE.with_name(f"session_data.corrupt-{datetime.now():%Y%m%d-%H%M%S}.bak")
            DATA_FILE.replace(bad)
            log_error(f"session_data.json was unreadable - kept as {bad.name}\n" + traceback.format_exc())
        except Exception:
            log_error("load_data (starting empty!):\n" + traceback.format_exc())
    return {}

def save_data(data, export=True):
    """Enrich with elapsed_hms, then atomically write (and refresh the month folder when export=True)."""
    try:
        for entry in data.values():
            if isinstance(entry, dict) and "elapsed" in entry:
                entry["elapsed_hms"] = hms_label(entry["elapsed"])
        write_json_atomic(DATA_FILE, data)
    except Exception:
        log_error("save_data:\n" + traceback.format_exc())
    if not export:
        return
    # Keep the current month's folder (json + csv + detailed summary) fresh
    try:
        now = ist_now()
        prefix = f"{now.year}-{now.month:02d}-"
        month_days = {k: v for k, v in data.items()
                      if k.startswith(prefix) and isinstance(v, dict)}
        if month_days:
            export_month_folder(now.year, now.month, month_days)
    except Exception:
        log_error("export_month_folder:\n" + traceback.format_exc())

# ── Month-end archive ───────────────────────────────────────────────────────

def month_name(year, month):
    return f"{calendar.month_name[month].lower()}-{year}"

def archive_old_months(data: dict) -> dict:
    """
    Move any day entries not belonging to the current IST month into a
    separate  logs/<month-name>-<year>.json  archive file.
    Returns the cleaned (current-month-only) data dict.
    """
    now    = ist_now()
    cur_ym = (now.year, now.month)

    past_months = set()
    for k in data:
        try:
            d  = datetime.strptime(k, "%Y-%m-%d")
            ym = (d.year, d.month)
            if ym != cur_ym:
                past_months.add(ym)
        except ValueError:
            pass

    for (yr, mo) in past_months:
        keys = [k for k in data if k.startswith(f"{yr}-{mo:02d}-")]
        archive_path = LOG_DIR / f"{month_name(yr, mo)}.json"

        existing = {}
        if archive_path.exists():
            try:
                existing = json.loads(archive_path.read_text(encoding="utf-8"))
            except Exception:
                pass

        for k in keys:
            if k in existing:
                if data[k].get("elapsed", 0) > existing[k].get("elapsed", 0):
                    existing[k] = data[k]
            else:
                existing[k] = data[k]

        write_json_atomic(archive_path, existing)
        try:
            export_month_folder(yr, mo, existing)   # final export for the finished month
        except Exception:
            log_error("export_month_folder (archive):\n" + traceback.format_exc())
        for k in keys:
            del data[k]

    return data

# ── Monthly export folder (json + csv + detailed summary csv) ───────────────

def _write_csv_atomic(path, rows):
    """Write rows to CSV (UTF-8 with BOM so Excel opens it correctly)."""
    tmp = path.with_suffix(".csv.tmp")
    with open(tmp, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows)
    try:
        tmp.replace(path)
    except PermissionError:
        # File is probably open in Excel - skip quietly, next save will retry.
        try: tmp.unlink()
        except Exception: pass

def _parse_ist(txt):
    try:
        return datetime.strptime(txt, "%Y-%m-%d %H:%M:%S IST")
    except Exception:
        return None

def export_month_folder(year, month, days):
    """
    Create/refresh  logs/<month-name>-<year>/  containing:
      <month>.json                   raw day data for the month
      <month>.csv                    one row per day (simple)
      <month>_detailed_summary.csv   per-day details + month totals
    Days marked as leave / holiday / weekend are included even if nothing was tracked.
    """
    name   = month_name(year, month)
    folder = LOG_DIR / name
    folder.mkdir(exist_ok=True)

    prefix    = f"{year}-{month:02d}-"
    data_keys = {k for k in days if isinstance(days[k], dict)}
    marked    = {k for k, t in _DAYS_OFF.items() if k.startswith(prefix) and t in DAY_TYPES}
    keys      = sorted(data_keys | marked)

    # 1) JSON
    tmp = folder / f"{name}.json.tmp"
    tmp.write_text(json.dumps({k: days[k] for k in sorted(data_keys)}, indent=2), encoding="utf-8")
    try:
        tmp.replace(folder / f"{name}.json")
    except PermissionError:
        pass

    def weekday(k):
        try:
            return datetime.strptime(k, "%Y-%m-%d").strftime("%a")
        except ValueError:
            return ""

    def type_label(k):
        t = day_type(k)
        return DAY_TYPES[t][0] if t else "Working"

    # 2) Simple CSV - one row per day
    simple = [["Date", "Day", "Day Type", "Floor Time", "Floor Time (hours)"]]
    for k in keys:
        el = float((days.get(k) or {}).get("elapsed", 0) or 0)
        simple.append([k, weekday(k), type_label(k), hms_label(el), round(el / 3600, 2)])
    _write_csv_atomic(folder / f"{name}.csv", simple)

    # 3) Detailed summary CSV
    target = TARGET_SECONDS
    rows = [["Date", "Day", "Day Type", "First Start", "Last End", "Floor Time", "Floor Seconds",
             "Target", "Target Met", "Over/Under Target", "% of Target",
             "PC Lock (Win+L) Count", "PC Lock Time", "Lock Time Counted",
             "Sleep Count", "Sleep Time", "Segments", "Manual Entries"]]
    tot_el = tot_lock = tot_lock_counted = tot_sleep = 0.0
    tot_lock_n = tot_sleep_n = hit = work_days = 0
    off_counts = {t: 0 for t in DAY_TYPES}
    worked, best_key, best_el = [], None, -1.0

    for k in keys:
        d    = days.get(k) or {}
        el   = float(d.get("elapsed", 0) or 0)
        segs = d.get("segments", []) or []
        froms = [t for t in (_parse_ist(x.get("from", "")) for x in segs) if t]
        tos   = [t for t in (_parse_ist(x.get("to", ""))   for x in segs) if t]
        first = min(froms).strftime("%H:%M:%S") if froms else ""
        last  = ""
        if tos:
            lt   = max(tos)
            last = lt.strftime("%H:%M:%S") if lt.strftime("%Y-%m-%d") == k else lt.strftime("%m-%d %H:%M:%S")
        manual = sum(1 for x in segs if str(x.get("why", "")).startswith("manual_entry"))

        locks    = d.get("lock_events", []) or []
        lock_s   = sum(e.get("duration_s", 0) for e in locks)
        counted  = sum(e.get("duration_s", 0) for e in locks if e.get("counted"))
        sleeps   = d.get("sleep_events", []) or []
        sleep_s  = sum(e.get("duration_s", 0) for e in sleeps)

        dtp  = day_type(k)                      # leave / holiday / weekend / None
        met  = dtp is None and el >= target
        diff = el - target
        if dtp:
            off_counts[dtp] += 1
            target_met, over_under, pct = "Day off", "", ""
        else:
            work_days += 1
            target_met = "Yes" if met else "No"
            over_under = ("+" if diff >= 0 else "-") + hms_label(abs(diff))
            pct        = f"{el / target * 100:.0f}%" if target else ""

        rows.append([k, weekday(k), type_label(k), first, last, hms_label(el), int(el),
                     hms_label(target), target_met, over_under, pct,
                     len(locks), hms_label(lock_s), hms_label(counted),
                     len(sleeps), hms_label(sleep_s), len(segs), manual])

        tot_el += el; tot_lock += lock_s; tot_lock_counted += counted; tot_sleep += sleep_s
        tot_lock_n += len(locks); tot_sleep_n += len(sleeps)
        hit += 1 if met else 0
        if el > 60:
            worked.append(el)
        if el > best_el:
            best_el, best_key = el, k

    rows += [[], ["MONTH SUMMARY", name],
             ["Days listed", len(keys)],
             ["Working days", work_days],
             ["Leave days", off_counts["leave"]],
             ["Holidays", off_counts["holiday"]],
             ["Weekend days", off_counts["weekend"]],
             ["Total floor time", hms_label(tot_el)],
             ["Total floor hours", round(tot_el / 3600, 2)],
             ["Average per day worked", hms_label(sum(worked) / len(worked)) if worked else "0s"],
             ["Best day", f"{best_key} ({hms_label(best_el)})" if best_key and best_el > 0 else ""],
             ["Daily target", hms_label(target)],
             ["Working days target met", f"{hit} of {work_days}"],
             ["Total PC lock (Win+L) time", hms_label(tot_lock)],
             ["PC lock count", tot_lock_n],
             ["Lock time counted as floor time", hms_label(tot_lock_counted)],
             ["Total sleep time", hms_label(tot_sleep)],
             ["Sleep count", tot_sleep_n],
             ["Last updated", ist_str()]]
    _write_csv_atomic(folder / f"{name}_detailed_summary.csv", rows)

# ── Single-instance guard ───────────────────────────────────────────────────

_MUTEX_NAME   = "ScreenTimeHUD_v3_SingleInstance" + (
    "_" + hashlib.md5(os.environ["STHUD_HOME"].encode("utf-8")).hexdigest()[:8] if os.environ.get("STHUD_HOME") else "")
_mutex_handle = None

RESTART_SIGNAL = LOG_DIR / "quit.signal"     # written by "--restart" to ask the running HUD to save + exit

def acquire_single_instance() -> bool:
    global _mutex_handle
    handle = ctypes.windll.kernel32.CreateMutexW(None, True, _MUTEX_NAME)
    if ctypes.windll.kernel32.GetLastError() == 183:   # ERROR_ALREADY_EXISTS
        ctypes.windll.kernel32.CloseHandle(handle)     # don't keep the old instance's mutex alive
        return False
    _mutex_handle = handle   # keep alive with the process
    return True

def request_restart(wait_s=15.0) -> bool:
    """Ask the running HUD to save and quit, then wait until we can take over. True = we may start."""
    try:
        RESTART_SIGNAL.write_text("quit", encoding="utf-8")
    except Exception:
        return False
    end = time.time() + wait_s
    while time.time() < end:
        time.sleep(0.25)
        if acquire_single_instance():
            try:
                RESTART_SIGNAL.unlink()
            except Exception:
                pass
            return True
    return False


# ── Start with Windows / relaunch ───────────────────────────────────────────
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_NAME = APP_NAME + ("_" + hashlib.md5(os.environ["STHUD_HOME"].encode("utf-8")).hexdigest()[:8]
                        if os.environ.get("STHUD_HOME") else "")


def _autostart_cmd():
    if FROZEN:
        return f'"{sys.executable}"'
    pyw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pyw if pyw.exists() else sys.executable}" "{Path(__file__).resolve()}"'


def autostart_value():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as k:
            return winreg.QueryValueEx(k, _RUN_NAME)[0]
    except Exception:
        return None


def set_autostart(on):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, _RUN_NAME, 0, winreg.REG_SZ, _autostart_cmd())
        else:
            try:
                winreg.DeleteValue(k, _RUN_NAME)
            except FileNotFoundError:
                pass


def spawn_self(extra=("--restart",)):
    """Start a fresh copy of the app (detached).  The new copy takes over from this one via --restart."""
    env = dict(os.environ)
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"        # a onefile exe must unpack itself again, not reuse our temp dir
    if FROZEN:
        cmd = [sys.executable, *extra]
    else:
        cmd = [sys.executable, str(Path(__file__).resolve()), *extra]
    flags = 0x00000008 | 0x00000200 | 0x08000000      # DETACHED_PROCESS | NEW_PROCESS_GROUP | NO_WINDOW
    subprocess.Popen(cmd, env=env, close_fds=True, creationflags=flags, cwd=str(Path(sys.executable).resolve().parent))


# ── Self-update from GitHub Releases ────────────────────────────────────────
#  A release contains ScreenTimeHUD.exe + ScreenTimeHUD.exe.sha256 (built by .github/workflows/release.yml).
#  The app checks the latest release, downloads the exe next to itself as ScreenTimeHUD.exe.new, verifies
#  the SHA-256, and swaps it in on request ("Install update") or the next time it starts.
UPDATE_API = os.environ.get("STHUD_UPDATE_API", "https://api.github.com").rstrip("/")
EXE_ASSET = APP_NAME + ".exe"
UPDATE_CHECK_EVERY_S = 6 * 3600
UPDATE_LOG = LOG_DIR / "updater.log"
_DL_HOSTS = {"github.com", "api.github.com", "objects.githubusercontent.com",
             "release-assets.githubusercontent.com", "github-releases.githubusercontent.com"}


def upd_log(msg):
    try:
        if UPDATE_LOG.exists() and UPDATE_LOG.stat().st_size > 200_000:
            UPDATE_LOG.write_text("", encoding="utf-8")
        with open(UPDATE_LOG, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat(timespec='seconds')}] {msg}\n")
    except Exception:
        pass


def parse_version(v):
    m = re.match(r"^\s*v?(\d+)\.(\d+)(?:\.(\d+))?\s*$", str(v or ""))
    return tuple(int(x or 0) for x in m.groups()) if m else None


def update_repo():
    return os.environ.get("STHUD_REPO") or UPDATE_REPO


def _url_ok(url):
    """Only talk to GitHub (or the local test server named by STHUD_UPDATE_API)."""
    from urllib.parse import urlparse
    u, api = urlparse(url), urlparse(UPDATE_API)
    host = (u.hostname or "").lower()
    if os.environ.get("STHUD_UPDATE_API") and host == (api.hostname or "").lower():
        return u.scheme in ("http", "https")
    return u.scheme == "https" and host in _DL_HOSTS


def _http_open(url, accept="*/*", timeout=25):
    import urllib.request
    if not _url_ok(url):
        raise ValueError(f"refusing to contact {url}")
    req = urllib.request.Request(url, headers={"User-Agent": f"{APP_NAME}/{APP_VERSION}", "Accept": accept})
    resp = urllib.request.urlopen(req, timeout=timeout)
    if not _url_ok(resp.geturl()):                        # a redirect must not leave GitHub either
        resp.close()
        raise ValueError(f"unexpected redirect to {resp.geturl()}")
    return resp


class Updater:
    """Checks / downloads / installs updates.  notify(status) is called from the worker thread."""

    def __init__(self, notify):
        self.notify = notify
        self.status, self.message = "idle", ""        # idle | checking | uptodate | available | downloading | ready | error | disabled
        self.latest = None                           # {"version", "notes", "url"}
        self.progress = 0.0
        self.busy = False

    # -- the staged download -------------------------------------------------
    @staticmethod
    def _paths():
        exe = Path(sys.executable).resolve()
        return exe, exe.with_name(exe.name + ".new"), exe.with_name(exe.name + ".new.json"), exe.with_name(exe.name + ".old")

    def pending(self):
        """Info about a downloaded, newer update waiting next to the exe (or None)."""
        if not FROZEN:
            return None
        try:
            _, new, js, _ = self._paths()
            info = json.loads(js.read_text(encoding="utf-8"))
            v, cur = parse_version(info.get("version")), parse_version(APP_VERSION)
            if not new.exists() or not v or v <= cur or new.stat().st_size != info.get("size"):
                return None
            return info
        except Exception:
            return None

    def _set(self, status, message):
        self.status, self.message = status, message
        upd_log(f"{status}: {message}")
        try:
            self.notify(status)
        except Exception:
            pass

    # -- check / download ----------------------------------------------------
    def check(self, download=True):
        if self.busy:
            return False
        self.busy = True
        threading.Thread(target=self._worker, args=(download,), daemon=True).start()
        return True

    def _latest_release(self, repo):
        import urllib.error
        if not re.match(r"^[\w.-]+/[\w.-]+$", repo):
            raise ValueError(f"bad repository name {repo!r}")
        try:
            with _http_open(f"{UPDATE_API}/repos/{repo}/releases/latest", "application/vnd.github+json") as r:
                return json.loads(r.read(2_000_000).decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (403, 429):                       # API rate limit (60/h per IP, no login): use the plain web URLs
                return self._latest_via_redirect(repo)
            raise

    @staticmethod
    def _latest_via_redirect(repo):
        """No API, no login: github.com/<repo>/releases/latest redirects to .../releases/tag/<tag>."""
        base = f"https://github.com/{repo}/releases"
        with _http_open(base + "/latest", "text/html") as r:
            final = r.geturl()
        m = re.search(r"/releases/tag/([^/?#]+)$", final)
        if not m:
            return None
        tag = m.group(1)
        dl = f"{base}/download/{tag}/"
        return {"tag_name": tag, "html_url": final, "body": "",
                "assets": [{"name": n, "size": 0, "browser_download_url": dl + n} for n in (EXE_ASSET, EXE_ASSET + ".sha256")]}

    def _worker(self, download):
        try:
            repo = update_repo()
            if not repo:
                self._set("disabled", "This build has no update repository configured.")
                return
            self._set("checking", "Checking for updates...")
            rel = self._latest_release(repo)
            if not rel:
                self._set("uptodate", f"No releases published yet (you have v{APP_VERSION}).")
                return
            ver, cur = parse_version(rel.get("tag_name")), parse_version(APP_VERSION)
            if not ver:
                raise ValueError(f"unreadable release tag {rel.get('tag_name')!r}")
            vtxt = ".".join(str(x) for x in ver)
            if ver <= cur:
                self.latest = None
                self._set("uptodate", f"You are on the latest version (v{APP_VERSION}).")
                return
            self.latest = {"version": vtxt, "notes": (rel.get("body") or "").strip(), "url": rel.get("html_url") or ""}
            if not FROZEN:
                self._set("available", f"v{vtxt} is available. You are running from source - pull the repo to update.")
                return
            assets = {a.get("name", "").lower(): a for a in rel.get("assets", [])}
            exe_a, sha_a = assets.get(EXE_ASSET.lower()), assets.get(EXE_ASSET.lower() + ".sha256")
            if not exe_a or not sha_a:
                raise ValueError(f"release v{vtxt} has no {EXE_ASSET} + .sha256 files")
            pend = self.pending()
            if pend and parse_version(pend["version"]) == ver:
                self._set("ready", f"v{vtxt} is downloaded and ready to install.")
                return
            if not download:
                self._set("available", f"v{vtxt} is available.")
                return
            self._download(vtxt, exe_a, sha_a)
            self._set("ready", f"v{vtxt} is downloaded and ready to install.")
        except Exception as e:
            self._set("error", f"Update check failed: {e}")
        finally:
            self.busy = False

    def _download(self, vtxt, exe_a, sha_a):
        _, new, js, _ = self._paths()
        part = new.with_name(new.name + ".part")
        with _http_open(sha_a["browser_download_url"]) as r:
            m = re.search(r"\b[0-9a-fA-F]{64}\b", r.read(4096).decode("utf-8", "replace"))
        if not m:
            raise ValueError("checksum file is unreadable")
        want = m.group(0).lower()
        h, got, last = hashlib.sha256(), 0, 0
        self.progress = 0.0
        with _http_open(exe_a["browser_download_url"], "application/octet-stream", 60) as r, open(part, "wb") as f:
            total = int(r.headers.get("Content-Length") or exe_a.get("size") or 0)
            first = True
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                if first and chunk[:2] != b"MZ":
                    raise ValueError("downloaded file is not a Windows program")
                first = False
                got += len(chunk)
                if got > 300_000_000:
                    raise ValueError("download is unexpectedly large")
                h.update(chunk)
                f.write(chunk)
                if total:
                    self.progress = got / total
                    if self.progress - last >= 0.05:
                        last = self.progress
                        self._set("downloading", f"Downloading v{vtxt}... {int(self.progress * 100)}%")
        if h.hexdigest().lower() != want:
            part.unlink(missing_ok=True)
            raise ValueError("checksum mismatch - the download was discarded")
        os.replace(part, new)
        js.write_text(json.dumps({"version": vtxt, "sha256": want, "size": got}), encoding="utf-8")

    # -- install ---------------------------------------------------------------
    def apply(self):
        """Swap the downloaded exe in (a running exe can be renamed but not overwritten) and start it. True = started."""
        info = self.pending()
        if not info:
            return False
        exe, new, js, old = self._paths()
        h = hashlib.sha256()
        with open(new, "rb") as f:                         # the staged file must still be what we downloaded
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest().lower() != info.get("sha256"):
            upd_log("staged update failed verification - discarded")
            new.unlink(missing_ok=True)
            js.unlink(missing_ok=True)
            return False
        try:
            old.unlink(missing_ok=True)
        except OSError:
            pass
        os.replace(exe, old)
        try:
            os.replace(new, exe)
        except Exception:
            os.replace(old, exe)                           # put the old version back
            raise
        js.unlink(missing_ok=True)
        upd_log(f"installed v{info['version']} (was v{APP_VERSION}); starting it")
        spawn_self()
        return True

    def startup_apply(self):
        """At launch: finish an update that was downloaded earlier.  True = a new copy was started, exit now."""
        try:
            return self.apply()
        except Exception:
            log_error("startup_apply:\n" + traceback.format_exc())
            return False

    def cleanup_old(self):
        try:
            if FROZEN:
                self._paths()[3].unlink(missing_ok=True)
        except Exception:
            pass

# ── Windows session / power watcher ─────────────────────────────────────────

class SessionWatcher(threading.Thread):
    """Invisible Win32 window that receives lock/unlock/sleep/wake/shutdown."""

    def __init__(self, on_lock, on_unlock, on_sleep, on_wake, on_shutdown):
        super().__init__(daemon=True)
        self.on_lock     = on_lock
        self.on_unlock   = on_unlock
        self.on_sleep    = on_sleep
        self.on_wake     = on_wake
        self.on_shutdown = on_shutdown

    def run(self):
        try:
            import win32gui, win32ts
        except ImportError:
            log_error("pywin32 missing — lock/sleep detection disabled.")
            return

        slf = self
        WM_WTS = 0x02B1   # WM_WTSSESSION_CHANGE
        WM_PWR = 0x0218   # WM_POWERBROADCAST

        def proc(hwnd, msg, wp, lp):
            try:
                if msg == WM_WTS:
                    if wp == 0x7:          # SESSION_LOCK  (Win+L)
                        slf.on_lock("lock")
                    elif wp == 0x6:        # SESSION_LOGOFF
                        slf.on_lock("logoff")
                    elif wp == 0x8:        # UNLOCK
                        slf.on_unlock()
                elif msg == WM_PWR:
                    if wp == 0x4:          # PBT_APMSUSPEND
                        slf.on_sleep()
                    elif wp in (0x7, 0x12):  # RESUMESUSPEND / RESUMEAUTOMATIC
                        slf.on_wake()
                elif msg == 0x0011:        # WM_QUERYENDSESSION: just a question, another app may veto it
                    return True
                elif msg == 0x0016:        # WM_ENDSESSION
                    if wp != 0:            # the session really is ending
                        slf.on_shutdown("logoff" if (lp & 0x80000000) else "shutdown")
                    return 0
            except Exception:
                log_error("watcher proc:\n" + traceback.format_exc())
            return win32gui.DefWindowProc(hwnd, msg, wp, lp)

        try:
            wc = win32gui.WNDCLASS()
            wc.lpszClassName = "ScreenTimeHUDv3Watcher"
            wc.lpfnWndProc   = proc
            try:
                win32gui.RegisterClass(wc)
            except Exception:
                pass
            hwnd = win32gui.CreateWindow(
                "ScreenTimeHUDv3Watcher", "", 0,
                0, 0, 0, 0, 0, 0, None, None)
            win32ts.WTSRegisterSessionNotification(
                hwnd, win32ts.NOTIFY_FOR_THIS_SESSION)
            win32gui.PumpMessages()
        except Exception:
            log_error("SessionWatcher:\n" + traceback.format_exc())


class SlimSlider(tk.Canvas):
    """Small custom-drawn slider: rounded track, accent fill and a round knob."""

    def __init__(self, parent, lo, hi, res, value, command, bg, track, fill, knob="#ffffff", height=20):
        super().__init__(parent, height=height, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self._lo, self._hi, self._res, self._cmd = lo, hi, res, command
        self._track, self._fill, self._knob, self._bgc = track, fill, knob, bg
        self._value = max(lo, min(hi, value))
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<Button-1>", self._on_mouse)
        self.bind("<B1-Motion>", self._on_mouse)

    def set(self, value):
        """Move the knob without firing the command."""
        self._value = max(self._lo, min(self._hi, value))
        self._draw()

    def _on_mouse(self, e):
        pad = 10
        t = (e.x - pad) / max(1, self.winfo_width() - 2 * pad)
        t = max(0.0, min(1.0, t))
        v = self._lo + t * (self._hi - self._lo)
        v = round(round((v - self._lo) / self._res) * self._res + self._lo, 4)
        self._value = max(self._lo, min(self._hi, v))
        self._draw()
        self._cmd(self._value)
        return "break"

    def _draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 24:
            return
        pad, y = 10, h / 2
        x = pad + (self._value - self._lo) / max(1e-9, self._hi - self._lo) * (w - 2 * pad)
        self.create_line(pad, y, w - pad, y, width=5, fill=self._track, capstyle="round")
        if x > pad + 1:
            self.create_line(pad, y, x, y, width=5, fill=self._fill, capstyle="round")
        self.create_oval(x - 8, y - 8, x + 8, y + 8, fill=self._fill, outline="")
        self.create_oval(x - 5, y - 5, x + 5, y + 5, fill=self._knob, outline="")


# ── Main HUD ────────────────────────────────────────────────────────────────

class ScreenTimeHUD(AnimeClocksMixin, FxMixin):

    def __init__(self):
        self.prefs      = load_prefs()
        _set_target(self.prefs.get("target_minutes", 510))
        load_days_off()
        set_auto_weekend(self.prefs.get("auto_weekend", False))
        self._lock      = threading.RLock()
        self._running   = True
        self._man_pause = False
        self._seg_start = None      # UTC datetime; None = not running
        self._sleep_dt  = None      # UTC datetime when sleep began
        self._lock_dt   = None      # UTC datetime when Win+L lock began
        self._lock_counted = False  # is the current lock counted as floor time?
        self._locked    = False     # screen is locked (Win+L / sign-out)
        self._asleep    = False     # PC is asleep
        self._away      = None      # the open lock / sleep period {"kind", "from"}
        self._clean_exit    = False
        self._export_busy   = False
        self._export_warned = False
        self._last_export_t = 0.0
        self._last_ckpt = 0.0       # time of the last heartbeat write
        self._cal_ym    = None      # (year, month) shown in the Days tab
        self._day_brush = "leave"   # what tapping a calendar day does

        # ── Load + archive ──────────────────────────────────────────────────
        self._data = load_data()
        self._data = archive_old_months(self._data)
        self._recover_unclean_exit()          # old 30 s checkpoints (v5)
        self._recover_unclean()               # heartbeat of a power cut / crash
        self._apply_eod_rule()

        key = today_key()
        if not isinstance(self._data.get(key), dict):
            self._data[key] = {"elapsed": 0.0, "segments": []}
        self._key = key
        self._day = self._data[key]
        self._init_day_fields(self._day)
        self._ensure_voyage()                 # One Piece voyage for today (picked at first login)
        self._ensure_hq_match()               # today's Haikyuu fixture (teams / tournament / winner)
        self._note_session_start()            # Windows logon time, PC-off gap, HUD start
        _sod = self._pick_daily_style()       # optional: a new clock style every day
        if _sod:
            self.prefs["clock_style"] = _sod
            save_prefs(self.prefs)
        self._persist()

        # "PC on today" counts from the moment you logged on
        n = ist_now()
        _fl = daily_log.parse_ts(self._day.get("first_login_ist"))
        self._day_start = _fl.replace(tzinfo=IST) if _fl and _fl <= n.replace(tzinfo=None) else n

        # ── Visual state ────────────────────────────────────────────────────
        self.popup        = None
        self._popup_tab   = "clock"
        self._drag_offset = (0, 0)
        self._dragged     = False
        self._anim_state  = {}      # per-style animation state (flip cards, gauge needle, ...)
        self._fx_init()             # particles, ambient layers, toasts, shake, glitch
        self._flash_until = 0.0
        self._scroll_pos  = {}      # per-tab scroll position inside HUD Studio
        self._last_cycle  = time.time()
        self.snd          = Sfx(SFX_DIR, lambda: self.prefs)
        self.snd.pregen()
        self._font_cache  = {}
        self._fit_cache   = {}
        self._arch_cache  = {}
        self._last        = {}      # change-detection cache for widget updates
        self._mon_cache   = None    # (timestamp, monitor list)
        self._region_sig  = None    # last applied window-shape region
        self._last_bar_t  = 0.0
        self._alpha_cur   = float(self.prefs.get("opacity", 0.92))
        self._celebrated  = self._elapsed() >= TARGET_SECONDS
        _el0              = self._elapsed()
        self._last_hour   = int(_el0 // 3600)
        _bm               = int(self.prefs.get("break_minutes", 0)) * 60
        self._last_break  = int(_el0 // _bm) if _bm else 0
        self._warned      = _el0 >= 0.9 * TARGET_SECONDS

        # ── Build HUD UI ────────────────────────────────────────────────────
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.report_callback_exception = self._on_tk_error

        # Tray-only: borderless, and flagged as a tool window BEFORE it is first
        # shown so Windows never creates a taskbar button / Alt+Tab entry.
        self.root.overrideredirect(True)
        self.root.update_idletasks()
        self._hide_from_taskbar(self.root)
        self.root.deiconify()
        self._hide_from_taskbar(self.root)
        self.root.attributes("-topmost", True)
        self.root.bind("<Map>", lambda e: self._hide_from_taskbar(self.root) if e.widget is self.root else None, add="+")
        self.root.after(3000, self._taskbar_guard)

        # Outer card (root bg doubles as the glowing border)
        self._outer_frame = tk.Frame(self.root, bd=0)
        self._outer_frame.pack(fill="both", expand=True)

        self._inner_frame = tk.Frame(self._outer_frame, padx=3, pady=2)
        self._inner_frame.pack(fill="both", expand=True)

        # 1. Timer row: clock-style canvas + status dot
        self._timer_row = tk.Frame(self._inner_frame)
        self.style_canvas = tk.Canvas(self._timer_row, bd=0, highlightthickness=0)
        self.status_dot = tk.Label(self._timer_row, text="●", font=("Segoe UI", 7, "bold"))

        # 2. Progress bar
        self.progress_canvas = tk.Canvas(self._inner_frame, height=4, bd=0, highlightthickness=0)

        # 3. Sub-row: remaining + percent
        self._sub_row = tk.Frame(self._inner_frame)
        self.rem_lbl = tk.Label(self._sub_row, text="Left: 08:30:00", font=("Segoe UI", 7))
        self.pct_lbl = tk.Label(self._sub_row, text="0%", font=("Segoe UI", 7, "bold"))

        all_widgets = [
            self.root, self._outer_frame, self._inner_frame,
            self._timer_row, self.style_canvas, self.status_dot,
            self.progress_canvas, self._sub_row, self.rem_lbl, self.pct_lbl,
        ]
        for w in all_widgets:
            w.bind("<Button-3>",        self._show_popup)
            w.bind("<ButtonPress-1>",   self._drag_start)
            w.bind("<B1-Motion>",       self._drag_move)
            w.bind("<ButtonRelease-1>", self._drag_end)
            w.bind("<MouseWheel>",      self._on_wheel)
            w.bind("<ButtonPress-2>",   self._on_middle_click)
            w.bind("<Double-Button-1>", self._on_double)

        self._layout_widgets()
        self.apply_theme()
        self.apply_geometry()
        self.root.bind("<Configure>", self._on_root_configure, add="+")

        # ── Background threads ──────────────────────────────────────────────
        SessionWatcher(
            on_lock     = self._on_lock,
            on_unlock   = self._on_unlock,
            on_sleep    = self._on_sleep,
            on_wake     = self._on_wake,
            on_shutdown = self._shutdown,
        ).start()

        self.tray = None
        self._overlay_hidden = False                 # hidden from the tray menu (timer keeps running)
        self._tray_q = queue.Queue()                 # tray callbacks run on the Tk thread via this queue
        threads = [self._hour_loop]
        if HAS_TRAY:
            threads.append(self._tray_loop)

        for fn in threads:
            threading.Thread(target=fn, daemon=True).start()

        import atexit
        atexit.register(lambda: self._shutdown("exit"))

        # Start counting immediately if past 9 AM (and today is not a day off / locked)
        self._resume_if_allowed()
        self._export_daily_log()              # refresh logs/daily_log.* at startup

        self._tick()
        self.root.after(0, self._anim_tick)
        self.root.after(200, self._drain_tray)
        self.updater = Updater(lambda kind: self._tray_post(lambda: self._on_update_event(kind)))
        self.root.after(25_000, self._upd_tick)                  # first update check shortly after start
        self.root.after(120_000, self.updater.cleanup_old)       # the previous exe is no longer needed
        self.root.after(1500, self._first_run_tasks)
        self.root.after(700, self._welcome)

    # ── Visual state & palette ──────────────────────────────────────────────

    def _snd(self, name):
        try:
            self.snd.play(name)
        except Exception:
            pass

    def _target(self):
        return TARGET_SECONDS

    def _welcome(self):
        self._snd("boot")
        self.fx_transition()
        if self._active():
            self.toast(random.choice(CHEERS), None, 2.0, sfx=None)

    def _state(self):
        """Snapshot of everything the draw functions need for this instant."""
        active  = self._active()
        off     = day_type(today_key())          # leave / holiday / weekend / None
        waiting = (off is not None or ist_now().hour < IST_START_HOUR) and not active
        el      = self._elapsed()
        met     = (not waiting) and off is None and el >= TARGET_SECONDS
        over    = False
        if waiting:
            shown = 0.0
        elif self.prefs.get("display_mode") == "remaining":
            if met:
                shown, over = el - TARGET_SECONDS, True
            else:
                shown = TARGET_SECONDS - el
        else:
            shown = el
        shown = max(0.0, shown)
        fmt   = self.prefs.get("time_format", "hms")
        si    = int(shown)
        return {
            "now": time.time(), "active": active, "waiting": waiting, "off": off,
            "el": el, "met": met, "over": over, "shown": shown,
            "pct": 0.0 if waiting else min(el / TARGET_SECONDS, 1.0),
            "text":  (DAY_TYPES[off][0].upper() if off else WAIT_TEXT) if waiting else fmt_secs(shown, fmt, plus=over),
            "clock": fmt_secs(shown, "hm" if fmt == "hm" else "hms"),
            "h": si // 3600, "m": (si % 3600) // 60, "s": si % 60,
        }

    def _palette(self, S):
        """Resolve every colour for this frame (theme + custom + rainbow + state)."""
        p = self.prefs
        t = THEMES.get(p.get("theme", "green"), THEMES["green"])
        bg     = p.get("custom_bg")     or t["bg"]
        border = p.get("custom_border") or t["border"]
        fg     = p.get("custom_fg")     or t["fg"]
        fg2    = p.get("custom_accent") or t["fg2"]
        accent = p.get("custom_accent") or t["accent"]
        bar    = p.get("slider_color")  or t["slider_color"]
        track  = lerp_color(bg, fg, 0.14) if p.get("custom_bg") else t["bar_track"]

        if p.get("rainbow"):
            hue    = (S["now"] * float(p.get("rainbow_speed", 0.08))) % 1.0
            fg     = hsv_hex(hue, 0.80, 1.0)
            fg2    = hsv_hex(hue + 0.20, 0.85, 1.0)
            accent = hsv_hex(hue + 0.08, 0.90, 1.0)
            bar    = hsv_hex(hue + 0.50, 0.80, 1.0)

        running = S["active"] and not S["waiting"]
        if S.get("off") and S["waiting"]:
            fg = fg2 = bar = DAY_TYPES[S["off"]][2]      # day off: tint with its colour
        elif not running:
            fg = fg2 = bar = PAUSED_FG
        elif S["met"]:
            fg, fg2, bar = TARGET_MET_FG, TARGET_MET_FG2, TARGET_MET_FG
        return {
            "fg": fg, "fg2": fg2, "bar": bar, "bar2": fg2, "accent": accent,
            "bg": bg, "border": border, "track": track,
            "card": lerp_color(bg, fg, 0.12), "dim": lerp_color(bg, fg, 0.22),
            "ghost": lerp_color(bg, fg, 0.09), "muted": "#64748b",
            "white": "#ffffff", "running": running,
            "glowing": running and bool(p.get("glow", True)),
        }

    def _border_color(self, P, S):
        b, now = P["border"], S["now"]
        if now < self._flash_until:
            return lerp_color(b, TARGET_MET_FG, 0.40 + 0.60 * (0.5 + 0.5 * math.sin(now * 14)))
        if self.prefs.get("rainbow"):
            return lerp_color(b, P["accent"], 0.55)
        if self.prefs.get("border_pulse", True) and P["running"]:
            return lerp_color(b, P["fg"], 0.10 + 0.40 * (0.5 + 0.5 * math.sin(now * 1.6)))
        return b

    # ── Layout, geometry & theming ──────────────────────────────────────────

    def _layout_widgets(self):
        """(Re)pack optional widgets according to prefs, preserving order."""
        p = self.prefs
        for w in (self._timer_row, self.progress_canvas, self._sub_row):
            w.pack_forget()
        for w in (self.style_canvas, self.status_dot, self.rem_lbl, self.pct_lbl):
            w.pack_forget()

        self._timer_row.pack(fill="x", pady=(0, 1))
        self.style_canvas.pack(side="left", expand=True, fill="both")
        if p.get("show_dot", True):
            self.status_dot.pack(side="right", padx=(2, 0))

        if p.get("show_slider", True):
            self.progress_canvas.pack(fill="x", pady=(2, 1))
        show_rem, show_pct = p.get("show_remaining", True), p.get("show_percent", True)
        if show_rem or show_pct:
            self._sub_row.pack(fill="x")
            if show_rem:
                self.rem_lbl.pack(side="left")
            if show_pct:
                self.pct_lbl.pack(side="right")

    def _round_corners(self, rounded=True):
        """Ask Windows 11 for rounded corners on the borderless window (off for custom shapes)."""
        if sys.platform != "win32":
            return
        try:
            self.root.update_idletasks()
            wid  = self.root.winfo_id()
            hwnd = ctypes.windll.user32.GetParent(wid) or wid
            pref = ctypes.c_int(2 if rounded else 1)   # DWMWCP_ROUND / DWMWCP_DONOTROUND
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref))
        except Exception:
            pass

    def apply_geometry(self):
        scale = self.prefs["scale"]
        style = self.prefs.get("clock_style", "digital")
        dim_w, dim_h = STYLE_DIMS.get(style, STYLE_DIMS["digital"])
        canvas_w = int(dim_w * scale)
        canvas_h = int(dim_h * scale)
        bw       = int(self.prefs.get("border_width", 1))

        self._outer_frame.pack_configure(padx=bw, pady=bw)
        self.style_canvas.config(width=canvas_w, height=canvas_h)
        self.progress_canvas.config(height=max(3, int(4 * scale)),
                                    width=canvas_w)
        font_sub = max(6, int(7.5 * scale))
        self.status_dot.config(font=("Segoe UI", max(5, int(7 * scale)), "bold"))
        self.rem_lbl.config(font=("Segoe UI", font_sub))
        self.pct_lbl.config(font=("Segoe UI", font_sub, "bold"))

        # shape: measure the clock, then reserve room around it so it sits inside the silhouette
        shape = self.prefs.get("shape", "rect")
        if shape not in SHAPE_KEYS:
            shape = "rect"
        self._inner_frame.pack_configure(padx=0, pady=0)
        self.root.geometry("")
        self.root.update_idletasks()
        if shape != "rect":
            cw = self._inner_frame.winfo_reqwidth() + 2 * bw
            ch = self._inner_frame.winfo_reqheight() + 2 * bw
            _W, _H, (pl, pt, pr, pb) = fit_shape(shape, cw, ch)
            self._inner_frame.pack_configure(padx=(pl, pr), pady=(pt, pb))
            self.root.update_idletasks()
        width, height = self.root.winfo_reqwidth(), self.root.winfo_reqheight()

        # placement - works across every monitor (virtual-desktop coordinates, negatives are fine)
        mons = self._monitors(refresh=True)
        mon  = self._hud_monitor()
        ml, mt = mon["l"], mon["t"]
        sw, sh = mon["r"] - ml, mon["b"] - mt
        pos = self.prefs["position"]
        if pos == "custom" and self.prefs.get("custom_x") is not None:
            x, y = int(self.prefs["custom_x"]), int(self.prefs["custom_y"])
        elif pos == "top-left":
            x, y = ml + MARGIN, mt + MARGIN
        elif pos == "bottom-left":
            x, y = ml + MARGIN, mt + sh - height - MARGIN
        elif pos == "bottom-right":
            x, y = ml + sw - width - MARGIN, mt + sh - height - MARGIN
        elif pos == "top-center":
            x, y = ml + (sw - width) // 2, mt + MARGIN
        elif pos == "bottom-center":
            x, y = ml + (sw - width) // 2, mt + sh - height - MARGIN
        else:
            x, y = ml + sw - width - MARGIN, mt + MARGIN
        x, y = clamp_to_desktop(mons, x, y, width, height)

        if shape == "rect":
            self.root.geometry(f"+{x}+{y}")
        else:
            self.root.geometry(f"{width}x{height}+{x}+{y}")   # fixed size so the clipped shape never drifts
        self._apply_shape()
        self._round_corners(shape == "rect")
        self.root.after(80, self._apply_shape)               # once more after Tk has settled
        try:
            self.root.attributes("-alpha", self._alpha_cur)
        except tk.TclError:
            pass
        self.root.after(10, self._render_style)
        self.root.after(15, self._draw_progress_bar)

    def apply_theme(self):
        S = self._state()
        P = self._palette(S)
        bg = P["bg"]
        self.root.configure(bg=self._border_color(P, S))
        self._outer_frame.configure(bg=bg)
        self._inner_frame.configure(bg=bg)
        self._timer_row.configure(bg=bg)
        self._sub_row.configure(bg=bg)
        self.style_canvas.configure(bg=bg)
        self.progress_canvas.configure(bg=P["track"])
        self.status_dot.configure(bg=bg)
        self.rem_lbl.configure(bg=bg)
        self.pct_lbl.configure(bg=bg)
        self._last.pop("dot", None)
        self._last.pop("rem", None)
        self._last.pop("pct", None)
        self._render_style()
        self._draw_progress_bar()

    # ── Monitors & window shape ─────────────────────────────────────────────

    def _monitors(self, refresh=False):
        """All connected monitors in virtual-desktop coordinates (primary first). Cached for 1.5 s."""
        now = time.time()
        c = self._mon_cache
        if refresh or c is None or now - c[0] > 1.5:
            try:
                fb = {"l": 0, "t": 0, "r": self.root.winfo_screenwidth(), "b": self.root.winfo_screenheight()}
            except tk.TclError:
                fb = None
            c = self._mon_cache = (now, get_monitors(fb))
        return c[1]

    def _hud_monitor(self):
        mons = self._monitors()
        try:
            i = int(self.prefs.get("monitor", 0) or 0)
        except (TypeError, ValueError):
            i = 0
        return mons[i] if 0 <= i < len(mons) else mons[0]

    def _monitor_index_at(self, x, y):
        mons = self._monitors()
        m = monitor_for_point(mons, x, y)
        return mons.index(m)

    def _apply_shape(self):
        """Clip the HUD window (and its inner card, so the border follows the outline) to the chosen shape."""
        try:
            shape = self.prefs.get("shape", "rect")
            self.root.update_idletasks()
            W, H = self.root.winfo_width(), self.root.winfo_height()
            if W < 8 or H < 8:
                W, H = self.root.winfo_reqwidth(), self.root.winfo_reqheight()
            bw = int(self.prefs.get("border_width", 1))
            wid = self.root.winfo_id()
            hwnd = ctypes.windll.user32.GetParent(wid) if sys.platform == "win32" else 0
            hwnd = hwnd or wid
            poly = shape_poly(shape, W, H) if shape in SHAPE_KEYS else None
            apply_region(hwnd, poly)
            inner = shape_poly(shape, W - 2 * bw, H - 2 * bw) if (poly and bw > 0) else None
            apply_region(self._outer_frame.winfo_id(), inner)
            self._region_sig = (shape, W, H, bw)
        except tk.TclError:
            pass
        except Exception:
            log_error("apply_shape:\n" + traceback.format_exc())

    def _on_root_configure(self, e):
        if e.widget is not self.root:
            return
        sig = self._region_sig
        if sig is not None and (e.width, e.height) != (sig[1], sig[2]):
            self.root.after_idle(self._apply_shape)

    def set_shape(self, key):
        if key not in SHAPE_KEYS:
            return
        self.prefs["shape"] = key
        save_prefs(self.prefs)
        self.apply_geometry()
        self.apply_theme()
        self._render_tab()
        self._snd("style")
        self.root.after(30, self.fx_transition)

    def set_monitor(self, idx):
        """Move the HUD to another screen (keeps the current preset corner, or top-right)."""
        self.prefs["monitor"] = int(idx)
        if self.prefs.get("position") == "custom":
            self.prefs["position"] = "top-right"
        save_prefs(self.prefs)
        self.apply_geometry()
        self._render_tab()

    # ── Preference setters ──────────────────────────────────────────────────

    def _pref(self, key, val, geo=False, layout=False, tab=True):
        """Set a pref, persist it, refresh what's needed."""
        self.prefs[key] = val
        save_prefs(self.prefs)
        if layout:
            self._layout_widgets()
        if geo or layout:
            self.apply_geometry()
        self.apply_theme()
        if tab:
            self._render_tab()

    def set_position(self, key):
        self.prefs["position"] = key
        save_prefs(self.prefs)
        self.apply_geometry()

    def set_scale(self, val):
        self.prefs["scale"] = round(float(val), 2)
        save_prefs(self.prefs)
        self.apply_geometry()

    def set_opacity(self, val):
        self.prefs["opacity"] = round(float(val), 2)
        save_prefs(self.prefs)
        self._alpha_cur = self.prefs["opacity"]
        try:
            self.root.attributes("-alpha", self._alpha_cur)
        except tk.TclError:
            pass

    def set_theme(self, key):
        self._snd("theme")
        self.prefs["theme"] = key
        for k in ("slider_color", "custom_fg", "custom_accent", "custom_bg", "custom_border"):
            self.prefs[k] = None            # a fresh theme starts from its own palette
        self.prefs["rainbow"] = False
        save_prefs(self.prefs)
        self.apply_theme()
        self._render_tab()

    def set_slider_color(self, color_hex):
        self._pref("slider_color", color_hex)

    def set_clock_style(self, key, quiet=False):
        self.prefs["clock_style"] = key
        self._anim_state = {}
        self._last_cycle = time.time()
        save_prefs(self.prefs)
        self.apply_geometry()
        self.apply_theme()
        self._render_tab()
        if not quiet:
            self._snd("style")
        self.root.after(30, self.fx_transition)

    def toggle_slider(self):
        self._pref("show_slider", not self.prefs.get("show_slider", True), layout=True)

    def set_target_minutes(self, minutes):
        minutes = max(1, min(int(minutes), 24 * 60))
        _set_target(minutes)
        self.prefs["target_minutes"] = minutes
        save_prefs(self.prefs)
        self._celebrated = self._elapsed() >= TARGET_SECONDS   # no surprise confetti
        self.apply_theme()
        self._render_tab()

    def _favs(self):
        return [k for k in self.prefs.get("favs", []) if k in CLOCK_STYLES]

    def _toggle_fav(self, key):
        favs = self._favs()
        if key in favs:
            favs.remove(key)
        else:
            favs.append(key)
        self.prefs["favs"] = favs
        save_prefs(self.prefs)
        self._render_tab()

    def _cycle_pool(self):
        """Styles that next / auto-rotate may land on (the favourites, if that is switched on)."""
        if self.prefs.get("cycle_favs_only"):
            favs = self._favs()
            if len(favs) >= 2:
                return favs
        return list(CLOCK_STYLES)

    def next_clock_style(self, step=1, quiet=False):
        keys = self._cycle_pool()
        cur  = self.prefs.get("clock_style", "digital")
        self.set_clock_style(keys[(keys.index(cur) + step) % len(keys)] if cur in keys else keys[0], quiet=quiet)

    def random_clock_style(self):
        pool = [k for k in self._cycle_pool() if k != self.prefs.get("clock_style")] or list(CLOCK_STYLES)
        self.set_clock_style(random.choice(pool))

    def _pick_daily_style(self):
        """'New style every day': choose one the first time each day is opened (None = keep the current one)."""
        mode = self.prefs.get("daily_style", "off")
        if mode == "off" or self._day.get("style_of_day"):
            return None
        pool = self._favs() if mode == "favs" and self._favs() else list(CLOCK_STYLES)
        pool = [k for k in pool if k != self.prefs.get("clock_style")] or pool
        key = random.choice(pool)
        self._day["style_of_day"] = key
        return key

    def surprise_me(self):
        """Random clock style + theme (+ sometimes rainbow / texture)."""
        self.prefs["clock_style"] = random.choice(list(CLOCK_STYLES))
        self.prefs["theme"]       = random.choice(list(THEMES))
        for k in ("slider_color", "custom_fg", "custom_accent", "custom_bg", "custom_border"):
            self.prefs[k] = None
        self.prefs["rainbow"] = random.random() < 0.18
        self.prefs["texture"] = random.choice(TEXTURES)
        self.prefs["font"]    = random.choice(FONTS)
        self._anim_state = {}
        save_prefs(self.prefs)
        self.apply_geometry()
        self.apply_theme()
        self._render_tab()
        self._snd("dice")
        self.root.after(30, self.fx_transition)

    def _pick_color(self, key, title):
        """Open the system colour chooser and store the result in prefs[key]."""
        P = self._palette(self._state())
        fallback = {"custom_fg": P["fg"], "custom_accent": P["fg2"], "custom_bg": P["bg"],
                    "custom_border": P["border"], "slider_color": P["bar"]}.get(key, "#ffffff")
        cur = self.prefs.get(key) or fallback
        pops = [w for w in (self.popup, self.root) if w is not None]
        self._no_top = True
        try:
            for w in pops:
                w.attributes("-topmost", False)
            res = colorchooser.askcolor(color=cur, title=title, parent=self.popup or self.root)
        finally:
            self._no_top = False
            for w in pops:
                try:
                    w.attributes("-topmost", True)
                except tk.TclError:
                    pass
        if res and res[1]:
            self._pref(key, res[1])

    # ── Progress bar ────────────────────────────────────────────────────────

    def _draw_progress_bar(self):
        c = self.progress_canvas
        if not self.prefs.get("show_slider", True) and not (
                self.prefs.get("show_remaining", True) or self.prefs.get("show_percent", True)):
            return
        S = self._state()
        P = self._palette(S)
        pct = S["pct"]

        # labels (updated only when they change, to avoid flicker)
        if S.get("off") and S["waiting"]:
            rem_txt = f"Day off · {DAY_TYPES[S['off']][0]}"
        elif S["waiting"]:
            rem_txt = f"Starts 0{IST_START_HOUR}:00"
        elif S["met"]:
            rem_txt = f"✓ Done  +{hms(S['el'] - TARGET_SECONDS)}"
        else:
            rem_txt = f"Left: {hms(TARGET_SECONDS - S['el'])}"
        rem_col = TARGET_MET_FG if S["met"] else P["muted"]
        pct_txt = f"{int(pct * 100)}%"
        if self._last.get("rem") != (rem_txt, rem_col):
            self.rem_lbl.config(text=rem_txt, fg=rem_col)
            self._last["rem"] = (rem_txt, rem_col)
        if self._last.get("pct") != (pct_txt, P["bar"]):
            self.pct_lbl.config(text=pct_txt, fg=P["bar"])
            self._last["pct"] = (pct_txt, P["bar"])

        if not self.prefs.get("show_slider", True):
            return
        w, h = c.winfo_width(), c.winfo_height()
        if w < 4:
            return
        if self._last.get("track") != P["track"]:
            c.configure(bg=P["track"])
            self._last["track"] = P["track"]
        c.delete("all")
        c.create_rectangle(0, 0, w, h, fill=P["track"], outline="")

        fw = int(w * pct)
        if fw > 0:
            if self.prefs.get("gradient_bar", True):
                n = max(1, min(fw, 40))
                for i in range(n):
                    x0, x1 = fw * i / n, fw * (i + 1) / n
                    col = lerp_color(P["bar"], P["bar2"], ((x0 + x1) / 2) / max(w, 1))
                    c.create_rectangle(x0, 0, x1 + 1, h, fill=col, outline="")
            else:
                c.create_rectangle(0, 0, fw, h, fill=P["bar"], outline="")
            if P["running"] and fw > 10:               # moving shimmer highlight
                pos = ((S["now"] * 0.55) % 1.35 - 0.15) * fw
                x0, x1 = max(0, pos - 9), min(fw, pos + 9)
                if x1 > x0:
                    c.create_rectangle(x0, 0, x1, max(1, h // 2),
                                       fill=lerp_color(P["bar"], P["white"], 0.55), outline="")
            c.create_rectangle(max(0, fw - 2), 0, fw, h, fill=lerp_color(P["bar"], P["white"], 0.7), outline="")

        if self.prefs.get("hour_ticks", True):
            for k in range(1, int(TARGET_SECONDS // 3600) + 1):
                x = w * k * 3600 / TARGET_SECONDS
                if 1 < x < w - 1:
                    c.create_line(x, 0, x, h, fill=P["bg"])


    # ── Days off ────────────────────────────────────────────────────────────

    def _is_off_today(self):
        return day_type(today_key()) is not None

    def _may_autostart(self):
        """True when the timer may start by itself: past 09:00, not paused, and today is NOT a day off."""
        return (ist_now().hour >= IST_START and not self._man_pause
                and not self._is_off_today())

    def _mark_day(self, key, t):
        """Mark a day as leave / holiday / weekend (t = None -> normal working day)."""
        set_day_type(key, t)
        save_days_off()
        self._snd("tab")
        self._refresh_day_state(today=(key == today_key()))
        self._export_month_for(key)

    def _refresh_day_state(self, today=True):
        """Apply a change in day marks: stop/start today's timer, keep files + UI in sync."""
        if today:
            if self._is_off_today():
                if self._active():
                    self._stop_seg("day_off")
            elif self._may_autostart() and not self._active():
                self._start_seg()
            self._celebrated = self._elapsed() >= TARGET_SECONDS      # no surprise confetti
        with self._lock:
            save_data(self._data)             # also refreshes this month's export folder
        self.apply_theme()
        self._render_tab()

    def _export_month_for(self, key):
        """Refresh the export folder of an already-archived past month after its marks changed."""
        try:
            y, m = int(key[0:4]), int(key[5:7])
            now = ist_now()
            path = LOG_DIR / f"{month_name(y, m)}.json"
            if (y, m) < (now.year, now.month) and path.exists():
                export_month_folder(y, m, json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            log_error("export_month_for:\n" + traceback.format_exc())

    def _set_auto_weekend(self, on):
        self.prefs["auto_weekend"] = bool(on)
        save_prefs(self.prefs)
        set_auto_weekend(on)
        self._refresh_day_state()

    def _set_brush(self, v):
        self._day_brush = v
        self._render_tab()

    def _cal_nav(self, delta):
        now = ist_now()
        y, m = self._cal_ym or (now.year, now.month)
        m += delta
        if m < 1:
            y, m = y - 1, 12
        elif m > 12:
            y, m = y + 1, 1
        self._cal_ym = (y, m)
        self._render_tab()

    def _cal_menu(self, event, key):
        """Right-click on a calendar day: pick its type from a small menu."""
        cur = day_type(key)
        try:
            title = datetime.strptime(key, "%Y-%m-%d").strftime("%a  %d %b %Y")
        except ValueError:
            title = key
        menu = tk.Menu(self.popup or self.root, tearoff=0, bd=0, bg=UI["card"], fg=UI["text"],
                       activebackground=UI["accent"], activeforeground="#06121f", font=("Segoe UI", 9))
        menu.add_command(label=title, state="disabled")
        menu.add_separator()
        for t, (lab, _short, col) in DAY_TYPES.items():
            menu.add_command(label=("✓  " if cur == t else "     ") + lab, foreground=col,
                             command=lambda t=t: self._mark_day(key, t))
        menu.add_separator()
        menu.add_command(label=("✓  " if cur is None else "     ") + "Working day",
                         command=lambda: self._mark_day(key, None))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()
            menu.after(1500, menu.destroy)

    def _cal_click(self, key):
        brush = self._day_brush
        t = brush if brush in DAY_TYPES else None
        if t is not None and _DAYS_OFF.get(key) == t:
            t = None                                   # tap the same mark again to remove it
        self._mark_day(key, t)

    def _month_off_counts(self, year, month):
        counts = {t: 0 for t in DAY_TYPES}
        for d in range(1, calendar.monthrange(year, month)[1] + 1):
            t = day_type(f"{year}-{month:02d}-{d:02d}")
            if t:
                counts[t] += 1
        return counts

    # ── Reset Today ─────────────────────────────────────────────────────────

    def _reset_today(self):
        if messagebox.askyesno("Reset Today", "Reset today's tracked floor time to 00:00:00?"):
            self._stop_seg("reset")
            with self._lock:
                self._day["elapsed"] = 0.0
                self._day["segments"] = []
                self._day.pop("carried_elapsed", None)
                self._log_event("reset_today")
                self._persist()
            self._resume_if_allowed()
            self.apply_theme()

    # ── Optional System Tray ────────────────────────────────────────────────

    # Tray callbacks run on pystray's own thread.  Touching Tk from there is unreliable, so they only
    # queue a function; the Tk thread picks it up every ~120 ms (see _drain_tray).
    def _tray_post(self, fn):
        self._tray_q.put(fn)

    def _drain_tray(self):
        try:
            while True:
                fn = self._tray_q.get_nowait()
                try:
                    fn()
                except Exception:
                    log_error("tray action:\n" + traceback.format_exc())
        except queue.Empty:
            pass
        except Exception:
            log_error("drain_tray:\n" + traceback.format_exc())
        if self._running:
            self.root.after(120, self._drain_tray)

    def _tray_mark(self, t):
        return lambda icon, item: self._tray_post(lambda: self._mark_day(today_key(), t))

    def _tray_checked(self, t):
        return lambda item: day_type(today_key()) == t

    def _tray_refresh(self):
        try:
            if self.tray is not None:
                self.tray.update_menu()
        except Exception:
            pass

    def _tray_notify(self, title, msg):
        try:
            if self.tray is not None:
                self.tray.notify(msg, title)
        except Exception:
            pass

    def toggle_overlay(self, show=None):
        """Hide the HUD window (the timer keeps counting) or bring it back.  Used by the tray menu."""
        show = self._overlay_hidden if show is None else show
        if show:
            self._overlay_hidden = False
            try:
                self.root.deiconify()
                self._hide_from_taskbar(self.root)
                self.root.attributes("-topmost", True)
                self.root.lift()
                self.apply_geometry()                       # re-place, re-clip and redraw
            except tk.TclError:
                pass
        else:
            if self.tray is None:                           # no tray icon = no way back, so never hide
                self.toast("Hiding needs the tray icon (pystray)", "#ff9d00", 2.4, sfx="warn")
                return
            self._close_popup()
            self._overlay_hidden = True
            try:
                self.root.withdraw()
            except tk.TclError:
                pass
        self._tray_refresh()

    def _open_settings(self):
        if self._overlay_hidden:
            self.toggle_overlay(True)
        if self.popup is None:
            self._show_popup()

    def _tray_loop(self):
        if not HAS_TRAY:
            return
        try:
            img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.ellipse([4, 4, 60, 60], fill="#0b1120", outline="#00e5ff", width=4)
            d.line([32, 32, 32, 13], fill="#ffffff", width=4)
            d.line([32, 32, 47, 39], fill="#ff2a85", width=4)
            post = self._tray_post
            self.tray = pystray.Icon(
                "ScreenTimeHUD", img, "Screen Time HUD",
                pystray.Menu(
                    pystray.MenuItem(lambda item: "Show Overlay" if self._overlay_hidden else "Hide Overlay",
                                     lambda i, it: post(self.toggle_overlay), default=True),
                    pystray.MenuItem("Bring to Front", lambda i, it: post(self._bring_to_front),
                                     visible=lambda item: not self._overlay_hidden),
                    pystray.MenuItem("Open Settings…", lambda i, it: post(self._open_settings)),
                    pystray.Menu.SEPARATOR,
                    pystray.MenuItem(lambda item: f"Install update v{self._pending_version()} and restart",
                                     lambda i, it: post(self.install_update),
                                     visible=lambda item: bool(self.updater.pending())),
                    pystray.MenuItem("Check for Updates", lambda i, it: post(lambda: self.check_updates(True))),
                    pystray.MenuItem("Pause / Resume", lambda i, it: post(self._toggle_pause)),
                    pystray.MenuItem("Mark Today", pystray.Menu(
                        pystray.MenuItem("Working day", self._tray_mark(None),      checked=self._tray_checked(None),      radio=True),
                        pystray.MenuItem("Leave",       self._tray_mark("leave"),   checked=self._tray_checked("leave"),   radio=True),
                        pystray.MenuItem("Holiday",     self._tray_mark("holiday"), checked=self._tray_checked("holiday"), radio=True),
                        pystray.MenuItem("Weekend",     self._tray_mark("weekend"), checked=self._tray_checked("weekend"), radio=True),
                    )),
                    pystray.MenuItem("Next Clock Style", lambda i, it: post(self.next_clock_style)),
                    pystray.MenuItem("Surprise Me", lambda i, it: post(self.surprise_me)),
                    pystray.MenuItem("Toggle Sound", lambda i, it: post(lambda: self._pref("sfx", not self.prefs.get("sfx", True), tab=True))),
                    pystray.MenuItem("Test Celebration", lambda i, it: post(lambda: self._celebrate(test=True))),
                    pystray.MenuItem("Reset Today",    lambda i, it: post(self._reset_today)),
                    pystray.Menu.SEPARATOR,
                    pystray.MenuItem(f"Version {APP_VERSION}  ·  {APP_AUTHOR}", lambda i, it: None, enabled=False),
                    pystray.MenuItem("Quit",           lambda i, it: post(self._quit)),
                )
            )
            self.tray.run()
        except Exception as e:
            log_error(f"tray error: {e}")

    # ── Updates, start-up, data import ──────────────────────────────────────

    def _pending_version(self):
        info = self.updater.pending()
        return info["version"] if info else ""

    def _upd_tick(self):
        try:
            if self.prefs.get("auto_update", True) and update_repo() and not self.updater.busy:
                if time.time() - float(self.prefs.get("update_last_check", 0) or 0) > UPDATE_CHECK_EVERY_S:
                    self.prefs["update_last_check"] = time.time()
                    save_prefs(self.prefs)
                    self.updater.check(download=True)
        except Exception:
            log_error("upd_tick:\n" + traceback.format_exc())
        if self._running:
            self.root.after(30 * 60 * 1000, self._upd_tick)

    def check_updates(self, download=True):
        self.prefs["update_last_check"] = time.time()
        save_prefs(self.prefs)
        self.updater.check(download=download)
        self._render_tab_if("app")

    def _render_tab_if(self, tab):
        if self.popup is not None and self._popup_tab == tab:
            self._render_tab()

    def _on_update_event(self, kind):
        """Runs on the Tk thread whenever the updater changes state."""
        up = self.updater
        if kind == "ready":
            v = self._pending_version() or (up.latest or {}).get("version", "")
            self._tray_refresh()
            self._tray_notify("Screen Time HUD update", f"Version {v} is downloaded. Tray menu > Install update and restart.")
            if not self._overlay_hidden:
                self.toast(f"Update v{v} downloaded  ·  Studio > App to install", "#34d399", 3.0, sfx="notify")
        elif kind == "error":
            self.prefs["update_last_check"] = time.time() - UPDATE_CHECK_EVERY_S + 3600       # retry in about an hour
            save_prefs(self.prefs)
        self._render_tab_if("app")

    def install_update(self):
        """Swap in the downloaded version and restart (the app saves its state first)."""
        if not self.updater.pending():
            self.toast("No update is downloaded yet", "#ff9d00", 2.0, sfx="warn")
            return
        try:
            self.toast("Installing update...", "#34d399", 2.0, sfx="notify")
            self.root.update_idletasks()
            if self.updater.apply():
                self._quit()
            else:
                self.toast("Update could not be installed", "#ff4d4d", 2.5, sfx="warn")
        except Exception:
            log_error("install_update:\n" + traceback.format_exc())
            self.toast("Update failed - see logs/error.log", "#ff4d4d", 2.5, sfx="warn")

    def _first_run_tasks(self):
        """Packaged app: replace the old Startup-folder shortcut by a registry entry; keep the entry's path fresh."""
        try:
            changed = False
            if FROZEN and not self.prefs.get("legacy_startup_migrated"):
                self.prefs["legacy_startup_migrated"] = True
                changed = True
                lnk = (Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
                       / "Startup" / "ScreenTimeHUD.lnk")
                if lnk.exists():
                    set_autostart(True)
                    lnk.unlink()
                    self._log_event("autostart_migrated")
            val = autostart_value()
            if val and val != _autostart_cmd():                   # the exe was moved: refresh the path
                set_autostart(True)
            if changed:
                save_prefs(self.prefs)
        except Exception:
            log_error("first_run_tasks:\n" + traceback.format_exc())

    def import_data(self):
        """Replace the current data with the logs / prefs of another folder (a backup of the current data is kept)."""
        from tkinter import filedialog
        d = filedialog.askdirectory(parent=self.popup, title="Pick the folder that contains 'logs' (and prefs.json)")
        if not d:
            return
        src = Path(d)
        logs = src / "logs" if (src / "logs").is_dir() else src
        if not (logs / "session_data.json").exists():
            messagebox.showwarning("Import data", "That folder has no logs/session_data.json, so it is not an old data folder.",
                                   parent=self.popup)
            return
        if not messagebox.askyesno("Import data",
                                   f"Replace your current data with the data from:\n{src}\n\n"
                                   f"Your current data is backed up first. The app restarts afterwards.",
                                   parent=self.popup):
            return
        prefs_src = src / "prefs.json" if (src / "prefs.json").exists() else (src.parent / "prefs.json")

        def do_import():
            stamp = ist_now().strftime("%Y%m%d_%H%M%S")
            bak = SCRIPT_DIR / f"backup_before_import_{stamp}"
            shutil.copytree(LOG_DIR, bak / "logs", dirs_exist_ok=True)
            if PREFS_FILE.exists():
                shutil.copy2(PREFS_FILE, bak / "prefs.json")
            shutil.copytree(logs, LOG_DIR, dirs_exist_ok=True)
            if prefs_src.exists():
                shutil.copy2(prefs_src, PREFS_FILE)
            upd_log(f"imported data from {src}; backup in {bak}")
            spawn_self()

        self._quit(then=do_import)

    def _tab_app(self, body):
        up = self.updater
        repo = update_repo()
        card = self._card(body, "ABOUT")
        tk.Label(card, text=f"Screen Time HUD   v{APP_VERSION}", fg=UI["text"], bg=UI["card"],
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(card, text=f"by {APP_AUTHOR}", fg="#38bdf8", bg=UI["card"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(card, text=("Packaged app" if FROZEN else "Running from source") + f"  ·  data folder:\n{SCRIPT_DIR}",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), justify="left",
                 wraplength=POP_W - 70).pack(anchor="w", pady=(2, 4))
        self._btn(card, "📁  Open data folder", lambda: os.startfile(str(SCRIPT_DIR)), fg=UI["text"],
                  font=("Segoe UI", 7, "bold")).pack(fill="x")

        card = self._card(body, "UPDATES")
        col = {"ready": "#34d399", "available": "#fbbf24", "error": "#ff6b6b", "downloading": "#38bdf8",
               "checking": "#38bdf8"}.get(up.status, UI["muted"])
        msg = up.message or ("Updates are checked automatically." if repo else "No update repository is configured in this build.")
        tk.Label(card, text=msg, fg=col, bg=UI["card"], font=("Segoe UI", 8, "bold"), justify="left",
                 wraplength=POP_W - 70).pack(anchor="w")
        if up.latest and up.latest.get("notes"):
            notes = "\n".join(up.latest["notes"].splitlines()[:7])[:600]
            tk.Label(card, text=notes, fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), justify="left",
                     wraplength=POP_W - 70).pack(anchor="w", pady=(3, 3))
        if up.pending():
            self._btn(card, f"⬇  Restart and install v{self._pending_version()}", self.install_update, selected=True,
                      font=("Segoe UI", 8, "bold"), pady=4).pack(fill="x", pady=(4, 2))
        elif up.status == "available" and FROZEN:
            self._btn(card, f"⬇  Download v{(up.latest or {}).get('version', '')}", lambda: self.check_updates(True),
                      selected=True, font=("Segoe UI", 8, "bold"), pady=4).pack(fill="x", pady=(4, 2))
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(2, 3))
        self._btn(row, "🔄  Check now" if not up.busy else "…  checking", lambda: None if up.busy else self.check_updates(True),
                  font=("Segoe UI", 7, "bold")).pack(side="left", expand=True, fill="x", padx=(0, 2))
        url = (up.latest or {}).get("url") or (f"https://github.com/{repo}/releases" if repo else "")
        if url.startswith("https://github.com/"):
            self._btn(row, "📝  Release page", lambda: __import__("webbrowser").open(url),
                      font=("Segoe UI", 7, "bold")).pack(side="left", expand=True, fill="x", padx=(2, 0))
        self._toggle_cb(card, "Check automatically and download updates", self.prefs.get("auto_update", True),
                        lambda v: self._pref("auto_update", v, tab=True)).pack(fill="x", pady=(3, 0))
        if repo:
            tk.Label(card, text=f"Source: github.com/{repo}", fg=UI["muted"], bg=UI["card"],
                     font=("Segoe UI", 6)).pack(anchor="w", pady=(3, 0))

        card = self._card(body, "STARTUP & DATA")
        self._toggle_cb(card, "Start with Windows", bool(autostart_value()), self._set_autostart_pref).pack(fill="x")
        self._btn(card, "📥  Import data from an older folder…", self.import_data, fg=UI["text"],
                  font=("Segoe UI", 7, "bold")).pack(fill="x", pady=(4, 0))

    def _set_autostart_pref(self, on):
        try:
            set_autostart(on)
        except Exception:
            log_error("autostart:\n" + traceback.format_exc())
        self._render_tab_if("app")

    def _hide_from_taskbar(self, win=None):
        """Mark a window as a TOOLWINDOW (no taskbar button, no Alt+Tab) so the app lives in the tray only."""
        if sys.platform != "win32" or win is None:
            return
        try:
            u32 = ctypes.windll.user32
            u32.GetParent.argtypes = [ctypes.c_void_p]
            u32.GetParent.restype = ctypes.c_void_p
            u32.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
            u32.GetWindowLongW.restype = ctypes.c_long
            u32.SetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_long]
            u32.SetWindowLongW.restype = ctypes.c_long
            u32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                         ctypes.c_int, ctypes.c_int, ctypes.c_uint]
            wid  = win.winfo_id()
            hwnd = u32.GetParent(wid) or wid
            ex   = u32.GetWindowLongW(hwnd, -20)                     # GWL_EXSTYLE
            new  = (ex | 0x00000080) & ~0x00040000                   # +TOOLWINDOW  -APPWINDOW
            if new != ex:
                u32.SetWindowLongW(hwnd, -20, new)
                # NOSIZE|NOMOVE|NOZORDER|NOACTIVATE|FRAMECHANGED
                u32.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x0037)
        except Exception:
            pass

    def _taskbar_guard(self):
        """Safety net: re-apply the tray-only style every few seconds (cheap no-op when already set)."""
        try:
            if not self._overlay_hidden:
                self._hide_from_taskbar(self.root)
            if self.popup is not None:
                self._hide_from_taskbar(self.popup)
        except Exception:
            pass
        try:
            self.root.after(5000, self._taskbar_guard)
        except Exception:
            pass

    def _keep_on_top(self):
        """Re-assert TOPMOST so the HUD stays above the taskbar (Windows raises the taskbar when it is clicked)."""
        if sys.platform != "win32" or getattr(self, "_no_top", False):
            return
        try:
            u32 = ctypes.windll.user32
            u32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                         ctypes.c_int, ctypes.c_int, ctypes.c_uint]
            for w in (self.root, self.popup):
                if w is None:
                    continue
                wid = w.winfo_id()
                hwnd = u32.GetParent(wid) or wid
                u32.SetWindowPos(hwnd, ctypes.c_void_p(-1), 0, 0, 0, 0, 0x0013)   # HWND_TOPMOST, NOSIZE|NOMOVE|NOACTIVATE
        except Exception:
            pass

    def _bring_to_front(self):
        if self._overlay_hidden:
            self.toggle_overlay(True)
            return
        self.root.deiconify()
        self.root.attributes("-topmost", True)
        self.root.lift()

    # ── EOD rule ────────────────────────────────────────────────────────────

    def _apply_eod_rule(self):
        """If the PC was shut down at/after 18:00 and is booted again the same day, start fresh.
        Quitting the HUD yourself (tray > Quit / the .bat restart), a lock, a crash or a pause
        never resets: the HUD simply resumes where it left off."""
        entry = self._data.get(today_key())
        if not entry:
            return
        if entry.get("last_stop_why") != "shutdown":
            return
        last = entry.get("last_shutdown_ist")
        if not last:
            return
        try:
            dt = datetime.strptime(last, "%Y-%m-%d %H:%M:%S IST")
            if dt.hour >= IST_EOD:
                # the timer starts again from zero, but the logbook keeps the earlier work time
                carried = float(entry.get("carried_elapsed", 0) or 0) + float(entry.get("elapsed", 0) or 0)
                fresh = {k: v for k, v in entry.items()
                         if k not in ("elapsed", "elapsed_hms", "segments", "last_stop_why",
                                      "last_shutdown_ist", "reset_reason")}
                fresh.update({
                    "elapsed": 0.0,
                    "segments": [],
                    "carried_elapsed": carried,
                    "reset_reason": f"EOD rule - last shutdown {last}; {hms_label(carried)} worked "
                                    f"before it is kept in the log",
                })
                self._data[today_key()] = fresh
        except ValueError:
            pass

    def _recover_unclean_exit(self):
        """The HUD was killed / crashed while counting: keep the time up to its last checkpoint."""
        fmt = "%Y-%m-%d %H:%M:%S IST"
        for entry in self._data.values():
            cp = entry.get("checkpoint") if isinstance(entry, dict) else None
            if not cp:
                continue
            try:
                a = datetime.strptime(cp["from"], fmt)
                b = datetime.strptime(cp["at"], fmt)
                entry["elapsed"] = float(entry.get("elapsed", 0)) + max(0.0, (b - a).total_seconds())
                entry.setdefault("segments", []).append({"from": cp["from"], "to": cp["at"], "why": "recovered"})
                entry["last_shutdown_ist"] = cp["at"]
                entry["last_stop_why"] = "recovered"
            except Exception:
                log_error("recover_unclean_exit:\n" + traceback.format_exc())
            entry.pop("checkpoint", None)

    # ── Day-log bookkeeping ─────────────────────────────────────────────────
    #
    # Every day entry in session_data.json carries, besides "elapsed"/"segments":
    #   first_login_ist / first_login_src   when the PC was first in use that day
    #   away[]        closed lock / sleep / sign-out / PC-off periods (from, to, secs)
    #   events[]      compact audit trail (logon, lock, unlock, sleep, wake, ...)
    #   last_active_ist, last_off_ist       when the day ended
    #   heartbeat_ist, session_open         crash detection (see _recover_unclean)
    #   voyage        today's One Piece route (see "ONE PIECE VOYAGE DATA")
    #   carried_elapsed                     work time kept from before an EOD reset

    def _init_day_fields(self, day):
        """Give a day entry every field the daily log needs (also seeds older days)."""
        day.setdefault("elapsed", 0.0)
        day.setdefault("segments", [])
        if "away" not in day:
            day["away"] = daily_log.legacy_away(day)
        day.setdefault("events", [])
        if not day.get("first_login_ist"):
            firsts = [daily_log.parse_ts(s.get("from")) for s in day["segments"]]
            firsts = [f for f in firsts if f]
            if firsts:
                day["first_login_ist"] = daily_log.fmt_ts(min(firsts))
                day["first_login_src"] = "estimated: first work segment"

    def _log_event(self, event, note="", when=None):
        with self._lock:
            ev = {"t": ist_str(when), "e": event}
            if note:
                ev["note"] = note
            evs = self._day.setdefault("events", [])
            evs.append(ev)
            if len(evs) > MAX_EVENTS:                      # keep the start of the day + the newest
                del evs[40:len(evs) - (MAX_EVENTS - 40)]

    def _mark_active(self, when, src):
        """The first moment the PC is in use each day becomes the 'logged on' time."""
        with self._lock:
            if not self._day.get("first_login_ist"):
                self._day["first_login_ist"] = ist_str(when)
                self._day["first_login_src"] = src

    def _recover_unclean(self):
        """
        Previous run ended without a clean shutdown (power cut, crash, task kill):
        close whatever was open at the last heartbeat so the log stays whole.
        """
        for k, e in self._data.items():
            if not isinstance(e, dict) or not e.get("session_open"):
                continue
            hb = e.get("heartbeat_ist")
            if not daily_log.parse_ts(hb):
                segs = e.get("segments") or []
                hb = segs[-1].get("to") if segs else None
            seg, away = e.pop("open_segment", None), e.pop("open_away", None)
            e.setdefault("segments", [])
            e.setdefault("away", [])
            e.setdefault("events", [])
            if hb:
                if seg and seg.get("from"):               # elapsed already includes it (snapshot)
                    e["segments"].append({"from": seg["from"], "to": hb, "why": "power_loss_recovered"})
                if away and daily_log.parse_ts(away.get("from")):
                    secs = (daily_log.parse_ts(hb) - daily_log.parse_ts(away["from"])).total_seconds()
                    rec = {"kind": away.get("kind", "lock"), "from": away["from"], "to": hb,
                           "duration_s": round(max(0.0, secs), 1), "ended_by": "power_loss"}
                    if away.get("counted"):
                        rec["counted"] = True
                    e["away"].append(rec)
                else:
                    e["last_active_ist"] = hb
                e["events"].append({"t": hb, "e": "unclean_exit",
                                    "note": "HUD/PC stopped without a clean shutdown; closed at last heartbeat"})
                e["last_off_ist"] = e["off_since_ist"] = hb
                e["ended_by"] = "power_loss"
                e["recovered"] = "power_loss"
                if k == today_key():
                    e["_recovered_hb"] = hb         # lets _note_session_start tell "PC off" from "HUD killed"
            e["session_open"] = False

    def _note_session_start(self):
        """HUD (re)started: record the Windows logon, close any 'PC off' gap, note the start."""
        now = ist_now()
        logon = daily_log.session_logon_time_ist()
        with self._lock:
            day = self._day
            first_run_of_logbook = not day["events"]
            on_today = logon is not None and logon.date() == now.date()
            on_at = logon if on_today else now

            # HUD was killed but the PC stayed on?  Then it was NOT a power loss.
            hb = daily_log.parse_ts(day.pop("_recovered_hb", None))
            if hb is not None and logon is not None and logon.replace(tzinfo=None) < hb:
                for f in ("last_off_ist", "off_since_ist", "ended_by"):
                    day.pop(f, None)
                day["recovered"] = "hud_killed"
                day["events"][-1:] = [{"t": daily_log.fmt_ts(hb), "e": "hud_stopped",
                                       "note": "HUD stopped unexpectedly; PC stayed on"}]

            off_from = daily_log.parse_ts(day.pop("off_since_ist", None))
            if off_from is None and first_run_of_logbook:
                off_from = daily_log.parse_ts(day.get("last_shutdown_ist"))    # pre-logbook data
            if off_from is not None:
                gap = (on_at.replace(tzinfo=None) - off_from).total_seconds()
                if gap >= daily_log.MIN_AWAY_S:
                    day["away"].append({"kind": "off", "from": daily_log.fmt_ts(off_from),
                                        "to": ist_str(on_at), "duration_s": round(gap, 1),
                                        "ended_by": "boot"})
            if on_today:
                ts = ist_str(logon)
                if not any(ev.get("e") == "logon" and ev.get("t") == ts for ev in day["events"]):
                    self._log_event("logon", "Windows session logon", when=logon)
                self._mark_active(logon, "windows logon")
            else:
                self._mark_active(now, "app start")
            self._log_event("hud_start", when=now)

    def _away_begin(self, kind, when=None, counted=False):
        """A lock / sleep / sign-out period starts."""
        when = when or ist_now()
        with self._lock:
            if self._away is not None:
                return
            prev = self._day["away"][-1] if self._day["away"] else None
            if prev and prev.get("ended_by") == "wake":     # lock screen showing up right after resume
                t1 = daily_log.parse_ts(prev.get("to"))
                if t1 and 0 <= (when.replace(tzinfo=None) - t1).total_seconds() <= 20:
                    self._day["away"].pop()
                    self._away = {"kind": prev["kind"], "from": prev["from"]}
                    return
            self._away = {"kind": kind, "from": ist_str(when)}
            if counted:
                self._away["counted"] = True
            self._day["last_active_ist"] = ist_str(when)

    def _away_end(self, ended_by, when=None):
        """The open lock / sleep period ends - store it."""
        when = when or ist_now()
        with self._lock:
            a = self._away
            if a is None:
                return
            t0 = daily_log.parse_ts(a["from"])
            secs = max(0.0, (when.replace(tzinfo=None) - t0).total_seconds()) if t0 else 0.0
            rec = {"kind": a["kind"], "from": a["from"], "to": ist_str(when),
                   "duration_s": round(secs, 1), "ended_by": ended_by}
            if a.get("counted"):
                rec["counted"] = True
            self._day["away"].append(rec)
            self._away = None

    # ── Persistence (one place that writes the live file) ───────────────────

    def _snapshot(self):
        """The data as it is RIGHT NOW: running segment + open lock period included."""
        with self._lock:
            now = datetime.now(timezone.utc)
            snap_day = dict(self._day)
            if self._seg_start is not None:
                snap_day["elapsed"] = self._day["elapsed"] + (now - self._seg_start).total_seconds()
                snap_day["open_segment"] = {"from": ist_str(self._seg_start.astimezone(IST))}
            if self._away is not None:
                snap_day["open_away"] = dict(self._away)
            snap = dict(self._data)
            snap[self._key] = snap_day
            return snap

    def _persist(self, export=True):
        """Write session_data.json (export=False: the cheap 30 s crash-safe heartbeat)."""
        try:
            with self._lock:
                now_s = ist_str()
                self._day["heartbeat_ist"] = now_s
                self._day["session_open"] = not self._clean_exit
                if self._away is None and not self._clean_exit:
                    self._day["last_active_ist"] = now_s
                save_data(self._snapshot(), export=export)
        except Exception:
            log_error("persist:\n" + traceback.format_exc())

    def _export_daily_log(self, wait=False):
        """Rebuild logs/daily_log.txt / .xlsx in the background (never blocks the HUD)."""
        if self._export_busy:
            return
        self._export_busy = True
        self._last_export_t = time.time()

        def work():
            try:
                with self._lock:
                    snap = copy.deepcopy(self._snapshot())
                    key = self._key
                res = daily_log.export_all(LOG_DIR, snap, TARGET_SECONDS, today_key=key,
                                           now=ist_now().replace(tzinfo=None),
                                           live_elapsed=snap[key].get("elapsed", 0.0))
                bad = {k: v for k, v in res.items() if k in ("txt", "xlsx") and v != "ok" and "locked" not in v}
                if bad and not self._export_warned:
                    self._export_warned = True
                    log_error(f"daily log export: {bad}")
            except Exception:
                log_error("daily log export:\n" + traceback.format_exc())
            finally:
                self._export_busy = False

        t = threading.Thread(target=work, daemon=True)
        t.start()
        if wait:
            t.join(4.0)

    # ── Segment helpers ─────────────────────────────────────────────────────

    def _can_run(self):
        """May floor time be counted right now?  (past 09:00, not paused, not a day off,
        awake, and not locked - unless lock time is set to count as floor time)"""
        return (self._running and not self._asleep and (not self._locked or self._lock_counted)
                and self._may_autostart())

    def _resume_if_allowed(self):
        if self._can_run():
            self._start_seg()

    def _start_seg(self):
        with self._lock:
            self._roll_day_if_needed()
            if self._seg_start is None:
                self._seg_start = datetime.now(timezone.utc)

    def _stop_seg(self, reason="pause"):
        """Flush the current open segment to disk immediately."""
        with self._lock:
            self._roll_day_if_needed()
            if self._seg_start is None:
                return
            now_utc = datetime.now(timezone.utc)
            now_ist = now_utc.astimezone(IST)
            delta   = (now_utc - self._seg_start).total_seconds()

            self._day["elapsed"] += delta
            self._day["segments"].append({
                "from": self._seg_start.astimezone(IST).strftime(TS_FMT),
                "to":   now_ist.strftime(TS_FMT),
                "why":  reason,
            })
            self._day["last_shutdown_ist"] = now_ist.strftime(TS_FMT)     # read by the EOD rule
            self._day["last_stop_why"] = reason
            self._seg_start = None
            self._persist()                  # immediate disk write

    def _elapsed(self) -> float:
        with self._lock:
            base = self._day["elapsed"]
            if self._seg_start is not None:
                base += (datetime.now(timezone.utc) - self._seg_start).total_seconds()
        return base

    def _active(self) -> bool:
        with self._lock:
            return self._seg_start is not None

    # ── Midnight roll-over ──────────────────────────────────────────────────

    def _roll_day_if_needed(self):
        if today_key() != self._key:
            self._roll_day()

    def _roll_day(self):
        """The date changed: close yesterday exactly at midnight, open today (also archives a month)."""
        with self._lock:
            new_key = today_key()
            if new_key == self._key:
                return
            now_i    = ist_now()
            midnight = now_i.replace(hour=0, minute=0, second=0, microsecond=0)
            mid_utc  = midnight.astimezone(timezone.utc)
            mid_s    = ist_str(midnight)
            mid_n    = midnight.replace(tzinfo=None)
            old      = self._day

            # yesterday gets the work segment up to midnight
            if self._seg_start is not None:
                if self._seg_start < mid_utc:
                    old["elapsed"] += (mid_utc - self._seg_start).total_seconds()
                    old["segments"].append({"from": ist_str(self._seg_start.astimezone(IST)),
                                            "to": mid_s, "why": "midnight"})
                self._seg_start = None

            # a lock that spans midnight is split between the two days
            carry_away = None
            if self._away is not None:
                a, t0 = self._away, daily_log.parse_ts(self._away["from"])
                if t0 and t0 < mid_n:
                    rec = {"kind": a["kind"], "from": a["from"], "to": mid_s,
                           "duration_s": round((mid_n - t0).total_seconds(), 1), "ended_by": "midnight"}
                    if a.get("counted"):
                        rec["counted"] = True
                    old["away"].append(rec)
                    carry_away = {"kind": a["kind"], "from": mid_s}
                    if a.get("counted"):
                        carry_away["counted"] = True
                else:
                    carry_away = a
                self._away = None
            else:
                old["last_active_ist"] = mid_s
            old["session_open"] = False
            self._log_event("day_end_midnight", when=midnight)

            self._data = archive_old_months(self._data)       # archives a finished month
            nd = self._data.get(new_key)                      # never overwrite an existing day
            if not isinstance(nd, dict):                      # (e.g. the PC clock was set back)
                nd = self._data[new_key] = {"elapsed": 0.0, "segments": []}
            self._key, self._day = new_key, nd
            self._init_day_fields(nd)
            self._ensure_voyage()                             # new day -> new voyage
            self._ensure_hq_match()                           # ... and a new Haikyuu fixture
            _sod = self._pick_daily_style()                   # ... and, optionally, a new clock style
            if _sod:
                self.root.after(0, lambda k=_sod: self.set_clock_style(k, quiet=True))
            self._away = carry_away
            if carry_away is None:
                self._mark_active(midnight, "session continued past midnight")
                self._day_start = midnight
            self._log_event("new_day", when=midnight)
            self._arch_cache.clear()
            self._celebrated = False
            self._last_hour, self._last_break, self._warned = 0, 0, False
            self._persist()
        self._resume_if_allowed()
        self._export_daily_log()
        try:
            self.root.after(0, self.apply_theme)
        except Exception:
            pass

    # ── Event handlers (called from the Windows watcher thread) ─────────────

    def _on_lock(self, reason="lock"):
        counted = False
        if reason == "lock":
            if self._lock_dt is None:
                self._lock_dt = datetime.now(timezone.utc)        # Win+L lock started
            self._lock_counted = counted = bool(self.prefs.get("count_lock_time", False))
        self._locked = True
        if not counted:                    # "count lock time" on: the running segment just keeps going
            self._stop_seg(reason)
        with self._lock:
            self._away_begin("logoff" if reason == "logoff" else "lock", counted=counted)
            self._log_event(reason, "counted as floor time" if counted else "")
        self._persist()
        self._export_daily_log()
        self.root.after(0, self.apply_theme)

    def _on_unlock(self):
        now = ist_now()
        with self._lock:
            if self._lock_dt is not None:          # keep the older lock_events record too
                unlock_utc = datetime.now(timezone.utc)
                duration   = (unlock_utc - self._lock_dt).total_seconds()
                self._day.setdefault("lock_events", []).append({
                    "lock_start":   self._lock_dt.astimezone(IST).strftime(TS_FMT),
                    "lock_end":     unlock_utc.astimezone(IST).strftime(TS_FMT),
                    "counted":      self._lock_counted,
                    "duration_s":   round(duration, 1),
                    "duration_hms": hms_label(duration),
                })
                self._lock_dt = None
            self._locked = False
            self._lock_counted = False
            self._asleep = False                  # being unlocked implies the PC is awake
            self._away_end("unlock", now)
            self._log_event("unlock", when=now)
            self._mark_active(now, "unlock")
        self._resume_if_allowed()
        self._persist()
        self._export_daily_log()
        self.root.after(0, self.apply_theme)

    def _on_sleep(self):
        self._sleep_dt = datetime.now(timezone.utc)
        self._asleep = True
        self._stop_seg("sleep")
        with self._lock:
            self._away_begin("sleep")
            self._log_event("sleep")
        self._persist()
        self._export_daily_log()
        self.root.after(0, self.apply_theme)

    def _on_wake(self):
        now = ist_now()
        self._asleep = False
        with self._lock:
            if self._sleep_dt is not None:        # keep the older sleep_events record too
                wake_utc  = datetime.now(timezone.utc)
                duration  = (wake_utc - self._sleep_dt).total_seconds()
                self._day.setdefault("sleep_events", []).append({
                    "sleep_start": self._sleep_dt.astimezone(IST).strftime(TS_FMT),
                    "sleep_end":   wake_utc.astimezone(IST).strftime(TS_FMT),
                    "duration_s":  round(duration, 1),
                    "duration_hms": hms_label(duration),
                })
                self._sleep_dt = None
            self._log_event("wake", when=now)
            if not self._locked:                  # lock screen still up -> the away period continues
                self._away_end("wake", now)
                self._mark_active(now, "wake")
        self._resume_if_allowed()
        self._persist()
        self._export_daily_log()
        self.root.after(0, self.apply_theme)

    _shutdown_called = False

    def _shutdown(self, why="shutdown"):
        """
        why = 'shutdown' | 'logoff'  Windows is ending the session (PC goes off)
              'quit' | 'exit'        the HUD itself is closing (PC stays on)
        """
        if self._shutdown_called:
            return
        self._shutdown_called = True
        self._running = False
        now = ist_now()
        os_end = why in ("shutdown", "logoff")
        self._stop_seg(why if os_end else "app_quit")
        with self._lock:
            self._away_end(why, now)              # closes a lock that was still open
            if os_end:
                self._day["last_off_ist"] = ist_str(now)
                self._day["off_since_ist"] = ist_str(now)
                self._day.pop("ended_by", None)
                if why == "shutdown":             # the EOD rule looks at these two
                    self._day["last_stop_why"] = "shutdown"
                    self._day["last_shutdown_ist"] = ist_str(now)
            self._log_event(why, when=now)
            self._clean_exit = True
            self._persist()
        self._export_daily_log(wait=True)

    # ── Background threads ──────────────────────────────────────────────────

    def _hour_loop(self):
        """Wakes exactly at 09:00 IST to begin counting."""
        while self._running:
            n = ist_now()
            if n.hour < IST_START:
                wake  = n.replace(hour=IST_START, minute=0, second=5, microsecond=0)
                secs  = (wake - n).total_seconds()
                time.sleep(max(1, secs))
                if self._can_run():
                    self._start_seg()
                    self.root.after(0, self.apply_theme)
            time.sleep(30)

    # ── Manual office entry time ────────────────────────────────────────────

    def _set_manual_entry_time(self):
        self._close_popup()

        answer = simpledialog.askstring(
            "Office Entry Time",
            "Enter the time you arrived at the office\n(24h format, e.g. 09:15):",
            parent=self.root)
        if not answer:
            return
        try:
            now_i = ist_now()
            parts = answer.strip().split(":")
            entered_dt = now_i.replace(
                hour=int(parts[0]), minute=int(parts[1]),
                second=0, microsecond=0)
        except Exception:
            messagebox.showerror("Invalid Time", f"Could not parse '{answer}'. Use HH:MM (24h).")
            return

        if entered_dt > ist_now():
            messagebox.showerror("Invalid Time", "Entry time cannot be in the future.")
            return

        # 1. Stop any current segment
        self._stop_seg("manual_entry_adjustment")

        # 2. Calculate exact time elapsed since entered time
        duration = (ist_now() - entered_dt).total_seconds()

        with self._lock:
            # Set today's elapsed to the backfilled duration
            self._day["elapsed"] = duration

            # Record the backfilled block in segments
            self._day["segments"].append({
                "from": entered_dt.strftime("%Y-%m-%d %H:%M:%S IST"),
                "to":   ist_now().strftime("%Y-%m-%d %H:%M:%S IST"),
                "why":  "manual_entry_backfill",
            })

            # Update day start for daytime stats + the logbook's "logged on" time
            if entered_dt < self._day_start:
                self._day_start = entered_dt
            self._day["first_login_ist"] = entered_dt.strftime(TS_FMT)
            self._day["first_login_src"] = "set manually"
            self._log_event("arrival_set_manually", entered_dt.strftime("%H:%M"))

            # 3. Start a fresh segment from right now so the timer continues ticking forward
            self._seg_start = datetime.now(timezone.utc)
            self._persist()

        self.apply_theme()
        messagebox.showinfo(
            "Entry Time Set",
            f"Office entry time set to: {answer.strip()}\n"
            f"Elapsed floor time now: {hms(self._elapsed())}")


    # ── Drawing toolkit ─────────────────────────────────────────────────────

    def _f(self, px, bold=True):
        return (self.prefs.get("font", "Consolas"), -max(6, int(px)), "bold" if bold else "normal")

    def _font_obj(self, px, bold=True):
        key = (self.prefs.get("font", "Consolas"), int(px), bold)
        f = self._font_cache.get(key)
        if f is None:
            f = tkfont.Font(family=key[0], size=-key[1], weight="bold" if bold else "normal")
            self._font_cache[key] = f
        return f

    def _fit(self, text, max_w, max_px, bold=True):
        """Largest pixel font size (<= max_px) whose rendering of text fits max_w."""
        key = (self.prefs.get("font", "Consolas"), len(text), int(max_w), int(max_px), bold)
        px = self._fit_cache.get(key)
        if px is None:
            px = max(7, int(max_px))
            while px > 7 and self._font_obj(px, bold).measure(text) > max_w:
                px -= 1
            self._fit_cache[key] = px
        return px

    def _text(self, c, x, y, text, px, fill, P, anchor="center", bold=True, halo=1):
        """Text with a soft glow (layered offsets) when the HUD is running."""
        font = self._f(px, bold)
        if P["running"] and self.prefs.get("glitch", True) and (time.time() % 11.0) < 0.12:
            for gx, gc in ((-2, "#ff2a6d"), (2, "#05d9e8")):          # chromatic-aberration flicker
                c.create_text(x + gx, y, text=text, fill=lerp_color(P["bg"], gc, 0.75), font=font, anchor=anchor)
        if P["glowing"]:
            g1 = lerp_color(P["bg"], fill, 0.30)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                c.create_text(x + dx, y + dy, text=text, fill=g1, font=font, anchor=anchor)
            if halo > 1:
                g2 = lerp_color(P["bg"], fill, 0.14)
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1.5, -1.5), (1.5, 1.5), (-1.5, 1.5), (1.5, -1.5)):
                    c.create_text(x + dx, y + dy, text=text, fill=g2, font=font, anchor=anchor)
        else:
            c.create_text(x + 1, y + 1, text=text, fill=P["bg"], font=font, anchor=anchor)
        c.create_text(x, y, text=text, fill=fill, font=font, anchor=anchor)

    def _side_text(self, c, x0, w, h, S, P):
        """Time + caption block used by the 'icon on the left' styles."""
        avail = max(20, w - x0 - 4)
        px = self._fit(S["text"], avail, h * 0.30)
        two_lines = h >= 48
        self._text(c, x0, h / 2 - (px * 0.55 if two_lines else 0), S["text"], px, P["fg"], P, anchor="w")
        if two_lines:
            cap = self._caption_text(S)
            cpx = self._fit(cap, avail, max(8, px * 0.62), bold=False)
            c.create_text(x0, h / 2 + px * 0.75, text=cap, fill=P["bar"] if P["running"] else P["muted"],
                          font=self._f(cpx, False), anchor="w")

    def _caption_text(self, S):
        """The small line under the time: '55% · done ~18:12' / '55% of 8h 30m' / '3h 49m left'."""
        if S.get("off") and S["waiting"]:
            return f"enjoy your {DAY_TYPES[S['off']][0].lower()}"
        if S["waiting"]:
            return "waiting for 9 AM"
        if S["met"]:
            return "TARGET MET!"
        pc = int(S["pct"] * 100)
        mode = self.prefs.get("caption_mode", "eta")
        if mode == "of":
            return f"{pc}% of {hm_label(TARGET_SECONDS // 60)}"
        left = max(0.0, TARGET_SECONDS - S["el"])
        if mode == "left":
            return f"{hm_label(int(left // 60))} left"
        if not S["active"]:
            return f"{pc}% · paused"
        return f"{pc}% · done ~{(ist_now() + timedelta(seconds=left)):%H:%M}"

    def _arc_progress(self, c, cx, cy, r, pct, P, width, segs=48):
        """Gradient progress ring (clockwise from 12 o'clock) with a glowing head."""
        bbox = (cx - r, cy - r, cx + r, cy + r)
        c.create_oval(*bbox, outline=P["track"], width=width)
        total = 359.9 * pct
        if total <= 0.4:
            return
        step, done = 360.0 / segs, 0.0
        while done < total - 0.01:
            span = min(step, total - done)
            c.create_arc(*bbox, start=90 - done, extent=-(span + 0.9), style="arc",
                         outline=lerp_color(P["bar"], P["bar2"], done / 360.0), width=width)
            done += span
        hx, hy = polar(cx, cy, r, total)
        hr = max(1.5, width * 0.62)
        c.create_oval(hx - hr, hy - hr, hx + hr, hy + hr,
                      fill=lerp_color(P["bar2"], P["white"], 0.65), outline="")

    def _draw_texture(self, c, w, h, P):
        t = self.prefs.get("texture", "none")
        if t == "grid":
            col = lerp_color(P["bg"], P["fg"], 0.07)
            step = max(6, int(8 * self.prefs["scale"]))
            for x in range(0, w, step):
                c.create_line(x, 0, x, h, fill=col)
            for y in range(0, h, step):
                c.create_line(0, y, w, y, fill=col)
        elif t == "scan":
            col = lerp_color(P["bg"], "#000000", 0.35)
            for y in range(0, h, 3):
                c.create_line(0, y, w, y, fill=col)
        elif t == "dots":
            col = lerp_color(P["bg"], P["fg"], 0.16)
            step = max(6, int(8 * self.prefs["scale"]))
            for x in range(step // 2, w, step):
                for y in range(step // 2, h, step):
                    c.create_rectangle(x, y, x + 1, y + 1, fill=col, outline="")

    # ── Clock-style rendering engine ────────────────────────────────────────

    def _render_style(self):
        c = self.style_canvas
        try:
            if not c.winfo_exists():
                return
        except tk.TclError:
            return
        w, h = c.winfo_width(), c.winfo_height()
        if w < 4 or h < 4:
            return
        S = self._state()
        P = self._palette(S)
        now = S["now"]
        dt = max(0.0, min(0.25, now - self._frame_t))
        self._frame_t = now
        if P["running"]:
            self._aclock += dt
        S["t"], S["dt"] = self._aclock, dt                     # t only advances while running
        if self._last.get("cbg") != P["bg"]:
            c.configure(bg=P["bg"])
            self._last["cbg"] = P["bg"]
        c.delete("all")
        self._draw_texture(c, w, h, P)

        style = self.prefs.get("clock_style", "digital")
        fn = self._draw_digital if S["waiting"] else getattr(self, "_draw_" + style, self._draw_digital)
        try:
            fn(c, w, h, S, P)
        except tk.TclError:
            raise
        except Exception:
            log_error(f"draw_{style}:\n" + traceback.format_exc())
        self._draw_ambient(c, w, h, S, P)
        self._draw_toast(c, w, h, S, P)          # banner sits under the particles so fireworks stay visible
        self._draw_fx(c, w, h, P, S)
        self._draw_glitch(c, w, h, P)

    def _draw_digital(self, c, w, h, S, P):
        """Classic LCD-style digits with soft glow."""
        px = self._fit(S["text"], w * 0.94, h * 0.84)
        self._text(c, w / 2, h / 2, S["text"], px, P["fg"], P)

    def _draw_neon(self, c, w, h, S, P):
        """Glowing neon-tube sign with a hot white core and flicker."""
        text = S["text"]
        px = self._fit(text, w * 0.90, h * 0.74)
        y = h / 2 - 2
        core = lerp_color(P["fg"], P["white"], 0.62)
        if P["running"] and int(S["now"] * 9) % 41 == 0:          # rare flicker
            core = lerp_color(P["bg"], core, 0.55)
        font = self._f(px)
        if P["running"] and self.prefs.get("glow", True):
            rings = [(3.0, 0.07), (2.2, 0.13), (1.4, 0.26)]
            for rad, a in rings:
                col = lerp_color(P["bg"], P["fg"], a)
                for k in range(10):
                    ang = k * math.tau / 10
                    c.create_text(w / 2 + math.cos(ang) * rad, y + math.sin(ang) * rad,
                                  text=text, fill=col, font=font)
        c.create_text(w / 2, y, text=text, fill=P["fg"] if not P["running"] else lerp_color(P["fg"], core, 0.55), font=font)
        if P["running"]:
            c.create_text(w / 2, y, text=text, fill=core, font=font)
        # glowing underline tube
        n, x0, x1 = 24, w * 0.10, w * 0.90
        for i in range(n):
            xa = x0 + (x1 - x0) * i / n
            xb = x0 + (x1 - x0) * (i + 1) / n
            c.create_line(xa, h - 3, xb + 1, h - 3, width=2, fill=lerp_color(P["fg"], P["fg2"], i / n))

    def _draw_flip(self, c, w, h, S, P):
        """Split-flap flip-clock cards with an animated flip."""
        text = S["clock"]
        st = self._anim_state.setdefault("flip", {"prev": "", "changed": {}})
        now = S["now"]
        if st["prev"] != text and len(st["prev"]) == len(text):
            for i, (a, b) in enumerate(zip(st["prev"], text)):
                if a != b:
                    st["changed"][i] = {"old": a, "new": b, "start": now}
        st["prev"] = text

        n = max(len(text), 1)
        card_w = w / n
        px = max(8, h * 0.62)
        card_top = lerp_color(P["bg"], P["fg"], 0.17)
        card_bot = lerp_color(P["bg"], P["fg"], 0.09)
        for i, ch in enumerate(text):
            cx = card_w * i + card_w / 2
            if ch == ":":
                for dy in (-h * 0.16, h * 0.16):
                    c.create_oval(cx - 1.8, h / 2 + dy - 1.8, cx + 1.8, h / 2 + dy + 1.8, fill=P["fg"], outline="")
                continue
            anim = st["changed"].get(i)
            scale, shown = 1.0, ch
            if anim:
                p = (now - anim["start"]) / FLIP_ANIM_SECS
                if p >= 1.0:
                    del st["changed"][i]
                else:
                    scale = abs(math.cos(min(p, 1.0) * math.pi))
                    shown = anim["old"] if p < 0.5 else anim["new"]
            half = max(1.0, h * 0.43 * scale)
            pad = card_w * 0.07
            x0, x1 = cx - card_w / 2 + pad, cx + card_w / 2 - pad
            c.create_polygon(rrect_points(x0, h / 2 - half, x1, h / 2, 3), smooth=True,
                             fill=card_top, outline=P["accent"])
            c.create_polygon(rrect_points(x0, h / 2, x1, h / 2 + half, 3), smooth=True,
                             fill=card_bot, outline=P["accent"])
            if scale > 0.2:
                c.create_text(cx, h / 2, text=shown, fill=P["fg"], font=self._f(px * scale))
            c.create_line(x0, h / 2, x1, h / 2, fill=P["bg"], width=2)

    def _draw_hourglass(self, c, w, h, S, P):
        """Animated sand timer: sand drains into the bottom bulb."""
        pct, active = S["pct"], S["active"]
        icon_w = min(h * 0.9, w * 0.30)
        icon_h = h * 0.86
        cx = icon_w / 2 + 4
        top_y = (h - icon_h) / 2
        bot_y = top_y + icon_h
        neck_y = h / 2
        half_w = icon_w / 2
        c.create_polygon(cx - half_w, top_y, cx + half_w, top_y, cx, neck_y,
                         outline=P["accent"], fill="", width=1.5)
        c.create_polygon(cx - half_w, bot_y, cx + half_w, bot_y, cx, neck_y,
                         outline=P["accent"], fill="", width=1.5)
        c.create_line(cx - half_w - 2, top_y, cx + half_w + 2, top_y, fill=P["accent"], width=2)
        c.create_line(cx - half_w - 2, bot_y, cx + half_w + 2, bot_y, fill=P["accent"], width=2)
        remaining = max(0.0, 1.0 - pct)
        sand = P["bar"]
        if remaining > 0.01:
            rh = (neck_y - top_y) * math.sqrt(remaining)
            rw = half_w * math.sqrt(remaining)
            c.create_polygon(cx - rw, neck_y - rh, cx + rw, neck_y - rh, cx, neck_y,
                             fill=lerp_color(sand, P["bg"], 0.25), outline="")
        if pct > 0.01:
            ph = (bot_y - neck_y) * math.sqrt(pct)
            pw = half_w * math.sqrt(pct)
            c.create_polygon(cx - pw, bot_y, cx + pw, bot_y, cx, bot_y - ph, fill=sand, outline="")
        if active and 0.01 < pct < 0.999:
            t = S["now"]
            for i in range(4):
                phase = (t * 2.4 + i * 0.7) % 1.0
                gy = neck_y - 2 + phase * (bot_y - neck_y) * 0.7
                gx = cx + math.sin(t * 6 + i) * 1.1
                c.create_oval(gx - 1, gy - 1, gx + 1, gy + 1, fill=sand, outline="")
        self._side_text(c, icon_w + 16, w, h, S, P)

    def _draw_ring(self, c, w, h, S, P):
        """Circular gradient ring that sweeps clockwise as the day fills up."""
        d = min(w, h) - 6
        cx, cy = w / 2, h / 2
        r = d / 2 - 2
        width = max(3, d * 0.10)
        self._arc_progress(c, cx, cy, r, S["pct"], P, width)
        text = S["text"]
        parts = text.split(":")
        inner = d * 0.62
        if len(parts) == 3:
            px = self._fit(f"{parts[0]}:{parts[1]}", inner, d * 0.24)
            self._text(c, cx, cy - px * 0.42, f"{parts[0]}:{parts[1]}", px, P["fg"], P)
            c.create_text(cx, cy + px * 0.78, text=parts[2], fill=P["fg2"],
                          font=self._f(max(7, px * 0.62)))
        else:
            px = self._fit(text, inner, d * 0.22)
            self._text(c, cx, cy, text, px, P["fg"], P)

    def _draw_analog(self, c, w, h, S, P):
        """Analog dial of elapsed time, gradient progress rim, sweeping second hand."""
        d = min(h - 4, w * 0.5)
        r = d / 2
        cx, cy = r + 4, h / 2
        width = max(2.5, r * 0.11)
        self._arc_progress(c, cx, cy, r - 1.5, S["pct"], P, width)
        face = r - 1.5 - width * 0.9
        c.create_oval(cx - face, cy - face, cx + face, cy + face, fill=P["card"], outline="")
        for i in range(12):
            ang = i * 30
            major = i % 3 == 0
            x0, y0 = polar(cx, cy, face - 1, ang)
            x1, y1 = polar(cx, cy, face - (5 if major else 3), ang)
            c.create_line(x0, y0, x1, y1, fill=P["fg"] if major else P["dim"], width=2 if major else 1)
        sh = S["shown"]
        a_h = ((sh / 3600.0) % 12) * 30
        a_m = ((sh / 60.0) % 60) * 6
        a_s = (sh % 60) * 6
        hx, hy = polar(cx, cy, face * 0.50, a_h)
        mx, my = polar(cx, cy, face * 0.74, a_m)
        sx, sy = polar(cx, cy, face * 0.84, a_s)
        tx, ty = polar(cx, cy, -face * 0.18, a_s)
        c.create_line(cx, cy, hx, hy, fill=P["fg"], width=3, capstyle="round")
        c.create_line(cx, cy, mx, my, fill=lerp_color(P["fg"], P["white"], 0.35), width=2, capstyle="round")
        c.create_line(tx, ty, sx, sy, fill=P["fg2"], width=1)
        c.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=P["fg2"], outline=P["bg"])
        self._side_text(c, d + 14, w, h, S, P)

    def _draw_segment(self, c, w, h, S, P):
        """True seven-segment display with ghost segments and a blinking colon."""
        text = S["clock"] if not S["over"] else "+" + S["clock"]
        SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
               "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
        dh = h * 0.82
        dw = dh * 0.55
        gap = dw * 0.20
        colon_w = dw * 0.40
        widths = [dw if ch.isdigit() else colon_w for ch in text]
        total = sum(widths) + gap * (len(text) - 1)
        k = min(1.0, (w - 8) / total) if total else 1.0
        dh, dw, gap, colon_w = dh * k, dw * k, gap * k, colon_w * k
        widths = [wd * k for wd in widths]
        total = sum(widths) + gap * (len(text) - 1)
        t = max(2.0, dh * 0.13)
        slant = 0.10
        x = (w - total) / 2
        y0 = (h - dh) / 2
        ghost = lerp_color(P["bg"], P["fg"], 0.08)
        blink_on = (int(S["now"] * 2) % 2 == 0) or not P["running"]

        def sk(px, py):                       # italic slant → (x, y)
            return px + (y0 + dh - py) * slant, py

        def hs(xa, xb, yy):
            pts = [(xa, yy), (xa + t / 2, yy - t / 2), (xb - t / 2, yy - t / 2),
                   (xb, yy), (xb - t / 2, yy + t / 2), (xa + t / 2, yy + t / 2)]
            return [v for p in pts for v in sk(*p)]

        def vs(xx, ya, yb):
            pts = [(xx, ya), (xx + t / 2, ya + t / 2), (xx + t / 2, yb - t / 2),
                   (xx, yb), (xx - t / 2, yb - t / 2), (xx - t / 2, ya + t / 2)]
            return [v for p in pts for v in sk(*p)]

        for ch, wd in zip(text, widths):
            if ch.isdigit():
                xl, xr = x + t / 2, x + wd - t / 2
                yt, ym, yb = y0 + t / 2, y0 + dh / 2, y0 + dh - t / 2
                m = t * 0.62
                polys = {
                    "a": hs(xl + m, xr - m, yt), "g": hs(xl + m, xr - m, ym), "d": hs(xl + m, xr - m, yb),
                    "f": vs(xl, yt + m, ym - m), "b": vs(xr, yt + m, ym - m),
                    "e": vs(xl, ym + m, yb - m), "c": vs(xr, ym + m, yb - m),
                }
                for name, pts in polys.items():                  # unlit ghosts first ...
                    if name not in SEG[ch]:
                        c.create_polygon(pts, fill=ghost, outline="")
                for name, pts in polys.items():                  # ... then glow + lit segments on top
                    if name in SEG[ch]:
                        if P["glowing"]:
                            c.create_polygon(pts, fill="", outline=lerp_color(P["bg"], P["fg"], 0.22), width=3)
                        c.create_polygon(pts, fill=P["fg"], outline="")
            elif ch == ":":
                col = P["fg2"] if blink_on else ghost
                for fy in (0.32, 0.68):
                    px_, py_ = sk(x + wd / 2, y0 + dh * fy)
                    c.create_rectangle(px_ - t / 2, py_ - t / 2, px_ + t / 2, py_ + t / 2, fill=col, outline="")
            elif ch == "+":
                px_, py_ = sk(x + wd / 2, y0 + dh / 2)
                c.create_line(px_ - t, py_, px_ + t, py_, fill=P["fg"], width=2)
                c.create_line(px_, py_ - t, px_, py_ + t, fill=P["fg"], width=2)
            x += wd + gap

    def _draw_binary(self, c, w, h, S, P):
        """BCD binary clock: each column is one decimal digit."""
        digits = [S["h"] // 10, S["h"] % 10, S["m"] // 10, S["m"] % 10, S["s"] // 10, S["s"] % 10]
        bits_needed = [2, 4, 3, 4, 3, 4]
        cols_col = [P["fg"], P["fg"], P["fg2"], P["fg2"], P["bar"], P["bar"]]
        if self.prefs.get("time_format") == "hm":
            digits, bits_needed, cols_col = digits[:4], bits_needed[:4], cols_col[:4]
        n = len(digits)
        rows = 4
        lab = max(9.0, h * 0.20)                                    # label row under the dots
        r = max(2.5, min((h - 8 - lab) / (rows * 2.5), (w - 8) / (n * 2.9 + 0.8)))
        pitch = r * 2.5
        pair_gap = r * 1.0 if n > 2 else 0
        total_w = n * pitch + pair_gap * (n // 2 - 1)
        x0 = (w - total_w) / 2 + pitch / 2
        y_bottom = 4 + r + (rows - 1) * pitch
        lpx = max(7, int(lab * 0.85))
        for i, dgt in enumerate(digits):
            cx = x0 + i * pitch + (i // 2) * pair_gap
            for b in range(bits_needed[i]):
                weight = 1 << b                                    # 1,2,4,8 from the bottom up
                cy = y_bottom - b * pitch
                lit = bool(dgt & weight)
                if lit and P["glowing"]:
                    c.create_oval(cx - r * 1.5, cy - r * 1.5, cx + r * 1.5, cy + r * 1.5,
                                  fill=lerp_color(P["bg"], cols_col[i], 0.28), outline="")
                c.create_oval(cx - r, cy - r, cx + r, cy + r,
                              fill=cols_col[i] if lit else P["ghost"], outline="")
                if lit:
                    c.create_oval(cx - r * 0.45, cy - r * 0.55, cx - r * 0.05, cy - r * 0.15,
                                  fill=lerp_color(cols_col[i], P["white"], 0.6), outline="")
            c.create_text(cx, y_bottom + r + lab * 0.55, text=str(dgt), fill=cols_col[i], font=self._f(lpx))
        tags = (("H", 0), ("M", 2), ("S", 4))
        for tg, i0 in tags:                                         # H / M / S tags on the side
            if i0 < n:
                xa = x0 + i0 * pitch + (i0 // 2) * pair_gap - pitch * 0.5
                c.create_text(xa - 2, 6, text=tg, fill=P["muted"], font=self._f(max(6, int(lpx * 0.8)), False), anchor="e")

    def _draw_orbit(self, c, w, h, S, P):
        """Planets orbit a pulsing sun: outer = day progress, middle = minutes, inner = seconds."""
        d = min(h - 4, w * 0.5)
        R = d / 2
        cx, cy = R + 4, h / 2
        sh, pct, now = S["shown"], S["pct"], S["now"]
        rings = [(R - 2, S["pct"] * 360, P["fg"], max(2.4, R * 0.09)),
                 (R * 0.66, (sh / 60.0 % 60) * 6, P["fg2"], max(2.0, R * 0.075)),
                 (R * 0.37, (sh % 60) * 6, P["bar"], max(1.8, R * 0.065))]
        for i, (rr, ang, col, pr) in enumerate(rings):
            if i == 0:
                self._arc_progress(c, cx, cy, rr, pct, P, max(1.5, R * 0.05))
            else:
                c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=P["track"], width=1)
            for k in range(5, 0, -1):                                        # comet trail
                tx, ty = polar(cx, cy, rr, ang - k * (4 + i * 2))
                tr = pr * (1 - k * 0.15)
                c.create_oval(tx - tr, ty - tr, tx + tr, ty + tr,
                              fill=lerp_color(P["bg"], col, 0.5 - k * 0.08), outline="")
            px_, py_ = polar(cx, cy, rr, ang)
            c.create_oval(px_ - pr, py_ - pr, px_ + pr, py_ + pr, fill=col, outline=P["bg"])
        pulse = 1 + 0.12 * math.sin(now * 3) if P["running"] else 1
        sr = R * 0.17 * pulse
        for k, a in ((2.4, 0.10), (1.7, 0.22), (1.25, 0.45)):
            c.create_oval(cx - sr * k, cy - sr * k, cx + sr * k, cy + sr * k,
                          fill=lerp_color(P["bg"], P["fg2"], a), outline="")
        c.create_oval(cx - sr, cy - sr, cx + sr, cy + sr, fill=lerp_color(P["fg2"], P["white"], 0.4), outline="")
        self._side_text(c, d + 14, w, h, S, P)

    def _draw_gauge(self, c, w, h, S, P):
        """Speedometer: gradient arc, tick marks and a springy needle."""
        st = self._anim_state.setdefault("gauge", {"needle": 0.0})
        st["needle"] += (S["pct"] - st["needle"]) * 0.12
        if abs(st["needle"] - S["pct"]) < 0.0004:
            st["needle"] = S["pct"]
        px = self._fit(S["text"], w * 0.80, h * 0.21)
        cy = h - px * 1.18 - 2
        r = max(8.0, min(w / 2 - 8, cy - 5))
        cx = w / 2
        width = max(3, r * 0.17)
        bbox = (cx - r, cy - r, cx + r, cy + r)
        c.create_arc(*bbox, start=180, extent=-180, style="arc", outline=P["track"], width=width)
        segs, total = 40, 180 * S["pct"]
        step, done = 180.0 / segs, 0.0
        while done < total - 0.01:
            span = min(step, total - done)
            c.create_arc(*bbox, start=180 - done, extent=-(span + 0.8), style="arc",
                         outline=lerp_color(P["bar"], P["bar2"], done / 180.0), width=width)
            done += span
        for k in range(11):
            ang = 180 - 18 * k
            ra, rb = r - width * 0.75, r - width * (1.6 if k % 5 == 0 else 1.2)
            x0, y0 = cx + ra * math.cos(math.radians(ang)), cy - ra * math.sin(math.radians(ang))
            x1, y1 = cx + rb * math.cos(math.radians(ang)), cy - rb * math.sin(math.radians(ang))
            c.create_line(x0, y0, x1, y1, fill=P["fg"] if k % 5 == 0 else P["dim"], width=1)
        na = math.radians(180 - 180 * st["needle"])
        nl = r - width * 0.9
        nx, ny = cx + nl * math.cos(na), cy - nl * math.sin(na)
        c.create_line(cx, cy, nx, ny, fill=P["white"] if P["running"] else P["fg"], width=2, capstyle="round")
        c.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=P["fg2"], outline=P["bg"], width=2)
        self._text(c, cx, h - px * 0.60 - 1, S["text"], px, P["fg"], P)

    def _draw_liquid(self, c, w, h, S, P):
        """A glass orb filling with a double wave as the day progresses."""
        d = min(h - 4, w * 0.5)
        R = d / 2
        cx, cy = R + 4, h / 2
        pct, now = S["pct"], S["now"]
        c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=P["card"], outline="")
        level = cy + R - 2 * R * pct
        amp = R * 0.07 * min(1.0, 5 * pct, 5 * (1 - pct) + 0.15)
        speed = 2.2 if P["running"] else 0.0
        for layer, (col, ph, mult) in enumerate((
                (lerp_color(P["bg"], P["fg2"], 0.65), 0.0, 1.0),
                (P["fg"], 1.7, 0.8))):
            x = cx - R + 1
            while x <= cx + R - 1:
                dx = x - cx
                chord = math.sqrt(max(R * R - dx * dx, 0))
                y = level + amp * mult * math.sin(dx * 0.17 + now * speed * (1 + layer * 0.3) + ph)
                y = max(cy - chord, min(y, cy + chord))
                if pct > 0.005:
                    c.create_line(x, y, x, cy + chord - 1, fill=col, width=2)
                x += 2
        if pct > 0.02 and P["running"]:                                      # bubbles
            for i in range(5):
                ph = (now * 0.30 + i * 0.21) % 1.0
                by = cy + R - 3 - ph * max(4.0, (cy + R - level) - 4)
                bx = cx + math.sin(i * 7.3 + now * 1.3) * R * 0.45
                br = 1 + (i % 2)
                c.create_oval(bx - br, by - br, bx + br, by + br, outline=lerp_color(P["fg2"], P["white"], 0.5))
        c.create_oval(cx - R, cy - R, cx + R, cy + R, outline=P["accent"], width=2)
        c.create_arc(cx - R * 0.78, cy - R * 0.78, cx + R * 0.78, cy + R * 0.78, start=110, extent=48,
                     style="arc", outline=lerp_color(P["accent"], P["white"], 0.7), width=2)
        ptxt = f"{int(pct * 100)}%"
        ppx = self._fit(ptxt, R * 1.2, R * 0.55)
        c.create_text(cx + 1, cy + 1, text=ptxt, fill=P["bg"], font=self._f(ppx))
        c.create_text(cx, cy, text=ptxt, fill=P["white"], font=self._f(ppx))
        self._side_text(c, d + 14, w, h, S, P)

    def _draw_radar(self, c, w, h, S, P):
        """Radar sweep; every completed 30-min block leaves a blip on the scope."""
        d = min(h - 4, w * 0.5)
        R = d / 2
        cx, cy = R + 4, h / 2
        now = S["now"]
        c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=lerp_color(P["bg"], P["fg"], 0.05),
                      outline=P["accent"], width=2)
        for f in (0.33, 0.66):
            c.create_oval(cx - R * f, cy - R * f, cx + R * f, cy + R * f, outline=P["dim"])
        c.create_line(cx - R, cy, cx + R, cy, fill=P["dim"])
        c.create_line(cx, cy - R, cx, cy + R, fill=P["dim"])
        sweep = (now * 80) % 360 if P["running"] else 35
        for k in range(16):
            a = sweep - k * 4.5
            c.create_arc(cx - R + 2, cy - R + 2, cx + R - 2, cy + R - 2, start=90 - sweep + k * 4.5,
                         extent=4.8, style="pieslice", outline="",
                         fill=lerp_color(P["fg"], P["bg"], 0.12 + k / 16 * 0.88))
        sx, sy = polar(cx, cy, R - 2, sweep)
        c.create_line(cx, cy, sx, sy, fill=P["fg"], width=2)
        blocks = min(int(S["el"] // 1800), 24)
        for i in range(blocks):
            ang = (i * 137.5 + 25) % 360
            rad = R * (0.22 + 0.68 * ((i * 0.618) % 1.0))
            bright = 1.0 - ((sweep - ang) % 360) / 360.0
            col = lerp_color(P["bg"], P["fg2"], 0.30 + 0.70 * bright ** 2) if P["running"] else P["dim"]
            bx, by = polar(cx, cy, rad, ang)
            br = 2.2 + 1.4 * bright
            c.create_oval(bx - br, by - br, bx + br, by + br, fill=col, outline="")
        c.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, fill=P["fg"], outline="")
        self._side_text(c, d + 14, w, h, S, P)

    def _draw_battery(self, c, w, h, S, P):
        """A battery that charges up cell by cell as you approach the target."""
        pct, now = S["pct"], S["now"]
        x0, y0, x1, y1 = 3, 3, w - 9, h - 3
        c.create_polygon(rrect_points(x1 + 1, h * 0.32, w - 3, h * 0.68, 2), smooth=True,
                         fill=P["accent"], outline="")
        c.create_polygon(rrect_points(x0, y0, x1, y1, 6), smooth=True,
                         fill=P["card"], outline=P["accent"], width=2)
        n = 10
        inner0, inner1 = x0 + 4, x1 - 4
        gap = 2
        cw = (inner1 - inner0 - gap * (n - 1)) / n
        for i in range(n):
            xa = inner0 + i * (cw + gap)
            col = lerp_color(P["bar"], P["bar2"], i / (n - 1))
            fill = pct * n - i
            if fill >= 1:
                fc = lerp_color(P["bg"], col, 0.58)
            elif fill > 0:
                pulse = 0.5 + 0.5 * math.sin(now * 5) if P["running"] else 0.6
                fc = lerp_color(P["bg"], col, 0.25 + 0.5 * fill * (0.6 + 0.4 * pulse))
            else:
                fc = P["ghost"]
            c.create_polygon(rrect_points(xa, y0 + 5, xa + cw, y1 - 5, 2), smooth=True, fill=fc, outline="")
        px = self._fit(S["text"], (inner1 - inner0) * 0.85, (y1 - y0) * 0.62)
        mid = (y0 + y1) / 2
        edge = lerp_color(P["bg"], "#000000", 0.55)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            c.create_text(w / 2 - 3 + dx, mid + dy, text=S["text"], fill=edge, font=self._f(px))
        c.create_text(w / 2 - 3, mid, text=S["text"], fill=P["white"], font=self._f(px))

    def _draw_pixels(self, c, w, h, S, P):
        """Text on top and one glowing block per 30 minutes of the daily goal underneath."""
        pct, now = S["pct"], S["now"]
        px = self._fit(S["text"], w * 0.92, h * 0.50)
        self._text(c, w / 2, h * 0.36, S["text"], px, P["fg"], P)
        n = max(1, int(math.ceil(TARGET_SECONDS / 1800.0)))
        gap = 2
        cw = (w - 8 - gap * (n - 1)) / n
        y0, y1 = h - 12, h - 4
        blocks = S["el"] / 1800.0
        for i in range(n):
            xa = 4 + i * (cw + gap)
            col = lerp_color(P["bar"], P["bar2"], i / max(1, n - 1))
            fill = blocks - i
            if fill >= 1:
                c.create_polygon(rrect_points(xa, y0, xa + cw, y1, 2), smooth=True, fill=col, outline="")
            elif fill > 0:
                pulse = 0.5 + 0.5 * math.sin(now * 5) if P["running"] else 0.7
                c.create_polygon(rrect_points(xa, y0, xa + cw, y1, 2), smooth=True,
                                 fill=lerp_color(P["track"], col, 0.35 + 0.65 * fill * (0.6 + 0.4 * pulse)), outline="")
            else:
                c.create_polygon(rrect_points(xa, y0, xa + cw, y1, 2), smooth=True, fill=P["track"], outline="")


    # ── Dragging, wheel & middle-click ──────────────────────────────────────

    def _drag_start(self, e):
        self._shake_home = None
        self._drag_offset = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())
        self._drag_origin = (e.x_root, e.y_root)
        self._dragged = False
        return "break"

    def _drag_move(self, e):
        ox, oy = getattr(self, "_drag_origin", (e.x_root, e.y_root))
        if not self._dragged and abs(e.x_root - ox) + abs(e.y_root - oy) < 4:
            return "break"
        self._dragged = True
        x = e.x_root - self._drag_offset[0]
        y = e.y_root - self._drag_offset[1]
        w, h = self.root.winfo_width(), self.root.winfo_height()
        mons = self._monitors()
        m = monitor_for_point(mons, x + w / 2, y + h / 2)      # snap to the screen the HUD is mostly on
        l, t, r, b = m["l"], m["t"], m["r"], m["b"]
        if abs(x - (l + MARGIN)) < SNAP_PX:       x = l + MARGIN
        if abs(x - (r - w - MARGIN)) < SNAP_PX:   x = r - w - MARGIN
        if abs(y - (t + MARGIN)) < SNAP_PX:       y = t + MARGIN
        if abs(y - (b - h - MARGIN)) < SNAP_PX:   y = b - h - MARGIN
        x, y = clamp_to_desktop(mons, x, y, w, h)               # free movement across ALL monitors
        self.root.geometry(f"+{x}+{y}")
        return "break"

    def _drag_end(self, e):
        if self._dragged:                         # a plain click no longer overwrites the preset corner
            self.prefs["position"] = "custom"
            self.prefs["custom_x"] = self.root.winfo_x()
            self.prefs["custom_y"] = self.root.winfo_y()
            try:                                  # remember which screen it landed on
                self.prefs["monitor"] = self._monitor_index_at(self.root.winfo_x() + self.root.winfo_width() / 2,
                                                               self.root.winfo_y() + self.root.winfo_height() / 2)
            except Exception:
                pass
            save_prefs(self.prefs)
        elif e is not None:                       # plain click → ripple at the cursor
            try:
                c = self.style_canvas
                self.fx_ripple(e.x_root - c.winfo_rootx(), e.y_root - c.winfo_rooty())
                self._snd("ripple")
            except Exception:
                pass
        self._dragged = False
        return "break"

    def _on_double(self, e):
        c = self.style_canvas
        self.fx_ripple(e.x_root - c.winfo_rootx(), e.y_root - c.winfo_rooty())
        self._mini_burst()
        self.toast(random.choice(CHEERS), None, 2.0, sfx="notify")
        return "break"

    def _on_wheel(self, e):
        if e.state & 0x0004:                      # Ctrl + wheel = cycle clock styles
            self.next_clock_style(1 if e.delta < 0 else -1)
            return "break"
        step = 0.05 if e.delta > 0 else -0.05
        self.set_scale(max(0.6, min(2.0, self.prefs["scale"] + step)))
        return "break"

    def _on_middle_click(self, e):
        self.next_clock_style()
        return "break"

    # ── HUD Studio: reusable widgets ────────────────────────────────────────

    TABS = [("clock", "🕒 Clock"), ("colors", "🎨 Color"), ("layout", "📐 Layout"),
            ("fx", "✨ FX"), ("goal", "🎯 Goal"), ("days", "📅 Days"), ("stats", "📊 Stats"),
            ("logs", "📋 Log"), ("app", "⚙ App")]

    def _btn(self, parent, text, cmd, selected=False, fg=None, font=None, pady=3, padx=6):
        bg  = UI["accent"] if selected else UI["btn"]
        fgc = "#06121f" if selected else (fg or UI["text"])
        def _go(cmd=cmd):
            self._snd("click")
            cmd()
        b = tk.Button(parent, text=text, command=_go, bg=bg, fg=fgc, bd=0, relief="flat",
                      activebackground=UI["btn_hi"], activeforeground=fgc, cursor="hand2",
                      font=font or ("Segoe UI", 8), pady=pady, padx=padx)
        if not selected:
            b.bind("<Enter>", lambda e, b=b: b.config(bg=UI["btn_hi"]))
            b.bind("<Leave>", lambda e, b=b: b.config(bg=UI["btn"]))
        return b

    def _card(self, parent, title=None):
        f = tk.Frame(parent, bg=UI["card"], padx=10, pady=7)
        f.pack(fill="x", pady=(0, 7))
        if title:
            tk.Label(f, text=title, fg=UI["muted"], bg=UI["card"],
                     font=("Segoe UI", 7, "bold")).pack(anchor="w", pady=(0, 4))
        return f

    def _btn_grid(self, parent, makers, cols):
        grid = tk.Frame(parent, bg=UI["card"])
        grid.pack(fill="x")
        for i in range(cols):
            grid.columnconfigure(i, weight=1, uniform="g")
        for idx, mk in enumerate(makers):
            r, col = divmod(idx, cols)
            mk(grid).grid(row=r, column=col, sticky="nsew", padx=1, pady=1)
        return grid

    def _seg(self, parent, options, current, cmd):
        row = tk.Frame(parent, bg=UI["card"])
        row.pack(fill="x", pady=(0, 3))
        for i, (label, val) in enumerate(options):
            self._btn(row, label, lambda v=val: cmd(v), selected=(val == current),
                      font=("Segoe UI", 7, "bold")).pack(side="left", expand=True, fill="x",
                                                         padx=(0 if i == 0 else 2, 0))

    def _toggle(self, parent, text, key, default=True, geo=False, layout=False):
        on = bool(self.prefs.get(key, default))
        return self._btn(parent, ("●  " if on else "○  ") + text,
                         lambda: self._pref(key, not on, geo=geo, layout=layout),
                         selected=on, font=("Segoe UI", 7, "bold"))

    def _toggle_cb(self, parent, text, on, cmd):
        """Like _toggle, but calls cmd(new_value) instead of storing a pref directly."""
        on = bool(on)
        return self._btn(parent, ("●  " if on else "○  ") + text, lambda: cmd(not on),
                         selected=on, font=("Segoe UI", 7, "bold"))

    def _slider(self, parent, label, lo, hi, res, value, cmd, fmt):
        row = tk.Frame(parent, bg=UI["card"])
        row.pack(fill="x")
        tk.Label(row, text=label, fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(side="left")
        val = tk.Label(row, text=fmt(value), fg=UI["accent"], bg=UI["card"], font=("Segoe UI", 7, "bold"))
        val.pack(side="right")
        sc = SlimSlider(parent, lo, hi, res, value,
                        lambda v: (cmd(float(v)), val.config(text=fmt(float(v)))),
                        bg=UI["card"], track=UI["panel"], fill=UI["accent"])
        sc.pack(fill="x", pady=(0, 3))
        return sc

    def _swatch(self, parent, c1, c2, selected, cmd, hover=None, w=38, h=22):
        cv = tk.Canvas(parent, width=w, height=h, bg=UI["card"], highlightthickness=0, bd=0, cursor="hand2")
        n = 8
        for i in range(n):
            cv.create_rectangle(i * w / n, 0, (i + 1) * w / n + 1, h,
                                fill=lerp_color(c1, c2, i / (n - 1)), outline="")
        if selected:
            cv.create_rectangle(1, 1, w - 1, h - 1, outline="#ffffff", width=2)
        cv.bind("<Button-1>", lambda e: cmd())
        if hover:
            cv.bind("<Enter>", lambda e: hover(True))
            cv.bind("<Leave>", lambda e: hover(False))
        return cv

    def _theme_palette(self):
        """Palette in its 'running' state, used by the Stats charts."""
        return self._palette({"active": True, "waiting": False, "met": False, "now": time.time()})

    # ── HUD Studio: window & tabs ───────────────────────────────────────────

    def _show_popup(self, event=None):
        if self.popup is not None:
            self._close_popup()
            return "break"

        p = tk.Toplevel(self.root)
        p.overrideredirect(True)
        p.attributes("-topmost", True)
        p.update_idletasks()
        self._hide_from_taskbar(p)
        self.popup = p
        p.configure(bg=UI["line"], padx=1, pady=1)

        box = tk.Frame(p, bg=UI["panel"], padx=12, pady=10)
        box.pack(fill="both", expand=True)

        hdr = tk.Frame(box, bg=UI["panel"], cursor="fleur")
        hdr.pack(fill="x", pady=(0, 8))
        ttl = tk.Label(hdr, text="✦  HUD Studio", fg=UI["text"], bg=UI["panel"], cursor="fleur",
                       font=("Segoe UI", 11, "bold"))
        ttl.pack(side="left")
        grip = tk.Label(hdr, text="⠿  drag", fg=UI["muted"], bg=UI["panel"], cursor="fleur", font=("Segoe UI", 7))
        grip.pack(side="left", padx=(8, 0))
        for wdg in (p, box, hdr, ttl, grip):               # drag the window by its title area or its frame
            wdg.bind("<ButtonPress-1>", self._pop_drag_start, add="+")
            wdg.bind("<B1-Motion>", self._pop_drag_move, add="+")
            wdg.bind("<ButtonRelease-1>", self._pop_drag_end, add="+")
        for wdg in (hdr, ttl, grip):
            wdg.bind("<Double-Button-1>", self._pop_reset_pos, add="+")
        tk.Button(hdr, text="✕", command=self._close_popup, bg=UI["card"], fg=UI["muted"], bd=0,
                  activebackground=UI["bad"], activeforeground="#ffffff",
                  font=("Segoe UI", 9, "bold"), cursor="hand2", padx=7, pady=1).pack(side="right")
        tk.Button(hdr, text="🎲 Surprise me", command=self.surprise_me, bg=UI["card"], fg="#f0abfc", bd=0,
                  activebackground=UI["btn_hi"], activeforeground="#f0abfc",
                  font=("Segoe UI", 8, "bold"), cursor="hand2", padx=8, pady=1).pack(side="right", padx=6)

        tabs = tk.Frame(box, bg=UI["panel"])
        tabs.pack(fill="x", pady=(0, 8))
        self._tab_btns = {}
        for key, label in self.TABS:
            b = tk.Button(tabs, text=label, command=lambda k=key: self._switch_tab(k), bd=0, relief="flat",
                          font=("Segoe UI", 7, "bold"), cursor="hand2", pady=4, padx=0,
                          activebackground=UI["btn_hi"])
            b.pack(side="left", expand=True, fill="x", padx=1)
            self._tab_btns[key] = b

        self._tab_body = tk.Frame(box, bg=UI["panel"], width=POP_W - 26,
                                  height=min(POP_BODY_H, max(240, self.root.winfo_screenheight() - 330)))
        self._tab_body.pack_propagate(False)
        self._tab_body.pack(fill="x")

        r1 = tk.Frame(box, bg=UI["panel"])
        r1.pack(fill="x", pady=(8, 3))
        self._btn(r1, "🕒 Set Arrival Time…", self._set_manual_entry_time, fg=UI["accent"],
                  font=("Segoe UI", 8)).pack(side="left", fill="x", expand=True, padx=(0, 2))
        self._btn(r1, "🔄 Reset Day", lambda: [self._reset_today(), self._close_popup()], fg="#fb923c",
                  font=("Segoe UI", 8)).pack(side="right", fill="x", expand=True, padx=(2, 0))

        r2 = tk.Frame(box, bg=UI["panel"])
        r2.pack(fill="x")
        self._btn_pause = tk.Button(
            r2, text="⏸ Pause Timer" if self._active() else "▶ Resume Timer",
            command=lambda: self._toggle_pause(p),
            bg="#0284c7" if not self._active() else "#334155", fg="#ffffff", bd=0,
            activebackground="#0369a1", font=("Segoe UI", 8, "bold"), cursor="hand2", pady=5)
        self._btn_pause.pack(side="left", fill="x", expand=True, padx=(0, 3))
        tk.Button(r2, text="✖ Quit", command=self._quit, bg=UI["bad"], fg="#ffffff", bd=0,
                  activebackground="#b91c1c", font=("Segoe UI", 8, "bold"), cursor="hand2",
                  pady=5).pack(side="right", fill="x", expand=True, padx=(3, 0))

        self._render_tab()
        self._keep_on_top()            # become TOPMOST *before* placing: doing it afterwards snaps Tk's position to 0,0
        p.update_idletasks()
        self._place_popup(p, event)
        for ms in (40, 160):           # belt and braces: re-place once the window is really on screen
            p.after(ms, lambda: self._place_popup(p) if (self.popup is p and not getattr(self, "_pop_moved", False)) else None)
        p.bind_all("<MouseWheel>", self._popup_wheel)
        self._snd("tab")
        return "break"

    def _place_popup(self, p, event=None):
        p.update_idletasks()
        pw, ph = p.winfo_reqwidth(), p.winfo_reqheight()
        hx, hy = self.root.winfo_x(), self.root.winfo_y()
        hw, hh = self.root.winfo_width(), self.root.winfo_height()
        m = monitor_for_point(self._monitors(refresh=True), hx + hw / 2, hy + hh / 2)   # the HUD's own screen
        ml, mt, mr, mb = m["l"], m["t"], m["r"], m["b"]
        if hx - pw - 8 >= ml:
            x = hx - pw - 8                          # prefer the left of the HUD…
        elif hx + hw + 8 + pw <= mr:
            x = hx + hw + 8                          # …else the right…
        else:
            x = max(ml, min(hx, mr - pw))            # …else overlap it
        y = max(mt, min(hy, mb - ph - 40))
        sp = self.prefs.get("popup_pos")                       # where the user last dropped it
        if isinstance(sp, (list, tuple)) and len(sp) == 2:
            try:
                x, y = clamp_to_desktop(self._monitors(refresh=True), int(sp[0]), int(sp[1]), pw, ph)
            except Exception:
                pass
        p.geometry(f"+{x}+{y}")

    def _pop_drag_start(self, e):
        p = self.popup
        if p is None:
            return
        self._pop_off = (e.x_root - p.winfo_x(), e.y_root - p.winfo_y())
        self._pop_moved = False

    def _pop_drag_move(self, e):
        p = self.popup
        off = getattr(self, "_pop_off", None)
        if p is None or off is None:
            return
        x, y = e.x_root - off[0], e.y_root - off[1]
        if not self._pop_moved and abs(x - p.winfo_x()) + abs(y - p.winfo_y()) < 3:
            return
        self._pop_moved = True
        pw, ph = p.winfo_width(), p.winfo_height()
        x, y = clamp_to_desktop(self._monitors(), x, y, pw, ph)
        p.geometry(f"+{x}+{y}")

    def _pop_drag_end(self, e):
        p = self.popup
        if p is not None and getattr(self, "_pop_moved", False):
            self.prefs["popup_pos"] = [p.winfo_x(), p.winfo_y()]
            save_prefs(self.prefs)
        self._pop_off = None
        self._pop_moved = False

    def _pop_reset_pos(self, e=None):
        """Double-click the title: put the Studio back next to the HUD."""
        self.prefs["popup_pos"] = None
        save_prefs(self.prefs)
        if self.popup is not None:
            self._place_popup(self.popup)
        return "break"

    NO_SCROLL_TABS = {"days"}          # tabs that always fit: no scrollbar, no wheel scrolling

    def _popup_wheel(self, e):
        try:
            if self.popup is None or self._popup_tab in self.NO_SCROLL_TABS:
                return
            w = self.popup.winfo_containing(e.x_root, e.y_root)
            if w is None or not str(w).startswith(str(self.popup)):
                return
            cv = getattr(self, "_scroll_cv", None)
            if cv is not None and cv.winfo_exists():
                cv.yview_scroll(-1 if e.delta > 0 else 1, "units")
                self._scroll_pos[self._popup_tab] = cv.yview()[0]
        except tk.TclError:
            pass

    def _draw_scrollbar(self, a, b):
        bar = getattr(self, "_scroll_bar", None)
        try:
            if bar is None or not bar.winfo_exists():
                return
            bar.delete("all")
            hh = bar.winfo_height()
            a, b = float(a), float(b)
            if b - a < 0.999:
                bar.create_rectangle(0, hh * a, 4, hh * b, fill=UI["accent"], outline="")
        except tk.TclError:
            pass

    def _close_popup(self):
        if self.popup is not None:
            try:
                self.popup.unbind_all("<MouseWheel>")
            except Exception:
                pass
            try:
                self.popup.destroy()
            except Exception:
                pass
        self.popup = None

    def _switch_tab(self, key):
        self._snd("tab")
        self._popup_tab = key
        self._render_tab()

    def _render_tab(self):
        p = self.popup
        if p is None:
            return
        try:
            if not p.winfo_exists():
                self.popup = None
                return
            for k, b in self._tab_btns.items():
                sel = k == self._popup_tab
                b.config(bg=UI["accent"] if sel else UI["btn"], fg="#06121f" if sel else UI["text"])
            for ch in self._tab_body.winfo_children():
                ch.destroy()
            holder = tk.Frame(self._tab_body, bg=UI["panel"])
            holder.pack(fill="both", expand=True)
            bar = tk.Canvas(holder, width=4, bg=UI["panel"], highlightthickness=0, bd=0)
            bar.pack(side="right", fill="y", padx=(2, 0))
            cv = tk.Canvas(holder, bg=UI["panel"], highlightthickness=0, bd=0)
            cv.pack(side="left", fill="both", expand=True)
            inner = tk.Frame(cv, bg=UI["panel"])
            win = cv.create_window(0, 0, window=inner, anchor="nw")
            cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width))
            self._scroll_cv, self._scroll_bar = cv, bar
            cv.configure(yscrollcommand=self._draw_scrollbar)
            getattr(self, "_tab_" + self._popup_tab)(inner)
            inner.update_idletasks()
            if self._popup_tab in self.NO_SCROLL_TABS:
                bar.pack_forget()                                     # no scrollbar on this tab
                cv.configure(scrollregion=(0, 0, 1, 1))               # nothing to scroll
                return
            cv.configure(scrollregion=(0, 0, inner.winfo_reqwidth(), inner.winfo_reqheight()))
            cv.yview_moveto(self._scroll_pos.get(self._popup_tab, 0.0))
            self._draw_scrollbar(*cv.yview())
        except tk.TclError:
            pass
        except Exception:
            log_error("render_tab:\n" + traceback.format_exc())

    # ── Tab: Clock ──────────────────────────────────────────────────────────

    def _tab_clock(self, body):
        cur = self.prefs.get("clock_style", "digital")
        if cur not in CLOCK_STYLES:
            cur = "digital"
        favs = self._favs()
        cat = self.prefs.get("style_cat", "all")
        if cat not in dict(STYLE_CATS):
            cat = "all"
        cat_names = dict(STYLE_CATS)

        # ── now showing ──
        m = CLOCK_STYLES[cur]
        card = self._card(body, "NOW SHOWING")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x")
        self._btn(row, "◀", lambda: self.next_clock_style(-1), font=("Segoe UI", 10, "bold"),
                  pady=8, padx=11).pack(side="left")
        self._btn(row, "▶", lambda: self.next_clock_style(1), font=("Segoe UI", 10, "bold"),
                  pady=8, padx=11).pack(side="right")
        mid = tk.Frame(row, bg=UI["card"])
        mid.pack(side="left", expand=True, fill="x", padx=6)
        tk.Label(mid, text=f"{m['icon']}  {m['name']}" + ("   ★" if cur in favs else ""), fg=UI["text"], bg=UI["card"],
                 font=("Segoe UI", 11, "bold")).pack()
        tk.Label(mid, text=STYLE_DESC.get(cur, ""), fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7),
                 wraplength=POP_W - 150, justify="center").pack()
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(6, 0))
        self._btn(row, ("★ Remove favourite" if cur in favs else "☆ Add to favourites"), lambda: self._toggle_fav(cur),
                  fg="#fde047", font=("Segoe UI", 7, "bold"), pady=3).pack(side="left", expand=True, fill="x", padx=(0, 2))
        self._btn(row, "🎲 Random style", self.random_clock_style, fg="#f0abfc",
                  font=("Segoe UI", 7, "bold"), pady=3).pack(side="right", expand=True, fill="x", padx=(2, 0))
        if cur == "voyage":
            self._voyage_card(body)
        if cur == "hqmatch":
            self._hqmatch_card(body)

        # ── the catalogue ──
        card = self._card(body, f"STYLES  ·  {len(CLOCK_STYLES)}")
        chips = []
        for k, label in STYLE_CATS:
            n = (len(CLOCK_STYLES) if k == "all" else len(favs) if k == "fav"
                 else sum(1 for sk in CLOCK_STYLES if STYLE_CAT.get(sk) == k))
            chips.append(lambda par, k=k, label=label, n=n: self._btn(
                par, f"{label} {n}", lambda: self._pref("style_cat", k), selected=(k == cat),
                font=("Segoe UI", 7, "bold"), pady=3, padx=1))
        self._btn_grid(card, chips, 4)
        if cat == "all":
            keys = ANIME_KEYS + CLASSIC_KEYS
        elif cat == "fav":
            keys = favs
        else:
            keys = [k for k in ANIME_KEYS + CLASSIC_KEYS if STYLE_CAT.get(k) == cat]
        if cat == "fav" and not favs:
            tk.Label(card, text="No favourites yet.  Press ☆ above, or right-click any style.", fg=UI["muted"],
                     bg=UI["card"], font=("Segoe UI", 7)).pack(pady=8)
        else:
            tk.Frame(card, bg=UI["card"], height=3).pack()

            def style_btn(k):
                mm = CLOCK_STYLES[k]

                def mk(par):
                    b = self._btn(par, f"{mm['icon']} {mm['name']}" + (" ★" if k in favs else ""),
                                  lambda: self.set_clock_style(k), selected=(k == cur),
                                  font=("Segoe UI", 7, "bold"), pady=4, padx=1)
                    b.bind("<Button-3>", lambda e, k=k: (self._toggle_fav(k), "break")[1])
                    return b
                return mk
            self._btn_grid(card, [style_btn(k) for k in keys], 3)
            tk.Label(card, text="Right-click a style to add / remove it from your favourites.", fg=UI["muted"],
                     bg=UI["card"], font=("Segoe UI", 6)).pack(anchor="w", pady=(4, 0))

        # ── automatic changes ──
        card = self._card(body, "AUTO-CHANGE")
        tk.Label(card, text="Rotate the clock style every…", fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(anchor="w")
        self._seg(card, [("Off", 0), ("5m", 5), ("10m", 10), ("30m", 30), ("60m", 60)],
                  int(self.prefs.get("auto_cycle_min", 0)), lambda v: self._pref("auto_cycle_min", v))
        self._toggle(card, "Only rotate through my ★ favourites (needs 2+)", "cycle_favs_only", False).pack(fill="x", pady=(0, 4))
        tk.Label(card, text="A new style each day (picked at your first login)…", fg=UI["muted"], bg=UI["card"],
                 font=("Segoe UI", 7)).pack(anchor="w")
        self._seg(card, [("Off", "off"), ("🎲 Random", "random"), ("★ From favourites", "favs")],
                  self.prefs.get("daily_style", "off"), lambda v: self._pref("daily_style", v))

        # ── look of the text ──
        card = self._card(body, "FONT")
        curf = self.prefs.get("font", "Consolas")
        makers = [
            (lambda par, f=fam: self._btn(par, FONT_LABELS.get(f, f),
                                          lambda: self._pref("font", f), selected=(f == curf),
                                          font=(f, 8, "bold"), pady=2, padx=1))
            for fam in FONTS
        ]
        self._btn_grid(card, makers, 4)

        card = self._card(body, "TIME DISPLAY")
        self._seg(card, [("⬆ Count up", "elapsed"), ("⬇ Count down", "remaining")],
                  self.prefs.get("display_mode", "elapsed"), lambda v: self._pref("display_mode", v))
        self._seg(card, [("HH:MM:SS", "hms"), ("HH:MM", "hm"), ("4h 55m", "label")],
                  self.prefs.get("time_format", "hms"), lambda v: self._pref("time_format", v))
        tk.Label(card, text="Line under the time (styles with a caption)", fg=UI["muted"], bg=UI["card"],
                 font=("Segoe UI", 7)).pack(anchor="w")
        self._seg(card, [("Done ~18:12", "eta"), ("55% of goal", "of"), ("3h 49m left", "left")],
                  self.prefs.get("caption_mode", "eta"), lambda v: self._pref("caption_mode", v))

        # ── motion ──
        card = self._card(body, "ANIMATION")
        self._seg(card, [("Smooth · 15 fps", 15), ("Balanced · 10", 10), ("Eco · 5", 5)],
                  int(self.prefs.get("anim_fps", 15)), lambda v: self._pref("anim_fps", v))
        tk.Label(card, text="Lower = less CPU / battery. The clock keeps exact time either way.", fg=UI["muted"],
                 bg=UI["card"], font=("Segoe UI", 6)).pack(anchor="w")

    def _voyage_card(self, body):
        card = self._card(body, "TODAY'S VOYAGE  ·  One Piece canon route")
        v = self._day.get("voyage")
        if valid_voyage(v):
            stops = [ROUTE[i][0] for i in range(v["start"], v["dest"] + 1)]
            tk.Label(card, text="  →  ".join(stops), fg=UI["accent"], bg=UI["card"],
                     font=("Segoe UI", 8, "bold"), wraplength=POP_W - 70, justify="left").pack(anchor="w")
            tk.Label(card, text="Picked at your first login; the ship docks when the day target is reached.",
                     fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), wraplength=POP_W - 70,
                     justify="left").pack(anchor="w", pady=(2, 4))
        self._btn(card, "🎲  Re-roll today's voyage", self.reroll_voyage, fg="#fde047",
                  font=("Segoe UI", 7, "bold")).pack(fill="x")

    def _hqmatch_card(self, body):
        card = self._card(body, "TODAY'S MATCH  ·  Haikyuu")
        try:
            M, scr = self._hq_data()
            S = self._state()
            tgt = scr["total"] if S["met"] else _bisect_right(scr["thr"], max(0.0, min(1.0, S["pct"])) + 1e-9)
            sa, sb, pa, pb, _, _ = scr["states"][tgt]
            A, B = HQ_TEAMS[M["a"]], HQ_TEAMS[M["b"]]
            tk.Label(card, text=f"{A['name']}  vs  {B['name']}", fg=UI["accent"], bg=UI["card"],
                     font=("Segoe UI", 9, "bold")).pack(anchor="w")
            tk.Label(card, text=f"{M['tour']} · {M['round']}", fg=UI["text"], bg=UI["card"],
                     font=("Segoe UI", 8)).pack(anchor="w")
            res = (f"Final: {(A, B)[M['winner']]['name']} win {max(sa, sb)}-{min(sa, sb)}" if tgt >= scr["total"]
                   else f"Now: sets {sa}-{sb}  ·  points {pa}-{pb}   ({tgt} of {scr['total']} points)")
            tk.Label(card, text=res, fg=UI["text"], bg=UI["card"], font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(3, 0))
            tk.Label(card, text="A new pair of teams, tournament and winner is drawn every day. The last point is "
                     "scored when your day target is reached - who wins stays a surprise until then.",
                     fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), wraplength=POP_W - 70,
                     justify="left").pack(anchor="w", pady=(2, 4))
        except Exception:
            log_error("hqmatch_card:\n" + traceback.format_exc())
        self._btn(card, "🎲  Re-draw today's match", self.reroll_hq_match, fg="#fde047",
                  font=("Segoe UI", 7, "bold")).pack(fill="x")

    def reroll_voyage(self):
        with self._lock:
            self._ensure_voyage(force=True)
            self._anim_state.pop("logpose", None)
            self._log_event("voyage_reroll")
            self._persist()
        self._render_tab()

    # ── Tab: Colors ─────────────────────────────────────────────────────────

    def _tab_colors(self, body):
        cur = self.prefs.get("theme", "green")
        card = self._card(body, "RESET")
        self._btn(card, "↺  Reset ALL colours to default", self.reset_all_colors, fg="#fb923c",
                  font=("Segoe UI", 8, "bold"), pady=4).pack(fill="x")

        card = self._card(body, "THEMES  ·  gradient pairs")
        name = tk.Label(card, text=THEMES.get(cur, THEMES["green"])["name"], fg=UI["accent"],
                        bg=UI["card"], font=("Segoe UI", 8, "bold"))
        name.pack(anchor="w", pady=(0, 3))
        grid = tk.Frame(card, bg=UI["card"])
        grid.pack(fill="x")
        for idx, (key, t) in enumerate(THEMES.items()):
            r, col = divmod(idx, 6)
            sw = self._swatch(grid, t["fg"], t["fg2"], key == cur, lambda k=key: self.set_theme(k),
                              hover=lambda on, n=t["name"]: name.config(
                                  text=n if on else THEMES.get(self.prefs.get("theme", "green"),
                                                               THEMES["green"])["name"]),
                              w=44, h=22)
            sw.grid(row=r, column=col, padx=2, pady=2)

        card = self._card(body, "EFFECTS")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 4))
        for i, (txt, key, d) in enumerate((("🌈 Rainbow", "rainbow", False), ("Glow", "glow", True),
                                           ("Gradient bar", "gradient_bar", True))):
            self._toggle(row, txt, key, d).pack(side="left", expand=True, fill="x", padx=(0 if i == 0 else 2, 0))
        self._slider(card, "Rainbow speed", 0.01, 0.40, 0.01, float(self.prefs.get("rainbow_speed", 0.08)),
                     lambda v: self._set_quiet("rainbow_speed", round(v, 2)), lambda v: f"{v:.2f}")

        card = self._card(body, "PROGRESS BAR COLOR")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x")
        curbar = self.prefs.get("slider_color")
        for col in BAR_COLORS:
            self._swatch(row, col, col, col == curbar, lambda c=col: self.set_slider_color(c),
                         w=20, h=20).pack(side="left", padx=1)

        card = self._card(body, "CUSTOM COLORS")
        P = self._theme_palette()
        pickers = [("Timer", "custom_fg", P["fg"]), ("Accent", "custom_accent", P["fg2"]),
                   ("Backdrop", "custom_bg", P["bg"]), ("Border", "custom_border", P["border"])]
        makers = []
        for label, key, shown in pickers:
            def mk(par, label=label, key=key, shown=shown):
                f = tk.Frame(par, bg=UI["btn"])
                tk.Frame(f, bg=self.prefs.get(key) or shown, width=14, height=14).pack(side="left", padx=(6, 4), pady=4)
                b = tk.Button(f, text=label, command=lambda: self._pick_color(key, f"{label} color"),
                              bg=UI["btn"], fg=UI["text"], bd=0, activebackground=UI["btn_hi"],
                              font=("Segoe UI", 7, "bold"), cursor="hand2", pady=3, anchor="w")
                b.pack(side="left", fill="x", expand=True)
                if self.prefs.get(key):
                    tk.Button(f, text="↺", command=lambda: self._pref(key, None), bg=UI["btn"], fg="#fb923c", bd=0,
                              activebackground=UI["btn_hi"], font=("Segoe UI", 8, "bold"), cursor="hand2",
                              padx=5).pack(side="right")
                return f
            makers.append(mk)
        self._btn_grid(card, makers, 2)
        self._btn(card, "↺  Reset to theme colours", self._reset_custom_colors, fg="#fb923c",
                  font=("Segoe UI", 7, "bold")).pack(fill="x", pady=(5, 0))

    def _set_quiet(self, key, val):
        """Set + save a pref without rebuilding the popup tab (used by sliders)."""
        self.prefs[key] = val
        save_prefs(self.prefs)

    def reset_all_colors(self):
        """Back to factory colours: default theme, no custom background/timer/accent/border/bar, no rainbow."""
        self._snd("theme")
        self.prefs["theme"] = DEFAULT_PREFS["theme"]
        self.prefs["glow"] = DEFAULT_PREFS["glow"]
        self.prefs["gradient_bar"] = DEFAULT_PREFS["gradient_bar"]
        self._reset_custom_colors()

    def _reset_custom_colors(self):
        for k in ("slider_color", "custom_fg", "custom_accent", "custom_bg", "custom_border"):
            self.prefs[k] = None
        self.prefs["rainbow"] = False
        save_prefs(self.prefs)
        self.apply_theme()
        self._render_tab()

    # ── Tab: Layout ─────────────────────────────────────────────────────────

    def _tab_layout(self, body):
        cur_shape = self.prefs.get("shape", "rect")
        card = self._card(body, f"WINDOW SHAPE  ·  {len(SHAPE_KEYS)} silhouettes")
        tk.Label(card, text=SHAPE_NAMES.get(cur_shape, "Classic"), fg=UI["accent"], bg=UI["card"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 2))
        for gname, keys in SHAPE_GROUPS:
            tk.Label(card, text={"BASIC": "BASIC", "TECH": "COOL  /  TECH", "CUTE": "CUTE", "ANIME": "ANIME"}.get(gname, gname),
                     fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 6, "bold")).pack(anchor="w", pady=(4, 1))
            self._btn_grid(card, [(lambda par, k=k: self._btn(
                par, f"{SHAPE_ICONS[k]} {SHAPE_NAMES[k]}", lambda: self.set_shape(k), selected=(k == cur_shape),
                font=("Segoe UI", 7, "bold"), pady=3, padx=1)) for k in keys], 3)

        card = self._card(body, "SIZE  ·  mouse-wheel on the HUD works too")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 3))
        sc_holder = {}
        for i, (lbl, v) in enumerate((("75%", 0.75), ("100%", 1.0), ("125%", 1.25), ("150%", 1.5), ("200%", 2.0))):
            self._btn(row, lbl, lambda v=v: [self.set_scale(v), sc_holder["sc"].set(v)],
                      font=("Segoe UI", 7), pady=2, padx=1).pack(side="left", expand=True, fill="x",
                                                                 padx=(0 if i == 0 else 2, 0))
        sc_holder["sc"] = self._slider(card, "HUD size", 0.6, 2.0, 0.05, self.prefs["scale"],
                                       self.set_scale, lambda v: f"{int(v * 100)}%")
        self._slider(card, "Transparency", 0.2, 1.0, 0.05, self.prefs["opacity"],
                     self.set_opacity, lambda v: f"{int(v * 100)}%")

        card = self._card(body, "POSITION")
        cur = self.prefs.get("position")
        spots = [("↖ Top-L", "top-left"), ("⬆ Top-C", "top-center"), ("↗ Top-R", "top-right"),
                 ("↙ Bot-L", "bottom-left"), ("⬇ Bot-C", "bottom-center"), ("↘ Bot-R", "bottom-right")]
        self._btn_grid(card, [(lambda par, k=k, l=l: self._btn(par, l, lambda: self._pos_click(k),
                                                               selected=(cur == k), font=("Segoe UI", 7, "bold")))
                              for l, k in spots], 3)

        mons = self._monitors(refresh=True)
        if len(mons) > 1:
            card = self._card(body, f"MONITOR  ·  {len(mons)} screens  ·  drag the HUD across them too")
            curm = self._hud_monitor()
            labels = []
            for i, m in enumerate(mons):
                nm = "Primary" if m.get("primary") else f"Screen {i + 1}"
                labels.append((f"🖥 {nm}  {m['r'] - m['l']}×{m['b'] - m['t']}", i, m is curm))
            self._btn_grid(card, [(lambda par, i=i, l=l, sel=sel: self._btn(
                par, l, lambda: self.set_monitor(i), selected=sel, font=("Segoe UI", 7, "bold"), pady=3, padx=1))
                for l, i, sel in labels], 2)

        card = self._card(body, "SHOW / HIDE")
        toggles = [("Progress bar", "show_slider", True, True), ("Time left", "show_remaining", True, True),
                   ("Percent", "show_percent", True, True), ("Status dot", "show_dot", True, True),
                   ("Hour ticks", "hour_ticks", True, False), ("Pulsing border", "border_pulse", True, False)]
        self._btn_grid(card, [(lambda par, t=t: self._toggle(par, t[0], t[1], t[2], layout=t[3])) for t in toggles], 3)
        if HAS_TRAY and self.tray is not None:
            self._btn(card, "🙈  Hide overlay  (bring it back from the tray icon)", lambda: self.toggle_overlay(False),
                      fg="#fbbf24", font=("Segoe UI", 7, "bold"), pady=3).pack(fill="x", pady=(5, 0))

        card = self._card(body, "BORDER  &  TEXTURE")
        self._seg(card, [(f"{n}px", n) for n in (0, 1, 2, 3, 4)], int(self.prefs.get("border_width", 1)),
                  lambda v: self._pref("border_width", v, geo=True))
        self._seg(card, [(t.title(), t) for t in TEXTURES], self.prefs.get("texture", "none"),
                  lambda v: self._pref("texture", v))

    def _pos_click(self, key):
        self.prefs["position"] = key
        save_prefs(self.prefs)
        self.apply_geometry()
        self._render_tab()

    # ── Tab: FX & Sound ─────────────────────────────────────────────────────

    def _tab_fx(self, body):
        card = self._card(body, "AMBIENT PARTICLES  ·  drifting over the clock")
        cur = self.prefs.get("ambient", "sparkles")
        self._btn_grid(card, [(lambda par, k=k, n=n, i=i: self._btn(
            par, f"{i} {n}", lambda: self._pref("ambient", k), selected=(k == cur),
            font=("Segoe UI", 7, "bold"), pady=3, padx=1)) for k, n, i in AMBIENT_MODES], 3)

        card = self._card(body, "SCREEN EFFECTS")
        tg = [("Glitch flicker", "glitch", True), ("Click ripple", "ripple", True),
              ("Window shake", "shake", True), ("Banner toasts", "toasts", True)]
        self._btn_grid(card, [(lambda par, t=t: self._toggle(par, t[0], t[1], t[2])) for t in tg], 2)

        card = self._card(body, "TARGET CELEBRATION")
        self._seg(card, [(n, k) for k, n in CELEBRATIONS], self.prefs.get("celebrate_style", "random"),
                  lambda v: self._pref("celebrate_style", v))
        self._btn(card, "🎆  Preview celebration", lambda: self._celebrate(test=True), fg="#fde047",
                  font=("Segoe UI", 7, "bold")).pack(fill="x", pady=(2, 0))

        card = self._card(body, "SOUND FX  ·  synthesised, no files needed")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 4))
        for i, (txt, key, d) in enumerate((("🔊 Sound", "sfx", True), ("UI clicks", "sfx_ui", True),
                                           ("Hour chime", "hour_chime", True))):
            self._toggle(row, txt, key, d).pack(side="left", expand=True, fill="x", padx=(0 if i == 0 else 2, 0))
        self._seg(card, [(n, k) for k, n in PACKS.items()], self.prefs.get("sfx_pack", "anime"), self._set_pack)
        self._slider(card, "Volume", 0.1, 1.0, 0.1, float(self.prefs.get("sfx_volume", 0.6)),
                     self._set_volume, lambda v: f"{int(v * 100)}%")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(3, 0))
        for i, (lbl, nm) in enumerate((("▶ Fanfare", "win"), ("▶ Chime", "hour"), ("▶ Alert", "warn"), ("▶ Sparkle", "theme"))):
            self._btn(row, lbl, lambda n=nm: self._snd(n), font=("Segoe UI", 7, "bold"),
                      pady=2, padx=1).pack(side="left", expand=True, fill="x", padx=(0 if i == 0 else 2, 0))

        card = self._card(body, "REMINDERS  &  AUTOMATION")
        self._toggle(card, "“Almost there!” alert at 90%", "almost_alert", True).pack(fill="x", pady=(0, 3))
        tk.Label(card, text="Eye-rest reminder every…", fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(anchor="w")
        self._seg(card, [("Off", 0), ("20m", 20), ("30m", 30), ("45m", 45), ("60m", 60)],
                  int(self.prefs.get("break_minutes", 0)), self._set_break)
        tk.Label(card, text="Clock style rotation lives in the Clock tab  (AUTO-CHANGE).", fg=UI["muted"], bg=UI["card"],
                 font=("Segoe UI", 6)).pack(anchor="w")

    def _set_pack(self, key):
        self._pref("sfx_pack", key)
        self.snd.pregen()
        self.root.after(250, lambda: self._snd("theme"))

    def _set_volume(self, v):
        self._set_quiet("sfx_volume", round(v, 1))
        job = getattr(self, "_vol_job", None)
        if job:
            try:
                self.root.after_cancel(job)
            except Exception:
                pass
        self._vol_job = self.root.after(350, lambda: (self.snd.pregen(), self.root.after(200, lambda: self._snd("notify"))))

    def _set_break(self, v):
        self.prefs["break_minutes"] = int(v)
        bm = int(v) * 60
        self._last_break = int(self._elapsed() // bm) if bm else 0
        save_prefs(self.prefs)
        self._render_tab()

    # ── Tab: Goal ───────────────────────────────────────────────────────────

    def _tab_goal(self, body):
        tm = int(self.prefs.get("target_minutes", 510))
        card = self._card(body, "DAILY TARGET")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 5))
        self._btn(row, "−15m", lambda: self.set_target_minutes(tm - 15), font=("Segoe UI", 8, "bold"),
                  padx=10).pack(side="left")
        tk.Label(row, text=hm_label(tm), fg=UI["accent"], bg=UI["card"],
                 font=("Segoe UI", 15, "bold")).pack(side="left", expand=True)
        self._btn(row, "+15m", lambda: self.set_target_minutes(tm + 15), font=("Segoe UI", 8, "bold"),
                  padx=10).pack(side="right")
        presets = [("4h", 240), ("6h", 360), ("7h", 420), ("8h", 480), ("8.5h", 510), ("9h", 540), ("10h", 600)]
        self._seg(card, [(l, v) for l, v in presets], tm, self.set_target_minutes)
        self._btn(card, "✎  Custom target…", self._ask_target, fg=UI["accent"],
                  font=("Segoe UI", 7, "bold")).pack(fill="x", pady=(2, 0))

        card = self._card(body, "CELEBRATION")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 4))
        self._toggle(row, "Celebrate at target", "celebrate", True).pack(side="left", expand=True, fill="x")
        self._btn(card, "🎉  Preview celebration  (style: FX tab)", lambda: self._celebrate(test=True), fg="#fde047",
                  font=("Segoe UI", 7, "bold")).pack(fill="x")

        card = self._card(body, "LOCK SCREEN  ·  Win+L")
        self._toggle(card, "Count lock-screen time as floor time", "count_lock_time", False).pack(fill="x", pady=(0, 3))
        tk.Label(card, text="Off: the timer pauses while the PC is locked.\n"
                            "On: it keeps counting through the lock (every lock is still logged).\n"
                            "A day marked as leave / holiday / weekend always takes priority.",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), justify="left",
                 wraplength=POP_W - 70).pack(anchor="w")

        card = self._card(body, "IDLE FADE")
        self._toggle(card, "Dim the HUD until I hover it", "idle_fade", False).pack(fill="x", pady=(0, 3))
        self._slider(card, "Idle transparency", 0.05, 0.9, 0.05, float(self.prefs.get("idle_opacity", 0.30)),
                     lambda v: self._set_quiet("idle_opacity", round(v, 2)), lambda v: f"{int(v * 100)}%")

        card = self._card(body, "TIPS")
        tk.Label(card, text="Drag to move (snaps to edges)  ·  Wheel to resize\n"
                            "Middle-click / Ctrl+wheel to cycle clock styles  ·  Double-click to cheer\n"
                            "Right-click for this panel",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), justify="left",
                 wraplength=POP_W - 70).pack(anchor="w")

    def _ask_target(self):
        pops = [w for w in (self.popup, self.root) if w is not None]
        self._no_top = True
        try:
            for w in pops:
                w.attributes("-topmost", False)
            ans = simpledialog.askstring("Daily target", "Target as H:MM (e.g. 8:30) or decimal hours (e.g. 7.5):",
                                         parent=self.popup or self.root)
        finally:
            self._no_top = False
            for w in pops:
                try:
                    w.attributes("-topmost", True)
                except tk.TclError:
                    pass
        if not ans:
            return
        try:
            ans = ans.strip()
            if ":" in ans:
                hh, mm = ans.split(":")[:2]
                minutes = int(hh) * 60 + int(mm)
            else:
                v = float(ans)
                minutes = int(round(v * 60)) if v <= 24 else int(round(v))
            self.set_target_minutes(minutes)
        except Exception:
            messagebox.showerror("Invalid target", f"Could not parse '{ans}'. Try 8:30 or 7.5.")

    # ── Tab: Days off ───────────────────────────────────────────────────────

    def _tab_days(self, body):
        now  = ist_now()
        tkey = today_key()

        y, m = self._cal_ym or (now.year, now.month)
        card = self._card(body, "CALENDAR  ·  pick a mark, then tap days")
        self._seg(card, [("Leave", "leave"), ("Holiday", "holiday"), ("Weekend", "weekend"), ("Clear", "clear")],
                  self._day_brush, self._set_brush)

        nav = tk.Frame(card, bg=UI["card"])
        nav.pack(fill="x", pady=(2, 3))
        self._btn(nav, "◀", lambda: self._cal_nav(-1), font=("Segoe UI", 8, "bold"), padx=10).pack(side="left")
        tk.Label(nav, text=f"{calendar.month_name[m]} {y}", fg=UI["text"], bg=UI["card"],
                 font=("Segoe UI", 9, "bold")).pack(side="left", expand=True)
        self._btn(nav, "▶", lambda: self._cal_nav(1), font=("Segoe UI", 8, "bold"), padx=10).pack(side="right")

        grid = tk.Frame(card, bg=UI["card"])
        grid.pack(fill="x")
        for c in range(7):
            grid.columnconfigure(c, weight=1, uniform="cal")
        for c, lab in enumerate("MTWTFSS"):
            tk.Label(grid, text=lab, fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7, "bold")).grid(row=0, column=c)
        for r, week in enumerate(calendar.monthcalendar(y, m), start=1):
            for c, d in enumerate(week):
                if not d:
                    continue
                key = f"{y}-{m:02d}-{d:02d}"
                t   = day_type(key)
                btn = tk.Button(grid, text=str(d), command=lambda k=key: self._cal_click(k),
                                bg=DAY_TYPES[t][2] if t else UI["btn"], fg="#0b1120" if t else UI["text"],
                                activebackground=UI["btn_hi"], bd=0, relief="flat", cursor="hand2",
                                font=("Segoe UI", 8, "bold"), pady=3,
                                highlightthickness=2 if key == tkey else 0,
                                highlightbackground="#ffffff", highlightcolor="#ffffff")
                btn.grid(row=r, column=c, sticky="nsew", padx=1, pady=1)
                btn.bind("<Button-3>", lambda e, k=key: self._cal_menu(e, k))      # right-click menu

        counts = self._month_off_counts(y, m)
        lg = tk.Frame(card, bg=UI["card"])
        lg.pack(fill="x", pady=(5, 0))
        for t, (lab, _short, col) in DAY_TYPES.items():
            tk.Label(lg, text="■", fg=col, bg=UI["card"], font=("Segoe UI", 8)).pack(side="left")
            tk.Label(lg, text=f"{lab} {counts[t]}   ", fg=UI["muted"], bg=UI["card"],
                     font=("Segoe UI", 7)).pack(side="left")
        tk.Label(card, text="Right-click a day for a quick menu  ·  tap a marked day again to un-mark it",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7), wraplength=POP_W - 70,
                 justify="left").pack(anchor="w", pady=(4, 0))

        card = self._card(body)
        self._toggle_cb(card, "Treat every Saturday & Sunday as a weekend", self.prefs.get("auto_weekend", False),
                        self._set_auto_weekend).pack(fill="x")

    # ── Tab: Stats ──────────────────────────────────────────────────────────

    def _day_seconds(self, d):
        key = d.strftime("%Y-%m-%d")
        if key == self._key:
            return self._elapsed()
        ent = self._data.get(key)
        if ent is None:
            ym = (d.year, d.month)
            arch = self._arch_cache.get(ym)
            if arch is None:
                path = LOG_DIR / f"{month_name(*ym)}.json"
                try:
                    arch = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
                except Exception:
                    arch = {}
                self._arch_cache[ym] = arch
            ent = arch.get(key)
        return float(ent.get("elapsed", 0)) if isinstance(ent, dict) else 0.0

    def _all_days(self):
        """{date_key: elapsed_seconds} across live data + every monthly archive."""
        out = {}
        for f in LOG_DIR.glob("*.json"):
            if f.name in ("session_data.json", "days_off.json"):
                continue
            try:
                for k, v in json.loads(f.read_text(encoding="utf-8")).items():
                    if isinstance(v, dict):
                        out[k] = max(out.get(k, 0.0), float(v.get("elapsed", 0)))
            except Exception:
                pass
        for k, v in self._data.items():
            if isinstance(v, dict):
                out[k] = max(out.get(k, 0.0), float(v.get("elapsed", 0)))
        out[self._key] = self._elapsed()
        return out

    def _streak(self, days):
        today, n = ist_now().date(), 0
        for i in range(0, 400):
            d = today - timedelta(days=i)
            v = days.get(d.strftime("%Y-%m-%d"), 0.0)
            if v >= TARGET_SECONDS:
                n += 1
            elif i == 0:
                continue                                    # today not finished yet: don't break
            elif day_type(d.strftime("%Y-%m-%d")) is not None:
                continue                                    # leave / holiday / weekend never break it
            elif d.weekday() >= 5 and v < 60:
                continue                                    # weekends off don't break it
            else:
                break
        return n

    def _export_csv(self):
        try:
            days = self._all_days()
            out = LOG_DIR / f"export_{ist_now().strftime('%Y%m%d_%H%M')}.csv"
            lines = ["date,weekday,day_type,elapsed_seconds,elapsed_hms,target_hit"]
            marked = {k for k, t in _DAYS_OFF.items() if t in DAY_TYPES}
            for k in sorted(set(days) | marked):
                v = days.get(k, 0.0)
                try:
                    wd = datetime.strptime(k, "%Y-%m-%d").strftime("%a")
                except ValueError:
                    wd = ""
                dt = day_type(k)
                hit = "yes" if (dt is None and v >= TARGET_SECONDS) else ("off" if dt else "no")
                lines.append(f"{k},{wd},{DAY_TYPES[dt][0].lower() if dt else 'working'},{int(v)},{hms(v)},{hit}")
            out.write_text("\n".join(lines) + "\n", encoding="utf-8")
            self.toast("CSV exported!", "#22c55e", 2.2, sfx="notify")
            try:
                os.startfile(str(LOG_DIR))
            except Exception:
                pass
        except Exception:
            log_error("export_csv:\n" + traceback.format_exc())
            self._snd("error")

    def _tab_stats(self, body):
        self._arch_cache.clear()
        el  = self._elapsed()
        rem = max(TARGET_SECONDS - el, 0)
        pct = int(min(el / TARGET_SECONDS, 1.0) * 100)
        day_on = max(0, (ist_now() - self._day_start).total_seconds())
        try:
            _ts = self._today_summary()
            lock_s, lock_n = _ts["locked_s"], _ts["lock_count"]
            logon_txt = _ts["first_login"].strftime("%H:%M") if _ts["first_login"] else "--:--"
        except Exception:
            log_error("stats summary:\n" + traceback.format_exc())
            lock_s, lock_n, logon_txt = 0, 0, "--:--"

        card = self._card(body, "TODAY")
        grid = tk.Frame(card, bg=UI["card"])
        grid.pack(fill="x")
        items = [("Floor time", hms(el), f"({pct}%)", UI["good"]),
                 ("Remaining", hms(rem), "left", UI["warn"]),
                 ("PC on", hms(day_on), f"since {logon_txt}", UI["muted"]),
                 ("Locked / away", hms(lock_s),
                  f"({lock_n}x · counted)" if self.prefs.get("count_lock_time") else f"({lock_n}x)", UI["muted"])]
        for i in range(2):
            grid.columnconfigure(i, weight=1, uniform="s")
        for idx, (label, val, sub, col) in enumerate(items):
            r, c = divmod(idx, 2)
            cell = tk.Frame(grid, bg=UI["card"])
            cell.grid(row=r, column=c, sticky="w", pady=2)
            tk.Label(cell, text=label, fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(anchor="w")
            vf = tk.Frame(cell, bg=UI["card"])
            vf.pack(anchor="w")
            tk.Label(vf, text=val, fg=col, bg=UI["card"], font=("Consolas", 10, "bold")).pack(side="left")
            tk.Label(vf, text=f" {sub}", fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 6)).pack(side="left")

        tdt = day_type(today_key())
        if tdt:
            tk.Label(card, text=f"●  Today is marked as {DAY_TYPES[tdt][0].lower()} (day off)", fg=DAY_TYPES[tdt][2],
                     bg=UI["card"], font=("Segoe UI", 7, "bold")).pack(anchor="w", pady=(4, 0))

        # rank / streak / power
        days_all = self._all_days()
        pctf = min(el / TARGET_SECONDS, 1.0)
        card = self._card(body, "ANIME RANK  ·  gamified")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x")
        P0 = self._theme_palette()
        rk = rank_for(pctf)
        rcv = tk.Canvas(row, width=54, height=54, bg=UI["card"], highlightthickness=0, bd=0)
        rcv.pack(side="left", padx=(0, 8))
        rcol = TARGET_MET_FG if rk in ("S", "SS") else P0["fg"]
        rcv.create_oval(3, 3, 51, 51, outline=lerp_color(UI["card"], rcol, 0.35), width=5)
        rcv.create_arc(3, 3, 51, 51, start=90, extent=-359.9 * pctf, style="arc", outline=rcol, width=5)
        rcv.create_text(27, 28, text=rk, fill=rcol, font=("Segoe UI", 15 if len(rk) == 1 else 12, "bold"))
        col2 = tk.Frame(row, bg=UI["card"])
        col2.pack(side="left", fill="x", expand=True)
        pl = power_level(el, TARGET_SECONDS)
        tk.Label(col2, text="POWER OVER 9000!" if pl > 9000 else f"Power level  {pl:,}",
                 fg=TARGET_MET_FG if pl >= 9000 else UI["text"], bg=UI["card"], font=("Segoe UI", 9, "bold")).pack(anchor="w")
        st = self._streak(days_all)
        tk.Label(col2, text=f"🔥 Streak: {st} day{'s' if st != 1 else ''}   ·   ⏱ Lifetime: {sum(days_all.values()) / 3600:.0f}h",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(anchor="w")

        # 7-day chart
        card = self._card(body, "LAST 7 DAYS")
        today = ist_now().date()
        days = [today - timedelta(days=i) for i in range(6, -1, -1)]
        vals = [self._day_seconds(d) for d in days]
        W, H, base, top = 302, 104, 84, 20
        cv = tk.Canvas(card, width=W, height=H, bg=UI["card"], highlightthickness=0, bd=0)
        cv.pack()
        P = self._theme_palette()
        maxv = max(max(vals), TARGET_SECONDS) * 1.06
        slot = W / 7
        for i, (d, v) in enumerate(zip(days, vals)):
            x0, x1 = i * slot + 9, (i + 1) * slot - 9
            hgt = (v / maxv) * (base - top)
            met = v >= TARGET_SECONDS
            col = TARGET_MET_FG if met else lerp_color(P["fg"], P["fg2"], i / 6)
            cv.create_rectangle(x0, base - (base - top), x1, base, fill=UI["panel"], outline="")
            if hgt > 0.5:
                cv.create_rectangle(x0, base - hgt, x1, base, fill=col, outline="")
                cv.create_rectangle(x0, base - hgt, x1, base - hgt + 2, fill=lerp_color(col, "#ffffff", 0.55), outline="")
            if i == 6:
                cv.create_rectangle(x0 - 1, base - (base - top) - 1, x1 + 1, base + 1, outline="#ffffff")
            dtp = day_type(d.strftime("%Y-%m-%d"))
            if dtp and v < 60:
                cv.create_text((x0 + x1) / 2, base - (base - top) / 2, text=DAY_TYPES[dtp][1],
                               fill=DAY_TYPES[dtp][2], font=("Segoe UI", 11, "bold"))
            cv.create_text((x0 + x1) / 2, max(8, base - hgt - 7), text=f"{v / 3600:.1f}",
                           fill=UI["text"] if v else UI["muted"], font=("Segoe UI", 7))
            cv.create_text((x0 + x1) / 2, base + 11, text=d.strftime("%a")[:2],
                           fill=UI["accent"] if i == 6 else UI["muted"], font=("Segoe UI", 7, "bold"))
        yt = base - (TARGET_SECONDS / maxv) * (base - top)
        cv.create_line(0, yt, W, yt, fill=TARGET_MET_FG, dash=(3, 3))
        cv.create_text(W - 2, yt - 6, text="goal", fill=TARGET_MET_FG, anchor="e", font=("Segoe UI", 6))

        # month summary
        card = self._card(body, "THIS MONTH")
        now = ist_now()
        month_vals = {}
        for k in list(self._data.keys()):
            if k.startswith(now.strftime("%Y-%m-")) and isinstance(self._data[k], dict):
                month_vals[k] = float(self._data[k].get("elapsed", 0))
        month_vals[self._key] = el
        worked = [v for v in month_vals.values() if v > 60]
        hit = sum(1 for v in month_vals.values() if v >= TARGET_SECONDS)
        avg = sum(worked) / len(worked) if worked else 0
        best = max(worked) if worked else 0
        wk = sum(vals)
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x")
        for i, (lbl, v, col) in enumerate((("Target hit", f"{hit} day{'s' if hit != 1 else ''}", TARGET_MET_FG),
                                           ("Daily avg", hm_label(int(avg // 60)) if worked else "—", UI["text"]),
                                           ("Best day", hm_label(int(best // 60)) if worked else "—", UI["good"]),
                                           ("7-day total", hm_label(int(wk // 60)), UI["accent"]))):
            cell = tk.Frame(row, bg=UI["card"])
            cell.pack(side="left", expand=True, fill="x")
            tk.Label(cell, text=lbl, fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 6)).pack()
            tk.Label(cell, text=v, fg=col, bg=UI["card"], font=("Segoe UI", 9, "bold")).pack()

        offs = self._month_off_counts(now.year, now.month)
        if any(offs.values()):
            tk.Label(card, text="Days off:  " + "   ·   ".join(f"{DAY_TYPES[t][0]} {n}" for t, n in offs.items() if n),
                     fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(anchor="w", pady=(4, 0))

        # 5-week heatmap
        card = self._card(body, "LAST 5 WEEKS  ·  heatmap")
        cs, gp = 14, 4
        hcv = tk.Canvas(card, width=7 * (cs + gp) + 22, height=5 * (cs + gp) + 4, bg=UI["card"], highlightthickness=0, bd=0)
        hcv.pack(anchor="w")
        start = today - timedelta(days=today.weekday() + 28)
        for i, lab in enumerate("MTWTFSS"):
            hcv.create_text(18 + i * (cs + gp) + cs / 2, 6, text=lab, fill=UI["muted"], font=("Segoe UI", 6))
        P1 = self._theme_palette()
        for n in range(35):
            d = start + timedelta(days=n)
            r, cidx = divmod(n, 7)
            x, y = 14 + cidx * (cs + gp), 14 + r * (cs + gp) - 4
            if d > today:
                hcv.create_rectangle(x + 4, y, x + 4 + cs, y + cs, outline=UI["line"])
                continue
            v = days_all.get(d.strftime("%Y-%m-%d"), 0.0)
            f = min(1.0, v / TARGET_SECONDS)
            colr = TARGET_MET_FG if f >= 1 else (UI["panel"] if v < 60 else lerp_color(lerp_color(UI["panel"], P1["fg"], 0.25), P1["fg"], f))
            dtp = day_type(d.strftime("%Y-%m-%d"))
            if dtp and v < 60:
                colr = DAY_TYPES[dtp][2]                    # day off: coloured by its type
            hcv.create_rectangle(x + 4, y, x + 4 + cs, y + cs, fill=colr, outline="#ffffff" if d == today else "")
        lg = tk.Frame(card, bg=UI["card"])
        lg.pack(anchor="w", pady=(4, 0))
        for t, (lab, _short, col) in DAY_TYPES.items():
            tk.Label(lg, text="■", fg=col, bg=UI["card"], font=("Segoe UI", 7)).pack(side="left")
            tk.Label(lg, text=f"{lab}   ", fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 7)).pack(side="left")
        self._btn(card, "📤  Export all days to CSV", self._export_csv, fg=UI["accent"],
                  font=("Segoe UI", 7, "bold")).pack(fill="x", pady=(6, 0))

    # ── Daily log: summaries, export, viewer ─────────────────────────────

    def _today_summary(self):
        """Today's live summary (running segment + open lock included)."""
        with self._lock:
            snap = copy.deepcopy(self._snapshot())
        return daily_log.summarize_day(self._key, snap[self._key], TARGET_SECONDS, live=True,
                                       now=ist_now().replace(tzinfo=None),
                                       live_elapsed=snap[self._key]["elapsed"])

    def _all_summaries(self):
        """Every recorded day (archives + live), newest first."""
        with self._lock:
            snap = copy.deepcopy(self._snapshot())
        days = daily_log.load_all_days(LOG_DIR, snap)
        return daily_log.build_summaries(days, TARGET_SECONDS, self._key,
                                         ist_now().replace(tzinfo=None), snap[self._key]["elapsed"])

    def _export_log_csv(self):
        """Export the daily log as a CSV timesheet (works with any spreadsheet)."""
        from tkinter import filedialog
        default_name = f"timesheet_{ist_now().strftime('%Y-%m')}.csv"
        path = filedialog.asksaveasfilename(
            parent=self.popup or self.root,
            title="Export Timesheet CSV",
            initialdir=str(LOG_DIR),
            initialfile=default_name,
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        if not path:
            return
        try:
            daily_log.write_csv(path, self._all_summaries())
            messagebox.showinfo("Export Successful", f"Daily log exported to:\n{path}")
        except Exception as e:
            messagebox.showerror("Export Failed", f"Could not export CSV:\n{e}")

    def _open_log_file(self, name):
        """Open logs/<name> (rebuilding the daily log first if it doesn't exist yet)."""
        path = LOG_DIR / name
        try:
            if not path.exists():
                self._export_daily_log(wait=True)
            os.startfile(str(path))
        except Exception as e:
            messagebox.showerror("Open failed", f"Could not open {name}:\n{e}")

    def _select_log_day(self, key, detail, by_key):
        self._log_sel = key
        s = by_key.get(key)
        if s:
            detail.config(text=daily_log.format_day_text(s))

    def _tab_logs(self, body):
        """Daily log: logon time, lock periods, day end and work screen time per day."""
        summaries = self._all_summaries()

        card = self._card(body, "DAILY LOG FILES")
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x", pady=(0, 3))
        self._btn(row, "📊 Open Excel log", lambda: self._open_log_file("daily_log.xlsx"), fg=UI["accent"],
                  font=("Segoe UI", 8, "bold"), pady=4).pack(side="left", expand=True, fill="x", padx=(0, 2))
        self._btn(row, "📄 Open text log", lambda: self._open_log_file("daily_log.txt"), fg=UI["text"],
                  font=("Segoe UI", 8), pady=4).pack(side="right", expand=True, fill="x", padx=(2, 0))
        row = tk.Frame(card, bg=UI["card"])
        row.pack(fill="x")
        self._btn(row, "⬇ Export CSV…", self._export_log_csv, fg=UI["text"],
                  font=("Segoe UI", 8), pady=4).pack(side="left", expand=True, fill="x", padx=(0, 2))
        self._btn(row, "📁 Logs folder", lambda: os.startfile(str(LOG_DIR)), fg=UI["text"],
                  font=("Segoe UI", 8), pady=4).pack(side="right", expand=True, fill="x", padx=(2, 0))
        tk.Label(card, text="Rebuilt automatically on every lock / unlock / shutdown and every 5 min.",
                 fg=UI["muted"], bg=UI["card"], font=("Segoe UI", 6)).pack(anchor="w", pady=(3, 0))

        if not summaries:
            tk.Label(body, text="No days recorded yet.", fg=UI["muted"], bg=UI["panel"],
                     font=("Segoe UI", 8)).pack(pady=8)
            return

        by_key = {s["key"]: s for s in summaries}
        sel = getattr(self, "_log_sel", None)
        if sel not in by_key:
            sel = summaries[0]["key"]
        card = self._card(body, "SELECTED DAY  ·  click a day below")
        detail = tk.Label(card, text=daily_log.format_day_text(by_key[sel]), justify="left", anchor="w",
                          fg=UI["text"], bg=UI["card"], font=("Consolas", 7), wraplength=POP_W - 62)
        detail.pack(anchor="w", fill="x")

        card = self._card(body, f"RECENT DAYS · {len(summaries)} recorded   (on → end · Nx = locks · work time)")
        for s in summaries[:45]:
            r = tk.Frame(card, bg=UI["card"], cursor="hand2", pady=1)
            r.pack(fill="x")
            logon = s["first_login"].strftime("%H:%M") if s["first_login"] else "--:--"
            if s["live"]:
                end = "now"
            else:
                end = s["day_end"].strftime("%H:%M") + ("+1" if s["day_end"] and s["day_end"].date() > s["date"] else "") \
                    if s["day_end"] else "--:--"
            met = s["met"]
            widgets = [
                tk.Label(r, text=f"{s['date'].strftime('%a %d %b')}" + (" ●" if s["live"] else ""),
                         fg=UI["accent"] if s["live"] else UI["text"], bg=UI["card"],
                         font=("Segoe UI", 8, "bold" if s["live"] else "normal"), width=9, anchor="w"),
                tk.Label(r, text=f"{logon} → {end}", fg=UI["muted"], bg=UI["card"], font=("Consolas", 8),
                         width=16, anchor="w"),
                tk.Label(r, text=("%dx" % s["lock_count"]) if s["lock_count"] else "", fg=UI["muted"],
                         bg=UI["card"], font=("Segoe UI", 7), width=3, anchor="w"),
                tk.Label(r, text=hms(s["work_s"]) + (" ✓" if met else "  "),
                         fg=TARGET_MET_FG if met else UI["text"], bg=UI["card"], font=("Consolas", 8, "bold"),
                         anchor="e"),
            ]
            for w_ in widgets[:3]:
                w_.pack(side="left")
            widgets[3].pack(side="right")
            for w_ in [r] + widgets:
                w_.bind("<Button-1>", lambda e, k=s["key"]: self._select_log_day(k, detail, by_key))

    # ── Pause toggle (also keeps the popup button in sync) ──────────────────

    def _toggle_pause(self, popup=None):
        if self._active():
            self._man_pause = True
            self._log_event("manual_pause")
            self._stop_seg("manual_pause")
            self._snd("pause")
        else:
            self._snd("resume")
            self._man_pause = False
            self._log_event("manual_resume")
            self._resume_if_allowed()
        self.apply_theme()
        if popup and popup.winfo_exists() and hasattr(self, "_btn_pause") and self._btn_pause.winfo_exists():
            self._btn_pause.config(
                text="⏸ Pause Timer" if self._active() else "▶ Resume Timer",
                bg="#0284c7" if not self._active() else "#334155")

    # ── Main UI ticks ───────────────────────────────────────────────────────

    def _check_target(self):
        S = self._state()
        if S["met"] and not self._celebrated:
            self._celebrated = True
            if self.prefs.get("celebrate", True):
                self._celebrate()
            if self._overlay_hidden:
                self._tray_notify("Daily target reached", f"You have logged {hm_label(TARGET_SECONDS // 60)} today. Well done!")
            self.apply_theme()
        elif not S["met"]:
            self._celebrated = False
        if S["waiting"] or not S["active"]:
            return
        el, p = S["el"], self.prefs
        hr = int(el // 3600)
        if hr > self._last_hour:
            self._last_hour = hr
            if p.get("hour_chime", True):
                self._mini_burst()
                self._snd("hour")
                self.toast(f"{hr}h logged!  Ganbatte!", None, 1.9, sfx=None)
        elif hr < self._last_hour:
            self._last_hour = hr
        if p.get("almost_alert", True) and not self._warned and not S["off"] and 0.9 <= el / TARGET_SECONDS < 1.0:
            self._warned = True
            self.toast(f"Almost there!  {hms_label(TARGET_SECONDS - el)} left", "#ff9d00", 2.6, sfx="warn")
        elif el / TARGET_SECONDS < 0.9:
            self._warned = False
        bm = int(p.get("break_minutes", 0)) * 60
        if bm:
            idx = int(el // bm)
            if idx > self._last_break:
                self._last_break = idx
                if not (hr > 0 and el % 3600 < 60):             # don't stack with the hour banner
                    self.toast("Rest your eyes  ·  look away 20s", "#5cc8ff", 3.0, sfx="notify")
            elif idx < self._last_break:
                self._last_break = idx

    def _tick(self):
        if not self._running:
            return
        try:
            if RESTART_SIGNAL.exists():      # a newer launch asked us to save and exit
                try:
                    RESTART_SIGNAL.unlink()
                except Exception:
                    pass
                self._quit()
                return
            self._roll_day_if_needed()
            now_t = time.time()
            if now_t - self._last_ckpt >= HEARTBEAT_S:
                self._last_ckpt = now_t
                self._persist(export=False)           # cheap crash-safe heartbeat
            if now_t - self._last_export_t >= LOG_EXPORT_S:
                self._export_daily_log()
            self._check_target()
            ac = int(self.prefs.get("auto_cycle_min", 0))
            if ac and time.time() - self._last_cycle > ac * 60 and self.popup is None:
                self.next_clock_style(random.randint(1, max(1, len(self._cycle_pool()) - 1)), quiet=False)
        except Exception:
            log_error("tick:\n" + traceback.format_exc())
        self.root.after(1000, self._tick)

    def _update_chrome(self):
        """Per-frame touch-ups: pulsing border, status dot, idle fade."""
        S = self._state()
        P = self._palette(S)
        bcol = self._border_color(P, S)
        if self._last.get("border") != bcol:
            self.root.configure(bg=bcol)
            self._last["border"] = bcol

        if S["waiting"]:
            dot = DAY_TYPES[S["off"]][2] if S.get("off") else "#f59e0b"
        elif S["active"]:
            dot = lerp_color(P["bg"], P["accent"], 0.55 + 0.45 * (0.5 + 0.5 * math.sin(S["now"] * 3)))
        else:
            dot = PAUSED_FG
        if self._last.get("dot") != dot:
            self.status_dot.config(fg=dot)
            self._last["dot"] = dot

        target = float(self.prefs.get("opacity", 0.92))
        if self.prefs.get("idle_fade") and self.popup is None:
            px, py = self.root.winfo_pointerxy()
            x0, y0 = self.root.winfo_rootx(), self.root.winfo_rooty()
            inside = x0 <= px <= x0 + self.root.winfo_width() and y0 <= py <= y0 + self.root.winfo_height()
            if not inside:
                target = min(target, float(self.prefs.get("idle_opacity", 0.30)))
        if abs(self._alpha_cur - target) > 0.004:
            self._alpha_cur += (target - self._alpha_cur) * 0.25
            if abs(self._alpha_cur - target) < 0.01:
                self._alpha_cur = target
            try:
                self.root.attributes("-alpha", self._alpha_cur)
            except tk.TclError:
                pass

    def _anim_tick(self):
        """Fast loop: redraws the clock artwork, bar shimmer and chrome (~15 fps)."""
        if not self._running:
            return
        if self._overlay_hidden:                       # nothing is visible: idle at 2 fps
            self.root.after(500, self._anim_tick)
            return
        try:
            self._apply_shake()
            self._render_style()
            now = time.time()
            if now - self._last_bar_t > 0.10:
                self._last_bar_t = now
                self._draw_progress_bar()
            self._update_chrome()
            if now - getattr(self, "_last_top", 0) > 0.4:
                self._last_top = now
                self._keep_on_top()
        except tk.TclError:
            pass
        except Exception:
            log_error("anim_tick:\n" + traceback.format_exc())
        self.root.after(int(1000 / max(3, int(self.prefs.get("anim_fps", 15) or 15))), self._anim_tick)


    # ── Misc ────────────────────────────────────────────────────────────────

    def _on_tk_error(self, exc, val, tb):
        log_error("".join(traceback.format_exception(exc, val, tb)))

    def _quit(self, then=None):
        self._shutdown("quit")        # a manual quit / restart: next launch resumes, never resets
        if then is not None:          # e.g. import data / start the new version, after the state is saved
            try:
                then()
            except Exception:
                log_error("quit hook:\n" + traceback.format_exc())
        try:
            if self.tray:
                self.tray.stop()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)

    def run(self):
        self.root.mainloop()


# ── Entry point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if "--version" in sys.argv:
        try:
            sys.stdout.write(APP_VERSION + "\n")
        except Exception:
            pass
        sys.exit(0)
    if not acquire_single_instance():
        # Already running. With --restart (used by run_screen_time_hud.bat) ask it to save
        # and quit, then take over; otherwise exit silently (no extra window).
        if "--restart" not in sys.argv or not request_restart():
            sys.exit(0)
    try:
        RESTART_SIGNAL.unlink()          # never inherit a stale signal
    except Exception:
        pass
    upd_log(f"start v{APP_VERSION} frozen={FROZEN}")
    if FROZEN and Updater(lambda k: None).startup_apply():
        os._exit(0)                      # a downloaded update was installed and started - this copy is done

    try:
        ScreenTimeHUD().run()
    except Exception:
        log_error("Startup:\n" + traceback.format_exc())
        try:
            messagebox.showerror("Screen Time HUD — startup failed",
                                  traceback.format_exc()[-1000:])
        except Exception:
            pass
