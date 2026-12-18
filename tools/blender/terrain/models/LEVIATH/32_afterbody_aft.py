"""The Leviathan's afterbody at its after edge (map tile (4, 1)): the deck sloping down to the stern and rounded over, a
seam and the vent's slots across it."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 4, 1)
