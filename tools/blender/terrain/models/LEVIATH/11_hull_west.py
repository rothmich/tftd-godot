"""The Leviathan's west side (map tiles (2, 6..9)): the rounded hull bulging out half a tile, seamed and riveted, and
the bay's lining inside - lockers two to a tile with slot lights, a pale rail over a riveted kick panel, a dark band
under the coping."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 2, 7)
