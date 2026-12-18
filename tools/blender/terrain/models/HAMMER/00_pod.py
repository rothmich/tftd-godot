"""A pod across the Hammerhead's south end (map tiles (3, 8) and (5, 8), a north wall): a rounded blue lobe, pinched
where it meets the next, a vent slit along its bulge; the cabin's lining on its inner face."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "hammer_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 3, 8)
