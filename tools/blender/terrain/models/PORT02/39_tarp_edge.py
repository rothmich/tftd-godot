"""What is left of the cyan tarpaulin cover along the tile's west and north edges: a low grey plinth along both,
the torn sheet sagging over them, the middle open."""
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
    k.block(0.01, 0.01, 0.0, 0.14, 0.99, 0.14, "steel", 0.008, "plinth")
    k.block(0.144, 0.01, 0.0, 0.99, 0.14, 0.137, "steel", 0.008, "plinth")

    def h(e, s):
        # the sheet piled high over the plinths where it comes in from the cover to the west and the north, highest at
        # the far ends (the south-west and north-east corners), sagging at the north-west corner between them
        hw = 0.13 + 0.36 * s ** 0.9 # above the plinth's top, along the west plinth
        hn = 0.13 + 0.26 * e ** 1.4 # along the north plinth
        ww = 0.17 + 0.04 * math.sin(s * 9.0) # how far in the torn edge reaches
        wn = 0.17 + 0.04 * math.sin(e * 11.0)
        uw = hw * (1.0 - b4.smooth(e / ww)) if e < ww else -1.0
        un = hn * (1.0 - b4.smooth(s / wn)) if s < wn else -1.0
        u = max(uw, un)
        if u < 0.0:
            return None
        return 0.155 + u + 0.018 * math.sin(e * 19.0 + s * 13.0) * min(1.0, u * 5)
    b4.sheet(k, h, 0.02, 0.02, 0.98, 0.98, 32)
