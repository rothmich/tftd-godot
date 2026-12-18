"""The Leviathan's west side over the sponson's after end (map tile (2, 5)): the sponson's deck rising to the hull, the
end of its bay in the after face, the bay's lockers inside."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 2, 5)
