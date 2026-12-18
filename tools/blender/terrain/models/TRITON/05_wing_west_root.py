"""The west wing's inner part, middle (map tile (1, 3)): its plated top rising to the root, the yellow stripe down it, seams and rivets, the blue underbody below."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "triton_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 1, 3)
