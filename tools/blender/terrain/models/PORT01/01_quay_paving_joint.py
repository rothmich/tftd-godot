"""The quay's paving as PORT01_00, its one joint across the tile east to west near the south edge."""
import importlib.util, os

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_here, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_batch1", os.path.join(_here, "_batch1.py"))
b1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b1)


def build(k):
    port.materials(k)
    b1.materials(k)
    port.paving(k, cuts_s=(0.92,))
