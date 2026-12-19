"""The east side of the cyan tarpaulin cover: the sheet carried high along the tile's north and west, sloping down
over a low grey plinth along its east edge, torn open in the south-west."""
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
    k.block(0.86, 0.01, 0.0, 0.99, 0.99, 0.14, "steel", 0.008, "plinth")

    def h(e, s):
        u = 0.5 * (1.0 - e) ** 0.7 * (1.0 - 0.3 * s) + 0.1 * math.exp(-((e - 0.6) / 0.2) ** 2)
        u += 0.02 * math.sin(e * 17.0 + s * 11.0)
        tear = 0.62 - 0.25 * e + 0.05 * math.sin(e * 25.0)
        if s > tear and e < 0.7:
            return None
        return 0.155 + max(0.0, u)
    b4.sheet(k, h, 0.02, 0.02, 0.98, 0.98, 32)
