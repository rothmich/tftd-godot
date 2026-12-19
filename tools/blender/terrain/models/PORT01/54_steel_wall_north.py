"""A ribbed steel wall on the tile's north edge (PORT01_52's twin)."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b3_p1", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "_batch3.py"))
b3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b3)


def build(k):
    b3.materials(k)
    port.panel_wall(k, "north")
    b3.ridges(k, "north", (0.1375, 0.375, 0.625, 0.8625), 0.0, port.WALL_T, 0.056, 0.95, w=0.16)
    b3.studs(k, "north", (0.25, 0.5, 0.75, 0.025, 0.975), 52)
