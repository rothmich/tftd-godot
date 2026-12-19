"""An open steel stair's upper half: four pale treads rising toward the north from a little above half a
level to a full level, on posts under both ends of the lowest and the highest tread."""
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
    b2.stair(k, "n", 0.625, 1.0, legs=[(0.07, 0.83, 0.565), (0.93, 0.83, 0.565), (0.07, 0.1, 0.94), (0.93, 0.1, 0.94)])
