"""Tow-drone: the palm-sized, throwaway drone an aquanaut clips onto anything thrown. Water is too thick to throw
through, so the drone tows the item along, lets go over the target and is spent. A hi-vis orange hull with the X-COM
blue band, a glass sensor dome at the nose, a ducted propeller and four small fins at the tail, and a two-jawed clamp
under its belly.

Modelled nose up the picture (nose at the top), its belly toward -z (away from the viewer): in the game the nose
points along the way it goes and the belly down, toward the item hanging from the clamp."""
import math, bmesh


def ring(k, cy, r, tube, mat, name="duct", verts=32, tube_verts=10):
    """A ring round the picture's vertical line x = 16, at height cy."""
    bm = bmesh.new()
    rows = []
    for i in range(verts):
        a = 2 * math.pi * i / verts
        row = []
        for j in range(tube_verts):
            b = 2 * math.pi * j / tube_verts
            rr = r + tube * math.cos(b)
            row.append(bm.verts.new(k.to3(16 + rr * math.cos(a), cy + tube * 1.6 * math.sin(b), rr * math.sin(a))))
        rows.append(row)
    for i in range(verts):
        for j in range(tube_verts):
            a, b = rows[i], rows[(i + 1) % verts]
            bm.faces.new((a[j], b[j], b[(j + 1) % tube_verts], a[(j + 1) % tube_verts]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0)


def build(k):
    k.material("hivis", (255, 120, 20), 0.1, 0.35)
    k.material("band", (30, 110, 210), 0.3, 0.3)
    k.lathe([(8.6, 0.0), (8.8, 2.6), (9.6, 4.4), (11.5, 5.4), (14, 5.6), (31, 5.6), (34, 5.0), (36.5, 3.6), (37.5, 2.0)], 16, "hivis", name="hull")
    k.lathe([(17.5, 5.7), (22.5, 5.7)], 16, "band", name="band")
    k.lathe([(24, 5.68), (25.2, 5.68)], 16, "white", name="stripe")
    k.sphere(16, 8.4, 2.5, "glass", z=0.0, name="dome")
    k.sphere(16, 7.2, 1.1, "glow_yellow", z=0.0, name="eye")
    ring(k, 39.5, 6.4, 0.8, "gunmetal")
    k.cyl(15, 37, 17, 41, "steel_dark", axis="y", name="hub")
    for i in range(3):
        blade = k.box(16, 39.1, 21.5, 39.9, 1.6, "steel", 0.15, name="blade")
        k.turn(blade, i * 120 + 15, (16, 39.5), axis="Y")
    for i in range(4): # the fins, between hull and duct
        fin = k.shape([(21.3, 31), (22.6, 31), (23.2, 38.5), (21.3, 38.5)], 0.7, "band", 0.1, name="fin")
        k.turn(fin, i * 90 + 45, (16, 35), axis="Y")
    # the clamp under the belly: a bar and two jaws
    k.box(13.5, 13, 18.5, 27, 2.0, "steel_dark", 0.4, z=-6.0, name="clamp_bar")
    for y0 in (13, 24.5):
        k.box(12.5, y0, 19.5, y0 + 2.5, 3.2, "gunmetal", 0.3, z=-7.6, name="jaw")
    k.box(15.3, 27, 16.7, 30, 1.2, "glow_red", 0.1, z=-5.6, name="lamp")
