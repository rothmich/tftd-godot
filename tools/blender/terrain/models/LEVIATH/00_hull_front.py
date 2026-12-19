"""The Leviathan's hull across its front (a north wall on map tiles (4..5, 11)): the fat rounded section bulging out
from the bay's line, cream over the shoulder to deep blue under the belly, a plain dark intake slot with a pale rim sunk
into its face, a pale frame at the tile line, and the bay's lockers inside."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 4, 11)
