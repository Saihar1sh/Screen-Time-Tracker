"""The sky-palace floor the fusion dance happens on: blue sky, palm trunks and a tiled floor."""
from ..util import lerp, lerp_color


def draw(c, W, H, horizon, tone=None):
    tone = tone or (lambda col: col)
    for i in range(10):
        c.create_rectangle(0, horizon * i / 10, W, horizon * (i + 1) / 10 + 1, fill=tone(lerp_color("#0a2a96", "#58a8ee", i / 9)), outline="")
    c.create_rectangle(0, horizon, W, H, fill=tone("#8cc4ee"), outline="")
    c.create_rectangle(0, horizon, W, horizon + max(1, H * 0.012), fill=tone("#2f8a58"), outline="")
    for x, tall in ((0.045, 0.92), (0.125, 0.70), (0.875, 0.70), (0.955, 0.92)):            # palm trunks and crowns
        top = horizon - horizon * tall
        c.create_line(W * x, horizon, W * x + W * 0.008 * (1 if x < 0.5 else -1), top, fill=tone("#c8d2dc"), width=max(2, W * 0.011))
        for dx, dy in ((-0.05, 0.05), (-0.025, -0.04), (0.025, -0.04), (0.05, 0.05)):
            c.create_line(W * x, top, W * (x + dx * 0.6), top + H * (dy * 0.3 - 0.03), W * (x + dx), top + H * dy,
                          fill=tone("#2f9a50"), width=max(2, H * 0.02), smooth=True, capstyle="round")
    depth = H - horizon
    line = tone("#4f86c4")
    for i in range(1, 6):                                                                    # tile rows, closer together far away
        y = horizon + depth * (i / 5.5) ** 1.7
        c.create_line(0, y, W, y, fill=line)
    for i in range(-6, 7):                                                                   # tile columns running to the horizon
        c.create_line(W / 2 + i * W * 0.045, horizon, lerp(W / 2, W / 2 + i * W * 0.17, 1.0), H, fill=line)
