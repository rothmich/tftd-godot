"""An alien sub's crystal lamp: a great pale-yellow eight-faced crystal, glowing from within, its square middle set
square to the tile, held up on an amber stem banded in bronze, gold-collared at its foot, the stem standing in a broad round bronze base
with a ring of orange lights round its foot."""
import bmesh, math

C = (0.5, 0.5) # the lamp stands in the tile's middle


def crystal(k, mid, half_up, half_down, a, mat, name="crystal"):
    """A square bipyramid: its middle a square 2a across (sides along the tile's) at height mid."""
    bm = bmesh.new()
    e, s = C
    ring = [bm.verts.new(k.to3(e + x * a, s + y * a, mid)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = bm.verts.new(k.to3(e, s, mid + half_up))
    bot = bm.verts.new(k.to3(e, s, mid - half_down))
    for i in range(4):
        bm.faces.new((ring[i], ring[(i + 1) % 4], top))
        bm.faces.new((ring[(i + 1) % 4], ring[i], bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, False, 0.012, 2)


def base(k):
    k.material("lamp_base", (186, 104, 30), 0.7, 0.35)
    k.material("lamp_base_dark", (158, 94, 49), 0.7, 0.45)
    k.material("lamp_amber", (207, 131, 0), 0.6, 0.3)
    k.material("lamp_collar", (223, 219, 55), 0.8, 0.25)
    k.material("lamp_light", (247, 91, 0), 0.0, 0.4, 0.8)
    e, s = C
    k.turned(e, s, [(0.0, 0.31), (0.025, 0.315), (0.045, 0.29), (0.06, 0.2), (0.075, 0.12), (0.085, 0.0)],
             "lamp_base", name="base")
    k.turned(e, s, [(0.0, 0.325), (0.012, 0.325), (0.012, 0.0)], "lamp_base_dark", name="foot_ring")
    for i in range(12): # the ring of lights round its foot
        t = 2 * math.pi * (i + 0.5) / 12
        k.ball(e + 0.25 * math.cos(t), s + 0.25 * math.sin(t), 0.048, 0.022, "lamp_light", 0.6, name="light")
    return e, s


def build(k):
    k.material("crystal", (230, 226, 80), 0.1, 0.15, 0.35)
    k.material("crystal_core", (255, 255, 199), 0.0, 0.2, 1.0)
    e, s = base(k)
    k.turned(e, s, [(0.07, 0.085), (0.1, 0.07), (0.44, 0.065), (0.5, 0.05), (0.52, 0.0)], "lamp_amber", name="stem")
    k.turned(e, s, [(0.07, 0.1), (0.09, 0.1), (0.11, 0.08)], "lamp_collar", name="collar")
    for u in (0.2, 0.3): # bands round the stem
        k.turned(e, s, [(u, 0.07), (u + 0.015, 0.075), (u + 0.03, 0.07)], "lamp_base_dark", name="band")
    crystal(k, 0.86, 0.43, 0.41, 0.33, "crystal")
    crystal(k, 0.86, 0.2, 0.2, 0.12, "crystal_core", "core") # the light within, seen through its faces
