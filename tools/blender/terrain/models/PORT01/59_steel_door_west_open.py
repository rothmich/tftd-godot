"""The west steel door (PORT01_56) open: its leaf swung into the tile, flat along the north edge. (The game files it as a
north wall; its frame is the west door's.)"""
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
    b3.steel_door(k, "west", 90)
