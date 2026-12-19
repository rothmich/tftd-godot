"""The Triton's bulkhead in a west wall beside the door: grey-blue plate the height of a level, a long navy
viewing slot high in it in a raised pale surround, a stiffening rib across it at waist height and another lower
down, a plate seam, a few rivets, a navy kick strip along the deck and a pale coping along the top."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _inside import Wall, materials, merge

T = 0.06


def build(k):
    materials(k)
    w = Wall(k, north=False)
    w.box(0.003, 0.0, 0.0, 0.997, T, 0.98, "plate", 0.004, "slab")
    w.box(0.0, 0.0, 0.965, 1.0, T + 0.012, 1.0, "plate_pale", 0.004, "coping")
    w.box(0.0, 0.0, 0.0, 1.0, T + 0.014, 0.1, "navy", 0.004, "kick")
    w.box(0.0, T + 0.014, 0.1, 1.0, T + 0.018, 0.11, "plate_light", 0.0, "kick_lip")
    # the viewing slot
    w.box(0.06, T, 0.585, 0.80, T + 0.016, 0.755, "plate_light", 0.005, "slot_surround")
    w.box(0.09, T + 0.004, 0.61, 0.77, T + 0.018, 0.73, "navy", 0.0, "slot")
    w.box(0.11, T + 0.006, 0.63, 0.75, T + 0.02, 0.71, "navy_deep", 0.0, "slot_glass")
    # ribs across, with dark seams under them
    for u in (0.43, 0.27):
        w.box(0.0, T, u, 1.0, T + 0.012, u + 0.03, "plate_light", 0.004, "rib")
        w.box(0.0, T, u - 0.012, 1.0, T + 0.004, u, "seam", 0.0, "rib_seam")
    # one plate seam standing up, a sparse row of rivets along the upper rib
    w.box(0.5 - 0.004, T, 0.085, 0.5 + 0.004, T + 0.004, 0.965, "seam", 0.0, "seam")
    w.rivets(0.0, 1.0, T + 0.012, 0.445, 4, 0.008)
    merge(k)
