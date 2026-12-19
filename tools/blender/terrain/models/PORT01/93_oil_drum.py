"""A rusty oil drum: rolled hoops, a rimmed lid with its bung, its sides mottled pink, brown and orange with rust."""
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
    b4.rusty_drum(k, port, 0.42, 0.42, 0.39, 0.6, seed=93)
