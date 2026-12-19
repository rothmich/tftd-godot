"""A half block of the quay wall (a floor, not lifted: it stands from u = 0 to half a level): blue concrete, the pale
stone band round its foot, a coping lip, a joint across its top running on down its east face."""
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
    port.quay_block(k, 0.5, seed=3)
    b1.top_joint(k, port, 0.5, 0.5)
