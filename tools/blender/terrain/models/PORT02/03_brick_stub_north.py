"""The north brick wall (PORT02_02) blown down to a ragged stub: high at its west end, low in the middle."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b5", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "_batch5.py"))
b5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b5)


def build(k):
    port.materials(k)
    top = b5.line([(0.0, 0.36), (0.18, 0.34), (0.3, 0.22), (0.45, 0.15), (0.65, 0.14), (0.8, 0.26), (1.0, 0.24)])
    port.brick_wall(k, "north", top=top, seed=2)
    b5.foot_rubble(k, "north", 103)
