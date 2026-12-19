"""A heap of rubble lying on the floor: broken concrete and steel scraps, a paler heap than PORT02_56."""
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
    b2.heap(k, seed=57, mats=("quay_dark", "steel_mid", "quay", "rust_dark", "steel_dark", "quay_deep"), base="steel_deep")
