"""The Leviathan's deck in the bay's north-east corner (map tile (6, 3)): the grating cut across the tile, its south-
west half."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_inside", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_inside.py"))
inside = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inside)


def build(k):
    inside.materials(k)
    inside.grating(k)
    inside.clip(k, "SW")
