"""The Leviathan's entry door in its east side, shut (a west wall on map tiles (7, 7) and (7, 8)): a leaf outlined in
the rounded hull from the shoulder to the belly, a pale hinge housing along its top, ribs and a sunk grip; inside, a
framed leaf in the lining. When it opens the leaf is gone (LEVIATH_18)."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.piece(k, 7, 7, doors=(7, 8))
