"""Window Hopper - a desktop overlay platformer for Windows (part of Screen Time HUD).

A little character runs across your real screen and jumps around grabbing
stars. Platforms are:
  * the top edges of your open windows (they carry you along when dragged)
  * anything drawn on screen: tabs, panel borders, toolbars, list rows and
    lines of text (the screen is captured once, then again only when its
    content changes - e.g. you switch a tab - or when you press F5).  This
    needs numpy; without it only window edges are used.

Power-ups appear now and then in coloured bubbles. Grab one for 12 seconds of:
    green  spring boots   super high jump
    blue   bolt           run fast
    purple wings          triple jump
    red    magnet         pulls stars towards you
    orange giant          grow big (easier to grab things)
The overlay is always-on-top and click-through, so you can keep working.

By default it plays itself (autopilot). Press the arrow keys to take over;
autopilot resumes after a few seconds without input.

Controls (global, work from any app):
    Left / Right    move
    Up              jump (press again in the air for a double jump)
    Down            drop down through the platform you're standing on
    F5              rescan the screen for platforms
    F6              show / hide the detected platforms
    F7              screen-scan platforms on/off (window edges only)
    F9              turn keyboard control on/off (handy while typing)
    F10             autopilot on/off (off = it only moves when you play)
    F8              hide / show the game
    Ctrl+Shift+Q    quit

It runs as its own process, started and closed by the HUD's top-right button
(or the tray menu).  The settings panel can be dragged by its title bar; its
position and toggles are saved in hopper_settings.json in the HUD's data folder.
"""

import ctypes
import ctypes.wintypes as wt
import json
import math
import os
import random
from bisect import bisect_left, bisect_right
import threading
import time
import tkinter as tk
import tkinter.font as tkfont

from .. import config
from .launcher import GAME_TITLE

# ----------------------------------------------------------------------------
# Win32 setup
# ----------------------------------------------------------------------------
def set_dpi_awareness():
    """Per-monitor DPI aware, so pixels here match the real screen.  Only the game process does this."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi

user32.IsWindowVisible.argtypes = [wt.HWND]
user32.IsIconic.argtypes = [wt.HWND]
user32.GetWindowTextLengthW.argtypes = [wt.HWND]
user32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
user32.SetWindowLongW.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_long]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetParent.argtypes = [wt.HWND]
user32.GetParent.restype = wt.HWND
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, ctypes.c_uint]
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
dwmapi.DwmGetWindowAttribute.argtypes = [wt.HWND, wt.DWORD, ctypes.c_void_p, wt.DWORD]

EnumWindowsProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x8
WS_EX_TRANSPARENT = 0x20
user32.GetForegroundWindow.restype = wt.HWND
user32.FindWindowW.restype = wt.HWND
user32.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
WS_EX_TOOLWINDOW = 0x80
WS_EX_LAYERED = 0x80000
DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14
HWND_TOPMOST = wt.HWND(-1)
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE = 0x1, 0x2, 0x10

SKIP_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}

VK_LEFT, VK_UP, VK_RIGHT, VK_DOWN = 0x25, 0x26, 0x27, 0x28
VK_F5, VK_F6, VK_F7, VK_F8, VK_F9, VK_F10 = 0x74, 0x75, 0x76, 0x77, 0x78, 0x79
VK_CTRL, VK_SHIFT, VK_Q = 0x11, 0x10, 0x51


def key_down(vk):
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


# ----------------------------------------------------------------------------
# Screen scanning: turn what's DRAWN on screen (tabs, panel borders, toolbars,
# lines of text) into platforms. Nothing is saved; the image is analysed in
# memory and thrown away.
# ----------------------------------------------------------------------------
gdi32 = ctypes.windll.gdi32
user32.GetDC.restype = ctypes.c_void_p
user32.GetDC.argtypes = [ctypes.c_void_p]
user32.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
gdi32.CreateCompatibleBitmap.restype = ctypes.c_void_p
gdi32.CreateCompatibleBitmap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
gdi32.SelectObject.restype = ctypes.c_void_p
gdi32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
gdi32.SetStretchBltMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
gdi32.StretchBlt.argtypes = [ctypes.c_void_p] + [ctypes.c_int] * 4 + \
    [ctypes.c_void_p] + [ctypes.c_int] * 4 + [ctypes.c_uint]
gdi32.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint,
                            ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
gdi32.DeleteDC.argtypes = [ctypes.c_void_p]

SCAN_SCALE = 2            # analyse the screen at 1/2 resolution
EDGE_DIFF = 22            # brightness jump that counts as a UI edge
EDGE_MIN = 70             # min length (screen px) of an edge platform
TEXT_DIFF = 45            # horizontal contrast that counts as a letter stroke
TEXT_MIN = 30             # min length (screen px) of a text platform


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", ctypes.c_long),
                ("biHeight", ctypes.c_long), ("biPlanes", wt.WORD),
                ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wt.DWORD),
                ("biClrImportant", wt.DWORD)]


def grab_gray(x, y, w, h, s):
    """Screenshot of a screen region, downscaled by s, as a grayscale array.
    Layered windows (like this game's overlay) are not included."""
    import numpy as np
    dw, dh = w // s, h // s
    sdc = user32.GetDC(None)
    mdc = gdi32.CreateCompatibleDC(sdc)
    bmp = gdi32.CreateCompatibleBitmap(sdc, dw, dh)
    old = gdi32.SelectObject(mdc, bmp)
    gdi32.SetStretchBltMode(mdc, 4)  # HALFTONE
    gdi32.StretchBlt(mdc, 0, 0, dw, dh, sdc, x, y, w, h, 0x00CC0020)  # SRCCOPY
    bi = BITMAPINFOHEADER()
    bi.biSize = ctypes.sizeof(bi)
    bi.biWidth, bi.biHeight, bi.biPlanes, bi.biBitCount = dw, -dh, 1, 32
    buf = (ctypes.c_ubyte * (dw * dh * 4))()
    gdi32.GetDIBits(mdc, bmp, 0, dh, buf, ctypes.byref(bi), 0)
    gdi32.SelectObject(mdc, old)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(None, sdc)
    a = np.frombuffer(buf, np.uint8).reshape(dh, dw, 4).astype(np.float32)
    return a[..., 2] * 0.3 + a[..., 1] * 0.59 + a[..., 0] * 0.11


def _row_runs(mask, minlen):
    """Yield (row, start, end) for horizontal runs of True at least minlen long."""
    import numpy as np
    rows = np.flatnonzero(mask.sum(axis=1) >= minlen)
    for y in rows:
        d = np.diff(np.concatenate(([0], mask[y].view(np.int8), [0])))
        starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
        for a, b in zip(starts, ends):
            if b - a >= minlen:
                yield int(y), int(a), int(b)


def scan_platforms(ox, oy, w, h, mons, gray=None):
    """Find UI edges and text lines on screen; return [(x1, x2, y)] in screen px."""
    import numpy as np
    s = SCAN_SCALE
    g = gray if gray is not None else grab_gray(ox, oy, w, h, s)
    H, W = g.shape

    # only look inside each monitor's work area (skip the taskbar)
    valid = np.zeros((H, W), bool)
    for l, t, r, b, _ in mons:
        valid[max(0, (t - oy) // s + 2):max(0, (b - oy) // s - 3),
              max(0, (l - ox) // s):max(0, (r - ox) // s)] = True

    segs = []
    # 1) UI edges: long horizontal lines where brightness changes
    edge = np.zeros((H, W), bool)
    edge[1:] = np.abs(np.diff(g, axis=0)) > EDGE_DIFF
    edge &= valid
    for y, a, b in _row_runs(edge, EDGE_MIN // s):
        segs.append((a, b, y))

    # 2) Text: rows of letter strokes -> platform on top of each line of text
    stroke = np.zeros((H, W), bool)
    stroke[:, 1:] = np.abs(np.diff(g, axis=1)) > TEXT_DIFF
    k = 4  # join letters / words that are close together
    c = np.cumsum(np.pad(stroke, ((0, 0), (k, k))).astype(np.int32), axis=1)
    blob = (c[:, 2 * k:] - c[:, :-2 * k]) > 0
    blob = blob[:, :W]
    tall = blob.copy()  # must be at least 3 rows tall (removes thin lines)
    tall[:-2] &= blob[1:-1] & blob[2:]
    tall[-2:] = False
    top = tall.copy()
    top[1:] &= ~tall[:-1]
    top &= valid
    pieces = sorted(((a + k // 2, b - k // 2, y) for y, a, b in _row_runs(top, 6)),
                    key=lambda t: t[0])
    # join word pieces of one text line (cap vs lowercase heights differ a bit)
    lines = []
    for a, b, y in pieces:
        for ln in lines:
            if abs(ln[2] - y) <= 5 and a <= ln[1] + 6:
                ln[1] = max(ln[1], b)
                ln[2] = min(ln[2], y)
                break
        else:
            lines.append([a, b, y])
    for a, b, y in lines:
        if b - a >= TEXT_MIN // s:
            segs.append((a, b, y))

    segs = [(ox + a * s, ox + b * s, oy + y * s) for a, b, y in segs]
    return drop_covered(segs)[:2500]


MIN_GAP = 14     # platforms closer together than this (px) count as the same one
MIN_PIECE = 24   # leftover pieces shorter than this (px) are dropped


def drop_covered(new, existing=(), gap=MIN_GAP, minlen=MIN_PIECE):
    """Only create a platform where there isn't one already.

    Goes through `new` platforms (x1, x2, y) from the top down. Any part that
    already has a platform at the same spot or within `gap` px above/below it
    (from `existing`, or one kept earlier) is cut away; the rest is kept if it
    is still at least `minlen` px long."""
    grid = {}

    def add(a, b, y):
        grid.setdefault(y // gap, []).append((a, b, y))

    for a, b, y in existing:
        add(a, b, y)
    out = []
    # top-down; at the same height the longest goes first
    for a, b, y in sorted(new, key=lambda t: (t[2], t[0] - t[1])):
        pieces = [(a, b)]
        k = y // gap
        for kk in (k - 1, k, k + 1):
            for ea, eb, ey in grid.get(kk, ()):
                if abs(ey - y) <= gap:
                    pieces = subtract(pieces, ea, eb)
                    if not pieces:
                        break
            if not pieces:
                break
        for pa, pb in pieces:
            if pb - pa >= minlen:
                out.append((pa, pb, y))
                add(pa, pb, y)
    return out


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT),
                ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]


MonitorEnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HMONITOR, wt.HDC,
                                     ctypes.POINTER(wt.RECT), wt.LPARAM)


def monitors():
    """Work areas (left, top, right, bottom, is_primary) of every monitor."""
    out = []

    def cb(hmon, hdc, rect, _):
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        user32.GetMonitorInfoW(hmon, ctypes.byref(mi))
        w = mi.rcWork
        out.append((w.left, w.top, w.right, w.bottom, bool(mi.dwFlags & 1)))
        return True

    user32.EnumDisplayMonitors(None, None, MonitorEnumProc(cb), 0)
    return out


def list_windows(skip_hwnd):
    """Visible top-level windows, in Z-order (topmost first)."""
    out = []
    buf = ctypes.create_unicode_buffer(256)

    def cb(hwnd, _):
        if not hwnd or hwnd == skip_hwnd:
            return True
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        if user32.GetWindowTextLengthW(hwnd) == 0:
            return True
        if user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
            return True
        user32.GetClassNameW(hwnd, buf, 256)
        if buf.value in SKIP_CLASSES:
            return True
        cloaked = wt.DWORD()
        dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(cloaked), 4)
        if cloaked.value:
            return True
        r = wt.RECT()
        if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS,
                                        ctypes.byref(r), ctypes.sizeof(r)) != 0:
            user32.GetWindowRect(hwnd, ctypes.byref(r))
        if r.right - r.left < 80 or r.bottom - r.top < 40:
            return True
        out.append((int(hwnd), r.left, r.top, r.right, r.bottom))
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return out


def subtract(segs, a, b):
    res = []
    for s, e in segs:
        if b <= s or a >= e:
            res.append((s, e))
            continue
        if a > s:
            res.append((s, a))
        if b < e:
            res.append((b, e))
    return res


class Plat:
    __slots__ = ("hwnd", "x1", "x2", "y")

    def __init__(self, hwnd, x1, x2, y):
        self.hwnd, self.x1, self.x2, self.y = hwnd, x1, x2, y


def build_platforms(wins, mons):
    """Top edge of every window, minus the parts hidden behind other windows."""
    plats = []
    for i, (h, l, t, r, b) in enumerate(wins):
        cx = (l + r) / 2
        mon = next((m for m in mons if m[0] <= cx < m[2] and m[1] <= t + 5 < m[3]), None)
        if mon is None or t < mon[1] + 30 or t > mon[3] - 30:
            continue  # maximized, off-screen or too low to use
        segs = [(max(l, mon[0]), min(r, mon[2]))]
        for (_, l2, t2, r2, b2) in wins[:i]:
            if t2 <= t < b2:
                segs = subtract(segs, l2, r2)
                if not segs:
                    break
        for a, c in segs:
            if c - a >= 50:
                plats.append(Plat(h, a, c, t))
    for m in mons:  # a floor on every monitor (top of the taskbar)
        plats.append(Plat(0, m[0], m[2], m[3] - 1))
    return plats


# ----------------------------------------------------------------------------
# Game
# ----------------------------------------------------------------------------
KEY = "#010203"          # transparent colour key
GRAV = 0.75
JUMP_V = -15.5
MAX_FALL = 18
RUN = 6.0
PW, PH = 22, 28          # player size
PANEL_ID = -2            # platform id of the settings panel
MAGNET_ID = -3           # owner id of a star that a magnet is pulling
WATCH_SCALE = 8          # change-watcher snapshot = 1/8 size (1/64 of the pixels)
POWER_TIME = 12.0        # seconds a power-up lasts
POWERUPS = {             # kind: (colour, icon, name)
    "spring": ("#2ecc71", "\u2191", "Spring"),
    "bolt": ("#00b4ff", "\u03df", "Bolt"),
    "wings": ("#b06cff", "W", "Wings"),
    "magnet": ("#ff4d6d", "U", "Magnet"),
    "giant": ("#ff9f1c", "+", "Giant"),
}
SETTINGS_FILE = os.path.join(str(config.SCRIPT_DIR), "hopper_settings.json")   # the HUD's data folder


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


class Panel:
    """Small always-on-top settings window. Drag it by its title bar,
    resize it with the grip in its bottom-right corner."""
    BG, HEAD, FG, DIM = "#1e1f26", "#2b2d42", "#f1f1f1", "#9aa0b4"
    FONT_SIZES = {"head": (10, "bold"), "status": (11, "bold"), "fx": (9, "bold"),
                  "text": (9, "normal"), "small": (8, "normal")}
    MIN_SCALE, MAX_SCALE = 0.7, 2.2

    def __init__(self, game, cfg):
        self.g = game
        t = self.top = tk.Toplevel(game.root)
        t.title("Window Hopper Settings")
        t.overrideredirect(True)
        t.attributes("-topmost", True)
        t.configure(bg=self.BG, highlightthickness=1, highlightbackground="#4a4e69")
        # every font is a shared Font object, so resizing the panel rescales all text
        self.F = {n: tkfont.Font(family="Segoe UI", size=sz, weight=w)
                  for n, (sz, w) in self.FONT_SIZES.items()}
        self.scale = 1.0

        head = tk.Frame(t, bg=self.HEAD)
        head.pack(fill="x")
        title = tk.Label(head, text="☰  Window Hopper", bg=self.HEAD, fg=self.FG,
                         font=self.F["head"], cursor="fleur", padx=8, pady=4)
        title.pack(side="left")
        btn = dict(bg=self.HEAD, fg=self.FG, bd=0, activebackground="#4a4e69",
                   activeforeground=self.FG, font=self.F["head"], padx=8,
                   cursor="hand2")
        tk.Button(head, text="✕", command=game.quit, **btn).pack(side="right")
        self.min_btn = tk.Button(head, text="–", command=self.toggle_collapse, **btn)
        self.min_btn.pack(side="right")
        for w in (head, title):
            w.bind("<ButtonPress-1>", self.drag_start)
            w.bind("<B1-Motion>", self.drag_move)
            w.bind("<ButtonRelease-1>", lambda e: self.g.save_settings())

        self.body = tk.Frame(t, bg=self.BG, padx=10, pady=6)
        self.status = tk.Label(self.body, bg=self.BG, fg="#ffd84a", anchor="w",
                               font=self.F["status"])
        self.status.pack(fill="x")
        self.fx = tk.Label(self.body, bg=self.BG, fg=self.FG, anchor="w",
                           font=self.F["fx"])
        self.fx.pack(fill="x")
        self.vars = {}
        for attr, text in (("autopilot_on", "Autopilot - plays by itself  (F10)"),
                           ("show_plats", "Show platforms  (F6)"),
                           ("scan_on", "Use tabs & text as platforms  (F7)"),
                           ("auto_rescan", "Auto-rescan when the screen changes"),
                           ("controls", "Arrow-key control  (F9)"),
                           ("hidden", "Hide game  (F8)")):
            v = tk.BooleanVar(value=getattr(game, attr))
            tk.Checkbutton(self.body, text=text, variable=v, anchor="w",
                           command=lambda a=attr, v=v: self.g.set_option(a, v.get()),
                           bg=self.BG, fg=self.FG, selectcolor="#3a3d55",
                           activebackground=self.BG, activeforeground=self.FG,
                           font=self.F["text"], cursor="hand2").pack(fill="x")
            self.vars[attr] = v
        row = tk.Frame(self.body, bg=self.BG)
        row.pack(fill="x", pady=(4, 0))
        tk.Button(row, text="⟳ Rescan screen  (F5)", command=game.start_scan,
                  bg="#3a3d55", fg=self.FG, bd=0, activebackground="#4a4e69",
                  activeforeground=self.FG, font=self.F["text"], padx=8, pady=2,
                  cursor="hand2").pack(side="left")
        self.info = tk.Label(row, bg=self.BG, fg=self.DIM, font=self.F["small"], padx=6)
        self.info.pack(side="left")
        srow = tk.Frame(self.body, bg=self.BG)
        srow.pack(fill="x", pady=(6, 0))
        tk.Label(srow, text="Character size", bg=self.BG, fg=self.FG,
                 font=self.F["text"]).pack(side="left")
        self.size_scale = tk.Scale(
            srow, from_=0.5, to=3.0, resolution=0.1, orient="horizontal",
            bg=self.BG, fg=self.FG, troughcolor="#3a3d55", activebackground="#6c7bd9",
            highlightthickness=0, bd=0, sliderrelief="flat", font=self.F["small"],
            length=150, width=10, cursor="hand2")
        self.size_scale.set(game.char_size)  # set first, then listen for changes
        self.size_scale.configure(
            command=lambda v: self.g.set_option("char_size", float(v)))
        self.size_scale.pack(side="left", fill="x", expand=True, padx=(8, 0))
        tk.Label(self.body, text="← → move    ↑ jump    ↓ drop down\n"
                                 "Ctrl+Shift+Q quit    (or the HUD's \U0001f3ae button)\n"
                                 "\u25e2 drag corner to resize", justify="left", anchor="w",
                 bg=self.BG, fg=self.DIM, font=self.F["small"]).pack(fill="x", pady=(4, 0))

        self.grip = tk.Label(t, text="\u25e2", bg=self.BG, fg=self.DIM,
                             font=self.F["text"], cursor="size_nw_se")
        self.grip.bind("<ButtonPress-1>", self.resize_start)
        self.grip.bind("<B1-Motion>", self.resize_move)
        self.grip.bind("<ButtonRelease-1>", lambda e: self.g.save_settings())
        self.grip.bind("<Double-Button-1>", lambda e: (self.apply_scale(1.0),
                                                       self.g.save_settings()))
        self.apply_scale(float(cfg.get("panel_scale", 1.0)))

        self.collapsed = bool(cfg.get("collapsed", False))
        if not self.collapsed:
            self.body.pack(fill="both")
            self.grip.place(relx=1.0, rely=1.0, anchor="se")
        else:
            self.min_btn.config(text="+")
        self.sync()
        t.update_idletasks()
        p = game.prim
        x = cfg.get("panel_x", p[2] - t.winfo_reqwidth() - 20)
        y = cfg.get("panel_y", p[3] - t.winfo_reqheight() - 20)
        # keep the whole panel on screen (it may have been saved bigger)
        x = min(max(x, game.ox), game.ox + game.sw - t.winfo_reqwidth())
        y = min(max(y, game.oy), game.oy + game.sh - t.winfo_reqheight())
        t.geometry(f"{x:+d}{y:+d}")
        t.update()
        self.hwnd = user32.GetParent(t.winfo_id())

    def toggle_collapse(self):
        self.collapsed = not self.collapsed
        if self.collapsed:
            self.body.pack_forget()
            self.grip.place_forget()
            self.min_btn.config(text="+")
        else:
            self.body.pack(fill="both")
            self.grip.place(relx=1.0, rely=1.0, anchor="se")
            self.min_btn.config(text="–")
        self.g.save_settings()

    def apply_scale(self, scale):
        """Resize the whole panel: all text, the slider and the spacing."""
        self.scale = min(max(scale, self.MIN_SCALE), self.MAX_SCALE)
        for name, (size, _) in self.FONT_SIZES.items():
            self.F[name].configure(size=max(6, round(size * self.scale)))
        self.size_scale.configure(length=int(150 * self.scale), width=int(10 * self.scale))
        self.body.configure(padx=int(10 * self.scale), pady=int(6 * self.scale))

    def resize_start(self, e):
        self._rs = (e.x_root, e.y_root, self.scale,
                    self.top.winfo_width(), self.top.winfo_height())

    def resize_move(self, e):
        x0, y0, s0, w0, h0 = self._rs
        grow = max((w0 + e.x_root - x0) / w0, (h0 + e.y_root - y0) / h0)
        self.apply_scale(s0 * grow)

    def drag_start(self, e):
        self._dx = e.x_root - self.top.winfo_rootx()
        self._dy = e.y_root - self.top.winfo_rooty()

    def drag_move(self, e):
        self.top.geometry(f"{e.x_root - self._dx:+d}{e.y_root - self._dy:+d}")
        self.g.refresh_windows()  # carry the character smoothly while dragging

    def rect(self):
        t = self.top
        x, y = t.winfo_rootx(), t.winfo_rooty()
        return x, y, x + t.winfo_width(), y + t.winfo_height()

    def sync(self):
        """Reflect keyboard toggles / score / scan state in the panel."""
        g = self.g
        for attr, v in self.vars.items():
            if v.get() != getattr(g, attr):
                v.set(getattr(g, attr))
        mode = "autopilot" if g.auto else "you"
        if not g.controls:
            mode += " (keys off)"
        txt = f"★ {g.score}     playing: {mode}"
        if self.status.cget("text") != txt:
            self.status.config(text=txt)
        now = time.time()
        fx = "   ".join(f"{POWERUPS[k][2]} {int(t - now) + 1}s"
                       for k, t in g.effects.items() if t > now)
        fx = ("Power: " + fx) if fx else "Power: none"
        if self.fx.cget("text") != fx:
            self.fx.config(text=fx)
        if g.scanning:
            info = "scanning…"
        elif not g.scan_on:
            info = "screen platforms off"
        else:
            info = f"{len(g.scan_plats)} screen platforms"
        if self.info.cget("text") != info:
            self.info.config(text=info)

    def raise_top(self):
        user32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)


class Game:
    def __init__(self):
        self.root = tk.Tk()
        # cover the whole virtual desktop (all monitors)
        self.ox = user32.GetSystemMetrics(76)
        self.oy = user32.GetSystemMetrics(77)
        self.sw = user32.GetSystemMetrics(78)
        self.sh = user32.GetSystemMetrics(79)
        self.mons = monitors()
        self.prim = prim = next((m for m in self.mons if m[4]), self.mons[0])

        r = self.root
        r.title(GAME_TITLE)
        # a normal close request (WM_CLOSE, e.g. from the HUD's button) saves and quits
        r.protocol("WM_DELETE_WINDOW", self.quit)
        r.overrideredirect(True)
        r.geometry(f"{self.sw}x{self.sh}{self.ox:+d}{self.oy:+d}")
        r.configure(bg=KEY)
        r.attributes("-topmost", True)
        r.attributes("-transparentcolor", KEY)
        self.cv = tk.Canvas(r, width=self.sw, height=self.sh, bg=KEY,
                            highlightthickness=0)
        self.cv.pack()
        r.update_idletasks()
        r.update()
        self.hwnd = user32.GetParent(r.winfo_id())
        ex = user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(self.hwnd, GWL_EXSTYLE,
                              ex | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW)

        # player / game state
        self.x, self.y = (prim[0] + prim[2]) / 2, prim[3] - 1
        self.vx = self.vy = 0.0
        self.grounded = True
        self.on = 0                 # id of the platform owner we stand on (0 = floor)
        self.jumps = 2
        self.face = 1
        self.anim = 0.0
        self.score = 0
        self.goal = None            # [x, y, owner id, spawn_time]
        self.particles = []
        self.hidden = False
        self.dead = False
        self.last_input = 0.0
        self.prev_keys = {}
        self.stuck_t = 0
        self.last_x = self.x
        self.frame = 0
        self.ai_jump_cd = 0

        # platforms
        self.win_plats = []         # window tops + panel + floors (kept live)
        self.scan_plats = []        # from the screen scan: [(x1, x2, y)], captured once
        self.scan_result = None     # handed over from the scan thread
        self.scanning = False
        self.plats, self.ys = [], []  # all platforms sorted by y (+ their y's for bisect)
        self.plat_ver = 0
        self.prev_pos = {}
        self.last_wins = None
        self.scan_request = False
        self.last_scan_t = 0.0
        self.panel_box = (0, 0, 0, 0)
        self.overlay_gen = 0        # bumped whenever we redraw/hide our own guide lines
        self.sprite_boxes = []      # where our sprites are (the watcher ignores these)
        self.capture_done = False
        self.layout_changed_t = None

        # power-ups
        self.power = None           # [x, y, owner id, spawn_time, kind]
        self.effects = {}           # kind -> time it runs out
        self.next_power_t = time.time() + 8

        cfg = load_settings()
        self.scan_on = bool(cfg.get("scan_on", True))
        self.show_plats = bool(cfg.get("show_plats", False))
        self.controls = bool(cfg.get("controls", True))
        self.autopilot_on = bool(cfg.get("autopilot_on", True))
        self.auto_rescan = bool(cfg.get("auto_rescan", True))
        self.char_size = min(max(float(cfg.get("char_size", 1.0)), 0.5), 3.0)
        self.auto = self.autopilot_on
        self.panel = Panel(self, cfg)
        threading.Thread(target=self.watch_loop, daemon=True).start()

        self.init_sprites()
        self.refresh_windows(force=True)
        if self.scan_on:
            self.start_scan()
        self.spawn_goal()
        self.next_t = time.perf_counter()
        self.tick()

    # ------------------------------------------------------------- settings
    def save_settings(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump({"panel_x": self.panel.top.winfo_rootx(),
                           "panel_y": self.panel.top.winfo_rooty(),
                           "collapsed": self.panel.collapsed,
                           "show_plats": self.show_plats,
                           "scan_on": self.scan_on,
                           "controls": self.controls,
                           "autopilot_on": self.autopilot_on,
                           "auto_rescan": self.auto_rescan,
                           "char_size": self.char_size,
                           "panel_scale": round(self.panel.scale, 2)}, f, indent=2)
        except Exception:
            pass

    def set_option(self, attr, value):
        """Change a setting (from the panel or a hotkey)."""
        setattr(self, attr, value)
        if attr == "hidden":
            self.cv.itemconfigure("all", state="hidden" if value else "normal")
        elif attr == "scan_on":
            if value and not self.scan_plats:
                self.start_scan()
            self.rebuild_index()
        elif attr == "autopilot_on":
            self.auto = value
        self.panel.sync()
        self.save_settings()

    def quit(self):
        self.save_settings()
        self.dead = True
        self.root.destroy()

    # ------------------------------------------------------------- platforms
    def start_scan(self):
        """Capture the screen ONCE (in a background thread) and find platforms."""
        if self.scanning:
            return
        self.scanning = True
        self.last_scan_t = time.time()
        mons = list(self.mons)
        px1, py1, px2, py2 = self.panel.rect()
        # Windows includes our own overlay in screenshots, so hide our drawings
        # for the moment of capture (otherwise the character, star or the green
        # guide lines could be "detected" as platforms)
        self.overlay_gen += 1
        self.cv.itemconfigure("all", state="hidden")

        def work():
            try:
                time.sleep(0.1)  # give the hidden overlay a moment to repaint
                try:
                    gray = grab_gray(self.ox, self.oy, self.sw, self.sh, SCAN_SCALE)
                finally:
                    self.capture_done = True  # main thread shows the overlay again
                segs = scan_platforms(self.ox, self.oy, self.sw, self.sh, mons, gray)
                # ignore the settings panel itself; it's a live platform already
                segs = [s for s in segs
                        if not (s[0] < px2 and s[1] > px1 and py1 - 4 <= s[2] <= py2 + 4)]
            except Exception:
                segs = []
            self.scan_result = segs  # picked up by the main thread in tick()

        threading.Thread(target=work, daemon=True).start()

    def watch_loop(self):
        """Background thread: notice when what's on screen changes (tab switch,
        scrolling, another app...) using a tiny snapshot, then ask for ONE rescan."""
        import numpy as np
        s = WATCH_SCALE
        prev, prev_gen, prev_boxes, dirty_since = None, -1, [], None
        while not self.dead:
            time.sleep(0.5)
            if not (self.scan_on and self.auto_rescan) or self.hidden or self.scanning:
                prev = None
                continue
            gen, boxes = self.overlay_gen, list(self.sprite_boxes)
            try:
                th = grab_gray(self.ox, self.oy, self.sw, self.sh, s)
            except Exception:
                continue
            if gen != self.overlay_gen:  # we redrew our own lines meanwhile
                prev = None
                continue
            # only compare inside the work areas, and ignore the settings panel
            mask = np.zeros(th.shape, bool)
            for l, t, r, b, _ in list(self.mons):
                mask[max(0, (t - self.oy) // s):max(0, (b - self.oy) // s),
                     max(0, (l - self.ox) // s):max(0, (r - self.ox) // s)] = True
            x1, y1, x2, y2 = self.panel_box
            mask[max(0, (y1 - self.oy) // s - 1):max(0, (y2 - self.oy) // s + 2),
                 max(0, (x1 - self.ox) // s - 1):max(0, (x2 - self.ox) // s + 2)] = False
            # ...and ignore our own moving sprites (where they are now and were before)
            for x1, y1, x2, y2 in boxes + prev_boxes:
                mask[max(0, int(y1 - self.oy) // s):max(0, int(y2 - self.oy) // s + 1),
                     max(0, int(x1 - self.ox) // s):max(0, int(x2 - self.ox) // s + 1)] = False
            changed = False
            if prev is not None and prev_gen == gen and prev.shape == th.shape and mask.any():
                changed = (np.abs(th - prev) > 25)[mask].mean() > 0.002
            prev, prev_gen, prev_boxes = th, gen, boxes
            now = time.time()
            if dirty_since is not None and self.last_scan_t >= dirty_since:
                dirty_since = None  # a scan already ran after this change
            if changed and dirty_since is None:
                dirty_since = now
            # rescan once things settle (or after 3 s of constant change),
            # at most once every 1.5 s
            if dirty_since is not None and (not changed or now - dirty_since > 3) \
                    and now - self.last_scan_t > 1.5:
                dirty_since = None
                self.scan_request = True

    def refresh_windows(self, force=False):
        """Re-read window positions; rebuild platforms only if something moved."""
        wins = list_windows(self.hwnd)
        px1, py1, px2, py2 = self.panel.rect()
        self.panel_box = (px1, py1, px2, py2)
        key = (tuple(wins), px1, py1, px2)
        if key == self.last_wins and not force:
            return
        if self.last_wins is not None and key[0] != self.last_wins[0]:
            # a window opened / closed / moved / resized: rescan once it settles
            self.layout_changed_t = time.time()
        self.last_wins = key
        pos = {w[0]: (w[1], w[2]) for w in wins}
        pos[PANEL_ID] = (px1, py1)
        prev = self.prev_pos
        # carry the player / star along with a window (or the panel) that moves
        if self.grounded and self.on in pos and self.on in prev:
            self.x += pos[self.on][0] - prev[self.on][0]
            self.y += pos[self.on][1] - prev[self.on][1]
        for obj in (self.goal, self.power):
            if obj and obj[2] in pos and obj[2] in prev:
                obj[0] += pos[obj[2]][0] - prev[obj[2]][0]
                obj[1] += pos[obj[2]][1] - prev[obj[2]][1]
        self.prev_pos = pos
        self.win_plats = [Plat(PANEL_ID, px1, px2, py1)] + build_platforms(wins, self.mons)
        self.rebuild_index()

    def rebuild_index(self):
        plats = list(self.win_plats)
        if self.scan_on:
            # window edges are live platforms; skip scanned ones already covered by them
            live = [(p.x1, p.x2, p.y) for p in self.win_plats]
            plats += [Plat(-1, a, b, y) for a, b, y in drop_covered(self.scan_plats, live)]
        # sorted by height; at equal height live platforms come first
        plats.sort(key=lambda p: (p.y, p.hwnd == -1))
        self.plats = plats
        self.ys = [p.y for p in plats]
        self.plat_ver += 1
        # star lost its platform (window closed / moved)? move it
        if self.goal and self.goal[2] != MAGNET_ID and not self.on_platform(self.goal):
            self.spawn_goal()
        if self.power and not self.on_platform(self.power):
            self.power = None

    def on_platform(self, obj):
        gx, gy = obj[0], obj[1]
        return any(p.x1 - 5 <= gx <= p.x2 + 5 for p in self.plats_in(gy, gy + 60))

    def plats_in(self, y0, y1):
        """Platforms with y0 <= y <= y1 (binary search, top-most first)."""
        return self.plats[bisect_left(self.ys, y0):bisect_right(self.ys, y1)]

    def support_at(self, x, y):
        for p in self.plats_in(y - 3, y + 3):
            if p.x1 - PW / 3 <= x <= p.x2 + PW / 3:
                return p
        return None

    def spawn_goal(self):
        if not self.plats:
            return
        choices = [p for p in self.plats if p.hwnd] or self.plats
        if random.random() < 0.15:  # floor only sometimes
            choices = self.plats
        for _ in range(30):
            p = random.choice(choices)
            x = random.uniform(p.x1 + 15, max(p.x1 + 16, p.x2 - 15))
            if abs(x - self.x) + abs(p.y - self.y) > 200:
                break
        self.goal = [x, p.y - 26, p.hwnd, time.time()]

    def spawn_power(self):
        choices = [p for p in self.plats if p.hwnd] or self.plats
        if not choices:
            return
        for _ in range(30):
            p = random.choice(choices)
            x = random.uniform(p.x1 + 15, max(p.x1 + 16, p.x2 - 15))
            if abs(x - self.goal[0]) + abs(p.y - 26 - self.goal[1]) > 150:
                break
        self.power = [x, p.y - 26, p.hwnd, time.time(), random.choice(list(POWERUPS))]

    def has(self, kind):
        return self.effects.get(kind, 0) > time.time()

    def max_jumps(self):
        return 3 if self.has("wings") else 2

    # ------------------------------------------------------------- input
    def pressed(self, vk):
        now = key_down(vk)
        was = self.prev_keys.get(vk, False)
        self.prev_keys[vk] = now
        return now and not was

    def read_input(self):
        if key_down(VK_CTRL) and key_down(VK_SHIFT) and key_down(VK_Q):
            self.quit()
            return None
        if self.pressed(VK_F8):
            self.set_option("hidden", not self.hidden)
        if self.pressed(VK_F6):
            self.set_option("show_plats", not self.show_plats)
        if self.pressed(VK_F7):
            self.set_option("scan_on", not self.scan_on)
        if self.pressed(VK_F9):
            self.set_option("controls", not self.controls)
        if self.pressed(VK_F10):
            self.set_option("autopilot_on", not self.autopilot_on)
        if self.pressed(VK_F5):
            self.start_scan()
        jump_edge = self.pressed(VK_UP)
        drop_edge = self.pressed(VK_DOWN)
        left, right = key_down(VK_LEFT), key_down(VK_RIGHT)
        if not self.controls:
            left = right = jump_edge = drop_edge = False
        if left or right or jump_edge or drop_edge:
            self.last_input = time.time()
            self.auto = False
        elif not self.autopilot_on:
            self.auto = False
        elif not self.auto and time.time() - self.last_input > 4:
            self.auto = True
        if self.auto:
            return None  # autopilot drives
        return (right - left, jump_edge, drop_edge)

    # ------------------------------------------------------------- autopilot
    def autopilot(self):
        gx, gy = self.goal[0], self.goal[1]
        px, py = self.x, self.y
        if self.power:  # grab a power-up first if it's closer than the star
            qx, qy = self.power[0], self.power[1]
            if abs(qx - px) + abs(qy - py) < abs(gx - px) + abs(gy - py):
                gx, gy = qx, qy
        tx, ty = gx, gy + 26          # aim for the platform under the star
        cur = self.support_at(px, py) if self.grounded else None

        if ty < py - 230:
            # too high: find a stepping-stone platform we can reach
            best, best_s = None, 1e9
            for p in self.plats_in(py - 250, py - 30):
                cx = min(max(gx, p.x1 + 15), p.x2 - 15)
                s = abs(cx - px) + abs(p.y - ty) * 0.6
                if s < best_s:
                    best, best_s = (cx, p.y), s
            if best:
                tx, ty = best
        drop = False
        if ty > py + 20 and cur and cur.hwnd != 0 and abs(gx - px) < 40:
            drop = True  # star is below us: drop through the platform

        dx = tx - px
        move = 0 if abs(dx) < 5 else (1 if dx > 0 else -1)
        need_up = ty < py - 8
        jump = False
        if self.ai_jump_cd > 0:
            self.ai_jump_cd -= 1
        if self.grounded and need_up and abs(dx) < 170 and self.ai_jump_cd == 0 and not drop:
            jump = True
        elif not self.grounded and need_up and self.vy > -2 and self.jumps > 0 \
                and self.y > ty - 10:
            jump = True

        # stuck detection
        if self.grounded and move and abs(self.x - self.last_x) < 0.3:
            self.stuck_t += 1
            if self.stuck_t > 30:
                jump, self.stuck_t = True, 0
        else:
            self.stuck_t = 0
        if jump:
            self.ai_jump_cd = 12
        # give up on unreachable stars
        if time.time() - self.goal[3] > 20:
            self.spawn_goal()
        return move, jump, drop

    # ------------------------------------------------------------- physics
    def step(self, move, jump, drop=False):
        run = RUN * (1.7 if self.has("bolt") else 1.0)
        self.vx += (move * run - self.vx) * (0.35 if self.grounded else 0.15)
        if move:
            self.face = move

        if jump and self.jumps > 0:
            jv = JUMP_V * (1.35 if self.has("spring") else 1.0)
            self.vy = jv if self.jumps == self.max_jumps() else jv * 0.85
            self.jumps -= 1
            self.grounded = False
            self.puff(self.x, self.y, 6, "#ffffff")

        if drop and self.grounded:
            sp = self.support_at(self.x, self.y)
            if sp and sp.hwnd != 0:  # can't drop through the floor
                self.y += 4          # now below it, so we won't land on it again
                self.vy = 2
                self.grounded = False
                self.jumps = self.max_jumps() - 1

        if self.grounded:
            sp = self.support_at(self.x, self.y)
            if sp:
                self.y = sp.y
            else:
                self.grounded = False
                self.jumps = self.max_jumps() - 1

        self.last_x = self.x
        nx = min(max(self.x + self.vx, self.ox + PW / 2), self.ox + self.sw - PW / 2)
        ny = self.y
        if not self.grounded:
            self.vy = min(self.vy + GRAV, MAX_FALL)
            ny = self.y + self.vy
            if self.vy >= 0:  # one-way platforms: only land while falling
                for p in self.plats_in(self.y - 3, ny + 0.5):  # top-most first
                    if p.x1 - PW / 3 <= nx <= p.x2 + PW / 3:
                        ny = p.y
                        self.vy = 0
                        self.grounded = True
                        self.jumps = self.max_jumps()
                        self.on = p.hwnd
                        self.puff(nx, ny, 4, "#cccccc")
                        break
        else:
            p = self.support_at(nx, self.y)
            self.on = p.hwnd if p else 0
        if ny > self.oy + self.sh + 40:  # fell into a gap between monitors
            m = min(self.mons, key=lambda m: abs((m[0] + m[2]) / 2 - nx))
            nx = min(max(nx, m[0] + PW), m[2] - PW)
            ny, self.vy, self.grounded, self.jumps, self.on = m[1] + 5, 0, False, 1, 0
        self.x, self.y = nx, ny
        self.anim += abs(self.vx) * 0.12

        k = self.char_size * (1.5 if self.has("giant") else 1.0)
        cy = self.y - PH * k / 2

        # magnet: pull the star in
        if self.has("magnet"):
            dx, dy = self.x - self.goal[0], cy - self.goal[1]
            d = math.hypot(dx, dy)
            if 1 < d < 320:
                sp = min(d, 9)
                self.goal[0] += dx / d * sp
                self.goal[1] += dy / d * sp
                self.goal[2] = MAGNET_ID

        # collect
        gx, gy = self.goal[0], self.goal[1]
        if abs(gx - self.x) < 24 * k and abs(gy - cy) < 30 * k:
            self.score += 1
            self.puff(gx, gy, 24, "#ffd84a", speed=5)
            self.spawn_goal()
        if self.power:
            qx, qy, kind = self.power[0], self.power[1], self.power[4]
            if abs(qx - self.x) < 26 * k and abs(qy - cy) < 32 * k:
                self.effects[kind] = time.time() + POWER_TIME
                if kind == "wings" and self.jumps > 0:
                    self.jumps += 1
                self.puff(qx, qy, 30, POWERUPS[kind][0], speed=6)
                self.power = None
                self.next_power_t = time.time() + random.uniform(10, 18)

    def puff(self, x, y, n, color, speed=2.5):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(0.5, speed)
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s - 1, 30, color])

    # ------------------------------------------------------------- drawing
    def init_sprites(self):
        """Create every shape once; each frame only moves them (no re-creating)."""
        c = self.cv
        self.s_glow = c.create_oval(0, 0, 0, 0, outline="#ffe680", width=2)
        self.s_star = c.create_polygon([0] * 20, fill="#ffd84a", outline="#b8860b", width=2)
        self.s_pow = c.create_oval(0, 0, 0, 0, width=3)
        self.s_pow_icon = c.create_text(-50, -50, text="", fill="white",
                                        font=("Segoe UI", 13, "bold"))
        self.pow_drawn = None
        self.s_aura = c.create_oval(0, 0, 0, 0, width=3)
        self.aura_col = None
        self.s_leg1 = c.create_rectangle(0, 0, 0, 0, fill="#1d3557", outline="")
        self.s_leg2 = c.create_rectangle(0, 0, 0, 0, fill="#1d3557", outline="")
        self.s_body = c.create_rectangle(0, 0, 0, 0, fill="#e63946", outline="#7a1c24", width=2)
        self.s_eyes = [c.create_rectangle(0, 0, 0, 0, fill="white", outline="") for _ in range(2)]
        self.s_pups = [c.create_rectangle(0, 0, 0, 0, fill="black", outline="") for _ in range(2)]
        self.s_tail = c.create_line(0, 0, 0, 0, fill="#ffb703", width=3)
        self.s_parts = []           # pool of particle rectangles
        self.parts_used = 0
        self.plat_drawn = None

    def draw(self):
        c, ox, oy = self.cv, self.ox, self.oy
        t = time.perf_counter()

        # platform guide lines: only redrawn when the platforms change
        want = self.plat_ver if self.show_plats else None
        if want != self.plat_drawn:
            c.delete("plat")
            if self.show_plats:
                for p in self.plats:
                    c.create_line(p.x1 - ox, p.y - oy, p.x2 - ox, p.y - oy, width=2,
                                  fill="#39ff14" if p.hwnd == -1 else "#00c8ff", tags="plat")
                c.tag_lower("plat")
            self.plat_drawn = want
            self.overlay_gen += 1

        # star
        gx, gy = self.goal[0] - ox, self.goal[1] - oy + math.sin(t * 3) * 4
        rot = t * 1.5
        pts = []
        for i in range(10):
            rr = 15 if i % 2 == 0 else 7
            a = rot + i * 0.6283185 - 1.5707963
            pts += (gx + math.cos(a) * rr, gy + math.sin(a) * rr)
        c.coords(self.s_star, pts)
        g = 22 + math.sin(t * 6) * 3
        c.coords(self.s_glow, gx - g, gy - g, gx + g, gy + g)

        # power-up bubble
        if self.power:
            qx, qy = self.power[0] - ox, self.power[1] - oy + math.sin(t * 4) * 5
            kind = self.power[4]
            if self.pow_drawn != kind:
                col = POWERUPS[kind][0]
                c.itemconfigure(self.s_pow, fill=col, outline="white")
                c.itemconfigure(self.s_pow_icon, text=POWERUPS[kind][1])
                self.pow_drawn = kind
            r = 14 + math.sin(t * 8) * 1.5
            c.coords(self.s_pow, qx - r, qy - r, qx + r, qy + r)
            c.coords(self.s_pow_icon, qx, qy)
        elif self.pow_drawn is not None:
            c.coords(self.s_pow, -50, -50, -50, -50)
            c.coords(self.s_pow_icon, -50, -50)
            self.pow_drawn = None

        # particles (reuse a pool of rectangles)
        parts, pool = self.particles, self.s_parts
        while len(pool) < len(parts):
            pool.append(c.create_rectangle(0, 0, 0, 0, outline=""))
        for item, p in zip(pool, parts):
            s = max(1, p[4] / 8)
            x, y = p[0] - ox, p[1] - oy
            c.coords(item, x - s, y - s, x + s, y + s)
            if len(p) == 6:              # set the colour once per particle
                c.itemconfigure(item, fill=p[5])
                p.append(item)
            elif p[6] != item:
                c.itemconfigure(item, fill=p[5])
                p[6] = item
        for item in pool[len(parts):self.parts_used]:
            c.coords(item, -10, -10, -10, -10)
        self.parts_used = len(parts)

        # player (k = size: bigger with the giant power-up)
        k = self.char_size * (1.5 if self.has("giant") else 1.0)
        x, y, f = self.x - ox, self.y - oy, self.face
        top = y - PH * k - (3 if not self.grounded and self.vy < 0 else 0)
        leg = math.sin(self.anim) * 5 * k if self.grounded and abs(self.vx) > 0.5 else 0
        c.coords(self.s_leg1, x - 7 * k + leg, y - 7 * k, x - 2 * k + leg, y)
        c.coords(self.s_leg2, x + 2 * k - leg, y - 7 * k, x + 7 * k - leg, y)
        c.coords(self.s_body, x - PW / 2 * k, top, x + PW / 2 * k, y - 6 * k)
        ex = x + f * 4 * k
        c.coords(self.s_eyes[0], ex - 5 * k, top + 6 * k, ex - 1 * k, top + 12 * k)
        c.coords(self.s_eyes[1], ex + 3 * k, top + 6 * k, ex + 7 * k, top + 12 * k)
        c.coords(self.s_pups[0], ex + (f - 3) * k, top + 8 * k, ex + (f - 1) * k, top + 12 * k)
        c.coords(self.s_pups[1], ex + (f + 5) * k, top + 8 * k, ex + (f + 7) * k, top + 12 * k)
        c.coords(self.s_tail, x - f * PW / 2 * k, top + 4 * k,
                 x - f * (PW / 2 + 8) * k, top + (2 + math.sin(t * 12) * 3) * k)

        # glowing aura in the colour of the newest active power-up
        now = time.time()
        active = [(e, kd) for kd, e in self.effects.items() if e > now]
        if active:
            e, kd = max(active)
            col = POWERUPS[kd][0]
            if e - now < 2.5 and int(now * 8) % 2:  # blink when running out
                col = "#ffffff"
            if col != self.aura_col:
                c.itemconfigure(self.s_aura, outline=col)
                self.aura_col = col
            cy = y - PH * k / 2
            r = PH * k * 0.9 + math.sin(t * 10) * 2
            c.coords(self.s_aura, x - r, cy - r, x + r, cy + r)
        elif self.aura_col is not None:
            c.coords(self.s_aura, -50, -50, -50, -50)
            self.aura_col = None

        # where our sprites are, so the change-watcher can ignore them
        boxes = [(self.x - 45 * k, self.y - PH * k - 45, self.x + 45 * k, self.y + 12),
                 (self.goal[0] - 35, self.goal[1] - 40, self.goal[0] + 35, self.goal[1] + 40)]
        if self.power:
            boxes.append((self.power[0] - 30, self.power[1] - 35,
                          self.power[0] + 30, self.power[1] + 35))
        if self.particles:
            xs = [p[0] for p in self.particles]
            ys = [p[1] for p in self.particles]
            boxes.append((min(xs) - 6, min(ys) - 6, max(xs) + 6, max(ys) + 6))
        self.sprite_boxes = boxes

    def other_topmost_in_front(self):
        """True while another always-on-top window is active, e.g. the
        Snipping Tool / Win+Shift+S screenshot overlay. We then don't push
        ourselves above it, so screenshots work normally."""
        fg = user32.GetForegroundWindow()
        if not fg or fg in (self.hwnd, self.panel.hwnd):
            return False
        return bool(user32.GetWindowLongW(fg, GWL_EXSTYLE) & WS_EX_TOPMOST)

    # ------------------------------------------------------------- loop
    def tick(self):
        try:
            inp = self.read_input()
        except tk.TclError:
            return
        if self.dead:
            return
        self.frame += 1

        if self.scan_result is not None:  # the one-off screen scan finished
            self.scan_plats, self.scan_result = self.scan_result, None
            self.scanning = False
            self.rebuild_index()
        if self.capture_done:             # scan screenshot taken: show our drawings again
            self.capture_done = False
            if not self.hidden:
                self.cv.itemconfigure("all", state="normal")
            self.overlay_gen += 1
        if self.layout_changed_t and time.time() - self.layout_changed_t > 0.7:
            self.layout_changed_t = None  # windows settled after moving
            if self.scan_on and self.auto_rescan and time.time() - self.last_scan_t > 1.5:
                self.scan_request = True
        if self.scan_request:             # the change-watcher saw the screen change
            self.scan_request = False
            self.start_scan()
        if self.frame % 10 == 0:
            self.panel.sync()

        if not self.hidden:
            if self.frame % 6 == 0:       # ~10x a second, cheap if nothing moved
                self.refresh_windows()
            if self.frame % 300 == 0:     # monitors rarely change
                self.mons = monitors()
            if self.frame % 120 == 0 and not self.other_topmost_in_front():
                user32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
                self.panel.raise_top()
            now = time.time()
            if self.power is None and now > self.next_power_t:
                self.spawn_power()
            elif self.power and now - self.power[3] > 25:  # nobody took it
                self.power = None
                self.next_power_t = now + random.uniform(6, 12)
            self.step(*(inp if inp is not None else self.autopilot()))
            for p in self.particles:
                p[0] += p[2]
                p[1] += p[3]
                p[3] += 0.15
                p[4] -= 1
            if self.particles and self.particles[0][4] <= 0:
                self.particles = [p for p in self.particles if p[4] > 0]
            self.draw()

        # steady 60 fps: schedule against a clock instead of a fixed delay
        self.next_t += 1 / 60
        now = time.perf_counter()
        if self.next_t < now - 0.1:
            self.next_t = now
        self.root.after(max(1, int((self.next_t - now) * 1000)), self.tick)


def run():
    """Entry point of the game process (the HUD starts it with --hopper)."""
    set_dpi_awareness()
    if user32.FindWindowW(None, GAME_TITLE):
        return                      # already running: don't start a second copy
    Game().root.mainloop()
