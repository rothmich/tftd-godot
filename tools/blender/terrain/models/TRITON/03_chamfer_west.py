"""The Triton's west side over the wing (map tiles (2, 2..5)): the hull's steep chamfer from the roof's edge down to the wing's root, a porthole and a riveted seam to each tile, and the cabin's lining inside."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "triton_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 2, 3)
