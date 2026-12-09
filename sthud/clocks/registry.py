"""The clock catalogue.

Each skin is described once, by a ClockSpec in the module that draws it.  Everything else (menus,
sizes, categories, the finale played at the target) is derived from these specs.
"""
from dataclasses import dataclass

STYLE_CATS = [
    ('all', 'All'),
    ('fav', '★ Favourites'),
    ('sport', '🏐 Sports'),
    ('adv', '⚔ Adventure'),
    ('game', '🎮 Games'),
    ('magic', '✨ Magic'),
    ('cute', '🌸 Cute & calm'),
    ('tech', '🤖 Tech & music'),
    ('classic', '🕒 Classic'),
]


@dataclass(frozen=True)
class ClockSpec:
    key: str                 # saved in prefs; the skin is drawn by the method _draw_<key>
    name: str                # menu name
    icon: str                # menu emoji
    size: tuple              # unscaled canvas (width, height)
    category: str            # one of STYLE_CATS
    description: str         # one line shown in the Studio
    finale: str = "classic"  # FinaleSpec key played when the target is met
    order: float = 1000.0    # position in menus


REGISTRY = {}
# live views used all over the app (filled by register_clocks)
CLOCK_STYLES, STYLE_DIMS, STYLE_DESC, STYLE_CAT = {}, {}, {}, {}
CLASSIC_KEYS, ANIME_KEYS = [], []


def register_clocks(specs):
    for spec in specs:
        if spec.key in REGISTRY:
            raise ValueError(f"clock {spec.key!r} registered twice")
        if spec.category not in dict(STYLE_CATS):
            raise ValueError(f"clock {spec.key!r}: unknown category {spec.category!r}")
        REGISTRY[spec.key] = spec
    ordered = sorted(REGISTRY.values(), key=lambda s: s.order)       # stable: equal numbers keep pack order
    for table in (CLOCK_STYLES, STYLE_DIMS, STYLE_DESC, STYLE_CAT):
        table.clear()
    for s in ordered:
        CLOCK_STYLES[s.key] = {"name": s.name, "icon": s.icon}
        STYLE_DIMS[s.key], STYLE_DESC[s.key], STYLE_CAT[s.key] = s.size, s.description, s.category
    CLASSIC_KEYS[:] = [s.key for s in ordered if s.category == "classic"]
    ANIME_KEYS[:] = [s.key for s in ordered if s.category != "classic"]


def clock_finale(key):
    spec = REGISTRY.get(key)
    return spec.finale if spec else "classic"
