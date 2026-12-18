"""Dye Grenade: a small grey-blue smoke canister standing upright, rounded at its shoulders and foot, with a fine
seam round its waist, a riveted stamped plate with a yellow dye-code stripe, a weld seam down its right front and a recessed foot ring. Two raised rims round its body, each with a groove and dark dye
ports (steel-ringed holes the dye vents through) on its face. On top a dark blue fuse head: a ribbed collar under a
domed cap with a screw; a flat dark blue spoon lever, its middle pressed in a channel, runs from the head down the right side over the rims, held by a
steel pin with a pull ring at the top right."""
import math

CX = 8.3


def surf(r, dx):
    return math.sqrt(max(r * r - dx * dx, 0.0))


def build(k):
    k.material("slate", (165, 192, 238), 0.05, 0.28, 0.15)
    k.material("slate_dark", (80, 100, 150), 0.2, 0.4)
    k.material("dye_stripe", (225, 185, 60), 0.0, 0.35)
    k.material("fuse_navy", (34, 52, 130), 0.35, 0.35)
    # the canister
    k.lathe([(5.0, 0.0), (5.05, 1.6), (5.3, 2.5), (5.8, 2.9), (6.2, 2.95), (12.3, 2.95), (12.8, 2.75), (13.2, 2.2),
             (13.4, 1.2), (13.45, 0.0)], CX, "slate", verts=40, name="body")
    k.torus(CX, 8.45, 2.95, 0.06, "slate_dark", axis="y", name="waist_seam")
    k.torus(CX, 13.2, 1.7, 0.12, "slate_dark", axis="y", name="foot_ring")
    # two raised rims with a groove and dye ports
    for y in (5.9, 9.9):
        k.lathe([(y, 2.95), (y + 0.12, 3.45), (y + 0.3, 3.6), (y + 0.95, 3.6), (y + 1.13, 3.45), (y + 1.25, 2.95)], CX,
                "slate", verts=40, name="rim")
        k.torus(CX, y + 0.62, 3.6, 0.05, "slate_dark", axis="y", name="rim_groove")
        for dx in (-1.9, 0.3, 2.3):
            z = surf(3.6, dx)
            k.torus(CX + dx, y + 0.62, 0.3, 0.07, "steel", axis="z", z=z - 0.02, name="port_ring")
            k.cyl(CX + dx - 0.24, y + 0.38, CX + dx + 0.24, y + 0.86, "black", axis="z", depth=0.2, z=z - 0.05, verts=12,
                  bevel=0.0, name="port")
    # a stamped plate on its waist with a coloured dye stripe, and a weld seam down its right front
    k.box(CX - 1.6, 7.45, CX + 0.4, 9.45, 0.3, "slate_dark", 0.1, z=surf(2.95, 0.8) - 0.05, name="plate")
    k.box(CX - 1.4, 8.05, CX + 0.2, 8.45, 0.2, "dye_stripe", 0.05, z=surf(2.95, 0.8) + 0.1, name="stripe")
    for x, y in ((CX - 1.3, 7.75), (CX + 0.1, 7.75), (CX - 1.3, 9.15), (CX + 0.1, 9.15)):
        k.sphere(x, y, 0.1, "steel", z=surf(2.95, x - CX) + 0.08, name="rivet")
    k.tube([(CX + 1.9, 7.2, surf(2.98, 1.9)), (CX + 1.9, 9.8, surf(2.98, 1.9))], 0.09, "slate", name="weld")
    # the fuse head: a ribbed collar under a domed cap
    hx = CX + 0.4
    k.lathe([(4.1, 1.5), (4.2, 1.85), (5.3, 1.85), (5.4, 1.5)], hx, "fuse_navy", verts=32, name="collar")
    for y in (4.45, 4.75, 5.05):
        k.torus(hx, y, 1.86, 0.07, "steel_dark", axis="y", tube_verts=6, name="collar_rib")
    k.lathe([(2.9, 0.0), (2.95, 0.9), (3.2, 1.5), (3.6, 1.8), (4.15, 1.85), (4.2, 0.0)], hx, "fuse_navy", verts=32, name="cap")
    k.screw(hx - 0.2, 3.35, 1.15, 0.28, "steel")
    # the spoon lever: from the head over its shoulder and down the right side, touching the rims
    k.shape([(hx + 0.9, 3.5), (CX + 3.9, 3.5), (CX + 4.5, 4.1), (CX + 4.5, 11.0), (CX + 4.2, 11.8), (CX + 3.7, 11.6),
             (CX + 3.8, 10.8), (CX + 3.8, 4.6), (CX + 3.5, 4.3), (hx + 0.9, 4.3)], 0.6, "fuse_navy", 0.18, z=0.7, name="lever")
    k.groove(CX + 4.1, 5.0, CX + 4.2, 10.6, 1.0, "black")
    k.box(CX + 3.6, 3.6, CX + 4.4, 4.5, 1.2, "black", 0.15, z=0.3, name="lever_hinge")
    # the pin through the head and its pull ring at the top right
    k.tube([(hx + 1.6, 4.6, 0.5), (CX + 4.0, 4.4, 1.3)], 0.1, "steel", name="pin")
    k.torus(CX + 4.7, 4.2, 0.65, 0.12, "steel", axis="z", z=1.4, name="pull_ring")
