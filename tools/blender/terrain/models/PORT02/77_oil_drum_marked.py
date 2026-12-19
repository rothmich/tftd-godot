"""A rusty oil drum as PORT01_93 with a black mark daubed on it (an upright stroke crossed at its top) and black
oil spilt at its foot."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)


def build(k):
    port.materials(k)
    b4.rusty_drum(k, port, 0.42, 0.42, 0.39, 0.6, seed=77)
    b4.patch(k, 0.42, 0.42, 0.4, 35, 0.04, 0.58, 0.07, "black", 0.012, "mark")
    for a in (5, 20, 35, 50, 65):
        b4.patch(k, 0.42, 0.42, 0.4, a, 0.52, 0.58, 0.1, "black", 0.012, "mark")
    k.prism([(0.72, 0.45), (0.9, 0.42), (0.97, 0.6), (0.9, 0.78), (0.76, 0.74)], 0.0, 0.006, "black", 0.0, "spill")
