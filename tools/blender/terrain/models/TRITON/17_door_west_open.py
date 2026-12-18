"""The Triton's inner bulkhead door in a west wall, open: the leaf has dropped into the deck, leaving only the
threshold, a navy sill with a pale tread on its top and a row of rivets."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _inside import Wall, materials, merge

T = 0.06


def build(k):
    materials(k)
    w = Wall(k, north=False)
    w.box(0.0, 0.0, 0.0, 1.0, T + 0.014, 0.045, "navy", 0.004, "sill")
    w.box(0.0, 0.0, 0.045, 1.0, T + 0.01, 0.065, "plate_pale", 0.003, "tread")
    w.box(0.0, T + 0.014, 0.0, 1.0, T + 0.02, 0.012, "seam", 0.0, "slot")
    w.rivets(0.0, 1.0, T + 0.014, 0.022, 8, 0.006, "plate_light")
    merge(k)
