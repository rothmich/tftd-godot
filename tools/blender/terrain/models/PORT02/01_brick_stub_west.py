"""The west brick wall (PORT02_00) blown down to a ragged stub, highest at its north end, a few bricks fallen."""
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
    top = b5.line([(0.0, 0.36), (0.16, 0.34), (0.28, 0.22), (0.45, 0.16), (0.7, 0.15), (0.88, 0.25), (1.0, 0.22)])
    port.brick_wall(k, "west", top=top, seed=0)
    b5.foot_rubble(k, "west", 101)
