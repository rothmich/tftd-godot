"""The solid hull at the cabin's north-east (map tile (5, 3)): the roof's flat on top turning down at its corner, and
on its south face the cabin's lining."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "hammer_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 5, 3)
