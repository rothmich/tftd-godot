"""Dart Pod: two slim steel darts standing point up with a dark gap between them, each with a barbed head and a red
marker band ringed with steel, their shafts going down into a small oval pale blue-grey canister. The canister has a
rolled steel lip round its dark mouth, two yellow clamp straps round its middle under a buckle with a latch and
screws, groove rings below, a dark red rubber cap at its foot between the darts' little jet nozzles."""


def materials(k):
    k.material("pod_steel", (168, 198, 218), 0.55, 0.3)
    k.material("pod_dark", (96, 128, 156), 0.55, 0.35)
    k.material("yellow", (255, 240, 50), 0.0, 0.3, 0.15)
    k.material("shaft", (190, 198, 208), 0.85, 0.22)
    k.material("shaft_pale", (236, 240, 246), 0.6, 0.2)
    k.material("band_red", (240, 30, 20), 0.1, 0.3, 0.5)
    k.material("trim", (200, 208, 216), 0.9, 0.22)
    k.material("rubber", (30, 34, 44), 0.0, 0.7)


def missile(k, x, y_tip, y_end, band, mat, z=0.0, r=0.32, name="harpoon"):
    """One harpoon standing point up: a barbed steel head, a red marker band, the shaft down into the canister."""
    k.lathe([(y_tip, 0.0), (y_tip + 0.6, 0.32), (y_tip + 1.5, 0.58), (y_tip + 1.7, 0.3), (y_tip + 1.9, r)], x, "trim",
            verts=16, z=z, name=name + "_head")
    for s in (-1, 1): # the barbs, swept back
        k.tube([(x + s * 0.35, y_tip + 1.2, z), (x + s * 0.75, y_tip + 2.1, z)], 0.1, "trim", name=name + "_barb", sides=6)
    k.cyl(x - r, y_tip + 1.8, x + r, y_end, mat, axis="y", depth=2 * r, z=z, verts=16, bevel=0.0, name=name + "_shaft")
    k.cyl(x - r - 0.14, band[0], x + r + 0.14, band[1], "band_red", axis="y", depth=2 * r + 0.28, z=z, verts=16,
          bevel=0.05, name=name + "_band")
    k.torus(x, band[0] - 0.1, r + 0.08, 0.06, "trim", axis="y", z=z, verts=16, tube_verts=6, name=name + "_ring")


def nozzle(k, x, y, z=0.0, r=0.45, name="nozzle"):
    """The tail of a harpoon showing under the canister: a small flared steel jet nozzle, dark inside."""
    k.lathe([(y, r * 0.6), (y + 0.9, r * 0.7), (y + 1.5, r), (y + 1.65, r * 0.75)], x, "trim", verts=16, z=z, name=name)
    k.lathe([(y + 1.6, r * 0.7), (y + 1.68, 0.0)], x, "black", verts=16, z=z, name=name + "_throat")


def canister(k, cx, y0, y1, r, squash, clamp, name="canister"):
    """A rounded oval canister from y0 to y1 with a rolled steel lip, a yellow clamp strap with a buckle, groove rings
    and a base cap."""
    k.lathe([(y0, r - 0.5), (y0 + 0.2, r - 0.1), (y0 + 0.6, r), (y1 - 0.8, r), (y1 - 0.3, r - 0.25), (y1, r - 0.7)],
            cx, "pod_steel", verts=40, squash=squash, name=name)
    k.lathe([(y0 + 0.2, r - 0.9), (y0 + 0.7, r - 0.9), (y0 + 0.7, 0.0)], cx, "black", verts=32, squash=squash,
            name=name + "_mouth")
    k.torus(cx, y0 + 0.25, r - 0.2, 0.28, "trim", axis="y", squash=squash * r / (r - 0.2), verts=40, tube_verts=8,
            name=name + "_lip")
    ya, yb = clamp
    h = (yb - ya) * 0.4 # two straps, a gap between
    for a, b in ((ya, ya + h), (yb - h, yb)):
        k.lathe([(a, r + 0.05), (a + 0.12, r + 0.3), (b - 0.12, r + 0.3), (b, r + 0.05)], cx, "yellow", verts=40,
                squash=squash, name=name + "_strap")
    zf = (r + 0.3) * squash
    k.box(cx - 1.2, ya - 0.2, cx + 1.2, yb + 0.2, 0.5, "yellow", 0.15, z=zf + 0.1, name=name + "_buckle")
    k.box(cx - 0.7, ya + 0.3, cx + 0.7, yb - 0.3, 0.3, "pod_dark", 0.1, z=zf + 0.4, name=name + "_latch")
    for x in (cx - 0.9, cx + 0.9):
        k.screw(x, (ya + yb) / 2, zf + 0.3, 0.2, "trim")
    for y in (yb + 1.0, yb + 1.8):
        k.torus(cx, y, r, 0.07, "pod_dark", axis="y", squash=squash, verts=40, tube_verts=6, name=name + "_groove")
    return zf
def build(k):
    materials(k)
    k.material("maroon", (150, 20, 14), 0.1, 0.5)
    canister(k, 8.5, 7.0, 14.8, 2.7, 0.6, (8.6, 11.4))
    k.cyl(7.9, 14.6, 9.1, 16.2, "maroon", axis="y", depth=1.6, verts=24, bevel=0.2, name="foot_cap")
    k.box(8.15, 2.6, 8.85, 7.6, 0.35, "gunmetal", 0.15, z=-0.4, name="divider")
    for x in (7.4, 9.6):
        missile(k, x, 1.4, 8.4, (4.9, 6.2), "shaft", z=0.2, r=0.3)
        nozzle(k, x - 0.15 if x < 8 else x + 0.15, 14.0, z=0.0, r=0.48)
