"""The cabin's east side behind the wing (map tile (6, 7), a west wall): the hull's edge rolled over from the roof to
the deck, cream to blue; the lining inside."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "hammer_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 6, 7)
