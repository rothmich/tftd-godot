"""The big grey loader's chute: a long open trough of grey plate, a lit side and a shaded side meeting in a valley,
running up from the south-west to the north-east."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)

V0, V1 = (0.0, 0.8, 0.05), (0.85, 0.0, 0.4)
LIT = [V0, V1, (-0.13, 0.65, 0.27)]
SHADE = [V0, V1, (0.13, 0.95, 0.27)]


def build(k):
    port.materials(k)
    b4.screen_plate(k, LIT, [(0, 26), (4, 23), (10, 21), (13, 19), (18, 18), (24, 15), (28, 13), (30, 13), (26, 19),
                             (16, 25), (8, 29), (1, 28)], 0.03, "steel", name="lit_side")
    b4.screen_plate(k, SHADE, [(10, 29.5), (16, 25.5), (26, 19.5), (30, 15), (29, 18), (22, 24), (16, 27.5), (11, 30.5)],
                    0.03, "steel_deep", name="shaded_side")
    b4.screen_bar(k, LIT, (0.5, 25.5), (29.5, 13), 0.012, "steel_pale", "lip")
    b4.screen_bar(k, SHADE, (11, 30), (29.5, 15.5), 0.012, "steel_dark", "lip")
