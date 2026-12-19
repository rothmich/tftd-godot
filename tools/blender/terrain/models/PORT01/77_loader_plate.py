"""The big grey loader: a great slanted plate falling from high across the tile's north to the ground in the
south-west, a cyan wheel housed under its lower edge."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)

PLATE = [(-0.1, 0.23, 0.8), (1.0, 0.2, 0.8), (0.05, 0.95, 0.05)]


def build(k):
    port.materials(k)
    b4.screen_plate(k, PLATE, [(6, 10), (10, 6), (13, 7), (30, 15), (28, 18), (21, 22), (12, 24.5), (7, 28.5), (5, 32),
                               (0, 31), (0, 22)], 0.04, "steel", name="plate")
    b4.screen_bar(k, PLATE, (6.5, 9.6), (10.2, 6.3), 0.014, "steel_pale", "lip")
    b4.screen_bar(k, PLATE, (10.2, 6.3), (29.5, 15), 0.014, "steel_pale", "lip")
    b4.screen_bar(k, PLATE, (0.5, 30.5), (5.5, 31.5), 0.012, "trim", "foot")
    b4.ring(k, 0.5, 0.42, 0.2, 0.2, 0.08, 0.1, (1.0, 0.35, 0.0), "trim", name="wheel")
    k.column(0.5, 0.42, 0.08, 0.15, 0.25, "navy", 16, 0.004, "hub")
    b4.ring(k, 0.5, 0.42, 0.2, 0.08, 0.06, 0.13, (1.0, 0.35, 0.0), "navy", name="hub")
