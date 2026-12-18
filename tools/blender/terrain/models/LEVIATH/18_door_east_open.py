"""The Leviathan's entry door open (in place of LEVIATH_17): the leaf is gone, leaving the threshold across the hull's
foot, a deep blue sill with a pale tread along its top and a row of rivets, and the dark slot the leaf ran in."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "leviath_inside", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_inside.py"))
inside = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inside)


def build(k):
    inside.materials(k)
    k.block(0.0, 0.0, 0.0, 0.4, 1.0, 0.03, "sill", 0.004, "sill")
    k.block(0.004, 0.02, 0.03, 0.12, 0.98, 0.045, "sill_tread", 0.003, "tread")
    k.block(0.2, 0.02, 0.03, 0.24, 0.98, 0.034, "deck_hole", 0.0, "slot")
    for i in range(8):
        k.ball(0.32, (i + 0.5) / 8, 0.03, 0.007, "deck_rivet", 0.5, "rivet")
    inside.merge(k)
