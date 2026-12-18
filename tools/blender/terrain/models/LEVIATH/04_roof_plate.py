"""A plain roof plate of the Leviathan (the level above the bay): pale cream, seamed along its north and west edges, a
row of rivets inside each seam."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 4, 5, 1, True)
