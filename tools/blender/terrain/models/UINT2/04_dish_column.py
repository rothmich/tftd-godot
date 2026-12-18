"""An alien sub's dish column: a teal drum ringed with yellow lamps, its top necking in and flaring out into a wide
dark-blue bowl; a teal mast rises from the bowl's middle and a glowing cyan orb hangs in it."""
import math

import bmesh
from mathutils import Vector


def _hoop(k, e, s, u, big, small, mat, name="hoop", n=48, m=12):
    """A ring lying flat round the upright line at (e, s), height u: big its radius, small its tube's, in tiles."""
    bm = bmesh.new()
    c = k.to3(e, s, u)
    rings = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rings.append([bm.verts.new(c + Vector(((big + small * math.cos(2 * math.pi * j / m)) * 2.0 * math.cos(a),
                                                (big + small * math.cos(2 * math.pi * j / m)) * 2.0 * math.sin(a),
                                                small * 2.4 * math.sin(2 * math.pi * j / m)))) for j in range(m)])
    for i in range(n):
        ra, rb = rings[i], rings[(i + 1) % n]
        for j in range(m):
            bm.faces.new((ra[j], ra[(j + 1) % m], rb[(j + 1) % m], rb[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0)


def build(k):
    k.material("teal", (44, 216, 184), 0.35, 0.3)
    k.material("teal_dark", (16, 130, 148), 0.5, 0.38)
    k.material("sub_blue", (2, 84, 150), 0.5, 0.3)
    k.material("bowl_in", (4, 60, 130), 0.4, 0.35)
    k.material("lamp_yellow", (240, 230, 60), 0.1, 0.4, 1.0)
    k.material("orb", (60, 240, 255), 0.0, 0.2, 3.0)
    c = 0.5
    k.turned(c, c, [(0.0, 0.42), (0.03, 0.42), (0.035, 0.4), (0.035, 0.0)], "teal_dark", 48, name="foot")
    k.turned(c, c, [(0.03, 0.39), (0.30, 0.39), (0.34, 0.40), (0.38, 0.40), (0.40, 0.37), (0.40, 0.0)], "teal", 48,
             name="drum")
    for u in (0.12, 0.22): # the drum's seams
        k.turned(c, c, [(u, 0.395), (u + 0.012, 0.395), (u + 0.012, 0.0)], "teal_dark", 48, name="seam")
    for i in range(16): # the lamps round its rim
        a = math.radians(i * 22.5)
        k.block(c + 0.40 * math.cos(a) - 0.02, c + 0.40 * math.sin(a) - 0.02, 0.34, c + 0.40 * math.cos(a) + 0.02,
                c + 0.40 * math.sin(a) + 0.02, 0.38, "lamp_yellow", 0.005, name="lamp")
    k.turned(c, c, [(0.38, 0.39), (0.40, 0.47), (0.45, 0.47), (0.47, 0.44), (0.47, 0.0)], "teal", 48, name="flange")
    # The bowl, a shell: up its outside to the lip, then down its inside to the floor of the bowl.
    k.turned(c, c, [(0.46, 0.0), (0.46, 0.40), (0.52, 0.44), (0.66, 0.455), (0.78, 0.45), (0.80, 0.445), (0.795, 0.42),
                    (0.72, 0.40), (0.66, 0.33), (0.62, 0.2), (0.61, 0.0)], "sub_blue", 48, name="bowl")
    _hoop(k, c, c, 0.795, 0.44, 0.014, "teal_dark", name="bowl_lip")
    for i in range(12): # the bowl's ribs, outside
        a = math.radians(i * 30 + 15)
        k.pipe([(c + 0.43 * math.cos(a), c + 0.43 * math.sin(a), 0.47), (c + 0.457 * math.cos(a), c + 0.457 * math.sin(a), 0.58),
                (c + 0.452 * math.cos(a), c + 0.452 * math.sin(a), 0.77)], 0.01, "teal_dark", name="rib")
    k.turned(c, c, [(0.60, 0.07), (0.66, 0.06), (0.76, 0.025), (0.80, 0.015), (0.80, 0.0)], "teal", 24, name="mast")
    k.ball(c, c, 0.81, 0.02, "lamp_yellow", name="mast_tip")
    k.ball(0.31, 0.45, 0.70, 0.065, "orb", name="orb")
