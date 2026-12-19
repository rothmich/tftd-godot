"""A block of the quay wall a level high: blue concrete in two courses, a band of pale rough stones round the foot of
each, a dark joint between them, and a lighter coping lip round its top."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)


def build(k):
    port.materials(k)
    port.quay_block(k, 1.0, seed=6)
