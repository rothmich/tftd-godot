"""The gantry's east-west girders damaged (PORT01_28 hit): the same four girders, stretches of them
scorched dark blue."""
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
    b2.bay(k, "e", seed=28, burnt=[[(0.3, 0.75, 0.0)], [(0.0, 0.45, 0.0)], [(0.55, 1.0, 0.0)], [(0.2, 0.6, 0.0)]])
