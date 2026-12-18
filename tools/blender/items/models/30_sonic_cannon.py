"""Sonic Cannon: the heavy sonic gun. On top a gold-domed emitter over a glowing cyan ring, on a narrow ringed neck; two
glossy blue resonator drums with fine grooves and panel seams, between inlaid gold bands set with small cyan beads. Under
them a broad pale grey-blue carrying handle reaching out to the right, with a darker ribbed hand panel, a seam, screws
and vents at its tip, coupled to the body by a short grooved blue collar; a thin gold rod with clamps down its left.
Below it all the cannon's body: a big round-bellied blue drum, gold-banded at top and foot, with seams round its back
and on its face a round sonic diaphragm, a raised rim round two fine grooves and a small gold boss at its centre."""
import math


# --- shared by the sonic weapons (copied into each of their files) ----------------------------------------------------
# The aliens' sonic family: glossy lacquered blue resonator drums turned round the gun's axis, inlaid gold bands with
# an engraved line and small cyan beads, fine resonator grooves and vertical seams on the drums, a gold-domed emitter
# on top, and pale grey-blue grips with lensed indicator lights.
def k_srgb(c):
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


def lacquer(k, name, stops, metal, rough, glow=0.3, coat=0.35):
    """A paint shaded across the part as the game paints it: pale on the left-facing side, dark on the right, under a
    clear glossy coat. stops: (position 0..1 from facing left to facing right, sRGB colour)."""
    m = k.material(name, stops[len(stops) // 2][1], metal, rough)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.95, 0.6
    cr = nt.nodes.new("ShaderNodeValToRGB")
    els = cr.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for el, (pos, col) in zip(els, stops):
        el.position, el.color = pos, k_srgb(col)
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = glow # the paint reads through the shading
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    bsdf.inputs["Specular IOR Level"].default_value = 0.3 # the coat gives the gloss; the paint stays saturated
    return m


def sonic_mats(k):
    lacquer(k, "sonic_blue", [(0.0, (0, 180, 240)), (0.34, (0, 226, 255)), (0.42, (180, 255, 255)),
                              (0.47, (0, 236, 255)), (0.62, (0, 196, 245)), (0.76, (0, 116, 220)), (0.88, (24, 62, 165)),
                              (1.0, (18, 34, 110))], 0.15, 0.3)
    lacquer(k, "sonic_grip", [(0.0, (200, 220, 236)), (0.44, (244, 250, 254)), (0.66, (186, 208, 226)),
                              (0.85, (140, 166, 194)), (1.0, (96, 126, 160))], 0.1, 0.38,
            0.08, 0.4)
    lacquer(k, "grip_dark", [(0.0, (130, 156, 182)), (0.4, (92, 116, 146)), (1.0, (56, 74, 104))], 0.0, 0.6, 0.04, 0.0)
    k.material("gold", (255, 214, 50), 0.7, 0.24, 0.12)
    k.material("gold_deep", (200, 150, 30), 0.8, 0.3)
    k.material("sonic_navy", (14, 26, 70), 0.4, 0.35)
    k.material("sonic_glow", (60, 220, 255), 0.0, 0.2, 1.2)
    k.material("sonic_line", (8, 70, 160), 0.3, 0.35)


def drum(k, cx, y0, y1, r, mat="sonic_blue", squash=1.0, round_=0.5, bulge=0.0, name="drum"):
    """A round drum up the picture from y0 to y1, its rims rounded off; bulge: how much fuller it is at its middle."""
    e = min(round_, (y1 - y0) / 3)
    R = lambda y: r - bulge * ((2 * (y - y0) / (y1 - y0) - 1) ** 2)
    prof = []
    for i in range(5):
        a = math.pi / 2 * i / 4
        prof.append((y0 + e - e * math.cos(a), R(y0 + e) - e + e * math.sin(a)))
    n = 8 if bulge else 1
    for i in range(1, n):
        y = y0 + e + (y1 - y0 - 2 * e) * i / n
        prof.append((y, R(y)))
    for i in range(5):
        a = math.pi / 2 * i / 4
        prof.append((y1 - e + e * math.sin(a), R(y1 - e) - e + e * math.cos(a)))
    return k.lathe(prof, cx, mat, 48, squash=squash, name=name)


def around(k, obj, cx, y, degrees):
    """Turns a part made on the front of a drum (axis x = cx) round the drum: + to the right."""
    return k.turn(obj, degrees, about=(cx, y), axis="Y")


def band(k, cx, y0, y1, r, beads=(), name="band"):
    """An inlaid gold band: a rounded gold ring with an engraved line round its middle and, at the given angles, small
    cyan beads set into it."""
    drum(k, cx, y0, y1, r, "gold", 1.0, min(0.3, (y1 - y0) / 3), name=name)
    ym = (y0 + y1) / 2
    k.torus(cx, ym, r, 0.07, "gold_deep", axis="y", verts=48, tube_verts=6, name=name + "_line")
    for a in beads:
        b = k.sphere(cx, ym, min(0.32, (y1 - y0) * 0.3), "sonic_glow", z=r, squash=0.6, rings=8, name=name + "_bead")
        around(k, b, cx, ym, a)


def grooves(k, cx, ys, r, name="groove"):
    """Fine resonator grooves round a drum, at the heights ys (r: the drum's radius there)."""
    for y, rr in zip(ys, r if isinstance(r, (list, tuple)) else [r] * len(ys)):
        k.torus(cx, y, rr - 0.02, 0.08, "sonic_navy", axis="y", verts=48, tube_verts=6, name=name)


def radius(y0, y1, r, bulge, y):
    """A bulged drum's radius at the height y."""
    return r - bulge * ((2 * (y - y0) / (y1 - y0) - 1) ** 2)


def seams(k, cx, y0, y1, r, angles, bulge=0.0, name="seam"):
    """Vertical panel seams down a drum's face (the drum from y0 to y1), at the given angles (0: facing the viewer)."""
    e = 0.6
    pts = [(cx, y, radius(y0, y1, r, bulge, y) - 0.04) for y in (y0 + e, (y0 + y1) / 2, y1 - e)]
    for a in angles:
        around(k, k.tube(pts, 0.08, "sonic_navy", name=name), cx, (y0 + y1) / 2, a)


def emitter(k, cx, y_tip, r=2.0, name="emitter"):
    """The gold-tipped emitter on top: a gold dome over a glowing cyan ring, a grooved gold collar under it."""
    k.sphere(cx, y_tip + 0.85, 0.85, "gold", name=name + "_dome", rings=12)
    k.torus(cx, y_tip + 1.25, 0.8, 0.16, "sonic_glow", axis="y", tube_verts=8, name=name + "_ring")
    band(k, cx, y_tip + 1.2, y_tip + 2.3, r, name=name + "_collar")
    k.torus(cx, y_tip + 1.3, r - 0.35, 0.12, "gold", axis="y", tube_verts=8, name=name + "_lip")


def neck(k, cx, y0, y1, r=1.6, name="neck"):
    """The narrow blue neck under the emitter, ringed by two fine grooves."""
    drum(k, cx, y0, y1, r, "sonic_blue", 1.0, 0.2, name=name)
    grooves(k, cx, [y0 + (y1 - y0) * 0.35, y0 + (y1 - y0) * 0.7], r, name + "_groove")


def lamp(k, x, y, z, r, glow, name="lamp"):
    """An indicator light: a lit domed lens in a steel bezel."""
    k.cyl(x - r - 0.2, y - r - 0.2, x + r + 0.2, y + r + 0.2, "sonic_navy", axis="z", depth=0.3, z=z + 0.1, verts=20,
          bevel=0.05, name=name + "_socket")
    k.torus(x, y, r + 0.08, 0.14, "steel", axis="z", z=z + 0.25, verts=20, tube_verts=6, name=name + "_bezel")
    k.sphere(x, y, r, glow, z=z + 0.25, squash=0.55, rings=10, name=name + "_lens")


def grip(k, x, y, depth=5.0):
    """The pale grip hanging under the drums, kicking out to the right; (x, y) its top left corner. A darker ribbed
    hand panel, a seam with two screws, the two lights (orange, green) in bezels, a gold trigger at its foot."""
    pts = [(1, 0), (8, 0), (8, 4.5), (10, 6), (13, 6.5), (13, 13), (10, 12.6), (8, 11.2), (6.4, 13), (4.4, 13),
           (1.6, 9.4), (0, 5), (0, 1.6)]
    k.shape([(x + a, y + b) for a, b in pts], depth, "sonic_grip", 1.0, name="grip")
    f = depth / 2
    # a darker hand panel set into its upper part, ribbed across
    k.shape([(x + a, y + b) for a, b in [(1.6, 1.2), (6.6, 1.2), (6.6, 4.8), (5.4, 6.2), (2.4, 6.2), (1.2, 4.4)]],
            0.4, "grip_dark", 0.15, z=f + 0.05, name="grip_panel")
    for i in range(4):
        yy = y + 2.0 + i * 1.1
        k.tube([(x + 1.6, yy, f + 0.3), (x + 6.4, yy, f + 0.3)], 0.16, "sonic_grip", name="grip_rib")
    # the seam across the kick, with two screws
    k.groove(x + 7.4, y + 7.3, x + 12.4, y + 7.6, f + 0.05, "sonic_navy", name="grip_seam")
    k.screw(x + 8.4, y + 9.6, f, 0.32, "steel")
    k.screw(x + 11.6, y + 9.6, f, 0.32, "steel")
    k.slots(x + 9.6, y + 10.6, x + 12.4, y + 11.9, 3, "sonic_navy", 0.2, f + 0.05, "x", 0.35, name="grip_vent")
    lamp(k, x + 4.5, y + 9.2, f, 0.62, "glow_orange", "lamp_orange")
    lamp(k, x + 4.5, y + 11.3, f, 0.62, "glow_green", "lamp_green")


def charge(k, cx, y0, y1, r, n=3, angle=-12, name="charge"):
    """A power cell's charge gauge on a drum's face: a small gold-framed dark window with n lit cyan cells, between
    the heights y0 and y1 (r: the drum's radius there), turned the given angle round the drum."""
    ym = (y0 + y1) / 2
    w = 0.55 * n + 0.3
    parts = [k.box(cx - w / 2 - 0.2, y0 - 0.2, cx + w / 2 + 0.2, y1 + 0.2, 0.3, "gold", 0.08, z=r - 0.02, name=name + "_frame"),
             k.box(cx - w / 2, y0, cx + w / 2, y1, 0.3, "sonic_navy", 0.05, z=r + 0.06, name=name + "_window")]
    for i in range(n):
        x = cx - w / 2 + 0.15 + 0.55 * i
        parts.append(k.box(x + 0.05, y0 + 0.15, x + 0.45, y1 - 0.15, 0.2, "sonic_glow", 0.05, z=r + 0.16, name=name + "_cell"))
    for p in parts:
        around(k, p, cx, ym, angle)


def lid(k, cx, y, r, name="lid"):
    """A deep blue top plate closing a cell at the height y, with a fine gold ring round its edge."""
    k.material("sonic_lid", (18, 52, 140), 0.4, 0.3)
    k.cyl(cx - r, y - 0.25, cx + r, y + 0.05, "sonic_lid", axis="y", verts=48, bevel=0.05, name=name)
    k.torus(cx, y - 0.2, r - 0.15, 0.1, "gold", axis="y", verts=48, tube_verts=6, name=name + "_ring")


def rod(k, pts, name="rod"):
    """The thin gold rod down the left side: a bent gold tube held at its ends by clamps."""
    k.tube([(a, b, 0.0) for a, b in pts], 0.6, "gold", name=name)
    for (a, b) in (pts[0], pts[-1]):
        k.sphere(a, b, 0.75, "gold_deep", name=name + "_end", rings=10)
    for (a, b), (c, d) in zip(pts, pts[1:]):
        if abs(c - a) < 0.1 and abs(d - b) > 3: # a clamp ring halfway down each long straight run
            k.torus(a, (b + d) / 2, 0.62, 0.16, "gold_deep", axis="y", verts=16, tube_verts=6, name=name + "_clamp")
# -----------------------------------------------------------------------------------------------------------------------


def smooth(pts, n=4):
    """A Catmull-Rom curve through the points, n steps between each two."""
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [pts[-1]]


BELLY = [(26.2, 0.0)] + smooth([(26.3, 6.6), (26.8, 7.6), (28, 9.8), (30, 12.4), (32, 13.9), (34, 14.5), (38, 14.5),
                                (40, 13.9), (42, 12.3), (43.6, 10.2), (44.6, 8.4)]) + [(45.0, 0.0)]
BX, SQ = 16.5, 0.6 # the belly's axis and how flat it is toward the viewer


def belly_z(x, y):
    """The depth of the belly's front face at the picture point (x, y)."""
    for (ya, ra), (yb, rb) in zip(BELLY, BELLY[1:]):
        if ya <= y <= yb:
            r = ra + (rb - ra) * (y - ya) / max(1e-6, yb - ya)
            break
    else:
        return 0.0
    return SQ * math.sqrt(max(0.0, r * r - (x - BX) ** 2))


def on_belly(k, cx, cy, rr, w, mat, lift=0.0, name="ring"):
    """A ring of radius rr round (cx, cy) laid on the belly's face, w its thickness."""
    pts = []
    for i in range(41):
        t = 2 * math.pi * i / 40
        x, y = cx + rr * math.cos(t), cy - rr * math.sin(t)
        pts.append((x, y, belly_z(x, y) + lift))
    return k.tube(pts, w, mat, name=name)


def build(k):
    sonic_mats(k)
    cx = 12.5
    emitter(k, cx, 0.4)
    neck(k, cx, 2.1, 3.8)
    band(k, cx, 3.2, 4.4, 5.8, beads=(-35, 5, 45))
    d0, d1, r0, b0 = 4.0, 9.0, 7.5, 0.5
    drum(k, cx, d0, d1, r0, bulge=b0, name="drum_1")
    grooves(k, cx, [d0 + 1.1, d0 + 1.6, d1 - 1.3], [radius(d0, d1, r0, b0, y) for y in (d0 + 1.1, d0 + 1.6, d1 - 1.3)])
    seams(k, cx, d0, d1, r0, (-55, -12, 30, 70), b0)
    band(k, 13.0, 8.6, 9.9, 7.0, beads=(-40, 0, 40))
    d0, d1, r0, b0 = 9.5, 15.6, 7.0, 0.5
    drum(k, 13.0, d0, d1, r0, bulge=b0, name="drum_2")
    seams(k, 13.0, d0, d1, r0, (-35, 20, 65), b0)
    grooves(k, 13.0, [d1 - 1.3, d1 - 0.8], [radius(d0, d1, r0, b0, y) for y in (d1 - 1.3, d1 - 0.8)])
    band(k, 12.0, 15.2, 16.6, 3.7)
    # the carrying handle
    pts = [(9.2, 16.2), (19, 15.8), (23, 16.6), (25, 18.2), (25, 24), (21.6, 24.4), (19.4, 22.2), (16.6, 21.8),
           (15, 26.6), (10.4, 26.6), (9, 22)]
    k.shape(pts, 6.0, "sonic_grip", 1.2, name="handle")
    f = 3.0
    k.shape([(10.6, 17.6), (17.6, 17.4), (17.4, 20.6), (15.4, 21.0), (14.2, 24.8), (11.2, 24.8), (10.4, 21.8)], 0.4,
            "grip_dark", 0.15, z=f + 0.05, name="handle_panel")
    for i in range(5):
        yy = 18.4 + i * 1.3
        x1 = 17.0 if yy < 20.6 else 14.6
        k.tube([(11.0, yy, f + 0.3), (x1, yy, f + 0.3)], 0.17, "sonic_grip", name="handle_rib")
    k.groove(19.2, 16.4, 19.5, 21.8, f + 0.05, "sonic_navy", name="handle_seam")
    k.screw(21.0, 18.0, f, 0.34, "steel")
    k.screw(23.4, 19.0, f, 0.34, "steel")
    k.slots(21.0, 20.4, 24.0, 23.2, 4, "sonic_navy", 0.2, f + 0.05, "y", 0.3, name="handle_vent")
    # the collar coupling handle and body
    drum(k, 14.2, 23.4, 27.0, 2.3, round_=0.3, name="collar")
    grooves(k, 14.2, [24.4, 25.2, 26.0], 2.3, "collar_groove")
    rod(k, [(6.6, 15.4), (6.6, 21.6), (8.6, 23.6), (8.6, 26.4)])
    # the body
    k.lathe(BELLY, BX, "sonic_blue", 72, squash=SQ, name="belly")
    for y0, y1, r in ((26.0, 27.0, 7.0), (44.2, 45.6, 8.4)):
        drum(k, BX, y0, y1, r, "gold", SQ, 0.3, name="belly_band")
        k.torus(BX, (y0 + y1) / 2, r, 0.07, "gold_deep", axis="y", verts=48, tube_verts=6, squash=SQ, name="belly_line")
    for a in (-72, -60, 62, 74): # seams round its back, where the diaphragm is not
        t = math.radians(a)
        pts = []
        for y in (27.6, 30, 33, 36, 39, 42, 43.8):
            r = next(ra + (rb - ra) * (y - ya) / (yb - ya) for (ya, ra), (yb, rb) in zip(BELLY, BELLY[1:])
                            if ya <= y <= yb)
            pts.append((BX + r * math.sin(t), y, SQ * r * math.cos(t) - 0.03))
        k.tube(pts, 0.09, "sonic_navy", name="belly_seam")
    # the diaphragm on its face
    dx, dy = 17.6, 36.4
    on_belly(k, dx, dy, 7.4, 0.42, "sonic_blue", 0.15, "diaphragm_rim")
    on_belly(k, dx, dy, 7.95, 0.12, "sonic_navy", 0.0, "diaphragm_seam")
    for rr in (3.4, 5.8):
        on_belly(k, dx, dy, rr, 0.06, "sonic_line", 0.0, "diaphragm_groove")
    k.sphere(dx, dy, 1.0, "gold", z=belly_z(dx, dy) - 0.3, squash=0.6, rings=12, name="diaphragm_boss")
    k.torus(dx, dy, 1.05, 0.12, "gold_deep", axis="z", z=belly_z(dx, dy) - 0.05, verts=24, tube_verts=6,
            name="diaphragm_boss_rim")
