"""The north teal wall (PORT02_13) broken down: the stump of its column and jagged lengths of boards, pale where broken."""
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
    top = b5.line([(0.0, 0.3), (0.07, 0.34), (0.12, 0.27), (0.18, 0.3), (0.3, 0.12), (0.42, 0.05), (0.55, 0.08),
                   (0.7, 0.18), (0.82, 0.28), (0.92, 0.34), (1.0, 0.3)])
    b5.teal_wall(k, "north", top=top, seed=13)
