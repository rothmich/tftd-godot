"""The Triton's troop-bay deck: a non-slip grating in an 8 x 8 checker. Every other square is a raised teal tread
plate, its edges chamfered and its face cross-scored; between them the grey-violet deck, and in each 2 x 2 block one
of its squares is an open grille (dark, with slots) for the bilge below. Seams along the plate's north and west edges
where the deck plates meet, a stud at two of each tread's corners."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _inside import merge


def build(k):
    k.material("deck", (120, 106, 134), 0.4, 0.5)
    k.material("deck_hole", (72, 80, 126), 0.3, 0.6)
    k.material("deck_slot", (40, 48, 98), 0.2, 0.7)
    k.material("tread", (90, 182, 188), 0.45, 0.42)
    k.material("tread_score", (52, 122, 140), 0.4, 0.5)
    k.material("deck_rivet", (150, 176, 190), 0.7, 0.3)
    k.material("seam", (24, 30, 60), 0.3, 0.6)
    k.block(0.0, 0.0, -0.04, 1.0, 1.0, 0.0, "deck", 0.004, name="plate")
    for e0, s0, e1, s1 in ((0, 0, 1, 0.008), (0, 0, 0.008, 1)): # seams where the plates meet
        k.panel(e0, s0, e1, s1, 0.0, "seam", 0.002)
    n = 8
    c = 1.0 / n
    g = 0.006 # the gap round each square
    for i in range(n):
        for j in range(n):
            e0, s0 = i * c, j * c
            if (i + j) % 2 == 0: # a raised tread plate
                k.block(e0 + g, s0 + g, 0.0, e0 + c - g, s0 + c - g, 0.012, "tread", 0.0, "tread")
                for t in (0.35, 0.65): # cross-scoring
                    k.panel(e0 + g * 3, s0 + c * t - 0.003, e0 + c - g * 3, s0 + c * t + 0.003, 0.012, "tread_score",
                            0.0015)
                k.panel(e0 + g * 2.5, s0 + g * 2.5, e0 + g * 4.5, s0 + g * 4.5, 0.012, "deck_rivet", 0.003)
                k.panel(e0 + c - g * 4.5, s0 + c - g * 4.5, e0 + c - g * 2.5, s0 + c - g * 2.5, 0.012, "deck_rivet", 0.003)
            elif i % 2 == 1: # an open grille
                k.panel(e0 + g, s0 + g, e0 + c - g, s0 + c - g, 0.0, "deck_hole", 0.0015)
                for t in range(3):
                    a = s0 + g * 2 + (c - g * 4) * (t + 0.5) / 3
                    k.panel(e0 + g * 2, a - 0.006, e0 + c - g * 2, a + 0.006, 0.0015, "deck_slot", 0.0015)
    merge(k)
