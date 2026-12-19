"""A pale teal panel wall on the tile's north edge with a window opening through it, lined in dark teal, a pale sill."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b5", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "_batch5.py"))
b5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b5)


def build(k):
    port.materials(k)
    b5.teal_wall(k, "north", holes=[(0.28, 0.75, 0.3, 0.84)], seed=17)
