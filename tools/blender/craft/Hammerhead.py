"""UP005. Pearl alloy lifting body with a raised, blunt hammer-shaped forward cabin."""
from pathlib import Path
import sys
from math import sqrt
HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from _wing import shell, rack, jets

NAME = "HAMMERHEAD"


def plane(t):
    span = sqrt(1-t**4)
    return 2.41 + 4.55*span - 4.0*t*t, -1.65 - 7.92*span, -.46+.92*t**4, .09+1.76*span*(1-.68*t*t)


def cabin(t):
    curve = sqrt(1-t**4)
    return 4.36 + 5.24*curve, 4.25 - 6.9*curve, .36-.5*t*t, .12 + 2.91*curve


def build(k):
    k.material("hull", (158,197,194), .53, .35)
    k.material("pearl", (180,211,206), .54, .33)
    k.material("belly", (67,121,126), .48, .33)
    k.material("edge", (132,177,180), .68, .25)
    k.material("well", (17,56,65), .42, .31)
    k.material("light", (103,235,255), .08, .23, 2.4)
    k.material("amber", (255,173,47), .2, .22, 2)
    k.material("inlay", (103,149,151), .56, .32)
    k.material("panel", (152,192,190), .55, .34)
    shell(k, "Foil", plane, 13.35, .73, "hull", "belly", "edge")
    shell(k, "Cabin", cabin, 5.88, .61, "pearl", "belly", "edge")
    # A wraparound visor follows the bow, set between narrow metallic rims.
    for width, reach, h, mat in [(4.41, 2.29, .58, "edge"), (4.31, 2.37, .46, "well")]:
        k.ball(0, 7.69, .65, 1, mat, scale=(width, reach, h), segs=64, rings=20)
    for side in (1, -1):
        with k.at(side*6.78, 3.76, -.55):
            k.boxc(0,0,0,1.53,4.15,3.44,"edge",bevel=.65,segments=6)
            k.boxc(0,2.06,0,.96,.23,.68,"well",bevel=.11,segments=3)
            k.boxc(0,2.19,0,.53,.095,.31,"amber",bevel=.045,segments=3)
    jets(k, 2.7, -9.45, -.44, 2.13)
    rack(k, 0, 2.6, -2.86, 1)
    k.waterline(.5)
