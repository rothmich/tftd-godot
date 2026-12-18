"""Small Torpedo: a slim pale-blue torpedo standing nose up. A rounded red warhead with a steel fuse tip, a seam ring
and a row of screws round its foot sits on a ribbed steel collar; the body has panel seams, a screwed access hatch,
and two raised red bands round its middle, each with a groove and screws. A cross of four white fins (thicker at
the root, with root fairings) a third of the way down and a longer cross of tail fins with a stepped trailing edge,
round a tapering tail cone with a steel propeller hub and four small blades."""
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


def build(k):
    k.material("fin_white", (250, 252, 255), 0.0, 0.3, 0.35)
    k.material("torp_blue", (130, 218, 255), 0.0, 0.25, 0.22)
    k.material("fin_line", (170, 200, 220), 0.0, 0.5)
    k.material("seam", (40, 90, 150), 0.2, 0.5)
    k.material("red", (250, 40, 28), 0.0, 0.25, 0.3)
    k.material("red_dark", (120, 10, 8), 0.2, 0.45)
    warhead(k, "red")
    collar(k)
    body(k)
    for y in (24.0, 28.2): # the two red bands, each with a groove and screws
        k.lathe([(y, 2.5), (y + 0.15, 3.25), (y + 0.4, 3.4), (y + 2.0, 3.4), (y + 2.25, 3.25), (y + 2.4, 2.5)], CX, "red",
                verts=40, name="band")
        k.torus(CX, y + 1.2, 3.4, 0.07, "red_dark", axis="y", name="band_groove")
        for dx in (-1.6, 1.6):
            k.screw(CX + dx, y + 0.65, on_body(dx, 3.4) - 0.12, 0.17, "steel")
    hatch(k, 30.6, 33.4)
    fins(k, 13.4, 19.8, 2.6)
    fins(k, 34.8, 45.4, 2.6, foot=2.0)
    tail(k)
