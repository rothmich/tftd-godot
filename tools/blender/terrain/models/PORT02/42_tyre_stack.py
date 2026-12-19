"""A heap of blue tyres: four lying in a stack, three more stood on their treads leaning against its foot."""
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
    b4.extra_materials(k)
    w = 0.22 # a lying tyre's height in tiles (the world's)
    for i in range(4):
        u = (w / 2 + i * (w + 0.004)) * 2.0 / 2.4 + 0.05
        b4.tyre(k, 0.5 + 0.015 * (i % 2), 0.34 - 0.01 * i, u, 0.42, 0.2, w, (0.0, 0.0, 1.0))
    k.block(0.3, 0.16, 0.0, 0.7, 0.52, 0.05, "tyre_dark", 0.01, "foot") # the lowest tyre's sunk under the rest
    r = 0.33 # the stood tyres
    b4.tyre(k, 0.1, 0.8, r * 2.0 / 2.4 + 0.004, r, 0.13, 0.24, (1.0, 0.3, 0.0))
    b4.tyre(k, 0.66, 0.84, r * 2.0 / 2.4 + 0.004, r, 0.13, 0.24, (0.25, 1.0, 0.0))
    b4.tyre(k, 0.93, 0.42, r * 2.0 / 2.4 + 0.004, r, 0.13, 0.24, (1.0, 0.3, 0.0))
