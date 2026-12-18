"""The alien sub's inside door, on the tile's west edge, shut: a thick bronze door in two halves that meet on a
jagged, interlocking seam (they part up and down to open), framed by darker ribs and rivets, standing on a grey sill
with a teal lip and the dark-blue track it runs in."""
import bmesh

WEST = True # the same door on the north edge is 02_door_north.py


def slab(k, pts, d0, d1, mat, bevel=0.0, name="slab"):
    """An outline in the wall's plane (along, up) made thick from d0 to d1 across the wall."""
    def p(a, u, d):
        return k.to3(d, a, u) if WEST else k.to3(a, d, u)
    bm = bmesh.new()
    f0 = [bm.verts.new(p(a, u, d0)) for a, u in pts]
    f1 = [bm.verts.new(p(a, u, d1)) for a, u in pts]
    bm.faces.new(f0)
    bm.faces.new(f1)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((f0[i], f0[j], f1[j], f1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, bevel >= 0.01, bevel, 3)


def box(k, a0, d0, u0, a1, d1, u1, mat, bevel=0.01, name="box"):
    return k.block(d0, a0, u0, d1, a1, u1, mat, bevel, name) if WEST else k.block(a0, d0, u0, a1, d1, u1, mat, bevel, name)


def ball(k, a, d, u, r, mat):
    return k.ball(d, a, u, r, mat, 1.0) if WEST else k.ball(a, d, u, r, mat, 1.0)


def materials(k):
    k.material("door", (207, 131, 0), 0.7, 0.35)
    k.material("door_light", (255, 175, 11), 0.7, 0.3)
    k.material("door_dark", (151, 103, 35), 0.65, 0.4)
    k.material("door_core", (70, 46, 30), 0.5, 0.5)
    k.material("sill", (107, 119, 119), 0.7, 0.4)
    k.material("sill_lip", (39, 207, 179), 0.4, 0.3, 0.1)
    k.material("track", (0, 40, 139), 0.4, 0.4)


def sill(k):
    box(k, -0.03, 0.0, 0.0, 1.0, 0.13, 0.045, "sill", 0.01, "sill")
    box(k, -0.03, 0.0, 0.045, 1.0, 0.035, 0.05, "track", 0.0, "track")
    box(k, -0.03, 0.085, 0.045, 1.0, 0.13, 0.055, "sill_lip", 0.004, "lip")


# The seam: blocky interlocking teeth, climbing from the door's west (north) end to its other end.
SEAM = [(0.0, 0.42), (0.12, 0.42), (0.12, 0.50), (0.22, 0.50), (0.22, 0.40), (0.32, 0.40), (0.32, 0.56),
        (0.42, 0.56), (0.42, 0.47), (0.55, 0.47), (0.55, 0.63), (0.66, 0.63), (0.66, 0.55), (0.78, 0.55),
        (0.78, 0.66), (0.88, 0.66), (0.88, 0.60), (1.0, 0.60)]


def door(k):
    lo, hi, d0, d1, g = 0.055, 0.98, 0.02, 0.115, 0.012
    lower = [(0.0, lo), (1.0, lo)] + [(a, u - g) for a, u in reversed(SEAM)]
    upper = [(a, u + g) for a, u in SEAM] + [(1.0, hi), (0.0, hi)]
    slab(k, lower, d0, d1, "door", 0.012, "door_lower")
    slab(k, upper, d0, d1, "door", 0.012, "door_upper")
    box(k, 0.01, 0.05, lo, 0.99, 0.085, hi - 0.01, "door_core", 0.0, "core") # seen through the seam
    for d, d2 in ((d1, d1 + 0.012), (d0 - 0.012, d0)): # both faces: ribs, a lit top band, rivets
        for a in (0.035, 0.965):
            box(k, a - 0.025, d, lo + 0.02, a + 0.025, d2, hi - 0.03, "door_dark", 0.006, "rib")
        box(k, 0.0, d, hi - 0.06, 1.0, d2, hi - 0.015, "door_light", 0.006, "band")
        box(k, 0.0, d, lo + 0.005, 1.0, d2, lo + 0.04, "door_dark", 0.006, "foot")
        dm = d2 if d2 > d1 else d - 0.0
        for a in (0.15, 0.38, 0.62, 0.85):
            ball(k, a, dm, hi - 0.1, 0.01, "door_light")
            ball(k, a, dm, lo + 0.1, 0.01, "door_light")
    box(k, -0.03, 0.0, hi - 0.005, 1.0, 0.13, hi + 0.015, "door_light", 0.008, "cap") # the lit top edge


def build(k):
    materials(k)
    sill(k)
    door(k)
