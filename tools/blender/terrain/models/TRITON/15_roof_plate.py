"""A plain roof plate of the Triton (the upper level over the cabin): pale grey-blue, seamed along its north and west edges, a row of rivets inside each seam."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "triton_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 4, 7, 1, True)
