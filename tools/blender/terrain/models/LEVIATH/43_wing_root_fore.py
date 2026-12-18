"""The Leviathan's east wing at its root, its front (map tile (7, 5)): the wing's deck over the big bay sunk into its
after face, a triangular vane standing in it."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 7, 5)
