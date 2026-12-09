"""The "Just do it" motivator: a bearded man in a grey tee in front of a green screen."""
from .fighter import STANCE, Look

_HAIR = ((0.96, -0.62), (0.52, -0.84), (0.12, -0.62), (-0.30, -0.56), (-0.46, 0.00), (-0.50, 0.56), (-0.66, 1.22), (-1.10, 0.90),
         (-1.26, 0.20), (-1.40, -0.42), (-1.20, -1.02), (-0.80, -1.36), (-0.30, -1.52), (0.30, -1.46), (0.82, -1.22), (1.12, -0.86))

GREEN = "#1fa83e"


def motivator():
    return Look(hair=_HAIR, hair_col="#2b1b12", hair_hi="#8a6248", eye="#3a2415", beard="#33211a", top="#9298a0",
                shirt="#9298a0", pants="#252932", boots="#18191d", trim="#4a4e58")


IDLE = dict(STANCE, el_f=(13, -55), ha_f=(15, -39), el_b=(-11, -56), ha_b=(-12, -39), kn_f=(9, -24), ft_f=(11, 0), kn_b=(-9, -24),
            ft_b=(-12, 0))
# winding up: knees bent, fists locked together
CLASP = dict(STANCE, hip=(-2, -37), chest=(5, -58), head=(12, -76), sh_f=(12, -62), el_f=(19, -46), ha_f=(31, -56),
             sh_b=(-3, -63), el_b=(9, -44), ha_b=(28, -52), kn_f=(18, -22), ft_f=(19, 0), kn_b=(-17, -19), ft_b=(-23, 0))
# the shout: leaning in, both arms flung wide
SHOUT = dict(STANCE, hip=(-3, -43), chest=(8, -63), head=(18, -79), sh_f=(15, -67), el_f=(33, -70), ha_f=(46, -86),
             sh_b=(0, -68), el_b=(-19, -70), ha_b=(-31, -87), kn_f=(17, -23), ft_f=(21, 0), kn_b=(-16, -22), ft_b=(-25, 0))
# "yes, you"
POINT = dict(STANCE, hip=(-2, -44), chest=(5, -65), head=(13, -83), sh_f=(12, -69), el_f=(28, -66), ha_f=(45, -68),
             el_b=(-14, -53), ha_b=(-5, -43), kn_f=(15, -23), ft_f=(19, 0), kn_b=(-13, -23), ft_b=(-21, 0))
