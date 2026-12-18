"""Large Torpedo: the small torpedo's slim pale-blue body, fins and tail with a red warhead (steel fuse tip, seam,
screws) at the nose and a fat red charge canister round its middle between two screwed steel-blue end rims, with
clamp straps; in its front a window in a raised steel bezel shows the charge glowing orange, yellow and white-hot
at its heart, and a steel fuse plug stands out of its right side."""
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
    for y in (12.6, 37.0, 42.2): # panel seams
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


def stretch(obj, cy, f):
    """Stretches a part up and down the picture by f about picture row cy."""
    from kit import H
    for v in obj.data.vertices:
        v.co.y = (H - cy) + (v.co.y - (H - cy)) * f
    return obj


def build(k):
    k.material("fin_white", (250, 252, 255), 0.0, 0.3, 0.35)
    k.material("torp_blue", (130, 218, 255), 0.0, 0.25, 0.22)
    k.material("fin_line", (170, 200, 220), 0.0, 0.5)
    k.material("seam", (40, 90, 150), 0.2, 0.5)
    k.material("red", (250, 40, 28), 0.0, 0.25, 0.3)
    k.material("red_dark", (120, 10, 8), 0.2, 0.45)
    k.material("rim_blue", (120, 210, 245), 0.4, 0.28)
    k.material("ember", (210, 45, 10), 0.0, 0.3, 0.7)
    k.material("hot", (250, 120, 15), 0.0, 0.3, 1.1)
    k.material("hotter", (255, 210, 40), 0.0, 0.3, 1.4)
    k.material("hottest", (255, 250, 190), 0.0, 0.3, 2.0)
    warhead(k, "red")
    collar(k)
    body(k)
    # the charge canister: a fat red drum between two steel-blue end rims, screwed down
    for y0, y1 in ((20.3, 21.7), (32.3, 33.7)):
        k.lathe([(y0, 2.5), (y0 + 0.1, 4.0), (y0 + 0.3, 4.3), (y1 - 0.3, 4.3), (y1 - 0.1, 4.0), (y1, 2.5)], CX, "rim_blue",
                verts=48, name="canister_rim")
        k.torus(CX, (y0 + y1) / 2, 4.3, 0.07, "seam", axis="y", name="rim_groove")
        for dx in (-3.2, -1.2, 1.2, 3.2):
            k.screw(CX + dx, (y0 + y1) / 2 - 0.35 if y0 < 30 else (y0 + y1) / 2 + 0.35, on_body(dx, 4.3) - 0.15, 0.17, "steel")
    k.lathe([(21.6, 4.1), (21.75, 4.5), (32.25, 4.5), (32.4, 4.1)], CX, "red", verts=48, name="charge")
    for y in (23.0, 31.0): # clamp straps round the drum, broken by the window
        k.torus(CX, y, 4.5, 0.12, "red_dark", axis="y", name="strap")
    # the window in its front: a raised steel bezel, the charge glowing through it, hottest in the middle
    curved_panel(k, 22.3, 32.7, 58, 134, 4.3, 4.85, "steel_dark", "bezel", 0.12)
    curved_panel(k, 22.8, 32.2, 64, 128, 4.3, 4.9, "ember", "window", 0.1)
    stretch(k.sphere(CX - 0.3, 27.8, 2.2, "hot", z=4.5, squash=0.25, name="flame_outer"), 27.8, 1.75)
    stretch(k.sphere(CX - 0.4, 28.4, 1.4, "hotter", z=4.7, squash=0.3, name="flame"), 28.2, 1.9)
    stretch(k.sphere(CX - 0.5, 29.2, 0.7, "hottest", z=4.95, squash=0.3, name="flame_core"), 29.0, 2.2)
    # a fuse plug on its right side
    k.cyl(CX + 4.3, 26.2, CX + 5.3, 27.8, "steel", axis="x", depth=1.6, verts=16, bevel=0.15, name="fuse_plug")
    k.torus(CX + 5.25, 27.0, 0.5, 0.1, "steel_dark", axis="z", z=0.0, name="plug_ring")
    fins(k, 13.4, 19.8, 2.6)
    fins(k, 34.8, 45.4, 2.6, foot=2.0)
    tail(k)
