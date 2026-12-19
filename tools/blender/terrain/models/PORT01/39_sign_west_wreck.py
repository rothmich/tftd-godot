"""The west signboard (PORT01_38) shot up: holed, scorched mauve, its south end broken off and lying below."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b3_p1", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "_batch3.py"))
b3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b3)


def build(k):
    b3.materials(k)
    b3.signboard(k, "west", "sign_orange", 0.27, 0.57, wreck=True, seed=39)
