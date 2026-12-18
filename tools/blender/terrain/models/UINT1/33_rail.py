"""The railing round the alien sub's stairwell, on a tile's west edge: a half-height teal wall of framed panels, each
with a dark recessed inset, under a rounded top rail; at its foot a sloped light-green kick plate, a grey lip where
it meets the deck, and an upright rib at its north end where it meets the corner post."""
import bmesh

SIDE = "w" # stands along the west edge; "n": along the north edge


def _box(k, d0, l0, d1, l1, u0, u1, mat, bevel=0.0, name="part"):
    """A box in the railing's terms: d out from the tile's edge into the tile, l along the edge (0..1)."""
    if SIDE == "w":
        return k.block(d0, l0, u0, d1, l1, u1, mat, bevel, name)
    return k.block(l0, d0, u0, l1, d1, u1, mat, bevel, name)


def _extrude(k, profile, l0, l1, mat, name):
    """A length of the railing of cross-section profile ((d, u) points) from l0 to l1 along the edge."""
    bm = bmesh.new()
    def at(d, l, u):
        return k.to3(d, l, u) if SIDE == "w" else k.to3(l, d, u)
    a = [bm.verts.new(at(d, l0, u)) for d, u in profile]
    b = [bm.verts.new(at(d, l1, u)) for d, u in profile]
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(len(profile)):
        j = (i + 1) % len(profile)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.008, 2)


def railing(k):
    k.material("rail_panel", (15, 127, 146), 0.45, 0.4)
    k.material("rail_inset", (9, 92, 143), 0.4, 0.45)
    k.material("rail_deep", (6, 75, 142), 0.35, 0.5)
    k.material("rail_light", (27, 183, 175), 0.45, 0.35)
    k.material("rail_bright", (43, 223, 179), 0.4, 0.3)
    k.material("rail_lip", (107, 119, 119), 0.7, 0.4)
    # The kick plate, sloping back from the deck to the panels, and the grey lip at its foot.
    _extrude(k, [(0.0, 0.0), (0.12, 0.0), (0.12, 0.014), (0.05, 0.18), (0.0, 0.18)], 0.0, 1.0, "rail_bright", "kick")
    _box(k, 0.105, 0.0, 0.145, 1.0, 0.0, 0.014, "rail_lip", 0.004, "lip")
    # The wall of panels: a frame, and in each bay a dark inset sunk into it.
    _box(k, 0.0, 0.0, 0.045, 1.0, 0.12, 0.45, "rail_panel", 0.0, "wall")
    for n in range(3):
        l0 = 0.1 + n * 0.3
        _box(k, 0.045, l0, 0.052, l0 + 0.26, 0.15, 0.42, "rail_light", 0.003, "frame")
        _box(k, 0.048, l0 + 0.025, 0.056, l0 + 0.235, 0.175, 0.395, "rail_inset", 0.0, "inset")
        _box(k, 0.052, l0 + 0.06, 0.06, l0 + 0.2, 0.25, 0.32, "rail_deep", 0.0, "vent")
        for m in range(3):
            u = 0.262 + m * 0.02
            _box(k, 0.058, l0 + 0.07, 0.062, l0 + 0.19, u, u + 0.008, "rail_panel", 0.0, "louvre")
    # The top rail, rounded, and the rib at the north end.
    _extrude(k, [(-0.0, 0.44), (0.06, 0.44), (0.07, 0.455), (0.06, 0.48), (0.0, 0.485)], 0.0, 1.0, "rail_light", "top_rail")
    _box(k, 0.0, 0.06, 0.065, 0.1, 0.0, 0.45, "rail_bright", 0.006, "end_rib")


def build(k):
    railing(k)
