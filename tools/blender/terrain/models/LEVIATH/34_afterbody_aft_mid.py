"""The Leviathan's afterbody at its after edge (map tile (5, 1)): the deck sloping to the stern, the vent's slots, a
seam down it."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 5, 1)
