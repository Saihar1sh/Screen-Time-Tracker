"""Win32 window regions and monitors."""
import ctypes
import sys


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
