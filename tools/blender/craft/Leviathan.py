"""The Leviathan, X-COM's heavy combat transport, built in Blender from scratch for interception.

Modelled after the game's UFOpaedia painting (UP003): no human-looking sub
but a smooth sea-green slab of alien alloy, a manta ray's disc. Seen from above a broad "D": a round front, a fuller,
squarer back with rounded corners. Seen from the side a thin lens: a tall rim band all round, a low dome over it
with a sharp delta crest at the top, and under the rim an overhanging lip with the flat dark underside set in from it.
Under the belly: a long keel plate and two swept side plates in a shallow chevron, outlined by fine blue seams, and
four round drive pads in a trapezoid, each a pale rim, a dark well and a bright cyan-white lens: the forward pair
the wider, the aft pair the narrower (the painting's pair by the pod is the narrower one). One short pod juts from the
rim at the port quarter, beside the narrow aft pair (a weapon blister; the base picture and the painting show one,
on that side), two small green lights sit on the front rim either side of a flush emitter, and a dark, almost flush
window strip lies just behind the front rim on top.

Coordinates are Blender's, in metres: +Y the bow, +X starboard, +Z up, the origin on the centreline at the water
line, the hull a third out of the water. The combat hull uses a 1.3x scale for the larger transport.

build(k) models it into a craft_kit.Kit (as build_craft.py passes it), which joins, exports and records the extras
(see craft_kit.py). The hull is built here as one bmesh of its own (a disc is easier as rings round its outline than
from the kit's lofts along the length), with the kit's materials ("Leviathan_<finish>"). build() with no kit makes its
own and finishes it the same way. The shapes are original work: nothing is taken from the game's files.
"""
import math, os, sys
import bmesh, bpy
from mathutils import Vector

try:
    import craft_kit
except ImportError:   # run on its own: load the kit beside this script
    import importlib.util
    _spec = importlib.util.spec_from_file_location("craft_kit", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                                            "craft_kit.py"))
    craft_kit = importlib.util.module_from_spec(_spec)
    sys.modules["craft_kit"] = craft_kit
    _spec.loader.exec_module(craft_kit)
GLOW, GLOW_SOFT = craft_kit.GLOW, craft_kit.GLOW_SOFT

NAME = "LEVIATHAN"

# --- size ---------------------------------------------------------------------------------------------------------
HALF_W = 9.7        # half the span (the shoulders a touch fuller: about 20 m across)
HALF_L = 9.5        # half the length (the bow at +HALF_L)
Z_TOP = 1.40        # the dome's top, at the crest's foot
Z_BOTTOM = -2.42    # the keel plate's underside: the hull over 4 m thick, a third of it above the water line
Z_RIM_TOP = -0.58   # where the rim band meets the dome
Z_LIP = -1.95       # the lip under the rim band
Z_PLATE = -2.30     # the flat underside, set in from the rim
PLATE_IN = 0.85     # how far the underside is set in from the rim (about 0.04 x the width)
N = 112             # points round the outline

# name: (sRGB colour, metallic, roughness, emission strength[, alpha])
MATERIALS = {
    "hull": ((70, 122, 122), 0.6, 0.27, 0.0),          # the sea-green alloy of the dome and rim
    "hull_light": ((112, 166, 164), 0.7, 0.22, 0.0),   # highlights: the crest's facets, the pads' rims
    "hull_deep": ((34, 78, 84), 0.7, 0.28, 0.0),       # the lip under the rim, the pods' undersides
    "belly": ((15, 40, 45), 0.65, 0.32, 0.0),          # the very dark blue-green underside
    "belly_plate": ((22, 52, 60), 0.65, 0.3, 0.0),     # the keel and side plates let into it
    "seam": ((58, 122, 170), 0.3, 0.4, 0.0),            # the fine blue panel lines round the plates
    "well": ((6, 20, 24), 0.4, 0.5, 0.0),              # the dark wells round the pads, the emitter's mouth
    "pad": ((200, 245, 250), 0.0, 0.2, GLOW),          # the drive pads' cores: pale cyan-white
    "pad_halo": ((90, 190, 200), 0.0, 0.3, GLOW_SOFT), # the softer ring round each core
    "led_green": ((70, 235, 110), 0.0, 0.3, GLOW),     # the front rim's lights
    "emitter": ((120, 230, 220), 0.0, 0.3, GLOW),      # the flush emitter in the bow
    "window": ((18, 44, 52), 0.3, 0.06, 0.0),          # the dark window strip
}


# --- the outline --------------------------------------------------------------------------------------------------

def _superellipse(t):
    """The plan outline at parameter t (0 = starboard, pi/2 = the bow): an ellipse in front, squarer behind."""
    c, s = math.cos(t), math.sin(t)
    p = 2.0 if s >= 0 else 2.0 + 2.6 * (-s) ** 0.7
    x = HALF_W * math.copysign(abs(c) ** (2.0 / p), c)
    y = HALF_L * math.copysign(abs(s) ** (2.0 / p), s)
    # the front a touch fuller at the shoulders than a plain ellipse, the bow still a smooth arc
    if s > 0:
        x *= 1.0 + 0.04 * math.sin(2 * t) ** 2
    return x, y


OUTLINE = [_superellipse(2 * math.pi * i / N) for i in range(N)]


def _normals(pts):
    out = []
    n = len(pts)
    for i in range(n):
        ax, ay = pts[i - 1]
        bx, by = pts[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        l = math.hypot(dx, dy) or 1.0
        out.append((dy / l, -dx / l))   # counter-clockwise outline: outward is the tangent turned clockwise
    return out


NORMALS = _normals(OUTLINE)


def ring_offset(d, z):
    """The outline moved d metres inward (negative: outward), at height z."""
    return [(x - nx * d, y - ny * d, z) for (x, y), (nx, ny) in zip(OUTLINE, NORMALS)]


def ring_scaled(s, z, base=None):
    """The outline (or base, a ring of x, y points) scaled by s about the middle, at height z."""
    pts = base or OUTLINE
    return [(p[0] * s, p[1] * s, z) for p in pts]


DOME_BASE = [(x, y) for x, y, _ in ring_offset(0.32, 0.0)]   # the dome rises from just inside the rim's shoulder
Z_DOME0 = Z_RIM_TOP + 0.16
DOME_H = Z_TOP - Z_DOME0


def dome_z(s):
    """The dome's height at scale s of its base outline (1 at the shoulder, 0 at the middle)."""
    s = min(max(s, 0.0), 1.0)
    return Z_DOME0 + DOME_H * (1.0 - s ** 2.6) ** 0.62


def dome_s(x, y):
    """The scale of the dome's base outline through (x, y): found along the ray from the middle."""
    r = math.hypot(x, y)
    if r < 1e-6:
        return 0.0
    ang = math.atan2(y, x)
    # the base outline's radius in that direction: the nearest outline point's direction, interpolated
    best = None
    n = len(DOME_BASE)
    for i in range(n):
        ax, ay = DOME_BASE[i]
        bx, by = DOME_BASE[(i + 1) % n]
        a0, a1 = math.atan2(ay, ax), math.atan2(by, bx)
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        rel = (ang - a0 + math.pi) % (2 * math.pi) - math.pi
        if da != 0 and 0 <= rel / da <= 1:
            f = rel / da
            best = math.hypot(ax + (bx - ax) * f, ay + (by - ay) * f)
            break
    if best is None:
        best = HALF_W
    return r / best


def dome_at(x, y, lift=0.0):
    return (x, y, dome_z(dome_s(x, y)) + lift)


# --- mesh building ------------------------------------------------------------------------------------------------

class Mesh:
    """One bmesh for the whole hull, a material slot per finish."""

    def __init__(self):
        self.bm = bmesh.new()
        self.slots = []

    def slot(self, mat):
        if mat not in self.slots:
            self.slots.append(mat)
        return self.slots.index(mat)

    def face(self, pts, mat, smooth=True, out=None):
        """One face; out a direction it should face (its winding turned to suit)."""
        if out is not None:
            a, b, c = (Vector(p) for p in pts[:3])
            if (b - a).cross(c - a).dot(Vector(out)) < 0:
                pts = list(reversed(pts))
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = self.slot(mat)
        f.smooth = smooth
        return f

    def loft(self, rings, mats, closed=True, smooth=True):
        """Quads between successive rings (all of one count); mats one per band (or one for all)."""
        if isinstance(mats, str):
            mats = [mats] * (len(rings) - 1)
        vs = [[self.bm.verts.new(p) for p in r] for r in rings]
        n = len(rings[0])
        for k, (a, b) in enumerate(zip(vs, vs[1:])):
            idx = self.slot(mats[k])
            for j in range(n if closed else n - 1):
                jj = (j + 1) % n
                f = self.bm.faces.new((a[j], a[jj], b[jj], b[j]))
                f.material_index = idx
                f.smooth = smooth
        return vs

    def cap(self, ring_verts, mat, centre=None, flip=False, smooth=False):
        """Closes a ring: a fan to centre (a point) or one n-gon."""
        idx = self.slot(mat)
        vs = list(reversed(ring_verts)) if flip else list(ring_verts)
        if centre is None:
            f = self.bm.faces.new(vs)
            f.material_index = idx
            f.smooth = smooth
            return
        c = self.bm.verts.new(centre)
        n = len(vs)
        for j in range(n):
            f = self.bm.faces.new((vs[j], vs[(j + 1) % n], c))
            f.material_index = idx
            f.smooth = smooth

    def prism(self, poly, z0, z1, top_mat, side_mat, chamfer=0.0):
        """A plate on a plan outline (x, y, counter-clockwise) from z0 up to z1 (z1 < z0 for one hanging down),
        its far face chamfered in by chamfer."""
        down = z1 < z0
        cx = sum(p[0] for p in poly) / len(poly)
        cy = sum(p[1] for p in poly) / len(poly)
        inner = []
        for (x, y) in poly:
            dx, dy = cx - x, cy - y
            l = math.hypot(dx, dy) or 1.0
            inner.append((x + dx / l * chamfer, y + dy / l * chamfer))
        ring0 = [(x, y, z0) for x, y in poly]
        ring1 = [(x, y, z1) for x, y in inner]
        rings = [ring0, ring1] if not down else [ring1, ring0]
        vs = self.loft(rings, side_mat, smooth=False)
        if down:
            self.cap(vs[0], top_mat, flip=True)   # the face below, seen from below
        else:
            self.cap(vs[1], top_mat)
        return vs

    def lathe(self, cx, cy, profile, mats, n=24, axis_down=True, cz=0.0):
        """A solid of revolution about a vertical axis at (cx, cy): profile (r, z) points from the outside in;
        the last point on the axis (r = 0) closes it."""
        rings = []
        for r, z in profile:
            rr = max(r, 1e-4)
            rings.append([(cx + rr * math.cos(2 * math.pi * i / n), cy + rr * math.sin(2 * math.pi * i / n), cz + z)
                          for i in range(n)])
        if axis_down:
            rings = [list(reversed(r)) for r in rings]
        return self.loft(rings, mats)

    def obj(self, name, k):
        """The finished mesh as an object, its slots the kit k's materials."""
        me = bpy.data.meshes.new(name)
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.slots:
            me.materials.append(k.material(m, *MATERIALS[m]))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        try:
            me.set_sharp_from_angle(angle=math.radians(40))
        except Exception:
            pass
        return o


# --- the parts ----------------------------------------------------------------------------------------------------

def hull(m):
    """The body: underside plate, lip, rim band, shoulder and dome, one closed skin."""
    rings, mats = [], []

    def add(r, mat=None):
        rings.append(r)
        if mat is not None:
            mats.append(mat)

    # the lip: the rim band's underside, flat, the belly (see belly) hanging from its middle
    add(ring_offset(PLATE_IN + 0.4, Z_LIP))
    add(ring_offset(0.12, Z_LIP), "hull_deep")
    add(ring_offset(0.02, Z_LIP + 0.06), "hull_deep")
    # the rim band: upright and a little full, rolled over at the top into the shoulder
    add(ring_offset(-0.03, Z_LIP + 0.3), "hull")
    add(ring_offset(-0.07, (Z_LIP + Z_RIM_TOP) / 2), "hull")
    add(ring_offset(-0.04, Z_RIM_TOP - 0.22), "hull")
    add(ring_offset(0.03, Z_RIM_TOP - 0.05), "hull")
    add(ring_offset(0.14, Z_RIM_TOP + 0.03), "hull")
    # a shallow groove where the dome starts
    add(ring_offset(0.24, Z_RIM_TOP + 0.04), "hull")
    add(ring_offset(0.28, Z_RIM_TOP + 0.0), "hull_deep")
    add(ring_offset(0.32, Z_DOME0 - 0.06), "hull_deep")
    # the dome
    steps = [1.0, 0.985, 0.96, 0.92, 0.86, 0.79, 0.71, 0.62, 0.52, 0.42, 0.32, 0.22, 0.12, 0.05]
    for s in steps:
        add(ring_scaled(s, dome_z(s), DOME_BASE), "hull")
    vs = m.loft(rings, mats)
    m.cap(vs[0], "hull_deep", flip=True)
    m.cap(vs[-1], "hull", centre=(0.0, 0.0, Z_TOP), smooth=True)


BELLY_T = [0, 22, 45, 68, 90, 112, 135, 158, 180, 203, 226, 250, 270, 290, 314, 337]   # degrees round the outline


def belly(m):
    """The flat dark underside, set in from the rim under the lip: an angular plate, its corners on a line PLATE_IN
    inside the rim, so that it reads as a cut plate (as in the painting) under the smooth hull."""
    inner = ring_offset(PLATE_IN, 0.0)
    poly = []
    for t in BELLY_T:
        i = int(round(t / 360.0 * N)) % N
        poly.append((inner[i][0], inner[i][1]))
    m.prism(poly, Z_LIP + 0.01, Z_PLATE, "belly", "belly", chamfer=0.14)


def belly_plates(m):
    """The keel plate and the two swept side plates let into the underside, each ringed by a fine blue seam."""
    z = Z_PLATE
    depth = Z_BOTTOM - Z_PLATE  # negative: they hang below the underside
    # rear end of the keel: the underside's edge there, a little in
    rear = -HALF_L + PLATE_IN + 0.55
    keel = [(-2.1, 5.2), (-2.7, 1.0), (-2.7, -3.0), (-2.2, rear), (2.2, rear), (2.7, -3.0), (2.7, 1.0), (2.1, 5.2)]
    side_r = [(3.4, 0.2), (3.4, -3.4), (7.4, -6.7), (7.4, -3.9)]
    side_l = [(-x, y) for x, y in reversed(side_r)]
    for poly in (keel, side_r, side_l):
        m.prism(_grow(poly, 0.15), z + 0.001, z - 0.012, "seam", "seam")
        m.prism(poly, z + 0.001, z + depth, "belly_plate", "belly_plate", chamfer=0.1)
    # a seam down the keel plate's middle and a cross seam at its waist, as panel lines on it
    zb = Z_BOTTOM - 0.006
    m.face([(-0.05, 4.8, zb), (-0.05, rear + 0.3, zb), (0.05, rear + 0.3, zb), (0.05, 4.8, zb)], "seam", False, (0, 0, -1))
    m.face([(-2.4, -1.05, zb), (-2.4, -0.95, zb), (2.4, -0.95, zb), (2.4, -1.05, zb)], "seam", False, (0, 0, -1))


def _grow(poly, d):
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    out = []
    for (x, y) in poly:
        dx, dy = x - cx, y - cy
        l = math.hypot(dx, dy) or 1.0
        out.append((x + dx / l * d, y + dy / l * d))
    return out


# the four drive pads: the forward pair wide, the aft pair narrow, clear of the keel and side plates
PADS = [(-6.2, 3.6), (6.2, 3.6), (-4.6, -6.0), (4.6, -6.0)]


def pads(m):
    """Each drive pad: a pale raised bezel, a dark well and a bright domed lens, hanging from the underside."""
    z0 = Z_PLATE + 0.001
    for (x, y) in PADS:
        k = 1.12   # the pads a little over 2 m across: a tenth of the span
        prof = [(r * k, zz) for r, zz in [
            (1.08, z0), (1.02, z0 - 0.10), (0.92, z0 - 0.15), (0.84, z0 - 0.12),   # bezel
            (0.80, z0 - 0.05), (0.66, z0 - 0.04),                                  # the dark well
            (0.62, z0 - 0.08), (0.50, z0 - 0.10),                                  # the halo
            (0.36, z0 - 0.13), (0.18, z0 - 0.155), (0.0, z0 - 0.16),               # the lens
        ]]
        mats = ["hull_light", "hull_light", "hull_light", "well", "well", "pad_halo", "pad_halo", "pad", "pad", "pad"]
        m.lathe(x, y, prof, mats, n=28)


def crest(m):
    """The sharp delta crest on top of the dome: wide and low in front, peaking two thirds back, falling to a point."""
    fl, fr = (-2.45, 3.6), (2.45, 3.6)   # its base a quarter of the hull's width, as the base picture's lit delta
    nose = (0.0, 4.1)
    peak = (0.0, -1.8)
    tail = (0.0, -5.8)
    b = lambda p, lift=0.0: dome_at(p[0], p[1], lift - 0.03)
    top_n = b(nose, 0.22)
    top_p = b(peak, 0.68)
    # flanks: from the foot (fl / fr) up to the ridge (nose .. peak) and down to the tail
    for foot, sgn in ((fl, -1), (fr, 1)):
        mid = (foot[0] * 0.55, -0.6)
        f0 = b(foot)
        f1 = b(mid)
        t = b(tail)
        tris = [(f0, top_n, top_p), (f0, top_p, f1), (f1, top_p, t)]
        for tri in tris:
            m.face(tri, "hull_light", False, (sgn, 0, 1))
    # the front facet between the two feet and the ridge's nose
    m.face((b(fl), b(nose), top_n), "hull_light", False, (0, 1, 1))
    m.face((b(nose), b(fr), top_n), "hull_light", False, (0, 1, 1))


def rim_pods(m):
    """The short pod jutting from the rim at the port quarter, beside the narrow aft pair of pads: a weapon blister
    with a dark mouth and a green tip light forward. One only: the base picture shows it on one end of the rim, the
    other clean, and the painting one at its corner by the narrow pair."""
    for sgn in (-1,):
        cx, cy = sgn * 9.35, -5.6
        L, W = 3.4, 1.9
        z0, z1 = Z_PLATE + 0.05, Z_LIP + 0.45
        # a rounded slab: rings across its length, a rounded-rectangle section
        sec = []
        nq = 5
        r = 0.34
        hw, hh = W / 2, (z1 - z0) / 2
        zc = (z0 + z1) / 2
        for q, (qx, qz) in enumerate(((hw - r, hh - r), (-(hw - r), hh - r), (-(hw - r), -(hh - r)), (hw - r, -(hh - r)))):
            for i in range(nq):
                a = math.pi / 2 * (q + i / (nq - 1))
                sec.append((qx + r * math.cos(a), qz + r * math.sin(a)))
        rings = []
        for yy, sc in ((-L / 2, 0.80), (-L / 2 + 0.25, 0.97), (-L / 2 + 0.6, 1.0), (L / 2 - 0.6, 1.0),
                       (L / 2 - 0.2, 0.93), (L / 2, 0.72)):
            rings.append([(cx + px * sc, cy + yy, zc + pz * sc) for px, pz in reversed(sec)])
        mats = ["hull", "hull", "hull", "hull", "hull"]
        vs = m.loft(rings, mats)
        m.cap(vs[0], "hull_deep", flip=True)
        m.cap(vs[-1], "hull")
        # the dark mouth in the front face and a green light above it
        yf = cy + L / 2 + 0.005
        m.face([(cx - 0.4, yf, zc - 0.28), (cx + 0.4, yf, zc - 0.28), (cx + 0.4, yf, zc + 0.06),
                (cx - 0.4, yf, zc + 0.06)], "well", False, (0, 1, 0))
        m.face([(cx - 0.3, yf + 0.004, zc - 0.2), (cx + 0.3, yf + 0.004, zc - 0.2), (cx + 0.3, yf + 0.004, zc - 0.02),
                (cx - 0.3, yf + 0.004, zc - 0.02)], "emitter", False, (0, 1, 0))
        m.face([(cx - 0.12, yf, zc + 0.16), (cx + 0.12, yf, zc + 0.16), (cx + 0.12, yf, zc + 0.3),
                (cx - 0.12, yf, zc + 0.3)], "led_green", False, (0, 1, 0))


def _front_point(x):
    """The rim band's outermost point forward at x (its middle height)."""
    best = None
    for (px, py), (nx, ny) in zip(OUTLINE, NORMALS):
        if py > 0 and (best is None or abs(px - x) < abs(best[0] - x)):
            best = (px, py, nx, ny)
    return best


def bow_lights(m):
    """The two small green lights on the front rim either side of the middle, and the flush emitter between."""
    mid = (Z_LIP + Z_RIM_TOP) / 2
    for x, mat, w, h in ((-2.7, "led_green", 0.2, 0.15), (2.7, "led_green", 0.2, 0.15), (0.0, "emitter", 0.55, 0.22)):
        zc = mid - (0.35 if mat == "led_green" else 0.1)   # the green lights low on the band, as the base picture has them
        px, py, nx, ny = _front_point(x)
        ox, oy = px + nx * 0.085, py + ny * 0.085   # proud of the band's bulge
        tx, ty = -ny, nx                              # along the rim
        if mat == "emitter":
            ww, hh = w + 0.12, h + 0.1
            m.face([(ox - tx * ww, oy - ty * ww, zc - hh), (ox + tx * ww, oy + ty * ww, zc - hh),
                    (ox + tx * ww, oy + ty * ww, zc + hh), (ox - tx * ww, oy - ty * ww, zc + hh)], "well", False)
            ox, oy = ox + nx * 0.01, oy + ny * 0.01
        m.face([(ox - tx * w, oy - ty * w, zc - h), (ox + tx * w, oy + ty * w, zc - h),
                (ox + tx * w, oy + ty * w, zc + h), (ox - tx * w, oy - ty * w, zc + h)], mat, False)


def window(m):
    """A dark, almost flush window strip on top just behind the front rim."""
    cy, a, b = 6.9, 2.1, 0.36
    n = 24
    ring = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = a * math.cos(t), cy + b * math.sin(t)
        ring.append(dome_at(x, y, 0.035))
    c = dome_at(0.0, cy, 0.035)
    vs = [m.bm.verts.new(p) for p in ring]
    cv = m.bm.verts.new(c)
    idx = m.slot("window")
    for j in range(n):
        f = m.bm.faces.new((vs[j], vs[(j + 1) % n], cv))
        f.material_index = idx
        f.smooth = True


def build(k=None):
    """Makes the Leviathan in the current scene. With k (a craft_kit.Kit, as build_craft.py passes it) the hull goes in
    as k's one part, already at the water line (z = 0), for k.finish() to join and k.export() to write. Without, it
    makes a kit of its own and finishes it (the same top empty "Craft_LEVIATHAN" and extras as the export), returned."""
    own = k is None
    if own:
        k = craft_kit.Kit(NAME)
    m = Mesh()
    hull(m)
    belly(m)
    belly_plates(m)
    pads(m)
    crest(m)
    rim_pods(m)
    bow_lights(m)
    window(m)
    hull_obj = m.obj("Leviathan_Hull", k)
    scale = 1.3
    hull_obj.scale = (scale,) * 3
    k.parts.append(hull_obj)
    # Both racks bolt to the keel plate, between the four drive pads.
    for i, side in enumerate((1, -1), 1):
        k.marker(f"Hardpoint_{i}", (side * 1.85 * scale, 0, Z_BOTTOM * scale))
    for i, (x, y) in enumerate(PADS, 1):
        k.marker(f"Engine_{i}", (x * scale, y * scale, (Z_PLATE - .16) * scale))
    k.waterline(0.0)
    if own:
        k.finish()
        return k.top
    return None
