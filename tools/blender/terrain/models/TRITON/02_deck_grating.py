"""The Triton's troop-bay deck: a fine non-slip grating, as the game paints it a dark violet-navy weave. A 16 x 16
grid of voxel-sized cells over a violet deck: on every other cell a small teal fleck (a tread's top catching the
light), and in each 2 x 2 block one cell an open hole, darker, for the bilge below. Flat and barely shaded, low in
contrast; a seam along the plate's north and west edges where the deck plates meet."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _inside import merge


def build(k):
    # the game's grating: violet 10..11 with the subs' teal 9 in small flecks
    k.paint("deck", "violet", 10, walk=0.5, foot=0)
    k.paint("deck_hole", "violet", 11, walk=0.5, foot=0)
    k.paint("fleck", "sub", 9, walk=0.5, foot=0)
    k.paint("seam", "violet", 11, walk=0.5, foot=0)
    k.block(0.0, 0.0, -0.04, 1.0, 1.0, 0.0, "deck", 0.004, name="plate")
    for e0, s0, e1, s1 in ((0, 0, 1, 0.008), (0, 0, 0.008, 1)): # seams where the plates meet
        k.panel(e0, s0, e1, s1, 0.0, "seam", 0.002)
    n = 16
    c = 1.0 / n
    for i in range(n):
        for j in range(n):
            e0, s0 = i * c, j * c
            if (i + j) % 2 == 0: # a fleck of teal, smaller than its cell
                g = c * 0.2
                k.panel(e0 + g, s0 + g, e0 + c - g, s0 + c - g, 0.0, "fleck", 0.0015, "fleck")
            elif i % 2 == 1: # an open hole
                g = c * 0.08
                k.panel(e0 + g, s0 + g, e0 + c - g, s0 + c - g, 0.0, "deck_hole", 0.001, "hole")
    merge(k)
