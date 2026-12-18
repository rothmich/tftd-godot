"""M.C. Disrupter: an upright alien jewel-rod. At its top a faceted cyan crystal; under it a fluted gold collar with a
bead round its waist and a row of tiny gold pearls. In the middle a large six-sided cyan crystal, pointed at both
ends and glowing from within, a white light streak down its face, held by four gold claws in an oval gold cage with an inner bezel and a polished pearl stud at either side.
Below it a second gold collar with two red cabochon studs in bezels, and a cyan crystal foot."""
import bmesh, math


def spindle(k, cx, profile, mat, n=6, squash=0.75, name="crystal"):
    """A cut crystal along the picture's y: n facets round it, a ridge toward the viewer, radius by profile
    ((y, r) from top to bottom, ending in points), flat-shaded so every facet catches the light its own way."""
    bm = bmesh.new()
    rings = []
    for y, r in profile:
        if r <= 1e-4:
            rings.append([bm.verts.new(k.to3(cx, y, 0.0))])
            continue
        rings.append([bm.verts.new(k.to3(cx + r * math.cos(math.pi / 2 + 2 * math.pi * j / n), y,
                                         r * squash * math.sin(math.pi / 2 + 2 * math.pi * j / n))) for j in range(n)])
    for ra, rb in zip(rings, rings[1:]):
        for j in range(n):
            jj = (j + 1) % n
            if len(ra) == 1:
                bm.faces.new((ra[0], rb[jj], rb[j]))
            elif len(rb) == 1:
                bm.faces.new((ra[j], ra[jj], rb[0]))
            else:
                bm.faces.new((ra[j], ra[jj], rb[jj], rb[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, False, 0.0)


def oval_ring(k, cx, cy, rx, ry, r, mat, name="ring", n=48, m=12, squash=0.8):
    """A ring (torus) of tube radius r round an ellipse in the picture plane."""
    bm = bmesh.new()
    rings = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        nx, ny = c / rx, s / ry
        l = math.hypot(nx, ny)
        nx, ny = nx / l, ny / l
        rings.append([bm.verts.new(k.to3(cx + rx * c + r * math.cos(b) * nx, cy + ry * s + r * math.cos(b) * ny,
                                         r * math.sin(b) * squash)) for b in (2 * math.pi * j / m for j in range(m))])
    for i in range(n):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(m):
            jj = (j + 1) % m
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0)


def collar(k, cx, y0, y1, r, name):
    """A fluted gold collar between y0 and y1, a bead round its waist and a row of pearls along it."""
    h = y1 - y0
    k.lathe([(y0, 2.4), (y0 + 0.06 * h, 3.4), (y0 + 0.18 * h, 4.6), (y0 + 0.33 * h, r - 0.5), (y0 + 0.55 * h, r),
             (y0 + 0.75 * h, r - 0.5), (y0 + 0.9 * h, 4.4), (y1, 3.0)], cx, "amber", squash=0.75, verts=40, name=name)
    yw = y0 + 0.55 * h
    k.torus(cx, yw, r, 0.3, "amber_dark", axis="y", squash=0.7, name=name + "_bead")
    for i in range(7):
        a = math.radians(20 + i * 23.3)
        k.sphere(cx + (r + 0.15) * math.cos(a), yw, 0.32, "gold", z=(r + 0.15) * math.sin(a) * 0.7, name="pearl")


def build(k):
    m = k.material("crystal", (40, 205, 250), 0.0, 0.05, 0.3)
    m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
    k.material("core", (120, 240, 255), 0.0, 0.3, 2.0)
    k.material("amber", (255, 180, 24), 0.3, 0.26, 0.08)
    k.material("amber_dark", (220, 124, 10), 0.3, 0.32)
    k.material("pearl", (255, 252, 240), 0.0, 0.2, 0.4)
    cx = 8.0
    spindle(k, cx, [(4.4, 0.0), (5.4, 2.2), (6.6, 3.1), (8.0, 2.8), (9.4, 1.6)], "crystal", n=8, name="cap")
    collar(k, cx, 8.2, 14.8, 6.2, "collar_top")
    # the cage and its crystal
    oval_ring(k, cx, 22.6, 5.7, 7.9, 1.7, "amber", "cage")
    oval_ring(k, cx, 22.6, 4.3, 7.2, 0.45, "amber_dark", "bezel", squash=1.0)
    k.sphere(cx, 22.6, 2.2, "core", z=-0.6, squash=0.6, name="core")
    spindle(k, cx, [(15.0, 0.0), (17.4, 2.6), (20.4, 3.9), (22.8, 4.2), (25.2, 3.9), (28.0, 2.6), (30.2, 0.0)],
            "crystal", n=6, squash=0.8, name="crystal")
    k.tube([(cx - 0.7, 18.6, 2.3), (cx - 0.9, 22.6, 3.2), (cx - 0.7, 26.6, 2.3)], 0.22, "pearl", name="streak")
    for a in (0, 90, 180, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.tube([(cx + 5.2 * c, 22.6 + 7.4 * s, 0.9), (cx + 4.2 * c, 22.6 + 6.6 * s, 1.5),
                (cx + 3.4 * c, 22.6 + 5.6 * s, 1.6)], 0.32, "gold", name="claw")
    for side in (-1, 1):
        k.torus(cx + side * 6.0, 22.0, 0.75, 0.18, "amber_dark", axis="z", z=1.2, name="stud_rim")
        k.sphere(cx + side * 6.0, 22.0, 0.65, "pearl", z=1.3, squash=0.8, name="stud")
    collar(k, cx, 30.4, 36.6, 6.2, "collar_low")
    for x in (cx - 2.6, cx + 2.4):
        k.torus(x, 35.2, 0.95, 0.2, "gold", axis="z", z=3.6, name="cabochon_rim")
        k.sphere(x, 35.2, 0.85, "glow_red", z=3.5, squash=0.8, name="cabochon")
    spindle(k, cx, [(36.2, 1.6), (37.6, 2.9), (39.0, 3.1), (40.4, 2.2), (41.4, 0.0)], "crystal", n=8, name="foot")
