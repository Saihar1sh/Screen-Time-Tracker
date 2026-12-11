"""Clock skins.

To add a pack: create a module here with ``CLOCKS`` (ClockSpec tuple) and a mixin class holding the
``_draw_<key>(canvas, w, h, S, P)`` methods, then add it to PACKS below.
"""
from . import classic, anime, adventure, collection, match, saga, saiyan, sekiro, mario, sonic, meme, fusion, kamehameha
from .registry import (ANIME_KEYS, CLASSIC_KEYS, CLOCK_STYLES, REGISTRY, STYLE_CAT, STYLE_CATS, STYLE_DESC,
                       STYLE_DIMS, ClockSpec, clock_finale, register_clocks)

PACKS = (
    (classic, classic.ClassicClocks),
    (anime, anime.AnimeClocksMixin),
    (adventure, adventure.AnimeMoreMixin),
    (collection, collection.AnimeExtraMixin),
    (match, match.AnimeMatchMixin),
    (saga, saga.AnimeSagaMixin),
    (saiyan, saiyan.SaiyanClocks),
    (sekiro, sekiro.SekiroClocks),
    (mario, mario.MarioClocks),
    (sonic, sonic.SonicClocks),
    (meme, meme.MemeClocks),
    (fusion, fusion.FusionClocks),
    (kamehameha, kamehameha.KamehamehaClocks),
)

for _module, _skins in PACKS:
    register_clocks(_module.CLOCKS)


class ClockSkins(*(skins for _, skins in PACKS)):
    """Every drawing method of every pack."""
