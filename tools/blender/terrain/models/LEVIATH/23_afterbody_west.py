"""The Leviathan's afterbody beside the bay's north-west corner (map tile (2, 2)): the decks of the sponson and the
afterbody meeting, rising to the hull."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 2, 2)
