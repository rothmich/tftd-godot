"""Phosphor Torpedo: the small torpedo's slim pale-blue body, fins and tail with a dark sea-green phosphor warhead
(steel fuse tip, seam ring, screws) at the nose, a lime phosphor window glowing in a bezel down its left front, and
two bright lime-green phosphor bands round its middle, each ribbed with two grooves and screwed down; a screwed
access hatch below them."""
import math

CX = 8.5 # the torpedo's axis
R = 2.5  # the body's radius


def on_body(dx, r=R):
    """The depth of the body's front surface dx pixels from the axis."""
    return math.sqrt(max(r * r - dx * dx, 0.0))


def fins(k, y0, y1, slope, span=3.0, foot=None):
    """Four fins round the body between y0 and y1, made as one on the right and turned round the axis: their
    leading edges slope out over slope pixels, the tail fins' trailing edge steps in by foot."""
    for ang in (0, 90, 180, 270):
        a, b = CX + R - 0.3, CX + R + span
        pts = [(a, y0), (b, y0 + slope), (b, y1), (a, y1)]
        if foot:
            pts = [(a, y0), (b, y0 + slope), (b, y1), (CX + R + 1.1, y1), (CX + R + 0.6, y1 - foot), (a, y1 - foot)]
        parts = [k.shape(pts, 0.55, "fin_white", 0.22, name="fin")]
        # the root: a fairing strip where the fin meets the body, and a seam a little out along the fin
        parts.append(k.groove(CX + R + 0.9, y0 + slope * 0.4 + 0.8, CX + R + 1.0, (y1 - foot - 0.4) if foot else y1 - 0.5, 0.25, "fin_line"))
        parts.append(k.groove(CX + R + 0.9, y0 + slope * 0.4 + 0.8, CX + R + 1.0, (y1 - foot - 0.4) if foot else y1 - 0.5, -0.37, "fin_line"))
        for p in parts:
            k.turn(p, ang, about=(CX, 0.0), axis="Y")


def warhead(k, mat):
    k.lathe([(1.2, 0.0), (1.35, 0.9), (2.1, 1.75), (3.3, 2.35), (4.6, 2.8), (5.4, 3.0)], CX, mat, verts=40, name="warhead_nose")
    k.lathe([(5.5, 3.0), (9.4, 3.0), (9.6, 2.8), (9.7, 0.0)], CX, mat, verts=40, name="warhead")
    k.torus(CX, 5.45, 2.98, 0.07, "seam", axis="y", name="warhead_seam")
    k.lathe([(0.5, 0.0), (0.6, 0.35), (0.9, 0.55), (1.5, 0.62), (1.7, 0.0)], CX, "steel", name="fuse_tip")
    k.torus(CX, 1.45, 0.75, 0.1, "steel_dark", axis="y", name="fuse_ring")
    for dx in (-1.9, 0.0, 1.9): # screws round the warhead's foot
        k.screw(CX + dx, 8.6, on_body(dx, 3.0) - 0.15, 0.2, "steel")


def collar(k):
    k.lathe([(9.3, 2.5), (9.4, 3.1), (10.7, 3.1), (10.8, 2.5)], CX, "steel", verts=40, name="collar")
    for y in (9.75, 10.3):
        k.torus(CX, y, 3.1, 0.08, "steel_dark", axis="y", name="collar_rib")


def body(k):
    k.lathe([(10.0, R), (42.4, R), (43.0, 2.3), (43.8, 1.7), (44.4, 1.2)], CX, "torp_blue", verts=40, name="body")
    for y in (12.6, 21.4, 34.2, 42.2): # panel seams
        k.torus(CX, y, R, 0.06, "seam", axis="y", name="seam")


def tail(k):
    k.lathe([(44.2, 1.25), (44.4, 1.0), (45.6, 0.85), (46.1, 0.5), (46.4, 0.0)], CX, "steel", name="prop_hub")
    for ang in (45, 135, 225, 315): # four small blades round the hub
        b = k.shape([(CX + 0.5, 44.7), (CX + 1.9, 44.5), (CX + 2.1, 45.0), (CX + 1.9, 45.5), (CX + 0.5, 45.6)], 0.18,
                    "steel_dark", 0.06, name="prop_blade")
        k.turn(b, ang, about=(CX, 0.0), axis="Y")


def hatch(k, y0, y1):
    """A small screwed access plate on the body's front."""
    k.box(CX - 0.9, y0, CX + 0.9, y1, 0.3, "torp_blue", 0.1, z=R - 0.12, name="hatch")
    k.groove(CX - 0.95, y0 - 0.05, CX + 0.95, y0 + 0.05, R + 0.03, "seam")
    k.groove(CX - 0.95, y1 - 0.05, CX + 0.95, y1 + 0.05, R + 0.03, "seam")
    for x in (CX - 0.55, CX + 0.55):
        for y in (y0 + 0.4, y1 - 0.4):
            k.screw(x, y, R + 0.02, 0.15, "steel")


def curved_panel(k, y0, y1, a0, a1, r0, r1, mat, name="panel", bevel=0.08):
    """A curved plate on the round body: from angle a0 to a1 (degrees, 90 = facing the viewer, 0 = to the right),
    y0 to y1 down the item, from radius r0 out to r1."""
    import bmesh
    bm = bmesh.new()
    n = 12
    rows = []
    for rr in (r0, r1):
        row = []
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            row.append((bm.verts.new(k.to3(CX + rr * math.cos(a), y0, rr * math.sin(a))),
                        bm.verts.new(k.to3(CX + rr * math.cos(a), y1, rr * math.sin(a)))))
        rows.append(row)
    inner, outer = rows
    for i in range(n):
        bm.faces.new((outer[i][0], outer[i + 1][0], outer[i + 1][1], outer[i][1]))
        bm.faces.new((inner[i][1], inner[i + 1][1], inner[i + 1][0], inner[i][0]))
        bm.faces.new((inner[i][0], inner[i + 1][0], outer[i + 1][0], outer[i][0]))
        bm.faces.new((outer[i][1], outer[i + 1][1], inner[i + 1][1], inner[i][1]))
    bm.faces.new((inner[0][0], outer[0][0], outer[0][1], inner[0][1]))
    bm.faces.new((inner[n][1], outer[n][1], outer[n][0], inner[n][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, bevel, 3)


def build(k):
    k.material("fin_white", (250, 252, 255), 0.0, 0.3, 0.35)
    k.material("torp_blue", (130, 218, 255), 0.0, 0.25, 0.22)
    k.material("fin_line", (170, 200, 220), 0.0, 0.5)
    k.material("seam", (40, 90, 150), 0.2, 0.5)
    k.material("phos_dark", (25, 105, 135), 0.35, 0.3)
    k.material("phos", (150, 235, 60), 0.05, 0.3, 0.5)
    k.material("phos_glow", (130, 235, 80), 0.0, 0.3, 0.7)
    k.material("phos_deep", (60, 130, 20), 0.1, 0.4)
    warhead(k, "phos_dark")
    # a phosphor window down the warhead's left front, glowing
    curved_panel(k, 5.9, 8.9, 105, 160, 2.9, 3.18, "steel_dark", "window_bezel", 0.06)
    curved_panel(k, 6.2, 8.6, 110, 155, 2.9, 3.22, "phos_glow", "window", 0.08)
    collar(k)
    body(k)
    for y in (24.0, 28.2): # the two lime-green phosphor bands, ribbed, with screws
        k.lathe([(y, 2.5), (y + 0.15, 3.25), (y + 0.4, 3.4), (y + 2.0, 3.4), (y + 2.25, 3.25), (y + 2.4, 2.5)], CX, "phos",
                verts=40, name="band")
        for yy in (y + 0.8, y + 1.6):
            k.torus(CX, yy, 3.4, 0.07, "phos_deep", axis="y", name="band_groove")
        for dx in (-1.6, 1.6):
            k.screw(CX + dx, y + 1.2, on_body(dx, 3.4) - 0.12, 0.17, "steel")
    hatch(k, 30.6, 33.4)
    fins(k, 13.4, 19.8, 2.6)
    fins(k, 34.8, 45.4, 2.6, foot=2.0)
    tail(k)
