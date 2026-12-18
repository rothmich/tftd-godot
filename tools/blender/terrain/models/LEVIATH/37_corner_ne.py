"""The Leviathan's bay's north-east corner, cut across the tile (map tile (6, 3)): the lockers on the corner's face, the
hull and the wing's root behind."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 6, 3)
