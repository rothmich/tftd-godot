"""The Leviathan's east wing at its blunt end, its front (map tile (8, 5)): the deck rounded down to the end face, the
bay's outer end with its second vane."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 8, 5)
