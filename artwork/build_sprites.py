"""Draw every character picture the app ships with, into sthud/art/pictures."""
import runpy
import sys
from pathlib import Path

import ink
from aura_art import aura

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sthud" / "art" / "pictures"
GOLD = dict(HR=(250, 198, 40), HRM=(206, 140, 22), HRH=(255, 240, 150), EYE=(18, 150, 130), SSJ=True)
RED = dict(HR=(206, 26, 58), HRM=(140, 12, 40), HRH=(255, 120, 138), EYE=(214, 30, 70))
BLUE = dict(HR=(28, 170, 238), HRM=(12, 110, 190), HRH=(190, 240, 255), EYE=(14, 130, 210), SSJ=True)

GOKU = {
    "base": {}, "ssj1": GOLD, "ssj2": GOLD, "ssj3": dict(GOLD, NOBROWS=True, MANE=True), "god": RED, "blue": BLUE,
    "omen": dict(HR=(34, 40, 58), HRM=(88, 100, 136), HRH=(178, 194, 232), EYE=(160, 176, 214), BARE=True),
    "ultra": dict(HR=(214, 222, 238), HRM=(150, 162, 192), HRH=(255, 255, 255), EYE=(140, 160, 200), BARE=True),
}
VEGETA = {
    "base": {}, "ssj1": GOLD, "ssj2": GOLD, "majin": dict(GOLD, OUTFIT="tournament", MARK="M"), "god": RED, "blue": BLUE,
    "evolved": dict(HR=(28, 80, 216), HRM=(16, 46, 150), HRH=(127, 214, 255), EYE=(15, 47, 184)),
    "ego": dict(HR=(154, 35, 146), HRM=(104, 18, 100), HRH=(245, 154, 238), EYE=(220, 40, 180), OUTFIT="bare", NOBROWS=True),
}


def render(script, name, colours):
    ink.OVERRIDES, ink.TARGET = colours, OUT / f"{name}.png"
    try:
        runpy.run_path(str(Path(__file__).with_name(script)))
    except SystemExit:
        pass


def back_colours(colours):
    """The back view names its hair shades differently."""
    if not colours:
        return dict(HR=(14, 12, 16), HRS=(40, 40, 52), HRD=(4, 4, 8), HRH=(96, 100, 124))
    r, g, b = colours["HR"]
    return dict(HR=colours["HR"], HRS=colours["HRM"], HRD=(r // 2, g // 2, b // 2), HRH=colours["HRH"])


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for form, colours in GOKU.items():
        render("stance.py", f"goku_stance_{form}", colours)
        render("crouch.py", f"goku_crouch_{form}", colours)
        render("ssj_back.py", f"goku_back_{form}", back_colours(colours))
    for form, colours in VEGETA.items():
        render("vegeta.py", f"vegeta_guard_{form}", colours)
    ink.BOX = (0, 0, 440, 492)                       # one box for every Sonic pose, so they stay in register
    for pose in ("point", "stand", "tap", "run0", "run1", "run2", "run3", "spin0", "spin1", "spin2"):
        render("sonic.py", f"sonic_{pose}", {"POSE": pose})
    ink.BOX = (100, 0, 432, 222)
    render("sonic.py", "sonic_head", {"POSE": "head"})
    ink.BOX = None
    for pose, box in (("charge", (120, 30, 800, 960)), ("fire", (95, 40, 770, 1110))):   # kame.py's boxes, see saiyans.KAME
        ink.BOX = box
        for form in ("ssj1", "blue"):
            render("kame.py", f"goku_kame_{pose}_{form}", dict(GOKU[form], POSE=pose))
    for script, name, box in (("naruto.py", "naruto_rasengan", (10, 125, 500, 740)), ("sasuke.py", "sasuke_chidori", (450, 60, 1010, 535))):
        ink.BOX = box                                # see art/ninja.py for where the hands are in these boxes
        render(script, name, {})
    ink.BOX = (0, 0, 760, 710)                       # one box for every dancer: same scale, same floor
    for boy in ("goten", "trunks"):
        for pose in ("stand", "ready", "swing", "sion", "ha"):
            render("fusion.py", f"fusion_{boy}_{pose}", {"CHAR": boy, "POSE": pose})
    for gotenks in ("gotenks", "gotenks_ssj"):
        render("fusion.py", f"fusion_{gotenks}", {"CHAR": gotenks, "POSE": "crossed"})
    ink.BOX = None
    sys.path.insert(0, str(ROOT))
    from sthud.art.saiyans import GOKU_FORMS, VEGETA_FORMS             # the colours the clock itself uses
    for colour in sorted({f.aura for f in GOKU_FORMS + VEGETA_FORMS if f.aura}):
        for frame in range(3):
            aura(tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5)), frame).save(OUT / f"aura_{colour[1:]}_{frame}.png")
    print(len(list(OUT.glob("*.png"))), "sprites")
