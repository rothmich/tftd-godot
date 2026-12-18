"""Heavy Thermic Lance: an orange-hot cutting lance pointing up, banded by four thin gold rings, rising from a glassy
cyan dome; below the dome a pale ice-blue gauntlet grip of bent tubes curls down like fingers, with a ball-topped
strut standing off to the right."""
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
    cx = 14.6
    k.lathe([(1.6, 0.0), (2.4, 0.9), (4.5, 1.6), (7.5, 2.2), (21.5, 2.6)], cx, "lance", name="lance")
    k.lathe([(1.4, 0.0), (2.4, 0.7), (3.6, 1.0)], cx, "lance_tip", name="tip")
    for y in (6.6, 10.6, 14.6, 18.6):
        k.lathe([(y - 0.45, 2.4), (y - 0.3, 4.0), (y + 0.3, 4.0), (y + 0.45, 2.4)], cx, "ring_gold", name="ring")
    # the dome
    k.lathe([(20.6, 0.0), (21.0, 3.4), (22.4, 5.4), (24.6, 6.4), (27.4, 6.8), (28.8, 6.4), (29.2, 0.0)], cx, "dome", name="dome")
    k.sphere(11.4, 24.2, 1.2, "white", z=4.0, name="glint")
    # the gauntlet's fingers
    r = 1.35
    tube(k, [(9.6, 27.6, 1.0), (6.2, 29.0, 1.2), (6.4, 38.4, 1.0), (10.8, 44.6, 0.6), (13.0, 44.4, 0.4)], r, "ice", "finger_l")
    tube(k, [(12.6, 28.4, 1.6), (10.4, 31.0, 1.8), (10.8, 38.2, 1.4), (12.8, 40.2, 1.0)], r, "ice_mid", "finger_2")
    tube(k, [(15.6, 28.6, 1.6), (15.4, 33.0, 1.8), (15.6, 43.0, 1.0), (18.0, 46.0, 0.6)], r, "ice", "finger_3")
    tube(k, [(19.0, 28.0, 1.0), (19.4, 34.6, 0.8), (21.6, 36.8, 0.4), (19.6, 42.6, 0.4)], r, "ice_mid", "finger_4")
    tube(k, [(10.2, 33.4, 1.6), (13.8, 35.6, 2.4), (17.6, 33.0, 1.6)], 0.8, "ice", "knuckle")
    # the strut on the right
    k.sphere(24.6, 25.6, 2.3, "dome", name="strut_ball")
    k.sphere(23.6, 24.8, 0.7, "white", z=1.8, name="strut_glint")
    tube(k, [(24.8, 28.0), (25.2, 33.0), (24.0, 37.0), (24.8, 40.4)], 1.0, "ice", "strut")
    tube(k, [(19.6, 36.4), (24.0, 35.4)], 0.9, "ice_mid", "brace")
