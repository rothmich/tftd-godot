"""Two wooden packing crates stacked a level high, as the crate PORT02_45: pale plank frames, crossed laths on
their south sides, laths on the slant on their east sides, a tin label on the lower one."""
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
    port.crate(k, 0.06, 0.06, 0.94, 0.94, 0.0, 0.49, label="s", slats=("lattice", "diagonal"), seed=43)
    port.crate(k, 0.06, 0.06, 0.94, 0.94, 0.502, 1.0, slats=("lattice", "diagonal"), seed=143)
