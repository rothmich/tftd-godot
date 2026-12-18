"""The Leviathan's east wing at its blunt end (map tile (8, 4)): the deck rounded down to the deep blue end face, the
hatch's edge."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 8, 4)
