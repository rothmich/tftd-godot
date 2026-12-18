"""The west wing's trailing edge on map tile (0, 4) (the game keeps it as that tile's north wall): its slice of
the whole hull (_hull.py), so it joins the rest of the wing without a seam."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "triton_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 0, 4)
