# Sculpting tools for the creatures and vehicles (one script each in creatures/), run by creature.py in Blender.
#
# A shape is a distance field: primitives are joined softly, cut and given materials and colours; a ready-made human body
# can be one of them. Meshing turns the field into an even mesh, then the surface gets relief, painted colour and the
# shade of its hollows. Everything is in sculpt space, in metres: x = the unit's right, y up from the sole, z forward.
# Colours are sRGB hex or tuples going in, linear inside.
import json, math, os, struct, zlib
import numpy as np
import openvdb as vdb
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
# Material slots of creature.gdshader
CLOTH, HARD, RUBBER, METAL, GLASS, LAMP, SKIN, WET, CLAW = range(9)
# Bones of a skinned body, in the order of RigPart
TORSO, ARM_L, ARM_R, FORE_L, FORE_R, THIGH_L, THIGH_R, SHIN_L, SHIN_R, HEAD = range(10)
SLOTS = ("skinned", "torso", "left_arm", "right_arm", "left_leg", "right_leg", "left_forearm", "right_forearm", "shell",
         "rude_hand_r", "rude_hand_l")


def lin(c):
    """'#rrggbb' or an sRGB triple 0..1 -> linear numpy triple."""
    if isinstance(c, str):
        c = [int(c.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def step(a, b, x):
    """Smoothstep; a > b runs downhill."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    """Blend colours (n,3) or values (n,) by t (n,)."""
    t = np.asarray(t)
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.ndim == 2 or b.ndim == 2 or (a.ndim == 1 and a.shape == (3,) and t.ndim == 1):
        t = t[..., None]
    return a + (b - a) * t


# ---- noise ----
def _hash(ix, iy, iz, s):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz.astype(np.int64) * 2147483647 + s * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((h ^ (h >> 13)) & 0xFFFFFF) / float(0xFFFFFF)


def noise(P, freq, seed=0):
    """Value noise 0..1 at points (n,3); freq in cycles per metre, may be a triple."""
    q = np.asarray(P) * np.asarray(freq, float)
    i = np.floor(q)
    f = q - i
    u = f * f * (3 - 2 * f)
    i = i.astype(np.int64)
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2])
                r = r + w * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return r


def fbm(P, freq, octaves=4, seed=0):
    s = a = 0.0
    amp, f = 0.5, np.asarray(freq, float)
    for o in range(octaves):
        s = s + amp * noise(P, f, seed + o * 17)
        a += amp
        amp *= 0.5
        f = f * 2.03
    return s / a


def cells(P, freq, seed=0, jitter=0.8):
    """Worley cells: (distance to the nearest centre, distance to the border 0.., random value of the cell), in cells."""
    q = np.asarray(P) * np.asarray(freq, float)
    i = np.floor(q).astype(np.int64)
    d1 = np.full(len(q), 9.0)
    d2 = np.full(len(q), 9.0)
    rid = np.zeros(len(q))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + (dx, dy, dz)
                o = np.stack([_hash(c[:, 0], c[:, 1], c[:, 2], seed + k) for k in (1, 2, 3)], 1)
                d = np.linalg.norm(c + 0.5 + (o - 0.5) * jitter - q, axis=1)
                near = d < d1
                d2 = np.where(near, d1, np.minimum(d2, d))
                rid = np.where(near, _hash(c[:, 0], c[:, 1], c[:, 2], seed + 9), rid)
                d1 = np.where(near, d, d1)
    return d1, d2 - d1, rid


# ---- primitives: functions of points (n,3) giving the distance, with a box ----
class Prim:
    def __init__(self, fn, lo, hi):
        self.fn, self.lo, self.hi = fn, np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float)

    def __call__(self, P):
        return self.fn(P)

    def mirrored(self):
        f = self.fn
        return Prim(lambda P: f(P * (-1, 1, 1)), (-self.hi[0], self.lo[1], self.lo[2]), (-self.lo[0], self.hi[1], self.hi[2]))

    def moved(self, d):
        f, d = self.fn, np.asarray(d, float)
        return Prim(lambda P: f(P - d), self.lo + d, self.hi + d)

    def turned(self, axis, degrees, about=(0, 0, 0)):
        R, c, f = rot(axis, degrees), np.asarray(about, float), self.fn
        cs = np.array([[(self.lo, self.hi)[(k >> a) & 1][a] for a in range(3)] for k in range(8)])
        cs = (cs - c) @ R.T + c
        return Prim(lambda P: f((P - c) @ R + c), cs.min(0), cs.max(0))

    def rough(self, fn, most):
        """Adds relief: fn(P) metres outward, at most `most` (cheap shapes only; for skin use Piece.relief)."""
        f = self.fn
        return Prim(lambda P: f(P) - fn(P), self.lo - most, self.hi + most)

    def shell(self, thick):
        f = self.fn
        return Prim(lambda P: np.abs(f(P)) - thick / 2, self.lo - thick, self.hi + thick)

    def cut_by(self, other, k=0.0):
        f, g = self.fn, other.fn
        return Prim(lambda P: smax(f(P), -g(P), k), self.lo, self.hi)

    def within(self, other, k=0.0):
        f, g = self.fn, other.fn
        return Prim(lambda P: smax(f(P), g(P), k), np.maximum(self.lo, other.lo - 0.05), np.minimum(self.hi, other.hi + 0.05))

    def plus(self, other, k=0.0):
        f, g = self.fn, other.fn
        return Prim(lambda P: smin(f(P), g(P), k), np.minimum(self.lo, other.lo), np.maximum(self.hi, other.hi))


def rot(axis, degrees):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = math.radians(degrees)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def smin(a, b, k):
    if k <= 1e-6:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def V3(*a):
    return np.asarray(a if len(a) > 1 else a[0], float)


def sphere(c, r):
    c = V3(c)
    return Prim(lambda P: np.linalg.norm(P - c, axis=1) - r, c - r, c + r)


def ellipsoid(c, r):
    c, r = V3(c), V3(r)

    def f(P):
        q = P - c
        k0 = np.linalg.norm(q / r, axis=1)
        k1 = np.linalg.norm(q / (r * r), axis=1)
        return np.where(k0 < 1e-6, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9))
    return Prim(f, c - r, c + r)


def box(c, half, bevel=0.0):
    c, b = V3(c), V3(half)

    def f(P):
        q = np.abs(P - c) - b + bevel
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - bevel
    return Prim(f, c - b, c + b)


def cone(a, b, ra, rb):
    """Round cone (capsule if ra == rb) between two points."""
    a, b = V3(a), V3(b)
    ba = b - a
    l2 = float(ba @ ba)
    if l2 < 1e-10:
        return sphere(a, max(ra, rb))
    rr = ra - rb
    a2 = l2 - rr * rr
    if a2 <= 1e-10:
        return sphere(a, ra) if ra > rb else sphere(b, rb)

    def f(P):
        pa = P - a
        y = pa @ ba
        z = y - l2
        x = pa * l2 - y[:, None] * ba
        x2 = (x * x).sum(1)
        y2, z2 = y * y * l2, z * z * l2
        k = math.copysign(1, rr) * rr * rr * x2
        return np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) / l2 - rb,
               np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) / l2 - ra,
                        (np.sqrt(np.maximum(x2 * a2 / l2, 0)) + y * rr) / l2 - ra))
    R = max(ra, rb)
    return Prim(f, np.minimum(a, b) - R, np.maximum(a, b) + R)


def cylinder(a, b, r, bevel=0.0, r2=None):
    """Flat-ended cylinder (or cone stump with r2) from a to b."""
    a, b = V3(a), V3(b)
    L = np.linalg.norm(b - a)
    u = (b - a) / L
    r2 = r if r2 is None else r2

    def f(P):
        pa = P - a
        t = pa @ u
        rad = np.linalg.norm(pa - t[:, None] * u, axis=1)
        dx = rad - (r + (r2 - r) * np.clip(t / L, 0, 1)) + bevel
        dy = np.abs(t - L / 2) - L / 2 + bevel
        return np.minimum(np.maximum(dx, dy), 0) + np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) - bevel
    R = max(r, r2)
    return Prim(f, np.minimum(a, b) - R, np.maximum(a, b) + R)


def torus(c, normal, R, r):
    c, n = V3(c), V3(normal)
    n = n / np.linalg.norm(n)

    def f(P):
        q = P - c
        h = q @ n
        return np.hypot(np.linalg.norm(q - h[:, None] * n, axis=1) - R, h) - r
    return Prim(f, c - R - r, c + R + r)


def tube(points, radii, flat=None):
    """A smooth limb, tentacle or tail through points (Catmull-Rom), with a radius at each; flat: (direction, factor)
    squashes it along that direction (factor < 1)."""
    p, r = resample(points, radii)
    lo, hi = (p - r[:, None]).min(0), (p + r[:, None]).max(0)
    fl = None
    if flat is not None:
        fl = (V3(flat[0]) / np.linalg.norm(flat[0]), flat[1])

    def f(P):
        best = np.full(len(P), 1e9)
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]
            ab = b - a
            t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
            q = P - a - t[:, None] * ab
            if fl:
                h = q @ fl[0]
                q = q + (h * (1 / fl[1] - 1))[:, None] * fl[0]
            best = np.minimum(best, np.linalg.norm(q, axis=1) - (r[i] + (r[i + 1] - r[i]) * t))
        return best * (fl[1] if fl else 1.0)
    return Prim(f, lo, hi)


def resample(points, radii, per=6):
    p = np.asarray(points, float)
    r = np.broadcast_to(np.asarray(radii, float), (len(p),)).copy()
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out, rad = [], []
    for i in range(1, len(q) - 2):
        for k in range(per):
            t = k / per
            a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            rad.append(r[i - 1] + (r[i] - r[i - 1]) * t)
    out.append(p[-1])
    rad.append(r[-1])
    return np.array(out), np.array(rad)


def plate(points, thick, bevel=0.004):
    """A flat web, fin or scute: a planar convex or concave polygon (3D points in order), `thick` metres thick."""
    p = np.asarray(points, float)
    c = p.mean(0)
    n = np.zeros(3)
    for i in range(len(p)):
        n += np.cross(p[i] - c, p[(i + 1) % len(p)] - c)
    n /= np.linalg.norm(n)
    u = p[0] - c
    u -= (u @ n) * n
    u /= np.linalg.norm(u)
    w = np.cross(n, u)
    poly = np.stack([(p - c) @ u, (p - c) @ w], 1)

    def f(P):
        q = P - c
        x, y, h = q @ u, q @ w, np.abs(q @ n) - thick / 2 + bevel
        d = np.full(len(P), 1e9)
        inside = np.zeros(len(P), bool)
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            e = b - a
            t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1]) / max(e @ e, 1e-12), 0, 1)
            d = np.minimum(d, np.hypot(x - a[0] - t * e[0], y - a[1] - t * e[1]))
            with np.errstate(divide='ignore', invalid='ignore'):
                cross = ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0])
            inside ^= cross
        s = np.where(inside, -d, d) + bevel
        return np.hypot(np.maximum(s, 0), np.maximum(h, 0)) + np.minimum(np.maximum(s, h), 0) - bevel
    return Prim(f, p.min(0) - thick, p.max(0) + thick)


def custom(fn, lo, hi):
    """Any distance function of points (n,3) within a box."""
    return Prim(fn, V3(lo), V3(hi))


# ---- the field ----
class Field:
    """What becomes one mesh. Order matters: each call works on what is there already."""

    def __init__(self, lo, hi, cell):
        self.h = cell
        self.lo = V3(lo) - 3 * cell
        self.n = np.ceil((V3(hi) - self.lo) / cell).astype(int) + 4
        self.d = np.full(self.n, 0.10, np.float32)  # distances are kept within 0.1 m
        self.ops = []  # (prim or grid, colour, material, bone, is_cut, sharpness)

    def _region(self, lo, hi, margin):
        a = np.clip(np.floor((lo - margin - self.lo) / self.h).astype(int), 0, self.n)
        b = np.clip(np.ceil((hi + margin - self.lo) / self.h).astype(int) + 1, 0, self.n)
        return a, b

    def _apply(self, prim, join, margin):
        a, b = self._region(prim.lo, prim.hi, margin)
        if (b <= a).any():
            return
        ax = [self.lo[k] + self.h * np.arange(a[k], b[k]) for k in range(3)]
        for i0 in range(0, len(ax[0]), 24):  # in slabs, for the memory
            xs = ax[0][i0:i0 + 24]
            G = np.stack(np.meshgrid(xs, ax[1], ax[2], indexing='ij'), -1).reshape(-1, 3)
            sl = (slice(a[0] + i0, a[0] + i0 + len(xs)), slice(a[1], b[1]), slice(a[2], b[2]))
            old = self.d[sl]
            new = np.clip(prim(G), -0.1, 0.1).reshape(old.shape)
            self.d[sl] = np.clip(join(old, new), -0.1, 0.1)

    def add(self, prim, k=0.02, color=None, mat=SKIN, bone=None, both=False, soft=0.004, tag=None):
        """Joins a shape with a blend of k metres. color: hex, or a function(P, N) -> linear (n,3). bone: for skinned
        bodies (None: like the nearest point of the human body). both: also its mirror image (bones swap sides).
        soft: how widely its colour runs into its neighbour's; 0.0015 for eyes and lips. tag: a name; Piece.tag(name) is
        then the share of each point that came from shapes of that name, for masks when painting."""
        for p, b in ((prim, bone),) + (((prim.mirrored(), MIRROR.get(bone, bone)),) if both else ()):
            self._apply(p, lambda o, n: smin(o, n, k), 0.1)  # distances reach 0.1: a later, wider blend needs them all
            self.ops.append((p, color, mat, b, False, soft, tag))
        return self

    def cut(self, prim, k=0.0, color=None, mat=None, both=False, tag=None):
        """Takes a shape away; with color or mat the cut surface gets them."""
        for p in (prim,) + ((prim.mirrored(),) if both else ()):
            self._apply(p, lambda o, n: smax(o, -n, k), 0.1)
            self.ops.append((p, color, mat, None, True, 0.003, tag))
        return self

    def keep(self, prim, k=0.0):
        """Keeps only what is inside the shape."""
        G = None
        for i0 in range(0, self.n[0], 24):
            xs = self.lo[0] + self.h * np.arange(i0, min(i0 + 24, self.n[0]))
            ys, zs = (self.lo[j] + self.h * np.arange(self.n[j]) for j in (1, 2))
            G = np.stack(np.meshgrid(xs, ys, zs, indexing='ij'), -1).reshape(-1, 3)
            sl = slice(i0, i0 + len(xs))
            self.d[sl] = np.clip(smax(self.d[sl], np.clip(prim(G), -0.1, 0.1).reshape(self.d[sl].shape), k), -0.1, 0.1)
        return self

    def add_mesh(self, verts, tris, k=0.0, color=None, mat=SKIN, bone=None, tag="body"):
        """Joins a closed mesh, e.g. Human().mesh()."""
        t = vdb.createLinearTransform(self.h)
        t.postTranslate(tuple(self.lo)) if hasattr(t, 'postTranslate') else t.translate(tuple(self.lo))
        band = int(math.ceil(0.1 / self.h))
        g = vdb.FloatGrid.createLevelSetFromPolygons(np.asarray(verts, np.float64), triangles=np.asarray(tris, np.uint32),
                                                     transform=t, halfWidth=band)
        a = np.full(self.n, 0.1, np.float32)
        g.copyToArray(a)
        a = np.clip(a, -0.1, 0.1)
        prim = Prim(lambda P, a=a: self.sample(P, a), V3(verts.min(0)), V3(verts.max(0)))
        self.d = np.clip(smin(self.d, a, k), -0.1, 0.1).astype(np.float32)
        self.ops.append((prim, color, mat, bone, False, 0.004, tag))
        return self

    def sample(self, P, a=None):
        a = self.d if a is None else a
        q = (np.asarray(P) - self.lo) / self.h
        q = np.clip(q, 0, self.n - 1.001)
        i = q.astype(int)
        f = q - i
        r = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                    r = r + w * a[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz]
        return r

    def gradient(self, P):
        e = self.h
        g = np.stack([self.sample(P + e * np.eye(3)[k]) - self.sample(P - e * np.eye(3)[k]) for k in range(3)], 1)
        return g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]

    def mesh(self, slot, human=None, drop=0.01):
        """Finishes the field: returns a Piece. slot: one of SLOTS. drop: loose bits smaller than this share vanish."""
        g = vdb.FloatGrid(0.1)
        g.copyFromArray(self.d)
        g.gridClass = vdb.GridClass.LEVEL_SET
        pts, quads = g.convertToQuads(isovalue=0.0)
        P = np.asarray(pts, float) * self.h + self.lo
        Q = np.asarray(quads, int)
        for _ in range(3):  # even out, then back onto the surface
            S, C = np.zeros_like(P), np.zeros(len(P))
            for a in range(4):
                i, j = Q[:, a], Q[:, (a + 1) % 4]
                np.add.at(S, i, P[j]); np.add.at(S, j, P[i]); np.add.at(C, i, 1); np.add.at(C, j, 1)
            P = P * 0.6 + 0.4 * S / np.maximum(C, 1)[:, None]
            for _ in range(2):
                P = P - self.gradient(P) * np.clip(self.sample(P), -self.h, self.h)[:, None]
        # the shorter diagonal
        d1 = np.linalg.norm(P[Q[:, 0]] - P[Q[:, 2]], axis=1) <= np.linalg.norm(P[Q[:, 1]] - P[Q[:, 3]], axis=1)
        T = np.where(np.repeat(d1, 2)[:, None], np.stack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]], 1).reshape(-1, 3),
                     np.stack([Q[:, [1, 2, 3]], Q[:, [1, 3, 0]]], 1).reshape(-1, 3))
        # all faces outward
        fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        if (fn * self.gradient(P[T].mean(1))).sum() < 0:
            T = T[:, ::-1]
        P, T = drop_loose(P, T, drop)
        pc = Piece(slot, P, T, self.h)
        pc.paint_from(self.ops, human)
        return pc


MIRROR = {ARM_L: ARM_R, ARM_R: ARM_L, FORE_L: FORE_R, FORE_R: FORE_L, THIGH_L: THIGH_R, THIGH_R: THIGH_L, SHIN_L: SHIN_R, SHIN_R: SHIN_L}


def join(slot, pieces):
    """Several pieces as one, for the skinned body: the file holds one mesh for each slot."""
    out = Piece(slot, np.vstack([p.P for p in pieces]),
                np.vstack([p.T + k for p, k in zip(pieces, np.cumsum([0] + [len(p.P) for p in pieces]))]), pieces[0].h)
    for name in ("rgb", "mats", "W", "N"):
        setattr(out, name, np.vstack([getattr(p, name) for p in pieces]))
    out.ao = np.concatenate([p.ao for p in pieces])
    return out


def drop_loose(P, T, share):
    root = np.arange(len(P))
    while True:
        m = root[T].min(1)
        new = root.copy()
        for k in range(3):
            np.minimum.at(new, T[:, k], m)
        new = new[new]
        if (new == root).all():
            break
        root = new
    lab, cnt = np.unique(root[T[:, 0]], return_counts=True)
    T = T[np.isin(root[T[:, 0]], lab[cnt >= share * len(T)])]
    used = np.unique(T)
    back = np.full(len(P), -1)
    back[used] = np.arange(len(used))
    return P[used], back[T]


# ---- a finished surface ----
class Piece:
    def __init__(self, slot, P, T, h):
        assert slot in SLOTS, slot
        self.slot, self.P, self.T, self.h = slot, P, T, h
        n = len(P)
        self.rgb = np.full((n, 3), 0.5)
        self.mats = np.zeros((n, 9))
        self.W = np.zeros((n, 10))
        self.ao = np.ones(n)
        self.tags = {}
        self.renormal()

    def renormal(self):
        a, b, c = (self.P[self.T[:, k]] for k in range(3))
        f = np.cross(b - a, c - a)
        N = np.zeros_like(self.P)
        for k in range(3):
            np.add.at(N, self.T[:, k], f)
        self.N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]

    def smooth_values(self, v, passes=1):
        """Averages a value (n,) or (n,k) over neighbouring points."""
        e = np.vstack([self.T[:, [0, 1]], self.T[:, [1, 2]], self.T[:, [2, 0]]])
        for _ in range(passes):
            s, c = np.array(v, float), np.ones(len(v))
            np.add.at(s, e[:, 0], v[e[:, 1]]); np.add.at(s, e[:, 1], v[e[:, 0]])
            np.add.at(c, e[:, 0], 1); np.add.at(c, e[:, 1], 1)
            v = s / (c[:, None] if s.ndim == 2 else c)
        return v

    def paint_from(self, ops, human):
        """Colour, material and bones from the shapes the surface came from."""
        n = len(self.P)
        D = np.full((len(ops), n), 9.0)
        for k, (prim, color, mat, bone, is_cut, soft, tag) in enumerate(ops):
            near = ((self.P > prim.lo - 0.08) & (self.P < prim.hi + 0.08)).all(1)
            if not near.any():
                continue
            idx = np.flatnonzero(near)
            d = prim(self.P[idx])
            if is_cut:
                if color is None and mat is None:
                    continue
                v = np.where(np.abs(d) < 1.5 * self.h, np.abs(d) - 0.003, 9.0)
            else:
                v = np.where(d < 0, np.minimum(-d, 0.03), d)  # deep inside a shape is not its surface
            # nor is a place where the shape's own surface faces elsewhere: it only passes through there
            c = np.flatnonzero(np.abs(d) < 0.02)
            if len(c):
                e, Pc = 0.4 * self.h, self.P[idx[c]]
                g = np.stack([prim(Pc + e * np.eye(3)[j]) - prim(Pc - e * np.eye(3)[j]) for j in range(3)], 1)
                g /= np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]
                face = (g * self.N[idx[c]]).sum(1) * (-1 if is_cut else 1)
                v[c] += 0.03 * step(0.45, -0.1, face)
            D[k, idx] = v
        best = D.min(0)
        base = np.zeros((n, 3)); wsum = np.zeros(n)
        bw = np.zeros((n, 10)); bsum = np.zeros(n)
        last_color = {}
        hw = human.weights_at(self.P) if human is not None else None
        for k, (prim, color, mat, bone, is_cut, soft, tag) in enumerate(ops):
            w = np.exp(-np.maximum(D[k] - best, 0) / max(soft, 1e-4)) * (D[k] < 8)
            if not (w > 1e-4).any():
                continue
            c = color
            if callable(c):
                c = c(self.P, self.N)
            elif c is None:
                c = lin('#808080')
            else:
                c = lin(c)
            base += np.broadcast_to(c, (n, 3)) * w[:, None]
            wsum += w
            if tag:
                self.tags[tag] = self.tags.get(tag, 0) + w
            self.mats[:, SKIN if mat is None else mat] += w
            if not is_cut:
                wb = np.exp(-np.maximum(D[k] - best, 0) / 0.02) * (D[k] < 8)
                if bone is None:
                    bw += (hw if hw is not None else np.eye(10)[TORSO]) * wb[:, None]
                else:
                    bw[:, bone] += wb
                bsum += wb
        self.rgb = base / np.maximum(wsum, 1e-9)[:, None]
        self.tags = {t: np.clip(w / np.maximum(wsum, 1e-9), 0, 1) for t, w in self.tags.items()}
        self.mats /= np.maximum(self.mats.sum(1), 1e-9)[:, None]
        self.W = bw / np.maximum(bsum, 1e-9)[:, None]
        lost = self.W.sum(1) < 0.5
        self.W[lost] = np.eye(10)[TORSO]

    def shade(self, others=(), rays=32, reach=0.45):
        """Bakes how open each point is to the light, 0 hollow .. 1 free. others: pieces that also cast shade."""
        Vs, Ts, base = [], [], 0
        for p in (self,) + tuple(others):
            Vs.append(p.P); Ts.append(p.T + base); base += len(p.P)
        V, T = np.vstack(Vs), np.vstack(Ts)
        tree = BVHTree.FromPolygons(V.tolist(), T.tolist())
        # every point with a share of the directions, then averaged: enough for a soft shade
        k = np.arange(rays) + 0.5
        phi, z = 2.39996 * k, np.sqrt(1 - k / rays)  # cosine weighted
        r = np.sqrt(1 - z * z)
        local = np.stack([r * np.cos(phi), r * np.sin(phi), z], 1)
        up = np.where(np.abs(self.N[:, :1]) < 0.8, np.array([[1.0, 0, 0]]), np.array([[0, 1.0, 0]]))
        X = np.cross(up, self.N); X /= np.linalg.norm(X, axis=1)[:, None]
        Y = np.cross(self.N, X)
        ao = np.zeros(len(self.P))
        O = self.P + self.N * 0.004
        per = 8
        for i in range(len(self.P)):
            hit = 0.0
            o = Vector(O[i])
            for j in range(per):
                l = local[(i * 5 + j * (rays // per)) % rays]
                d = X[i] * l[0] + Y[i] * l[1] + self.N[i] * l[2]
                q = tree.ray_cast(o, Vector(d), reach)
                if q[0] is not None:
                    hit += 1 - (q[3] / reach) ** 1.0
            ao[i] = 1 - hit / per
        self.ao = np.clip(self.smooth_values(ao, 3), 0.05, 1)
        return self

    def relief(self, fn, where=None):
        """Moves the surface along its normals by fn(P, N) metres (n,), weighted by where (n,). At this mesh size only
        relief broader than about 2.5 cells holds; anything finer belongs to the shader (uniforms scale_size ...)."""
        d = fn(self.P, self.N)
        if where is not None:
            d = d * where
        self.P = self.P + self.N * d[:, None]
        self.renormal()
        return self

    def curvature(self, passes=2):
        """-1 sharp creases .. 0 flat .. 1 sharp ridges, for wear, dirt and painted light."""
        e = np.vstack([self.T[:, [0, 1]], self.T[:, [1, 2]], self.T[:, [2, 0]]])
        s, c = np.zeros_like(self.P), np.zeros(len(self.P))
        np.add.at(s, e[:, 0], self.P[e[:, 1]]); np.add.at(s, e[:, 1], self.P[e[:, 0]])
        np.add.at(c, e[:, 0], 1); np.add.at(c, e[:, 1], 1)
        lap = ((self.P - s / np.maximum(c, 1)[:, None]) * self.N).sum(1) / self.h
        return np.clip(self.smooth_values(lap, passes) * 8, -1, 1)

    def tag(self, name):
        """Share of the shapes added with this tag (n,)."""
        return self.tags.get(name, np.zeros(len(self.P)))

    def mat(self, m):
        """Share of a material (n,)."""
        return self.mats[:, m]


# ---- the human body under an alien ----
class Human:
    """The CC0 male, 2.60 m to the crown, arms hanging 7 degrees out. Reshape it, then field.add_mesh(*h.mesh()).
    Coordinates of the plain body: crown 2.60, chin 2.28, shoulders y 2.00 x 0.335, elbows y 1.65, wrists y 1.36,
    navel 1.55, hips y 1.33 x 0.125, knees y 0.74, ankles y 0.15, chest front z 0.17, back z -0.22.
    woman: the CC0 female at the same 2.60 m, shoulders x 0.285; `tall` is what to scale her by in the end.
    level: how often the mesh is refined (1: 5 mm in the face, 14 mm on the body; each level halves it).
    head_mesh() gives the head with its eyes as it is, for faces finer than a field."""

    def __init__(self, woman=False, level=1):
        import sys
        old = sys.argv
        sys.argv = [old[0], "--", "x", str(level)] + (["woman"] if woman else [])
        g = {"__file__": os.path.join(HERE, "human_base.py")}
        exec(compile(open(os.path.join(HERE, "human_base.py"), encoding="utf8").read(), "human_base.py", "exec"), g)
        sys.argv = old
        part = np.array(g["PART"])
        self.woman, self.tall, self.shoulder_x = woman, g["TALL"], g["SHOULDER_X"]
        all_v, all_t = np.array([tuple(v) for v in g["V"]]), np.array(g["I"]).reshape(-1, 3)
        self._whole = all_v, all_t[(part[all_t] < 2).all(1)], part
        keep = part == 0
        back = np.cumsum(keep) - 1
        tri = np.array(g["I"]).reshape(-1, 3)
        self.T = back[tri[keep[tri].all(1)]]
        self.V = np.array([tuple(v) for v in g["V"]])[keep]
        self.V0 = self.V.copy()  # the plain body, for masks
        w7 = np.zeros((len(part), 7))
        for k in range(4):
            np.add.at(w7, (np.arange(len(part)), np.array(g["BONES"])[:, k]), np.array(g["WEIGHTS"])[:, k] / 255)
        w7 = w7[keep]
        self.arm = w7[:, 1] + w7[:, 2] + w7[:, 3] + w7[:, 4]  # 1 on the arms and hands
        self.fore = w7[:, 3] + w7[:, 4]
        self.leg = w7[:, 5] + w7[:, 6]
        self.arm_t = np.array(g["ARM_T"])[keep] / g["arm_len"]  # along the arm: 0 shoulder .. 1 wrist .. 1.3 finger tips
        low = lambda p: np.array(tuple(g["lower"](p, Vector((0, 1, 0)), 1.0, 1)[0]))
        self.J = {"shoulder": V3(tuple(g["shoulder"])), "elbow": low(g["elbow"]), "wrist": low(g["wrist"]),
                  "palm": low(g["shoulder"] + g["axis"] * (g["arm_len"] + 0.09)), "hip": V3(tuple(g["hip"])),
                  "knee": V3(0.16, 0.74, -0.03), "neck": V3(0.0, 2.23, -0.02)}
        self._w7 = w7
        self._tree = None

    def _all(self, fn):
        """Applies fn(P, plain, arm, leg, arm_t) to the points and the joints alike."""
        names = list(self.J)
        jp = np.array([self.J[k] for k in names])
        arm = np.array([1.0 if k in ("elbow", "wrist", "palm", "shoulder") else 0.0 for k in names])
        leg = np.array([1.0 if k == "knee" else 0.0 for k in names])
        at = np.array([{"shoulder": 0, "elbow": 0.55, "wrist": 1, "palm": 1.13}.get(k, 0) for k in names])
        if not hasattr(self, "_jp0"):
            self._jp0 = jp.copy()
        jn = fn(jp.copy(), self._jp0, arm, leg, at)
        self.V = fn(self.V.copy(), self.V0, self.arm, self.leg, self.arm_t)
        self.J = {k: jn[i] for i, k in enumerate(names)}
        self._tree = None

    def heights(self, knots_from, knots_to):
        """Stretches the body vertically: y values knots_from (of its present state) move to knots_to."""
        def f(P, p0, arm, leg, at):
            P[:, 1] = np.interp(P[:, 1], knots_from, knots_to)
            return P
        self._all(f)

    def trunk(self, ys, width, depth, shift=None):
        """Scales the trunk and head about the middle: factors for x (width) and z (depth) at heights ys of the plain
        body, and an optional shift in z. Shoulders and arms ride along with the trunk at shoulder height."""
        def f(P, p0, arm, leg, at):
            y = np.where(arm > 0.5, np.minimum(p0[:, 1], 2.0) * 0 + 2.0, p0[:, 1])
            y = p0[:, 1] * (1 - arm) + 2.0 * arm
            w, d = np.interp(y, ys, width), np.interp(y, ys, depth)
            z0 = -0.03
            # arms move as a whole, without getting thicker
            ax = np.sign(P[:, 0]) * 0.335
            x = P[:, 0] * w * (1 - arm) + (P[:, 0] + ax * (w - 1)) * arm
            z = (z0 + (P[:, 2] - z0) * d) * (1 - arm) + P[:, 2] * arm
            # hips carry the legs: below 1.30 nothing but a sideways move
            lg = np.clip(leg, 0, 1)
            x = x * (1 - lg) + (P[:, 0] + np.sign(P[:, 0]) * 0.125 * (np.interp(1.33, ys, width) - 1)) * lg
            z = z * (1 - lg) + P[:, 2] * lg
            P[:, 0] = x
            P[:, 2] = z + (np.interp(y, ys, shift) if shift is not None else 0)
            return P
        self._all(f)

    def arms(self, ts, girth, length=1.0):
        """Thickness of the arms at places ts (0 shoulder, 0.55 elbow, 1 wrist, 1.3 finger tips) and their length."""
        sh, el, wr = self.J["shoulder"].copy(), self.J["elbow"].copy(), self.J["wrist"].copy()

        def f(P, p0, arm, leg, at):
            s = np.where(P[:, 0] < 0, -1.0, 1.0)
            q = P * np.stack([s, np.ones(len(P)), np.ones(len(P))], 1)
            t = np.clip(at, 0, 1.4)
            on = np.where((t < 0.55)[:, None], sh + (el - sh) * (t / 0.55)[:, None], el + (wr - el) * ((t - 0.55) / 0.45)[:, None])
            g = np.interp(at, ts, girth)
            new = on + (q - on) * g[:, None] + (on - sh) * (length - 1)
            new = q + (new - q) * arm[:, None]
            return new * np.stack([s, np.ones(len(P)), np.ones(len(P))], 1)
        self._all(f)

    def legs(self, ys, girth):
        """Thickness of the legs at heights ys of the plain body (foot 0 .. hip 1.35)."""
        cs = {}
        for s in (-1, 1):
            m = (self.leg > 0.5) & (self.V0[:, 0] * s > 0)
            yy = np.arange(0.16, 1.30, 0.04)
            cs[s] = (yy, np.array([self.V[m & (np.abs(self.V0[:, 1] - y) < 0.03)][:, [0, 2]].mean(0) for y in yy]))

        def f(P, p0, arm, leg, at):
            for s in (-1, 1):
                m = np.where(p0[:, 0] < 0, -1, 1) == s
                yy, c = cs[s]
                cx, cz = np.interp(p0[m, 1], yy, c[:, 0]), np.interp(p0[m, 1], yy, c[:, 1])
                g = 1 + (np.interp(p0[m, 1], ys, girth) - 1) * leg[m]
                P[m, 0] = cx + (P[m, 0] - cx) * g
                P[m, 2] = cz + (P[m, 2] - cz) * g
            return P
        self._all(f)

    def spread_legs(self, degrees):
        """Feet further apart, turning about the hips; the soles stay flat."""
        hip = self.J["hip"].copy()

        def f(P, p0, arm, leg, at):
            s = np.where(p0[:, 0] < 0, -1.0, 1.0)
            P[:, 0] += s * leg * np.maximum(hip[1] - P[:, 1], 0) * math.tan(math.radians(degrees))
            return P
        self._all(f)

    def hunch(self, y0, degrees):
        """Call it before heights(). Bends the back forward above the plain height y0, spread over 0.6 m; arms keep hanging from the shoulders."""
        sh0 = self.J["shoulder"].copy()

        def bend(P, y):
            a = np.radians(degrees) * step(y0, y0 + 0.6, y)
            c = V3(0, y0 + 0.1, -0.05)
            r = P - c
            q = r.copy()
            q[:, 1] = r[:, 1] * np.cos(a) - r[:, 2] * np.sin(a)
            q[:, 2] = r[:, 1] * np.sin(a) + r[:, 2] * np.cos(a)
            return q + c

        def f(P, p0, arm, leg, at):
            q = bend(P, p0[:, 1])
            s0 = np.tile(sh0, (len(P), 1))
            moved = bend(s0, np.full(len(P), 2.0)) - s0
            moved[:, 0] = 0
            return q * (1 - arm[:, None]) + (P + moved) * arm[:, None]
        self._all(f)

    def mesh(self):
        return self.V, self.T

    def normals(self):
        f = np.cross(self.V[self.T[:, 1]] - self.V[self.T[:, 0]], self.V[self.T[:, 2]] - self.V[self.T[:, 0]])
        N = np.zeros_like(self.V)
        for k in range(3):
            np.add.at(N, self.T[:, k], f)
        return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]

    def head_mesh(self, above):
        """(P, T, eye) of the plain body's head with its eyes, cut off at the height `above`; eye: 1 on the eyeballs."""
        V, T, part = self._whole
        T = T[(V[T][:, :, 1] > above).all(1)]
        used = np.unique(T)
        back = np.full(len(V), -1)
        back[used] = np.arange(len(used))
        return V[used], back[T], (part[used] == 1).astype(float)

    def soften(self, passes, where=None):
        """Melts the muscles away: passes of smoothing, weighted by where (n,)."""
        e = np.vstack([self.T[:, [0, 1]], self.T[:, [1, 2]], self.T[:, [2, 0]]])
        c = np.zeros(len(self.V))
        np.add.at(c, e[:, 0], 1); np.add.at(c, e[:, 1], 1)
        w = 0.5 * (np.ones(len(self.V)) if where is None else where)[:, None]
        for _ in range(passes):
            s = np.zeros_like(self.V)
            np.add.at(s, e[:, 0], self.V[e[:, 1]]); np.add.at(s, e[:, 1], self.V[e[:, 0]])
            self.V = self.V + (s / np.maximum(c, 1)[:, None] - self.V) * w
        self._tree = None

    def weights10(self):
        """Weights to the ten bones, knees and neck split off by the plain height."""
        y, w7 = self.V0[:, 1], self._w7
        W = np.zeros((len(y), 10))
        W[:, :7] = w7
        shin = step(0.815, 0.665, y)
        for a, b in ((THIGH_L, SHIN_L), (THIGH_R, SHIN_R)):
            W[:, b] = W[:, a] * shin
            W[:, a] *= 1 - shin
        head = step(2.18, 2.28, y)
        W[:, HEAD] = W[:, TORSO] * head
        W[:, TORSO] *= 1 - head
        return W

    def weights_at(self, P):
        if self._tree is None:
            self._tree = KDTree(len(self.V))
            for i, v in enumerate(self.V):
                self._tree.insert(v, i)
            self._tree.balance()
            self._w10 = self.weights10()
        out = np.zeros((len(P), 10))
        for i, p in enumerate(P):
            near = self._tree.find_n(p, 4)
            w = np.array([1 / (d + 1e-4) for _, _, d in near])
            out[i] = (self._w10[[k for _, k, _ in near]] * w[:, None]).sum(0) / w.sum()
        return out

    def meta(self, **more):
        """The joints for save(): shoulder, elbow, palm, hip, knee, neck."""
        leg = (self.leg > 0.5) & (np.abs(self.V0[:, 1] - 0.74) < 0.04) & (self.V0[:, 0] > 0)
        self.J["knee"] = self.V[leg].mean(0)  # wherever the reshaping has put it
        m = {k: [float(x) for x in self.J[k]] for k in ("shoulder", "elbow", "palm", "hip", "knee", "neck")}
        m.update(more)
        return m


# ---- file ----
def save(path, pieces, meta):
    """meta needs height, shoulder, elbow, palm, hip, hold (right side, sculpt space); for skinned bodies knee, neck.
    See creature_model.cpp for the rest."""
    head = dict(meta)
    head["pieces"] = []
    blob = b""
    for p in pieces:
        W = p.W
        top = np.argsort(-W, 1)[:, :4]
        w = np.take_along_axis(W, top, 1)
        w = w / w.sum(1)[:, None]
        wb = np.floor(w * 255 + 0.5).astype(int)
        wb[:, 0] += 255 - wb.sum(1)
        m = np.floor(np.clip(p.mats[:, :8], 0, 1) * 255 + 0.5).astype(np.uint8)
        col = np.floor(np.sqrt(np.clip(np.hstack([p.rgb, (p.ao ** 2)[:, None]]), 0, 1)) * 255 + 0.5).astype(np.uint8)
        lo, size = p.P.min(0), np.ptp(p.P, axis=0).max()
        head["pieces"].append({"slot": p.slot, "nv": len(p.P), "nt": len(p.T), "lo": [float(v) for v in lo], "size": float(size)})
        blob += np.floor((p.P - lo) / size * 65535 + 0.5).astype('<u2').tobytes() + col.tobytes() + m.tobytes()
        blob += top.astype(np.uint8).tobytes() + wb.astype(np.uint8).tobytes() + p.T.astype('<u4').tobytes()
        print("PIECE %s %d vertices %d triangles, box %s .. %s" % (p.slot, len(p.P), len(p.T), p.P.min(0).round(2), p.P.max(0).round(2)))
    js = json.dumps(head).encode()
    js += b" " * (-len(js) % 4)
    raw = struct.pack("<I", len(js)) + js + blob
    with open(path, "wb") as f:
        f.write(b"TCR1" + struct.pack("<I", len(raw)) + zlib.compress(raw, 9))
    print("WROTE", path, os.path.getsize(path))
