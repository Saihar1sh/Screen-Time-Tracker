"""One Piece route data and voyage progress."""
import random

from .util import lerp_color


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
