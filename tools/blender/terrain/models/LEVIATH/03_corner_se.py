"""The Leviathan's south-east corner, cut across the tile (map tile (6, 10)): the hull's rounded face looking south-east
with its running light (a soft pale streak low on the bulge), the lockers inside."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 6, 10)
