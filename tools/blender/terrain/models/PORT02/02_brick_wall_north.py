"""A warehouse's rose brick wall on the tile's north edge: the west wall's twin (PORT02_00)."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)


def build(k):
    port.materials(k)
    port.brick_wall(k, "north", seed=2)
