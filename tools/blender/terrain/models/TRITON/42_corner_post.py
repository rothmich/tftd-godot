"""The Triton's corner post at a tile's north-west corner, where two bulkheads meet: a slim grey-blue upright the
height of a level, a navy foot, a pale cap and two rivets."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _inside import materials, merge


def build(k):
    materials(k)
    k.block(0.0, 0.0, 0.0, 0.045, 0.045, 0.965, "plate", 0.004, "post")
    k.block(0.0, 0.0, 0.0, 0.05, 0.05, 0.07, "navy", 0.003, "foot")
    k.block(0.0, 0.0, 0.96, 0.05, 0.05, 1.0, "plate_pale", 0.003, "cap")
    k.block(0.0, 0.0, 0.47, 0.05, 0.05, 0.5, "plate_light", 0.003, "band")
    for u in (0.25, 0.75):
        k.ball(0.045, 0.045, u, 0.008, "rivet", 1.0, "rivet")
    merge(k)
