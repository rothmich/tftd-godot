"""The Triton's inner bulkhead door in a west wall, shut: a grey-blue bulkhead the height of a level, its doorway a
raised pale frame round a sunk leaf. The leaf is plated in two halves with a horizontal seam, stiffening ribs and a
recessed grip; rivets along the frame; a navy kick strip along the deck, a pale coping along the top. When it opens
the leaf drops into the deck (TRITON_17)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _inside import Wall, materials, merge

T = 0.06 # the bulkhead's face, out from the tile's edge


def bulkhead(k, w):
    """The wall's body: the slab, its coping, its kick strip."""
    w.box(0.003, 0.0, 0.0, 0.997, T, 0.98, "plate", 0.004, "slab")
    w.box(0.0, 0.0, 0.965, 1.0, T + 0.012, 1.0, "plate_pale", 0.004, "coping")
    w.box(0.0, 0.0, 0.0, 1.0, T + 0.014, 0.1, "navy", 0.004, "kick")
    w.box(0.0, T + 0.014, 0.1, 1.0, T + 0.018, 0.11, "plate_light", 0.0, "kick_lip")


def door(k, w):
    a0, a1, u0, u1 = 0.08, 0.95, 0.11, 0.92
    f = 0.05 # the frame's width
    for b in ((a0, u0, a0 + f, u1 - f), (a1 - f, u0, a1, u1 - f), (a0, u1 - f, a1, u1)): # the raised frame
        w.box(b[0], T, b[1], b[2], T + 0.02, b[3], "plate_light", 0.006, "frame")
    w.box(a0 + f, T - 0.012, u0, a1 - f, T + 0.002, u1 - f, "plate_dark", 0.004, "leaf")
    w.box(a0 + f, T + 0.002, 0.48, a1 - f, T + 0.006, 0.495, "seam", 0.0, "leaf_seam")
    for a in (0.32, 0.71): # upright stiffeners on the leaf
        w.box(a - 0.012, T + 0.002, u0 + 0.05, a + 0.012, T + 0.012, u1 - f - 0.05, "plate", 0.003, "rib")
    w.box(0.47, T + 0.002, 0.40, 0.56, T + 0.004, 0.46, "navy_deep", 0.0, "grip") # the sunk grip
    w.box(0.48, T + 0.004, 0.425, 0.55, T + 0.01, 0.435, "plate_pale", 0.002, "grip_bar")
    for a in (a0 + f / 2, a1 - f / 2):
        for i in range(6):
            w.rivet(a, T + 0.02, u0 + 0.06 + (u1 - u0 - 0.14) * i / 5, 0.009)
    w.rivets(a0 + f, a1 - f, T + 0.02, u1 - f / 2, 7, 0.009)


def build(k):
    materials(k)
    w = Wall(k, north=False)
    bulkhead(k, w)
    door(k, w)
    merge(k)
