"""The big yellow skip's west side: its west wall, stiffened on its inner face, and the floor of the skip filling the
tile, blue edging round its south and east."""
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
    U = b4.SKIP_U
    b4.skip_floor(k, 0.064, 0.0, 1.0, 1.0, "se")
    b4.skip_wall(k, (0.0, 0.0), (0.0, 1.0), (1.0, 0.0), hi=(U, U), ribs=(0.42, 0.75), rib_side=1)
