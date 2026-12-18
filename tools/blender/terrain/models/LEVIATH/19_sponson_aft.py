"""The Leviathan's low west sponson at its after end (map tile (1, 5)): its deck sloping down to the west, rounded over
at the edge, and the bay sunk into its after face with a grille in it."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 1, 5)
