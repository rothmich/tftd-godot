"""The Triton's stub at a tile's north-east corner: the low end of a bulkhead's skirting, a small block of pale
plate on a navy foot with a teal band."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _inside import materials, merge


def build(k):
    materials(k)
    k.block(0.955, 0.0, 0.0, 1.0, 0.045, 0.08, "navy", 0.003, "foot")
    k.block(0.955, 0.0, 0.08, 1.0, 0.045, 0.16, "teal", 0.003, "band")
    k.block(0.955, 0.0, 0.16, 1.0, 0.045, 0.27, "bulk", 0.003, "stub")
    merge(k)
