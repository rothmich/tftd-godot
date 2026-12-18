"""Thermic Lance: the lighter lance: an orange-hot cutting point banded by four thin gold rings, rising from a glassy
cyan dome over a compact pale ice-blue gauntlet grip of bent tubes, its fingers curling down and in like a claw."""
import bmesh
from mathutils import Matrix


def rod(k, p0, p1, r, mat, z0=0.0, z1=None, name="rod"):
    """A round bar from picture point p0 to p1 (z0, z1 its depth at either end)."""
    a = k.to3(p0[0], p0[1], z0)
    b = k.to3(p1[0], p1[1], z0 if z1 is None else z1)
    d = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r, depth=d.length)
    m = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return k._obj(name, bm, mat, True, 0.0)


def tube(k, pts, r, mat, name="tube"):
    """A bent bar through picture points (x, y) or (x, y, z), a ball at every bend."""
    pts = [p if len(p) == 3 else (p[0], p[1], 0.0) for p in pts]
    for p, q in zip(pts, pts[1:]):
        rod(k, p[:2], q[:2], r, mat, p[2], q[2], name)
    for p in pts:
        k.sphere(p[0], p[1], r, mat, z=p[2], name=name + "_joint", rings=10)


def build(k):
    k.material("ice", (200, 240, 255), 0.2, 0.3)
    k.material("ice_mid", (90, 200, 235), 0.2, 0.3)
    k.material("dome", (20, 180, 220), 0.3, 0.15, 0.15)
    k.material("lance", (230, 110, 20), 0.5, 0.35, 0.35)
    k.material("ring_gold", (255, 230, 40), 0.4, 0.25, 0.5)
    k.material("lance_tip", (250, 90, 10), 0.3, 0.3, 0.9)
    cx = 15.2
    k.lathe([(5.6, 0.0), (6.4, 0.9), (8.5, 1.6), (11.5, 2.2), (25.5, 2.6)], cx, "lance", name="lance")
    k.lathe([(5.4, 0.0), (6.4, 0.7), (7.6, 1.0)], cx, "lance_tip", name="tip")
    for y in (10.6, 14.6, 18.6, 22.6):
        k.lathe([(y - 0.45, 2.4), (y - 0.3, 4.0), (y + 0.3, 4.0), (y + 0.45, 2.4)], cx, "ring_gold", name="ring")
    k.lathe([(24.4, 0.0), (24.8, 3.4), (26.2, 5.4), (28.4, 6.6), (31.0, 7.0), (32.4, 6.6), (32.8, 0.0)], cx, "dome", name="dome")
    k.sphere(12.0, 28.0, 1.2, "white", z=4.0, name="glint")
    r = 1.35
    tube(k, [(10.6, 32.6, 1.2), (8.4, 34.0, 1.2), (7.0, 37.0, 1.0), (10.4, 41.6, 0.8), (13.2, 44.6, 0.4)], r, "ice", "finger_l")
    tube(k, [(12.6, 33.2, 1.6), (11.4, 36.6, 1.8), (13.6, 39.0, 1.4)], r, "ice_mid", "finger_2")
    tube(k, [(16.0, 33.0, 1.6), (15.6, 37.0, 1.8), (17.0, 42.0, 1.2), (19.2, 45.0, 0.6)], r, "ice", "finger_3")
    tube(k, [(20.6, 32.6, 1.2), (22.2, 36.4, 0.8), (21.8, 41.6, 0.6), (20.6, 44.6, 0.4)], r, "ice_mid", "finger_4")
    tube(k, [(24.0, 33.2, 0.4), (24.2, 39.0, 0.2), (23.6, 41.2, 0.2)], 0.9, "ice", "finger_5")
    tube(k, [(9.4, 33.8, 1.6), (14.0, 34.6, 2.4), (19.0, 34.0, 2.0), (24.0, 33.4, 0.6)], 0.9, "ice", "knuckle")
