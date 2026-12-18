"""The Triton's rear wall (map tiles (3..5, 1)): the hull's plate across the cabin's back, up to the roof, lined inside with teal panels between pale ribs."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "triton_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 4, 1)
