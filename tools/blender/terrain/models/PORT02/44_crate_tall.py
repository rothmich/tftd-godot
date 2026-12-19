"""A tall wooden packing crate most of a level high, as the crate PORT02_45, a long tin label strapped
across its south side on the slant."""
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
    e0, s0, e1, s1 = 0.14, 0.24, 0.88, 0.88
    port.crate(k, e0, s0, e1, s1, 0.0, 0.86, slats=("lattice", "diagonal"), seed=44)
    # the label: a strip from low on the west to high on the east, standing off the laths
    a, b, w = (0.3, 0.14), (0.6, 0.6), 0.032
    q = [(a[0] - w, a[1] + w), (b[0] - w, b[1] + w), (b[0] + w, b[1] - w), (a[0] + w, a[1] - w)]
    b6.hexa(k, [(e, s1 + 0.004, u) for e, u in q] + [(e, s1 + 0.016, u) for e, u in q], "label", 0.004, "label")
