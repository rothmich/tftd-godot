"""The girders' junction box wrecked (PORT01_32 hit): the box crushed down and scorched dark
blue between the girders, the girders burnt in stretches."""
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
    b2.bay(k, "e", seed=32, burnt=[[(0.0, 0.6, 0.0)], [(0.0, 0.55, 0.0)], [(0.3, 1.0, 0.0)], [(0.5, 1.0, 0.0)]])
    b2.junction(k, 0.2, 0.3, 0.985, 0.985, 0.12, 0.38, wreck=True)
