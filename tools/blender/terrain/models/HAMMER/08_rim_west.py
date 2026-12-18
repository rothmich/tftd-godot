"""The cabin's west side behind the wing (map tiles (2, 6) and (2, 7)): the hull's edge rolled over from the roof to
the deck, and inside it the lining, lockers either side of a pillar."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "hammer_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 2, 7)
