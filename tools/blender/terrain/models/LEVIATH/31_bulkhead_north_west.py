"""The Leviathan's bay's after wall, its west half (map tile (4, 2)): lockers two to a tile on its face, the afterbody's
deck behind sloping down to the stern."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 4, 2)
