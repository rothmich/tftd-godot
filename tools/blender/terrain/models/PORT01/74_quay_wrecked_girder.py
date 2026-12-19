"""A wrecked quay floor as PORT01_73, the girder lying further east."""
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
    b1.wrecked_quay(k, port, 74, 0.47, [(0.04, 0.26, 0.37, 0.38), (0.05, 0.42, 0.36, 0.55), (0.06, 0.59, 0.37, 0.72),
                                        (0.62, 0.28, 0.93, 0.41), (0.64, 0.6, 0.94, 0.76)])
