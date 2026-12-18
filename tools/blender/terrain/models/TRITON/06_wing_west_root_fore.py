"""The west wing's inner part, forward (map tile (1, 2)): its plated top, the yellow stripe, seams and rivets, its leading edge falling to the blue underbody."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "triton_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 1, 2)
