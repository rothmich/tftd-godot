"""UP002. Swept marine-alloy interceptor with recurved tips and a recessed dorsal spine."""
from pathlib import Path
import sys
from math import sqrt
HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from _wing import shell, rack, jets

NAME = "MANTA"


def wing(t):
    chord = sqrt(1 - t*t) * (1 - .36*t*t)
    return 10.0 - 14.14*t*t + 1.55*t**10 + .06*chord, -4.2 + 1.55*t**10 - 1.35*chord, -.44 + 2.15*t**9, .048 + 1.33*chord


def build(k):
    k.material("hull", (43,116,123), .64, .34)
    k.material("belly", (24,69,81), .51, .32)
    k.material("edge", (130,202,204), .72, .24)
    k.material("well", (8,33,44), .38, .27)
    k.material("light", (100,247,252), .16, .2, 2.4)
    k.material("glass", (12,47,59), .55, .13)
    k.material("inlay", (30,88,99), .5, .32)
    k.material("panel", (42,115,123), .57, .31)
    shell(k, "Crescent", wing, 10.3, .89, "hull", "belly", "edge")
    def spine(t):
        return 4.55-3.5*t, -4.42+2.4*t, .41-.13*t, .08+1.09*(1-t**.85)
    shell(k, "Spine", spine, 3.45, .67, "hull", "well", "edge", 32)
    k.ball(0, 3.22, .96, 1, "edge", scale=(.84,1.46,.37), segs=40, rings=18)
    k.ball(0, 3.23, 1.01, 1, "glass", scale=(.76,1.39,.35), segs=40, rings=18)
    for i, side in enumerate((1,-1),1):
        rack(k, side*3.65, -.2, -1.83, i)
    jets(k, 2.34, -5.38, -.43, 1.52)
    k.ball(10.22,-2.71,1.57,.095,"light", mirror=True)
    # Forked trailing fins below the central fairing.
    k.foil([((1.56,-1.1,-1.42),(1.56,-4.9,-1.2),.27,(1,0,0)),
            ((1.79,-3.4,-2.47),(1.79,-5.42,-2.14),.09,(1,0,0))],
           "hull", mirror=True, name="Stabiliser")
    k.waterline(0)
