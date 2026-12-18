"""The Leviathan's roof plate over the bay's north-east corner (map tile (6, 3) of the level above): cut across the
tile, its south-west half."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 6, 3, 1, True)
