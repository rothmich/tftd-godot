"""The alien sub's inside wall, a diagonal stretch (facing south-east, along the tile's diagonal): a thin teal plate
with a lit orange slot along its top and raised light-teal ribs: a frame, two struts, a chevron and braced corners."""
import math, bmesh


class Face:
    """A flat face of the hull from plan point a to b (e, s), its outside towards out; lean tips its top inward."""

    def __init__(self, a, b, out, lean=0.0, off=0.0):
        self.a, self.b, self.lean, self.off = a, b, lean, off
        self.len = math.dist(a, b)
        n = math.hypot(*out)
        self.out = (out[0] / n, out[1] / n)

    def p(self, f, u, n):
        n = n + self.off - self.lean * u
        return (self.a[0] + (self.b[0] - self.a[0]) * f + self.out[0] * n,
                self.a[1] + (self.b[1] - self.a[1]) * f + self.out[1] * n, u)


def fbox(k, F, f0, f1, u0, u1, n0, n1, mat, bevel=0.02, name="fbox"):
    """A block on the face: f0..f1 along it, u0..u1 up, n0..n1 out."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        x, y, z = v.co.x + 0.5, v.co.y + 0.5, v.co.z + 0.5
        v.co = k.to3(*F.p(f0 + x * (f1 - f0), u0 + z * (u1 - u0), n0 + y * (n1 - n0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    size = min(abs(f1 - f0) * F.len * 2.0, abs(u1 - u0) * 2.4, abs(n1 - n0) * 2.0)
    bevel = min(bevel, 0.45 * size)
    return k._obj(name, bm, mat, bevel >= 0.01, bevel, 3)


def fbar(k, F, a, b, n, r=0.011, mat="rib", name="rib"):
    """A round rib along the face from (f, u) a to b, its middle n out."""
    return k.bar(F.p(a[0], a[1], n), F.p(b[0], b[1], n), r, mat, 10, name)


def teal_materials(k):
    k.material("teal", (24, 150, 162), 0.3, 0.4)
    k.material("rib", (90, 232, 214), 0.3, 0.3)
    k.material("teal_dark", (12, 66, 128), 0.4, 0.45)
    k.material("glow_slot", (70, 30, 16), 0.3, 0.5)
    k.material("glow", (250, 104, 16), 0.0, 0.4, 0.8)
    k.material("glow_dim", (170, 70, 20), 0.0, 0.4, 0.25)


def teal_panel(k, F, back=-0.045):
    """The sub's inside wall: a teal plate with a lit orange slot along its top, and raised light-teal ribs in the
    builders' pattern: a frame, two struts meeting under the slot, a chevron and braced corners low down."""
    fbox(k, F, 0.0, 1.0, 0.0, 1.0, back, -0.006, "teal", 0.006, "plate")
    fbox(k, F, 0.0, 1.0, 0.0, 0.05, back, 0.004, "teal_dark", 0.004, "skirting")
    fbox(k, F, 0.12, 0.88, 0.87, 0.94, back, 0.0, "glow_slot", 0.004, "slot")
    fbox(k, F, 0.17, 0.83, 0.888, 0.922, back, 0.002, "glow_dim", 0.003, "slot_light")
    fbox(k, F, 0.3, 0.7, 0.888, 0.922, back, 0.004, "glow", 0.003, "slot_light")
    r, n = 0.016, -0.006
    for a, b in (((0.01, 0.05), (0.01, 0.985)), ((0.99, 0.05), (0.99, 0.985)), ((0.01, 0.985), (0.99, 0.985)),
                 ((0.01, 0.83), (0.99, 0.83)), # the frame, the rail under the slot
                 ((0.34, 0.83), (0.34, 0.69)), ((0.34, 0.69), (0.44, 0.6)), ((0.65, 0.83), (0.65, 0.69)),
                 ((0.65, 0.69), (0.55, 0.6)), ((0.44, 0.6), (0.55, 0.6)), # the struts meeting
                 ((0.42, 0.57), (0.03, 0.4)), ((0.58, 0.57), (0.97, 0.4)), ((0.42, 0.57), (0.58, 0.57)), # the chevron
                 ((0.05, 0.36), (0.05, 0.17)), ((0.05, 0.17), (0.12, 0.1)), ((0.12, 0.1), (0.26, 0.07)), # braced corners
                 ((0.95, 0.36), (0.95, 0.17)), ((0.95, 0.17), (0.88, 0.1)), ((0.88, 0.1), (0.74, 0.07)),
                 ((0.05, 0.36), (0.16, 0.36)), ((0.16, 0.36), (0.16, 0.25)), ((0.16, 0.25), (0.28, 0.16)),
                 ((0.28, 0.16), (0.38, 0.13)),
                 ((0.95, 0.36), (0.84, 0.36)), ((0.84, 0.36), (0.84, 0.25)), ((0.84, 0.25), (0.72, 0.16)),
                 ((0.72, 0.16), (0.62, 0.13))):
        fbar(k, F, a, b, n, r)


def build(k):
    teal_materials(k)
    F = Face((0.0, 1.0), (1.0, 0.0), (1.0, 1.0))
    teal_panel(k, F)
