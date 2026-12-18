"""The front of the raised block on the Triton's roof (map tile (4, 3) of the upper level): its chamfered top with the fan let into it, the yellow mark on its front, the dark port and vents on its east face."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "triton_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 4, 3, 1)
