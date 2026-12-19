"""A wooden packing crate half a level high: pale planks framing every edge, crossed laths on its south side with a
tin label, laths on the slant on its east side, its lid planked."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)


def build(k):
    port.materials(k)
    port.crate(k, 0.06, 0.06, 0.94, 0.94, 0.0, 0.47, label="s", slats=("lattice", "diagonal"), seed=45)
