"""The big yellow skip's south-east corner: its south and east walls meeting in a tall corner, each a triangle whose
foot climbs away from the corner (the skip's sloped end), a bright rolled rim along their tops, stiffeners up the
east wall."""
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
    U = 0.75
    # the south wall, its outer (south) face seen
    b4.skip_wall(k, (0.0, 0.7), (0.7, 0.7), (0.0, 1.0), lo=(0.66, 0.2), hi=(0.71, U))
    # the east wall, its outer (east) face seen, ribs on it
    b4.skip_wall(k, (0.7 + 0.003, 0.12), (0.7 + 0.003, 0.764), (1.0, 0.0), lo=(0.7, 0.2), hi=(U, U),
                 ribs=(0.35, 0.7), rib_side=1, rib_mat="yellow_bright")
