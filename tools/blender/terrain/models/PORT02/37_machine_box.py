"""A white machine housing filling the tile, its top drawn in with chamfered edges and set with a grid of cyan
louvres."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)


def build(k):
    port.materials(k)
    a, b = 0.01, 0.99
    k.block(a, a, 0.0, b, b, 0.4, "steel_pale", 0.01, "body")
    k.block(a - 0.008, a - 0.008, 0.0, b + 0.008, b + 0.008, 0.035, "steel_dark", 0.006, "plinth")
    b4.frustum(k, a + 0.003, a + 0.003, b - 0.003, b - 0.003, 0.396, 0.47, 0.05, "steel_pale", 0.006, "lid")
    n, c0, c1 = 9, a + 0.08, b - 0.08
    cw = (c1 - c0) / n
    for i in range(n):
        for j in range(n):
            e0, s0 = c0 + i * cw + 0.006, c0 + j * cw + 0.006
            if (i + j) % 2 == 0:
                k.panel(e0, s0, e0 + cw - 0.012, s0 + cw - 0.012, 0.47, "trim", 0.006, "louvre")
            elif i % 2 == 0:
                k.panel(e0, s0, e0 + cw - 0.012, s0 + cw - 0.012, 0.47, "trim_light", 0.004, "louvre")
