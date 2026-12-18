"""A roof plate with a fan (map tiles (4, 4..6) of the upper level): a square well with diagonal slats, a ring and a bladed hub."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "triton_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 4, 5, 1, "fan")
