"""A half block of the quay wall as PORT01_03, an object; its top's joint further south."""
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
    port.quay_block(k, 0.5, seed=4)
    b1.top_joint(k, port, 0.85, 0.5)
