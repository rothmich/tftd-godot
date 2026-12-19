"""The big yellow skip's north-west corner: its west and north walls meeting, braced inside with diagonal stays, the
skip's floor between them."""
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
    b4.skip_floor(k, 0.064, 0.064, 1.0, 1.0, "se")
    b4.skip_wall(k, (0.0, 0.0), (0.0, 1.0), (1.0, 0.0), hi=(U, U), ribs=(0.45, 0.8), rib_side=1)
    b4.skip_wall(k, (0.064, 0.0), (1.0, 0.0), (0.0, 1.0), hi=(U - 0.004, U - 0.004), ribs=(0.5,), rib_side=1)
    # diagonal stays inside the north wall
    for a, b in (((0.12, U - 0.08), (0.48, 0.1)), ((0.55, U - 0.08), (0.92, 0.1))):
        k.bar((a[0], 0.085, a[1]), (b[0], 0.085, b[1]), 0.016, "yellow", 8, "stay")
    k.block(0.985, 0.0, 0.0, 1.004, 0.08, U - 0.03, "sheet", 0.004, "edging")
