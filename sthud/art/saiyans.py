"""Goku and Vegeta: the eight stages of the Saiyan Clash clock and its celebration.

Each fighter has a form list of their own.  Vegeta's has no Super Saiyan 3 (Majin Vegeta stands there,
as in the manga).  Against Goku's two Ultra Instinct stages come Super Saiyan Blue Evolved and then
Ultra Ego, shown with the armour broken since that form grows with the damage taken.
"""
from dataclasses import dataclass

from .fighter import Look


@dataclass(frozen=True)
class Form:
    key: str
    label: str
    hair: str                    # base | ssj | ssj2 | ssj3 | god | evolved | omen | ultra | ego
    hair_col: str
    hair_hi: str
    eye: str
    aura: str = None             # aura colour
    flame: bool = False          # soft, flickering flame aura (god ki) instead of spikes
    bolts: bool = False          # lightning crackles round the body
    sparks: bool = False         # drifting motes
    bare: bool = False           # upper clothes gone
    brows: bool = True
    outfit: str = "usual"        # Vegeta: usual (armour) | tournament (sleeveless blue, no armour)
    mark: str = None             # letter on the forehead
    swell: float = 1.0           # aura size


_BASE = Form("base", "BASE", "base", "#1b1823", "#575072", "#17141d")
_SSJ = Form("ssj1", "SUPER SAIYAN", "ssj", "#ffd52e", "#fff4ad", "#12b59b", "#ffc414")
_SSJ2 = Form("ssj2", "SUPER SAIYAN 2", "ssj2", "#ffcf1c", "#fff6bd", "#12b59b", "#ffb90a", bolts=True)
_GOD = Form("god", "SUPER SAIYAN GOD", "god", "#d3173a", "#ff7488", "#f0214f", "#ff4326", flame=True, sparks=True)
_BLUE = Form("blue", "SUPER SAIYAN BLUE", "ssj", "#18aef2", "#bdf1ff", "#12c8ff", "#1484ff", sparks=True)

GOKU_FORMS = (
    _BASE,
    _SSJ,
    _SSJ2,
    Form("ssj3", "SUPER SAIYAN 3", "ssj3", "#ffc716", "#ffee99", "#12b59b", "#ffab00", bolts=True, brows=False),
    _GOD,
    _BLUE,
    Form("omen", "PARTIAL ULTRA INSTINCT", "omen", "#252b3d", "#b3c2e6", "#c9d8f4", "#7f97e0", flame=True, sparks=True, bare=True),
    Form("ultra", "PERFECT ULTRA INSTINCT", "ultra", "#d9e0ee", "#ffffff", "#aebfe0", "#e4ecff", flame=True, sparks=True, bare=True),
)

VEGETA_FORMS = (
    _BASE,
    _SSJ,
    _SSJ2,
    Form("majin", "MAJIN VEGETA", "ssj2", "#ffca14", "#fff1a8", "#12b59b", "#ff9d00", bolts=True, outfit="tournament", mark="M"),
    _GOD,
    _BLUE,
    Form("evolved", "SUPER SAIYAN BLUE EVOLVED", "evolved", "#1b4fd8", "#7fd6ff", "#0f2fb8", "#2b45ff", sparks=True, swell=1.14),
    Form("ego", "ULTRA EGO", "ego", "#9a2392", "#f59aee", "#ff5ad6", "#c22ee8", flame=True, sparks=True, bolts=True,
         bare=True, brows=False, swell=1.2),
)

STAGE_COUNT = len(GOKU_FORMS)

# The Kamehameha pictures (goku_kame_<pose>_<form>): where his hands are, as fractions of the picture's width and
# height.  The charge picture faces left, the fire picture right.
KAME = {"charge": (0.2706, 0.2925), "fire": (0.767, 0.353)}
KAME_FORMS = ("ssj1", "blue")

# hair outlines in head radii, facing right; all outlines of a character have the same point count
_GOKU_BASE = ((0.95, -0.15), (0.55, -0.45), (0.62, 0.02), (0.25, -0.42), (0.05, -0.05), (-0.12, -0.46), (-0.45, 0.36), (-0.62, -0.05),
              (-1.30, 0.78), (-1.02, 0.08), (-2.05, 0.26), (-1.28, -0.40), (-2.10, -0.82), (-1.12, -0.96), (-1.50, -1.82), (-0.52, -1.36),
              (-0.22, -2.18), (0.20, -1.36), (0.98, -1.72), (0.86, -1.00), (1.48, -0.80), (0.92, -0.58))
_GOKU_SSJ = ((0.98, -0.35), (0.70, -0.55), (0.74, 0.02), (0.40, -0.60), (0.02, -0.28), (-0.20, -0.62), (-0.48, 0.30), (-0.70, -0.12),
             (-1.22, 0.45), (-1.05, -0.28), (-1.80, -0.46), (-1.20, -0.86), (-1.92, -1.58), (-1.00, -1.45), (-1.10, -2.50), (-0.35, -1.76),
             (0.10, -2.92), (0.42, -1.70), (1.08, -2.40), (0.95, -1.35), (1.54, -1.48), (1.05, -0.85))
_GOKU_MANE = ((-0.2, -1.3), (-1.4, -2.4), (-1.6, -1.4), (-3.1, -1.4), (-2.4, -0.4), (-4.0, 0.5), (-2.9, 1.3), (-4.4, 3.0), (-3.0, 3.0),
              (-4.2, 5.4), (-2.4, 4.3), (-2.4, 6.6), (-1.3, 4.3), (-0.5, 5.4), (-0.6, 2.8), (-0.2, 1.4), (0.0, 0.2))
_VEGETA_BASE = ((0.92, -0.45), (0.56, -0.66), (0.38, -0.34), (0.10, -0.74), (-0.36, -0.36), (-0.55, 0.28), (-0.76, -0.22), (-1.18, 0.12),
                (-1.10, -0.62), (-1.52, -0.96), (-1.14, -1.30), (-1.36, -2.10), (-0.76, -1.88), (-0.62, -2.86), (-0.16, -2.36),
                (0.16, -3.22), (0.38, -2.30), (0.82, -2.62), (0.76, -1.80), (1.16, -1.70), (0.98, -1.02))
_VEGETA_SSJ = ((0.96, -0.52), (0.58, -0.72), (0.40, -0.40), (0.10, -0.80), (-0.40, -0.40), (-0.55, 0.24), (-0.86, -0.28), (-1.38, -0.05),
               (-1.20, -0.72), (-1.75, -1.18), (-1.22, -1.42), (-1.55, -2.45), (-0.82, -2.02), (-0.68, -3.25), (-0.18, -2.55),
               (0.18, -3.65), (0.42, -2.48), (0.96, -3.00), (0.82, -1.95), (1.34, -1.98), (1.04, -1.14))


def _hair(base, ssj, style):
    def mix(k):
        return tuple((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for a, b in zip(base, ssj))

    def stretch(shape, sx, sy):
        return tuple((x * sx, (y + 0.4) * sy - 0.4) if y < -0.6 else (x, y) for x, y in shape)

    if style == "ssj":
        return ssj
    if style == "ssj2":
        return stretch(ssj, 1.05, 1.13)
    if style == "ssj3":
        return stretch(ssj, 0.96, 0.92)
    if style == "god":
        return stretch(base, 0.90, 0.97)
    if style == "evolved":
        return stretch(ssj, 1.06, 1.07)
    if style == "omen":
        return stretch(mix(0.28), 1.0, 1.04)
    if style == "ultra":
        return mix(0.55)
    if style == "ego":                                       # wilder than usual, flaring at the ends
        return stretch(mix(0.7), 1.42, 1.07)
    return base


def goku(form):
    return Look(hair=_hair(_GOKU_BASE, _GOKU_SSJ, form.hair), hair_col=form.hair_col, hair_hi=form.hair_hi, eye=form.eye,
                mane=_GOKU_MANE if form.hair == "ssj3" else (), brows=form.brows,
                top=None if form.bare else "#f47b18", shirt=None if form.bare else "#2548a8", emblem=not form.bare,
                pants="#f47b18", belt="#2548a8", boots="#233f94", trim="#d8452e", wrist="#2548a8")


def vegeta(form):
    armored = not form.bare and form.outfit == "usual"
    return Look(hair=_hair(_VEGETA_BASE, _VEGETA_SSJ, form.hair), hair_col=form.hair_col, hair_hi=form.hair_hi, eye=form.eye,
                brows=form.brows, mark=form.mark,
                top="#2a4fae" if form.outfit == "tournament" else None,
                sleeves="#24449c" if armored else None, armor="#eef0f5" if armored else None,
                torn="#eef0f5" if form.bare else None,
                pants="#24449c", belt=None if armored else "#1a2f6e", boots="#eef0f5", trim="#e0b23a", glove="#eef0f5",
                height=0.95)
