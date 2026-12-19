"""A wrecked quay floor: blue rubble on the dark seabed, wooden planks thrown down on it, a pale steel girder lying
across it north to south."""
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
    b1.wrecked_quay(k, port, 73, 0.17, [(0.4, 0.26, 0.9, 0.39), (0.38, 0.43, 0.94, 0.56), (0.46, 0.59, 0.88, 0.7)])
