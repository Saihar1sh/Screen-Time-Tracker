"""The streaked flame aura from the Super Saiyan scene, on a clear background, in any colour."""
import numpy as np
from PIL import Image, ImageFilter

W, H = 400, 505
STREAKS = (  # tip x, tip y, foot x, foot y, half width, strength
    (24, 25, 82, 118, 15, 1.0), (58, -12, 96, 78, 14, 1.0), (96, -22, 92, 58, 12, 0.9), (118, -14, 112, 40, 9, 0.75),
    (41, 118, 76, 248, 14, 1.0), (5, 143, 66, 262, 15, 1.0), (8, 220, 66, 318, 15, 1.0), (24, 236, 76, 372, 13, 0.9),
    (9, 295, 80, 392, 16, 1.0), (10, 388, 92, 470, 17, 1.0), (36, 462, 108, 512, 14, 1.0),
    (376, 18, 330, 100, 15, 1.0), (334, -14, 318, 92, 14, 1.0), (304, -18, 297, 62, 11, 0.85), (282, -8, 284, 40, 8, 0.7),
    (393, 106, 346, 190, 15, 1.0), (398, 200, 348, 262, 14, 1.0), (376, 248, 332, 360, 13, 0.9), (398, 300, 330, 372, 15, 1.0),
    (396, 392, 320, 470, 17, 1.0), (368, 462, 296, 505, 13, 1.0))
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)


def _streak(field, tip, foot, half, strength, soft=0.65):
    """One tapering tongue of light: pointed at the tip, dissolving below the foot."""
    (tx, ty), (fx, fy) = tip, foot
    dx, dy = tx - fx, ty - fy
    length = float(np.hypot(dx, dy)) or 1.0
    px, py = X - fx, Y - fy
    t = (px * dx + py * dy) / (length * length)
    across = np.abs(px * dy - py * dx) / length
    width = half * np.clip(1 - t, 0, 1) ** 0.8 * np.where(t < 0, np.clip(1 + t, 0.3, 1), 1)
    body = np.clip((width - across) / (width * soft + 0.35) + 0.12, 0, 1) * (width > 0.05)
    field[:] = 1 - (1 - field) * (1 - body * np.clip((t + 0.7) / 0.7, 0, 1) * strength)


def _blur(field, radius):
    im = Image.fromarray((np.clip(field, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255


def aura(colour, seed):
    """An RGBA aura; each seed flickers differently."""
    rng = np.random.default_rng(seed)
    halo = np.zeros(X.shape, np.float32)
    core = np.zeros(X.shape, np.float32)
    for tx, ty, fx, fy, half, power in STREAKS:
        stretch = rng.uniform(0.9, 1.08)                              # the tongues lick up and down between frames
        tx, ty = fx + (tx - fx) * stretch, fy + (ty - fy) * stretch
        _streak(halo, (tx, ty), (fx, fy), half * 2.1, 0.5 * power, 1.0)
        _streak(core, (tx, ty), (fx, fy), half * 1.2, 0.92 * power)
        dx, dy = tx - fx, ty - fy
        length = np.hypot(dx, dy)
        for _ in range(4):
            off, at = rng.uniform(-1, 1) * half, rng.uniform(0.05, 0.7)
            nx, ny = -dy / length * off, dx / length * off
            end = min(1.04, at + rng.uniform(0.15, 0.55))
            _streak(core, (fx + dx * end + nx * 0.45, fy + dy * end + ny * 0.45), (fx + dx * (at - 0.35) + nx, fy + dy * (at - 0.35) + ny),
                    rng.uniform(1.2, 3.0), rng.uniform(0.3, 0.75) * power)
    for side in (-1, 1):
        column = np.clip(1 - np.abs(X - (200 + side * (112 - (Y - 250) * 0.1))) / 44, 0, 1) ** 1.3
        halo = 1 - (1 - halo) * (1 - column * 0.6 * np.clip(Y / 120, 0.25, 1))
    halo, core = _blur(halo, 5), _blur(core, 1.2)
    c = np.array(colour, np.float32)
    stops = (c * 0.82, c, c + (255 - c) * 0.35, c + (255 - c) * 0.72)
    rgb = np.dstack([np.interp(core, (0, 0.45, 0.75, 1), [s[i] for s in stops]) for i in range(3)])
    alpha = 1 - (1 - halo * 0.7) * (1 - np.clip(core * 1.05, 0, 1))
    alpha *= np.clip(Y / 46, 0, 1) * np.clip((H - 1 - Y) / 34, 0, 1) * np.clip(X / 10, 0, 1) * np.clip((W - 1 - X) / 10, 0, 1)   # no hard edges
    return Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8))
