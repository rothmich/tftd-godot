"""The big grey loader: the inside of its hopper's north-west corner, two plates sloping in toward the mouth below,
cyan trim down the corner and along their feet, a low ledge to the east."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)

WEST = [(0.0, 1.0, 0.88), (0.0, 0.41, 0.9), (0.31, 0.72, 0.05)]
NORTH = [(0.0, 0.41, 0.9), (0.9, 0.41, 0.9), (0.31, 0.72, 0.05)]
LEDGE = [(0.0, 0.0, 0.1), (1.0, 0.0, 0.1), (0.0, 1.0, 0.1)]


def build(k):
    port.materials(k)
    b4.screen_plate(k, WEST, [(0, 11), (9.5, 6), (9.5, 31), (4, 31), (2, 24), (0, 17)], 0.035, "steel_mid", name="west")
    b4.screen_plate(k, NORTH, [(9.6, 6), (13, 6), (24, 12), (26, 13), (26, 24), (20, 32), (17, 35), (13, 36), (9.6, 32)],
                    0.035, "steel", name="north")
    b4.screen_plate(k, LEDGE, [(22, 25), (28.5, 27), (28.5, 30.5), (22, 31.5)], 0.04, "steel_mid", name="ledge")
    b4.screen_bar(k, NORTH, (9.7, 7), (9.7, 31), 0.014, "trim", "corner")
    b4.screen_bar(k, WEST, (4, 30.6), (9.4, 31.4), 0.012, "trim", "foot")
    b4.screen_bar(k, NORTH, (9.8, 31.4), (18, 34.6), 0.012, "trim", "foot")
    b4.screen_bar(k, WEST, (0.5, 11), (9.4, 6.4), 0.014, "steel_pale", "lip")
    b4.screen_bar(k, NORTH, (9.8, 6.4), (25, 12.4), 0.014, "steel_pale", "lip")
    p = b4.on_plane(21, 29.5, *LEDGE)
    k.block(p[0] - 0.04, p[1] - 0.04, 0.1, p[0] + 0.04, p[1] + 0.04, 0.16, "trim_light", 0.006, "lamp_box")
