"""A single blue tyre stood on its tread."""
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
    r = 0.39
    b4.tyre(k, 0.34, 0.46, r * 2.0 / 2.4 + 0.004, r, 0.16, 0.26, (0.22, 1.0, 0.0))
