"""The west wing's tip (map tile (0, 4)): cream, a seam across it."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "hammer_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 0, 4)
