"""The west wing's leading edge at its root (map tile (1, 1)): the sliver of the wing reaching north of the tile line."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "triton_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 1, 1)
