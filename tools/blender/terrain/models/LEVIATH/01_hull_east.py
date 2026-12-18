"""The Leviathan's east side either side of the door (a west wall on map tiles (7, 6) and (7, 9)): the rounded hull
bulging out half a tile, a seam along its shoulder and its belly, and the bay's lockers on its inner face."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 7, 9)
