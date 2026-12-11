"""Target-met celebrations.

To add one: write ``SCENES`` (FinaleSpec tuple) and a mixin with ``_fin_<key>`` methods in a module here,
add it to PACKS below, and point a ClockSpec at it with ``finale="<key>"``.
"""
from . import dragonball, adventure, demonslayer, sports, power, festive, sekiro, mario, sonic, meme, fusion
from .common import FinaleToolkit
from .engine import FINALE_SECONDS, FinaleEngine
from .registry import FINALES, FinaleSpec, finale_spec, register_finales

PACKS = (
    (dragonball, dragonball.DragonballScenes),
    (adventure, adventure.AdventureScenes),
    (demonslayer, demonslayer.DemonslayerScenes),
    (sports, sports.SportsScenes),
    (power, power.PowerScenes),
    (festive, festive.FestiveScenes),
    (sekiro, sekiro.SekiroScenes),
    (mario, mario.MarioScenes),
    (sonic, sonic.SonicScenes),
    (meme, meme.MemeScenes),
    (fusion, fusion.FusionScenes),
)

for _module, _scenes in PACKS:
    register_finales(_module.SCENES)


class FinaleMixin(FinaleEngine, FinaleToolkit, *(scenes for _, scenes in PACKS)):
    """The engine plus every scene."""
