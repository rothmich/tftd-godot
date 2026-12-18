"""The alien sub's inside wall, its north side: a teal metal wall with a coping and a chamfered plinth, nearly
all its face a framed light panel glowing yellow, brightest in the middle, and at its corner end a post with lamps."""


def _wall(k, north):
    """Places in the wall's own terms: a along the wall from its corner end (the tile's north-west corner), d out from
    the tile's edge into the tile, u up. A west wall runs south (a = s, d = e), a north wall east (a = e, d = s)."""
    import bmesh

    def es(a, d):
        return (a, d) if north else (d, a)

    def box(a0, d0, u0, a1, d1, u1, mat, bevel=0.008, name="part"):
        e0, s0 = es(a0, d0)
        e1, s1 = es(a1, d1)
        return k.block(min(e0, e1), min(s0, s1), u0, max(e0, e1), max(s0, s1), u1, mat, bevel, name)

    def run(profile, a0, a1, mat, bevel=0.0, name="run"):
        """A cross-section of (d, u) points run along the wall from a0 to a1: a moulding, a plinth, a coping."""
        bm = bmesh.new()
        ends = [[bm.verts.new(k.to3(*es(a, d), u)) for d, u in profile] for a in (a0, a1)]
        bm.faces.new(ends[0])
        bm.faces.new(ends[1])
        n = len(profile)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ends[0][i], ends[0][j], ends[1][j], ends[1][i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return k._obj(name, bm, mat, bevel >= 0.01, bevel, 3)

    return box, run


T = 0.07 # the wall's face, out from the tile's edge


def _materials(k):
    k.material("wall", (38, 156, 182), 0.4, 0.42)
    k.material("wall_rib", (70, 220, 204), 0.4, 0.35)
    k.material("wall_seam", (10, 44, 128), 0.3, 0.45)
    k.material("light_orange", (250, 84, 0), 0.0, 0.4, 0.8)
    k.material("light_off", (14, 40, 120), 0.2, 0.3)


def _shell(k, box, run, plinth=True, bottom=0.0):
    """The wall: a teal slab with a coping along its top, a chamfered plinth at its foot, its far end trimmed, a dark
    seam where it meets the next wall at the corner."""
    _materials(k)
    box(0.0, 0.0, bottom, 1.0, T, 1.0, "wall", 0.006, "slab")
    run([(0.0, 0.94), (T + 0.018, 0.94), (T + 0.018, 0.975), (T, 1.0), (0.0, 1.0)], 0.0, 1.0, "wall_rib", 0.0, "coping")
    box(0.0, T, 0.905, 1.0, T + 0.006, 0.925, "wall_seam", 0.0, "coping_seam")
    if plinth:
        run([(0.0, 0.0), (0.21, 0.0), (0.21, 0.025), (T + 0.01, 0.11), (0.0, 0.11)], 0.0, 1.0, "wall_rib", 0.0, "plinth")
        box(0.0, T, 0.11, 1.0, T + 0.006, 0.125, "wall_seam", 0.0, "plinth_seam")
    box(0.965, 0.0, bottom, 1.0, T + 0.012, 0.94, "wall_rib", 0.006, "end_trim")
    box(0.0, T, bottom, 0.03, T + 0.004, 0.94, "wall_seam", 0.0, "corner_seam")


def _rib(box, a0, u0, a1, u1, name="rib"):
    """A raised trim line on the face (a horizontal or upright run), with a dark seam beside it."""
    if u1 - u0 < a1 - a0:
        u0, u1 = (u0 + u1) / 2 - 0.016, (u0 + u1) / 2 + 0.016
    else:
        a0, a1 = (a0 + a1) / 2 - 0.016, (a0 + a1) / 2 + 0.016
    box(a0, T - 0.005, u0, a1, T + 0.016, u1, "wall_rib", 0.006, name)


def _seam(box, a0, u0, a1, u1, name="seam"):
    box(a0, T - 0.005, u0, a1, T + 0.004, u1, "wall_seam", 0.0, name)


def _post(k, box, lights=True):
    """The corner post: a rib standing out from the wall at its corner end, a column of lamps down its face, orange
    lit and dark blue unlit by turns."""
    box(0.0, 0.0, 0.0, 0.07, 0.25, 0.94, "wall", 0.008, "post")
    box(0.07, 0.015, 0.04, 0.078, 0.045, 0.92, "wall_rib", 0.0, "post_trim")
    box(0.07, 0.21, 0.04, 0.078, 0.24, 0.92, "wall_rib", 0.0, "post_trim")
    if lights:
        for i in range(8):
            u = 0.12 + i * 0.1
            box(0.07, 0.085, u, 0.085, 0.165, u + 0.06, "light_orange" if i % 2 == 0 else "light_off", 0.004, "lamp")


def build(k):
    NORTH = True
    box, run = _wall(k, NORTH)
    _shell(k, box, run)
    _post(k, box)
    # the light panel: a broad frame, and in it a pane glowing yellow, brightest at its middle (nested plates, each
    # brighter and a little prouder than the one round it)
    for a0, u0, a1, u1 in ((0.08, 0.20, 0.92, 0.25), (0.08, 0.80, 0.92, 0.85), (0.08, 0.20, 0.12, 0.85), (0.88, 0.20, 0.92, 0.85)):
        _rib(box, a0, u0, a1, u1, "panel_frame")
    steps = ((150, 140, 96, 0.15), (186, 170, 90, 0.35), (214, 200, 70, 0.6), (236, 224, 50, 1.0), (255, 246, 20, 1.6))
    for i, (r, g, b, glow) in enumerate(steps):
        k.material("pane%d" % i, (r, g, b), 0.0, 0.35, glow)
        f = 1.0 - i * 0.19
        ha, hu = 0.38 * f, 0.275 * f
        box(0.5 - ha, T - 0.005, 0.525 - hu, 0.5 + ha, T + 0.006 + 0.003 * i, 0.525 + hu, "pane%d" % i, 0.0, "pane")
    _rib(box, 0.03, 0.12, 0.965, 0.135, "rib_low")
