"""The Leviathan's low west sponson at its north end (map tile (1, 3)), where its deck turns round the cut-off corner of
the afterbody."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 1, 3)
