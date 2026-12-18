"""The Leviathan's hull where its east side turns into the cut-off front corner (map tiles (7, 10) and (6, 11), the
same piece on both): the bulge of the corner stretch's rounded section reaching past the bay's tile, cream over the
top to deep blue under the belly. Cut from that stretch alone, run on past its ends, so it is alike in either tile."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 7, 10, side=hull.SE)
