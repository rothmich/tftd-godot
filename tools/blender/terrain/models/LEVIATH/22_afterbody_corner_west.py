"""The Leviathan's afterbody's cut-off north-west corner, its west part (map tile (1, 2)): the low deck rounded down to
the corner's face."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 1, 2)
