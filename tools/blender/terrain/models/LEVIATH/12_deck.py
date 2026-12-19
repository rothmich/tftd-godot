"""The Leviathan's troop-bay deck: a dark, fine grating, a cell to the original pictures' pixel: a grey-violet plate,
its holes a step darker, small sea-green and paler violet flecks between them."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_inside", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_inside.py"))
inside = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inside)


def build(k):
    inside.materials(k)
    inside.grating(k)
    inside.merge(k)
