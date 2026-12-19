"""The west end of the cyan tarpaulin cover: a hump draped onto a low grey plinth along the tile's south edge, the
sheet carried on eastward over a ridge and falling to the plinth, its east edge open."""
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
    k.block(0.01, 0.86, 0.0, 0.99, 0.99, 0.14, "steel", 0.008, "plinth")

    def h(e, s):
        top = 0.62 * min(1.0, e * 2.5)
        s_r = 0.14 + 0.12 * (1 - e) # the ridge's line
        if s < s_r:
            ridge = top * math.exp(-((s - s_r) / 0.2) ** 2)
        else: # south of the ridge the sheet falls all the way to the plinth; its east edge hangs open
            ridge = (top - (top - 0.09) * min(1.0, (s - s_r) / (0.9 - s_r))) * b4.smooth((0.99 - s) / 0.12)
        edge = min(e, s, 1.0 - s) - 0.01
        pillow = b4.smooth(edge / 0.2) * math.exp(-max(0.0, e - 0.62) ** 2 / 0.02)
        u = max(pillow * (0.56 + b4.bump(e, s, 0.3, 0.4, 0.25, 0.3, 0.1)), ridge)
        u += 0.02 * math.sin(e * 21.0 - s * 7.0) * min(1.0, u * 4)
        return 0.155 + max(0.0, u)
    b4.sheet(k, h, 0.01, 0.01, 0.99, 0.99, 36)
