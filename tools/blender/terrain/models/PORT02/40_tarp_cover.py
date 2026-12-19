"""A cyan tarpaulin thrown over a heap of goods on a low grey plinth that fills the tile: two humps under it, its
skirts draped down onto the plinth's edges."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)
import math


def build(k):
    port.materials(k)
    b4.extra_materials(k)
    k.block(0.01, 0.01, 0.0, 0.99, 0.99, 0.14, "steel", 0.008, "plinth")

    def h(e, s):
        edge = min(e, 1.0 - e, s, 1.0 - s) - 0.01
        pillow = b4.smooth(edge / 0.2)
        u = pillow * (0.5 + max(b4.bump(e, s, 0.38, 0.4, 0.3, 0.3, 0.14), b4.bump(e, s, 0.74, 0.26, 0.2, 0.2, 0.1)))
        u -= 0.06 * math.exp(-((e - s - 0.25) / 0.08) ** 2) * pillow # a fold down its middle
        u += 0.02 * math.sin(e * 23.0 + s * 9.0) * min(1.0, u * 4) # wrinkles
        return 0.155 + u
    b4.sheet(k, h, 0.01, 0.01, 0.99, 0.99, 36)
