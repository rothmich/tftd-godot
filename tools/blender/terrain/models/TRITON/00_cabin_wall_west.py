"""The Triton's west wall in front of the wing (map tiles (2, 6..8)): the hull's plate standing up to the roof, and inside it the cabin's lining, teal panels between pale ribs."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "triton_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 2, 7)
