"""A little litter: a bottle standing, a crushed can and a few scraps."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b6", os.path.join(_HERE, "_batch6.py"))
b6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b6)


def build(k):
    port.materials(k)
    b6.extra_materials(k)
    k.turned(0.56, 0.7, [(0.0, 0.0), (0.0, 0.035), (0.13, 0.035), (0.17, 0.016), (0.24, 0.013), (0.24, 0.0)],
             "navy", 20, "bottle")
    b6.rubbish(k, 0.48, 0.74, 0.82, 0.92, 0.0, 0.04, 8, 55, ("black", "navy", "trim", "sheet_dark"), (0.02, 0.04))
