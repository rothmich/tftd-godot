"""The Triton's troop-bay partition in a north wall: a pale green-grey bulkhead the height of a level, its face in
two plates with a fine seam between, a shallow rubbing strip at waist height, rivets along the seams, a lighter
coping and a lighter end post where it meets the next wall."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _inside import Wall, materials, merge

T = 0.06


def build(k):
    materials(k)
    w = Wall(k, north=True)
    w.box(0.0, 0.0, 0.0, 0.96, T, 0.98, "bulk", 0.004, "slab")
    w.box(0.0, 0.0, 0.97, 1.0, T + 0.008, 1.0, "bulk_light", 0.003, "coping")
    w.box(0.955, 0.0, 0.0, 1.0, T + 0.01, 0.972, "bulk_light", 0.004, "end_post")
    w.box(0.0, T, 0.0, 0.955, T + 0.008, 0.05, "bulk_seam", 0.002, "foot")
    w.box(0.0, T, 0.50, 0.955, T + 0.004, 0.507, "bulk_seam", 0.0, "seam")
    w.box(0.47, T, 0.05, 0.477, T + 0.004, 0.97, "bulk_seam", 0.0, "seam_up")
    w.box(0.0, T, 0.40, 0.955, T + 0.01, 0.43, "bulk_light", 0.004, "rub_strip")
    for u in (0.12, 0.58, 0.92):
        w.rivets(0.0, 0.955, T, u, 8, 0.008, "bulk_light")
    merge(k)
