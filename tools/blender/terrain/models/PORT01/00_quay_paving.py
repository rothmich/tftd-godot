"""The quay's paving: blue concrete slabs, a sunk joint across the tile east to west a little south of its middle, the
slabs' north and west arrises catching the light."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)


def build(k):
    port.materials(k)
    port.paving(k, cuts_s=(0.55,))
