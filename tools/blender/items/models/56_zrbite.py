"""Zrbite: a long crystal of yellow alien mineral lying across the top of the frame, six-sided and terminated in
faceted points at both ends, translucent lemon yellow and faintly glowing, its prism faces uneven and chipped, with
hairline growth striations along it and a small twin crystal growing out of its back. Its lower facets are a duller khaki and its
underside is crusted with the khaki-grey rock it was broken from; its left point is pale and glinting."""
import bmesh, math, random


def crystal(k, x0, x1, xs, cy, r, mat, z=0.0, seed=1, name="crystal"):
    """A six-sided prism along the picture's x through the stations xs, ending in faceted points at x0 and x1.
    Its corners are jittered so it reads as grown rock, not cut glass."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    n = 6

    def ring(x, s=1.0, dx=0.4):
        out = []
        for j in range(n):
            a = 2 * math.pi * j / n + math.pi / 6
            q = s * (1.0 + rnd.uniform(-0.07, 0.07))
            out.append(bm.verts.new(k.to3(x + rnd.uniform(-dx, dx), cy - r * q * math.cos(a), z + r * q * math.sin(a))))
        return out
    rings = [ring(x) for x in xs]
    # the terminations: a ring of smaller facets, then the point, set a little off the axis
    cap0 = ring(x0 + (xs[0] - x0) * 0.45, 0.5, 0.3)
    cap1 = ring(x1 - (x1 - xs[-1]) * 0.45, 0.5, 0.3)
    tip0 = bm.verts.new(k.to3(x0, cy + 0.4, z + 0.3))
    tip1 = bm.verts.new(k.to3(x1, cy + 0.2, z - 0.2))
    seq = [cap0] + rings + [cap1]
    for j in range(n):
        jj = (j + 1) % n
        bm.faces.new((tip0, cap0[j], cap0[jj]))
        bm.faces.new((cap1[j], tip1, cap1[jj]))
        for ra, rb in zip(seq, seq[1:]):
            bm.faces.new((ra[j], rb[j], rb[jj], ra[jj]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return k._obj(name, bm, mat, False, 0.0)


def build(k):
    m = k.material("zrbite", (255, 240, 30), 0.0, 0.15, 0.35)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 0.35
    b.inputs["Coat Weight"].default_value = 0.6
    k.material("zrbite_pale", (255, 252, 210), 0.0, 0.2, 0.6)
    k.material("vein", (220, 190, 20), 0.0, 0.3, 0.2)
    k.material("zrbite_low", (200, 190, 96), 0.0, 0.4, 0.08)
    k.material("rock", (186, 176, 110), 0.0, 0.85)
    k.material("rock_dark", (122, 126, 120), 0.0, 0.9)
    obj = crystal(k, 3.2, 29.2, (8.0, 13.5, 18.5, 24.0), 7.4, 4.3, "zrbite", seed=3, name="crystal")
    # the twin growing out of the back, its point showing above the right shoulder
    twin = crystal(k, 15.0, 27.0, (18.0, 23.0), 6.0, 1.8, "zrbite", z=-2.2, seed=8, name="twin")
    k.turn(twin, -6, (21.0, 6.0))
    # growth striations along the upper faces
    for y, z in ((4.6, 2.6), (5.6, 3.5), (6.6, 4.0)):
        k.tube([(9.0, y, z), (16.0, y + 0.1, z + 0.1), (23.0, y, z)], 0.06, "vein", name="striation")
    # the left point's upper facets pale and glinting
    obj.data.materials.append(k.mat("zrbite_pale"))
    obj.data.materials.append(k.mat("zrbite_low"))
    for poly in obj.data.polygons:
        c = poly.center
        if c.x < 7.6 and c.y > 48 - 7.8:
            poly.material_index = 1
        elif poly.normal.y < -0.3:
            poly.material_index = 2
    # the rock crust it was broken from, clinging under the crystal
    rnd = random.Random(5)
    for i in range(14):
        x = 8.4 + i * 1.15 + rnd.uniform(-0.3, 0.3)
        y = 10.4 + rnd.uniform(-0.3, 0.6)
        rr = rnd.uniform(0.9, 1.4)
        k.sphere(x, y, rr, "rock" if i % 5 else "rock_dark", z=rnd.uniform(2.0, 2.6), squash=0.6, rings=6,
                 name="crust")
