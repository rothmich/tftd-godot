"""The Leviathan's troop-bay deck: a grating, an 8 x 8 checker of raised sea-green treads with open grille between, on a
grey-violet frame of bars over a dark well, seamed along the plate's north and west edges."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_inside", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_inside.py"))
inside = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inside)


def build(k):
    inside.materials(k)
    inside.grating(k)
    inside.merge(k)
