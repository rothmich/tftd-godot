"""The big grey loader's drive: a grey housing with a panel of hazard stripes on its south face, the rim of a cyan
wheel turning beside it to the west, a slanted plate rising behind and a grey deck to the east."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)

UPPER = [(0.3, 0.3, 0.6), (0.8, -0.2, 0.6), (0.8, 0.8, 0.1)]
DECK = [(0.0, 0.0, 0.3), (1.0, 0.0, 0.3), (0.0, 1.0, 0.3)]


def build(k):
    port.materials(k)
    b4.screen_plate(k, UPPER, [(5, 9), (12, 5), (15, 4), (18, 6), (21, 12), (21, 17), (16, 18), (8, 13)], 0.04,
                    "steel", name="plate")
    b4.screen_bar(k, UPPER, (5.5, 9), (14.5, 4.3), 0.014, "steel_pale", "lip")
    # the housing, hazard stripes on its face
    e0, e1, s0, s1 = 0.24, 0.8, 0.12, 0.53
    k.block(e0, s0, 0.0, e1, s1 - 0.024, 0.46, "steel_mid", 0.01, "housing")
    b4.stripes(k, e0 + 0.05, e1 - 0.05, s1, 0.06, 0.42, n=4)
    k.block(e0 - 0.01, s0 - 0.01, 0.46, e1 + 0.01, s1 + 0.004, 0.5, "steel", 0.008, "housing_top")
    # the cyan wheel beside it
    b4.ring(k, 0.14, 0.55, 0.26, 0.27, 0.17, 0.09, (1.0, 0.0, 0.0), "trim", name="wheel")
    b4.ring(k, 0.14, 0.55, 0.26, 0.17, 0.05, 0.05, (1.0, 0.0, 0.0), "trim_light", name="wheel_web")
    k.bar((0.1, 0.55, 0.26), (0.24, 0.55, 0.26), 0.03, "navy", 12, "axle")
    # the deck to the east
    b4.screen_plate(k, DECK, [(20, 23), (26, 21), (32, 24), (30, 27), (24, 28.5), (20, 27)], 0.04, "steel_mid",
                    name="deck")
    for x, y in ((24, 28), (30, 26.5)):
        p = b4.on_plane(x, y, *DECK)
        k.block(p[0] - 0.02, p[1] - 0.02, 0.0, p[0] + 0.02, p[1] + 0.02, 0.26, "steel_dark", 0.004, "post")
