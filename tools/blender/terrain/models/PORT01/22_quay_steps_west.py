"""Quay steps on a half block as PORT01_21, rising to the west."""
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
    port.quay_block(k, 0.5, faces="nsew", seed=22)
    b1.steps(k, port, 0.5, 0.125, 4, up="w", band_faces="s", seed=22)
