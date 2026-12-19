"""The big yellow skip's south-west end: the top of its west wall, standing on a sloped plate that falls from the
wall's foot to the tile's east edge (the skip's chute), the plate's free edge cut on the slant toward the south-west,
a blue edge along its north side."""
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
    foot = 0.25

    def u(e): # the plate's top
        return foot * (1.0 - e) + 0.02
    b4.skip_wall(k, (0.0, 0.0), (0.0, 0.92), (1.0, 0.0), lo=(foot, foot), hi=(U, U), ribs=(0.35,), rib_side=1)
    outline = [(0.0, 0.0), (1.0, 0.0), (1.0, 0.16), (0.68, 0.44), (0.0, 0.92)]
    pts = []
    for e, s in outline:
        pts += [(e, s, u(e)), (e, s, u(e) - 0.035)]
    b4.hull(k, pts, "yellow_dirty", 0.004, "chute")
    b4.hull(k, [(0.06, -0.012, u(0.06) + 0.012), (1.0, -0.012, u(1.0) + 0.012), (0.06, 0.02, u(0.06) + 0.012),
                (1.0, 0.02, u(1.0) + 0.012), (0.06, -0.012, u(0.06) - 0.045), (1.0, -0.012, u(1.0) - 0.045),
                (0.06, 0.02, u(0.06) - 0.045), (1.0, 0.02, u(1.0) - 0.045)], "sheet", 0.004, "edging")
    # the slanted free edge's rolled lip
    k.bar((0.0, 0.92, u(0.0) + 0.005), (0.68, 0.44, u(0.68) + 0.005), 0.012, "yellow_bright", 8, "lip")
    k.bar((0.68, 0.44, u(0.68) + 0.005), (1.0, 0.16, u(1.0) + 0.005), 0.012, "yellow_bright", 8, "lip")
