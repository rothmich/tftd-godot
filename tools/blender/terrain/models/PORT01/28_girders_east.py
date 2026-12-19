"""A bay of the gantry's girders running east-west: a pair of box girders along the tile's north and south
sides at the top of the level and another pair lower down, cream rails on their tops round a dark groove, mint sides
with teal stiffeners and pale rivets; they run on into the next bays east and west."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec2 = importlib.util.spec_from_file_location("port_batch2", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "PORT01", "_batch2.py"))
b2 = importlib.util.module_from_spec(_spec2)
_spec2.loader.exec_module(b2)


def build(k):
    port.materials(k)
    b2.bay(k, "e", seed=28)
