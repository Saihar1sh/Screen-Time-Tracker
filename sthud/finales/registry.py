"""The finale catalogue: one FinaleSpec per celebration scene."""
from dataclasses import dataclass


@dataclass(frozen=True)
class FinaleSpec:
    key: str                  # drawn by the method _fin_<key>(canvas, W, H, u, t, P, info)
    title: str
    subtitle: str
    appear: float = 1.0       # second at which the title pops up
    sound: str = "win"        # sound effect played with the scene


FINALES = {}


def register_finales(specs):
    for spec in specs:
        if spec.key in FINALES:
            raise ValueError(f"finale {spec.key!r} registered twice")
        FINALES[spec.key] = spec


def finale_spec(key):
    return FINALES.get(key) or FINALES["classic"]
