"""The big grey loader: one of its tall side plates, standing north-south near the tile's west edge, its foot cut on
the slant where the chute runs under it, and a low deck beside it to the east with a cyan edge."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)

SIDE = [(0.12, 0.0, 0.0), (0.12, 1.0, 0.0), (0.12, 0.0, 1.0)]
DECK = [(0.0, 0.0, 0.1), (1.0, 0.0, 0.1), (0.0, 1.0, 0.1)]


def build(k):
    port.materials(k)
    b4.screen_plate(k, SIDE, [(0, 10), (14, 3), (20, 8), (20, 21), (10, 30), (1, 16)], 0.04, "steel_mid", name="side")
    b4.screen_bar(k, SIDE, (0.5, 10), (14, 3.2), 0.014, "steel_pale", "lip")
    b4.screen_plate(k, DECK, [(9.5, 29), (22, 24), (29, 27), (16, 35)], 0.05, "steel", name="deck")
    b4.screen_bar(k, [(0.0, 0.0, 0.106), (1.0, 0.0, 0.106), (0.0, 1.0, 0.106)], (9.5, 29), (22, 24), 0.012, "trim",
                  "deck_edge")
