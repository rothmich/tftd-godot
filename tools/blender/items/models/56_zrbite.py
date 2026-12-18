"""Zrbite: a long crystal of yellow alien mineral lying across the top of the frame, six-sided and pointed at both
ends, its upper facets bright lemon yellow, its lower ones a duller khaki-grey, its left point pale and glinting."""
import bmesh, math, random


def crystal(k, x0, x1, xa, xb, cy, r, mat_top, mat_low, z=0.0, seed=1, name="crystal"):
    """A six-sided prism along the picture's x from xa to xb, ending in points at x0 and x1; faces turned toward the
    top take mat_top, the rest mat_low. Its corners are jittered a little so it reads as rock, not glass."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    n = 6
    def ring(x):
        out = []
        for j in range(n):
            a = 2 * math.pi * j / n + math.pi / 6
            s = 1.0 + rnd.uniform(-0.08, 0.08)
            out.append(bm.verts.new(k.to3(x + rnd.uniform(-0.4, 0.4), cy - r * s * math.cos(a), z + r * s * math.sin(a))))
        return out
    tip0 = bm.verts.new(k.to3(x0, cy + 0.3, z))
    tip1 = bm.verts.new(k.to3(x1, cy + 0.3, z))
    ra, rb = ring(xa), ring(xb)
    for j in range(n):
        jj = (j + 1) % n
        bm.faces.new((tip0, ra[j], ra[jj]))
        bm.faces.new((ra[j], rb[j], rb[jj], ra[jj]))
        bm.faces.new((rb[j], tip1, rb[jj]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = k._obj(name, bm, mat_top, False, 0.0)
    obj.data.materials.append(k.mat(mat_low))
    for poly in obj.data.polygons:
        poly.material_index = 0 if poly.normal.y > 0.25 else 1
    return obj


def build(k):
    k.material("zrbite", (250, 240, 30), 0.15, 0.3, 0.25)
    k.material("zrbite_low", (190, 180, 90), 0.1, 0.55)
    k.material("zrbite_pale", (255, 252, 200), 0.05, 0.3, 0.3)
    crystal(k, 3.0, 29.2, 8.0, 24.0, 7.6, 4.6, "zrbite", "zrbite_low", seed=3, name="crystal")
    k.shape([(5.0, 7.0), (8.2, 3.4), (9.4, 3.6), (8.8, 8.0), (6.0, 8.6)], 0.6, "zrbite_pale", 0.1, z=4.2, name="glint")
    k.shape([(21.0, 3.2), (23.4, 3.2), (23.8, 4.8), (21.4, 4.4)], 0.6, "zrbite_pale", 0.1, z=4.0, name="glint_r")
