"""Dark dock concrete with the yellow lane lines turning: from the west into the south."""
import importlib.util, os

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_here, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_batch1", os.path.join(_here, "_batch1.py"))
b1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b1)

A, B, W, G = 0.375, 0.685, 0.11, 0.003  # the lane lines (e or s), their width, the hair between two that meet


def along_s(k, e, s0, s1):
    b1.stripe(k, port, (e, s0), (e, s1), W)


def along_e(k, s, e0, e1):
    b1.stripe(k, port, (e0, s), (e1, s), W)


def build(k):
    port.materials(k)
    b1.materials(k)
    b1.worn_seabed(k, port, 14)
    along_e(k, A, 0.0, B + W / 2)
    along_s(k, B, A + W / 2 + G, 1.0)
    along_e(k, B, 0.0, A + W / 2)
    along_s(k, A, B + W / 2 + G, 1.0)
