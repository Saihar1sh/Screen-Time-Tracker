"""Players, the stage idol, and the moves they make."""
from .fighter import RAISE, STANCE, Look

_SPORT_HAIR = ((0.98, -0.40), (0.64, -0.56), (0.50, -0.30), (0.20, -0.66), (-0.10, -0.40), (-0.34, 0.12), (-0.60, 0.30), (-0.98, 0.02),
               (-1.34, 0.02), (-1.14, -0.40), (-1.46, -0.74), (-1.02, -0.88), (-1.10, -1.38), (-0.56, -1.22), (-0.34, -1.66),
               (0.08, -1.28), (0.52, -1.58), (0.62, -1.18), (1.14, -1.16), (0.98, -0.80))
_BUZZ_HAIR = ((0.96, -0.52), (0.62, -0.62), (0.30, -0.58), (-0.14, -0.40), (-0.40, 0.06), (-0.74, 0.20), (-1.06, -0.12), (-1.14, -0.56),
              (-0.96, -0.98), (-0.58, -1.24), (-0.06, -1.36), (0.46, -1.28), (0.86, -1.04))
_IDOL_HAIR = ((0.98, -0.20), (0.70, -0.52), (0.46, -0.18), (0.22, -0.58), (-0.12, -0.28), (-0.30, 0.30), (-0.66, 0.40), (-1.10, 0.20),
              (-1.26, -0.52), (-1.06, -1.08), (-0.60, -1.44), (0.02, -1.58), (0.62, -1.40), (1.02, -1.02), (1.18, -0.56))
_IDOL_TAIL = ((-0.8, -1.0), (-1.8, -1.2), (-2.6, -0.2), (-2.5, 1.4), (-3.1, 2.8), (-2.1, 2.5), (-2.0, 3.7), (-1.3, 2.2), (-1.5, 0.8),
              (-1.2, -0.2), (-0.8, 0.2))


def hoopster():
    return Look(hair=_BUZZ_HAIR, hair_col="#c42a22", hair_hi="#ff7a62", top="#c8262c", shirt="#f2f0ea", pants="#c8262c", shorts=True,
                boots="#f2f0ea", trim="#c8262c", wrist="#f2f0ea", number="10")


def forward():
    return Look(hair=_SPORT_HAIR, hair_col="#1c1d2b", hair_hi="#5a6fb8", eye="#1f8fe0", top="#2360d8", shirt="#f2f4f8", pants="#141a2e",
                shorts=True, boots="#1c1d2b", trim="#5ee6ff", number="11")


def idol():
    return Look(hair=_IDOL_HAIR, hair_col="#ffcf4a", hair_hi="#fff3b8", eye="#d9327e", mane=_IDOL_TAIL, top="#ff4d8d", shirt="#ffffff",
                pants="#ffffff", skirt="#ff7ab0", belt="#ffffff", boots="#ffffff", trim="#ff4d8d", wrist="#38d6ff", skin="#f8d3b2",
                brows=False, height=0.96)


def _pose(base, **joints):
    return dict(base, **joints)


LEAP = _pose(RAISE, hip=(0, -46), chest=(4, -68), head=(6, -87), sh_f=(10, -73), el_f=(18, -88), ha_f=(21, -104), sh_b=(-4, -73),
             el_b=(-17, -66), ha_b=(-25, -55), kn_f=(18, -33), ft_f=(9, -12), kn_b=(-10, -26), ft_b=(-29, -19))
SLAM = _pose(LEAP, chest=(7, -66), head=(11, -84), sh_f=(13, -71), el_f=(25, -80), ha_f=(35, -84), el_b=(-12, -62), ha_b=(-22, -52),
             kn_f=(17, -29), ft_f=(10, -7), kn_b=(-11, -26), ft_b=(-24, -8))
LAND = _pose(STANCE, hip=(0, -36), chest=(6, -57), head=(11, -76), sh_f=(12, -61), el_f=(21, -48), ha_f=(28, -37), sh_b=(-2, -61),
             el_b=(-15, -50), ha_b=(-21, -38), kn_f=(18, -22), ft_f=(21, 0), kn_b=(-15, -20), ft_b=(-19, 0))
CHEER = _pose(RAISE, el_f=(20, -83), ha_f=(21, -101), el_b=(-18, -83), ha_b=(-18, -101))
KICK_BACK = _pose(STANCE, hip=(-3, -45), chest=(4, -66), head=(10, -85), sh_f=(11, -71), el_f=(22, -64), ha_f=(31, -71), sh_b=(-5, -72),
                  el_b=(-19, -72), ha_b=(-29, -63), kn_f=(-15, -26), ft_f=(-35, -29), kn_b=(9, -23), ft_b=(7, 0))
KICK_HIT = _pose(KICK_BACK, hip=(0, -46), chest=(-2, -68), head=(1, -87), sh_f=(5, -73), el_f=(-4, -62), ha_f=(-14, -67), sh_b=(-10, -72),
                 el_b=(-19, -60), ha_b=(-18, -48), kn_f=(16, -27), ft_f=(28, -9), kn_b=(3, -23), ft_b=(-2, 0))
KICK_THRU = _pose(KICK_HIT, chest=(-8, -66), head=(-8, -85), sh_f=(-1, -71), el_f=(-15, -64), ha_f=(-26, -70), sh_b=(-16, -70),
                  el_b=(-27, -60), ha_b=(-30, -48), kn_f=(24, -39), ft_f=(44, -44))
DANCE_A = _pose(STANCE, sh_f=(9, -73), el_f=(22, -80), ha_f=(25, -97), sh_b=(-7, -73), el_b=(-19, -62), ha_b=(-9, -53))
DANCE_B = _pose(STANCE, hip=(2, -46), chest=(0, -68), head=(0, -87), sh_f=(7, -73), el_f=(22, -66), ha_f=(36, -73), sh_b=(-9, -73),
                el_b=(-21, -86), ha_b=(-17, -102))
