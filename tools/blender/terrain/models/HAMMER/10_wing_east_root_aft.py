"""The east wing's root at its trailing edge (map tile (6, 5)): the shoulder falling from the cabin's crest, and under
its edge the ribbed vents."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "hammer_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 6, 5)
