"""A roof plate of the Hammerhead (the upper level over the cabin, every tile alike): cream, a fine seam along its north
and west edges where the plates meet, an inspection panel's outline in its middle."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "hammer_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 4, 5, 1, True)
