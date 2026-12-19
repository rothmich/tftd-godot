"""The dock floor destroyed: the dark seabed under, broken concrete lying flat across it."""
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
    port.slab(k, "quay_abyss", top=-0.008)
    b1.gravel(k, port, 19, ("quay_abyss", "quay_deep", "quay_dark", "quay_abyss", "quay_joint"), n=200, top=-0.002)
    port.rubble(k, 0.1, 0.1, 0.9, 0.9, 0.05, ("quay_deep", "quay_dark", "quay_joint", "quay"), n=16, seed=19,
                size=(0.025, 0.05))
