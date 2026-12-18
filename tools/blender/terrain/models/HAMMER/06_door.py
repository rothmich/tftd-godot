"""The Hammerhead's door (map tile (4, 8), a north wall that opens): the middle pod, its hatch outlined by seams round
its bulge, a grip in it. When it opens the pod is gone and only its sill is left (HAMMER_07)."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "hammer_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 4, 8)
