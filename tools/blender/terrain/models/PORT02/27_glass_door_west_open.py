"""The west edge's glass door (PORT02_25) swung open: the open north door's twin (PORT02_26)."""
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
    W = b6.door_frame(k, "west", threshold=True)
    W.swing(b6.door_leaf(k, "west"), b6.LEAF[0], b6.T, 90.0)
