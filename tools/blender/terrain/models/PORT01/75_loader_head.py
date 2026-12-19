"""The big grey loader's head: the top of its chute running off to the north-east, a slanted plate rising behind to
the north-west, a grey housing with hazard stripes on its south face, and the big cyan wheel that drives it."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)

UPPER = [(0.3, 0.3, 0.6), (0.8, -0.2, 0.6), (0.8, 0.8, 0.1)]
V0, V1 = (0.0, 0.8, 0.05), (0.85, 0.0, 0.4)
LIT = [V0, V1, (-0.13, 0.65, 0.27)]
SHADE = [V0, V1, (0.13, 0.95, 0.27)]


def build(k):
    port.materials(k)
    b4.screen_plate(k, UPPER, [(4, 9), (7, 8), (12, 11), (20, 16), (17, 21), (8, 18), (5, 14)], 0.04, "steel",
                    name="plate")
    b4.screen_bar(k, UPPER, (4.5, 9), (19.5, 16), 0.014, "steel_pale", "lip")
    # the chute's top end
    b4.screen_plate(k, LIT, [(18, 17), (24, 15), (28, 13), (30, 13), (26, 19), (20, 22)], 0.03, "steel", name="chute")
    b4.screen_plate(k, SHADE, [(20, 22.5), (26, 19.5), (30, 15), (29, 18), (22, 24)], 0.03, "steel_deep", name="chute")
    b4.screen_bar(k, LIT, (18, 17), (29.5, 13), 0.012, "steel_pale", "lip")
    # the housing with the hazard stripes, on the west
    e0, e1, s0, s1 = 0.02, 0.42, 0.4, 0.76
    k.block(e0, s0, 0.0, e1, s1 - 0.024, 0.6, "steel_mid", 0.01, "housing")
    b4.stripes(k, e0 + 0.03, e1 - 0.03, s1, 0.26, 0.57, n=3)
    k.block(e0 - 0.01, s0 - 0.01, 0.6, e1 + 0.01, s1 + 0.004, 0.64, "steel", 0.008, "housing_top")
    k.block(e0, s1 - 0.004, 0.0, e1 + 0.1, 0.95, 0.07, "steel_mid", 0.008, "base")
    # the drive wheel
    b4.ring(k, 0.6, 0.78, 0.3, 0.29, 0.1, 0.1, (0.5, -1.0, 0.0), "trim", name="wheel")
    b4.ring(k, 0.6, 0.78, 0.3, 0.2, 0.04, 0.06, (0.5, -1.0, 0.0), "trim_light", name="wheel_web")
    k.ball(0.6, 0.78, 0.3, 0.06, "navy", 1.0, "hub")
