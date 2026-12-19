"""The west teal wall (PORT02_15) broken down: its column standing to a third of a level, the boards low and jagged."""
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
    top = b5.line([(0.0, 0.42), (0.1, 0.45), (0.2, 0.41), (0.25, 0.25), (0.35, 0.18), (0.5, 0.12), (0.62, 0.15),
                   (0.75, 0.22), (0.86, 0.3), (1.0, 0.27)])
    b5.teal_wall(k, "west", top=top, seed=15)
