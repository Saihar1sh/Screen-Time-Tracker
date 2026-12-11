"""A tiny illustration kit: closed curve shapes with clipped cel shadows and ink lines, in a reference's own coordinates."""
import math
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

LINE = (30, 14, 12)
WHITE = (250, 250, 250)
OUT_DIR = Path(__file__).resolve().parent.parent / "samples"          # previews only, never committed
OUT_DIR.mkdir(exist_ok=True)
HEIGHT = 520                        # pixel height of a finished sprite
OVERRIDES = {}                      # another form's colours, picked up by the drawing scripts
TARGET = None                       # when set, save() writes only a trimmed sprite there
BOX = None                          # fixed crop instead of trimming, so animation frames stay aligned


def cjk_font(size):
    """MS Gothic on Windows; elsewhere any installed Japanese font."""
    for name in ("msgothic.ttc", "NotoSansCJK-Bold.ttc", "NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
                 "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


class Drawing:
    def __init__(self, width, height, out=3, ss=3):
        self.w, self.h, self.out = width, height, out
        self.s = out * ss
        self.img = Image.new("RGBA", (width * self.s, height * self.s), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.origin = (0.0, 0.0)            # extra room: where the reference's (0, 0) sits on this canvas
        self.frame()
        self.move()

    def frame(self, x=0.0, y=0.0, zoom=1.0):
        """Take later coordinates from an enlarged view whose top-left is (x, y); line widths stay as they are."""
        self.ox, self.oy, self.zoom = x, y, zoom

    def move(self, angle=0.0, pivot=(0.0, 0.0), shift=(0.0, 0.0)):
        """Turn later shapes about pivot and slide them (drawing coordinates), to re-place a drawn part."""
        self.turn = (math.cos(math.radians(angle)), math.sin(math.radians(angle)), pivot, shift)

    def at(self, x, y):
        x, y = self.ox + x / self.zoom, self.oy + y / self.zoom
        c, s, (px, py), (dx, dy) = self.turn
        return (px + (x - px) * c - (y - py) * s + dx + self.origin[0], py + (x - px) * s + (y - py) * c + dy + self.origin[1])

    def path(self, d):
        """'M x y L x y Q cx cy x y C ax ay bx by x y' -> list of points on the big canvas."""
        tok = re.findall(r"[MLQCZ]|-?\d+(?:\.\d+)?", d)
        pts, i, cmd = [], 0, None
        while i < len(tok):
            if tok[i] in "MLQCZ":
                cmd, i = tok[i], i + 1
                if cmd == "Z":
                    continue
            n = {"M": 1, "L": 1, "Q": 2, "C": 3}[cmd]
            p = [(float(tok[i + 2 * k]), float(tok[i + 2 * k + 1])) for k in range(n)]
            i += 2 * n
            if n == 1:
                pts.append(p[0])
                continue
            cur = pts[-1]
            for step in range(1, 17):
                t = step / 16
                if n == 2:
                    q = [(1 - t) ** 2 * cur[a] + 2 * (1 - t) * t * p[0][a] + t * t * p[1][a] for a in (0, 1)]
                else:
                    q = [(1 - t) ** 3 * cur[a] + 3 * (1 - t) ** 2 * t * p[0][a] + 3 * (1 - t) * t * t * p[1][a] + t ** 3 * p[2][a] for a in (0, 1)]
                pts.append(tuple(q))
        return [(px * self.s, py * self.s) for px, py in (self.at(x, y) for x, y in pts)]

    def mask(self, d):
        m = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(m).polygon(self.path(d), fill=255)
        return m

    def shape(self, d, fill, shades=(), width=0.8, line=LINE):
        """Fill a closed path, lay shadows and lights clipped to it, then ink the edge."""
        pts = self.path(d)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, y0 = max(0, int(min(xs)) - 2), max(0, int(min(ys)) - 2)
        x1, y1 = min(self.img.width, int(max(xs)) + 3), min(self.img.height, int(max(ys)) + 3)

        def local(path_d):
            m = Image.new("L", (x1 - x0, y1 - y0), 0)
            ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in self.path(path_d)], fill=255)
            return m

        m = local(d)
        self.img.paste(fill + (255,), (x0, y0, x1, y1), m)
        for colour, sd in shades:
            self.img.paste(colour + (255,), (x0, y0, x1, y1), ImageChops.multiply(m, local(sd)))
        if width:
            self._line(pts + pts[:1], width, line)

    def _line(self, pts, width, colour, taper=False):
        w = max(1, round(width * self.s))
        if taper and len(pts) > 2:                                   # a brush stroke: thin ends, full middle
            n = len(pts) - 1
            for i in range(n):
                k = max(0.25, min(1.0, 4.0 * (i + 0.5) / n * (1 - (i + 0.5) / n) * 1.6))
                wi = max(1, round(w * k))
                self.d.line(pts[i:i + 2], fill=colour + (255,), width=wi)
                x, y = pts[i + 1]
                self.d.ellipse((x - wi / 2, y - wi / 2, x + wi / 2, y + wi / 2), fill=colour + (255,))
            return
        self.d.line(pts, fill=colour + (255,), width=w, joint="curve")
        for x, y in (pts[0], pts[-1]):
            self.d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=colour + (255,))

    def stroke(self, d, width=0.7, colour=LINE, taper=True):
        self._line(self.path(d), width, colour, taper)

    def oval(self, cx, cy, rx, ry, fill, outline=None, width=0.8):
        s = self.s
        (cx, cy), rx, ry = self.at(cx, cy), rx / self.zoom, ry / self.zoom
        self.d.ellipse(((cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s), fill=fill + (255,),
                       outline=None if outline is None else outline + (255,), width=round(width * s))

    @staticmethod
    def tube(spine, offset=0.0, scale=1.0):
        """Closed outline round a spine of (x, y, radius) joints, as a path string. offset slides it sideways."""
        pts = []
        for i in range(len(spine) - 1):                                  # smooth through the joints
            p0, p1, p2, p3 = spine[max(i - 1, 0)], spine[i], spine[i + 1], spine[min(i + 2, len(spine) - 1)]
            for step in range(10):
                t = step / 10
                pts.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                        + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1, 2)))
        pts.append(spine[-1])
        left, right, heads = [], [], []
        for i, (x, y, r) in enumerate(pts):
            ax, ay, _ = pts[max(i - 1, 0)]
            bx, by, _ = pts[min(i + 1, len(pts) - 1)]
            angle = math.atan2(by - ay, bx - ax)
            nx, ny = -math.sin(angle), math.cos(angle)
            cx, cy, rr = x + nx * r * offset, y + ny * r * offset, r * scale
            left.append((cx + nx * rr, cy + ny * rr))
            right.append((cx - nx * rr, cy - ny * rr))
            heads.append((cx, cy, rr, angle))

        def cap(head, first, last):
            cx, cy, r, angle = head
            return [(cx + r * math.cos(angle + math.radians(d)), cy + r * math.sin(angle + math.radians(d)))
                    for d in range(first, last - 1, -15 if first > last else 15)]

        ring = left + cap(heads[-1], 90, -90) + right[::-1] + cap(heads[0], 270, 90)
        return "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in ring) + " Z"

    def finger(self, spine, fill, shade, light=None, side=1, width=1.0, line=LINE):
        """One finger: shadow down one side, a light along the other."""
        shades = [(shade, self.tube(spine, 0.55 * side, 0.7))]
        if light:
            shades.append((light, self.tube(spine, -0.5 * side, 0.3)))
        self.shape(self.tube(spine), fill, shades, width=width, line=line)

    def kanji(self, cx, cy, char, size, colour=LINE, angle=0.0):
        (cx, cy), size = self.at(cx, cy), size / self.zoom
        side = round(size * self.s * 1.5)
        tile = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((side / 2, side / 2), char, font=cjk_font(round(size * self.s)),
                                  fill=colour + (255,), anchor="mm", stroke_width=round(0.25 * self.s), stroke_fill=colour + (255,))
        tile = tile.rotate(angle, resample=Image.BICUBIC)
        self.img.alpha_composite(tile, (round(cx * self.s - side / 2), round(cy * self.s - side / 2)))

    def save(self, name, reference=None):
        """Write <name>.png (transparent); with a reference also <name>_compare.png, reference on the left."""
        if TARGET:
            cut = self.img.crop(tuple(v * self.s for v in BOX) if BOX else self.img.getbbox())
            small = cut.resize((max(1, round(cut.width * HEIGHT / cut.height)), HEIGHT), Image.LANCZOS)
            small.quantize(255, method=Image.Quantize.FASTOCTREE).save(TARGET, optimize=True)
            return
        small = self.img.resize((self.w * self.out, self.h * self.out), Image.LANCZOS)
        small.save(OUT_DIR / f"{name}.png")
        if reference:
            ref = Image.open(reference).convert("RGBA").resize(small.size, Image.LANCZOS)
            sheet = Image.new("RGBA", (small.width * 2 + 20, small.height), (30, 32, 44, 255))
            sheet.alpha_composite(ref, (0, 0))
            sheet.alpha_composite(small, (small.width + 20, 0))
            sheet.convert("RGB").save(OUT_DIR / f"{name}_compare.png")
