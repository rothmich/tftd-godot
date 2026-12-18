"""What is left of the alien sub's hull when a piece is destroyed: torn gold plates, dark-blue inner panels and brown
spars lying in a heap across the tile, a few pieces propped up at its east and west corners."""
import math, random
from mathutils import Matrix


def tilt(k, obj, c, ax, ay, az):
    """Turns a part about the point c (e, s, u) by ax, ay, az degrees about east, north and up."""
    p = k.to3(*c)
    r = Matrix.Rotation(math.radians(az), 4, "Z") @ Matrix.Rotation(math.radians(ay), 4, "Y") @ \
        Matrix.Rotation(math.radians(ax), 4, "X")
    obj.matrix_world = Matrix.Translation(p) @ r @ Matrix.Translation(-p) @ obj.matrix_world


def shard(k, rnd, e, s, size, mat, lift=0.0, steep=25):
    """A torn plate: a jagged outline a little thick, lying tilted about its middle."""
    n = rnd.randint(4, 6)
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / n
        r = size * rnd.uniform(0.5, 1.0)
        pts.append((e + r * math.cos(a), s + r * math.sin(a)))
    th = 0.03 if mat != "spar" else 0.05
    obj = k.prism(pts, lift, lift + th, mat, 0.006, "shard")
    tilt(k, obj, (e, s, lift), rnd.uniform(-steep, steep), rnd.uniform(-steep, steep), rnd.uniform(0, 360))
    return obj


def stump(k, rnd, e, s, h, mat, along):
    """A torn stump of hull wall still standing: a plate on edge, its top jagged."""
    n = 5
    w = 0.04 * n
    pts = [(0.0, 0.0)] + [((i + 0.5) / n * w, h * rnd.uniform(0.45, 1.0)) for i in range(n)] + [(w, 0.0)]
    ca, sa = math.cos(math.radians(along)), math.sin(math.radians(along))
    import bmesh
    bm = bmesh.new()
    th = 0.035
    A = [bm.verts.new(k.to3(e + x * ca, s + x * sa, u)) for x, u in pts]
    B = [bm.verts.new(k.to3(e + x * ca - th * sa, s + x * sa + th * ca, u)) for x, u in pts]
    bm.faces.new(A)
    bm.faces.new(B)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = k._obj("stump", bm, mat, False, 0.006)
    tilt(k, obj, (e, s, 0.0), rnd.uniform(-12, 12), rnd.uniform(-12, 12), 0)
    return obj


def build(k):
    k.material("gold", (210, 140, 20), 0.55, 0.45)
    k.material("bronze", (150, 102, 38), 0.5, 0.5)
    k.material("navy", (34, 46, 100), 0.4, 0.45)
    k.material("spar", (104, 72, 52), 0.4, 0.55)
    rnd = random.Random(305)
    mats = ["gold", "navy", "bronze", "navy", "spar", "gold", "navy", "bronze"]
    for i in range(56): # the heap over the floor
        e, s = rnd.uniform(0.04, 0.96), rnd.uniform(0.04, 0.96)
        shard(k, rnd, e, s, rnd.uniform(0.05, 0.1), mats[i % len(mats)], rnd.uniform(0.0, 0.05))
    # stumps of the wall still standing, along the north and west edges, highest at the east and west corners
    stump(k, rnd, 0.74, 0.03, 0.3, "bronze", 0)
    stump(k, rnd, 0.4, 0.02, 0.14, "navy", 0)
    stump(k, rnd, 0.03, 0.74, 0.22, "gold", 90)
    stump(k, rnd, 0.02, 0.42, 0.12, "navy", 90)
    for i in range(6): # bent spars
        e, s = rnd.uniform(0.2, 0.8), rnd.uniform(0.2, 0.8)
        a = rnd.uniform(0, math.pi)
        l = rnd.uniform(0.12, 0.25)
        k.bar((e - l * math.cos(a), s - l * math.sin(a), 0.02), (e + l * math.cos(a), s + l * math.sin(a), rnd.uniform(0.02, 0.1)),
              0.012, "spar", 8, "spar")
