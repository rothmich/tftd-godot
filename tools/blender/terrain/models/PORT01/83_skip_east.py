"""The big yellow skip's east side: its east wall standing down the middle of the tile, its outer face stiffened with
upright ribs, the skip's floor inside it to the west with its blue edging."""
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
    U = b4.SKIP_U - 0.06
    b4.skip_floor(k, 0.0, 0.0, 0.5, 1.0, "s")
    b4.skip_wall(k, (0.5, 0.0), (0.5, 1.0), (1.0, 0.0), hi=(U, U), ribs=(0.2, 0.55, 0.9), rib_side=1)
    k.block(0.49, 0.985, 0.0, 0.575, 1.004, U - 0.03, "sheet", 0.004, "edging")
