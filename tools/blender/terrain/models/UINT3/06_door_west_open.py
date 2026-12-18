"""The alien sub's inside door on the tile's west edge, open: its halves gone into the floor and the ceiling, only
the grey sill left, its teal lip and, wide open now, the dark-blue track the door runs in."""
import bmesh

WEST = True # the same on the north edge is 03_door_north_open.py


def box(k, a0, d0, u0, a1, d1, u1, mat, bevel=0.01, name="box"):
    return k.block(d0, a0, u0, d1, a1, u1, mat, bevel, name) if WEST else k.block(a0, d0, u0, a1, d1, u1, mat, bevel, name)


def build(k):
    k.material("sill", (107, 119, 119), 0.7, 0.4)
    k.material("sill_lip", (39, 207, 179), 0.4, 0.3, 0.1)
    k.material("track", (0, 40, 139), 0.4, 0.4)
    k.material("track_deep", (6, 30, 90), 0.3, 0.5)
    k.material("door_dark", (151, 103, 35), 0.65, 0.4)
    box(k, -0.03, 0.0, 0.0, 1.0, 0.13, 0.03, "sill", 0.01, "sill")
    box(k, -0.03, 0.0, 0.03, 1.0, 0.012, 0.05, "sill", 0.004, "rail_back")
    box(k, -0.03, 0.012, 0.03, 1.0, 0.095, 0.034, "track_deep", 0.0, "slot") # the slot the lower half sank into
    box(k, -0.03, 0.015, 0.034, 1.0, 0.092, 0.05, "track", 0.004, "track")
    box(k, -0.03, 0.095, 0.03, 1.0, 0.13, 0.052, "sill_lip", 0.004, "lip")
    for a in (0.1, 0.3, 0.5, 0.7, 0.9): # the rollers the door runs on
        box(k, a - 0.015, 0.035, 0.05, a + 0.015, 0.07, 0.056, "sill", 0.002, "roller")
    if WEST: # the teeth of the upper half's lower edge show under the ceiling
        for a0, a1 in ((0.0, 0.3), (0.38, 0.64)):
            box(k, a0, 0.03, 0.93, a1, 0.1, 1.0, "door_dark", 0.006, "door_tooth")
