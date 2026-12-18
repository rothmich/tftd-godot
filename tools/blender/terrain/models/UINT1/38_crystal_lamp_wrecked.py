"""An alien sub's crystal lamp, wrecked (what record 37 becomes): its bronze base cracked and tipped, the amber stem
snapped off short, and the shattered yellow crystal lying round it in shards, some still glowing."""
import bmesh, math, random


def shard(k, e, s, u, size, turn, tilt, mat, rnd):
    """A splinter of crystal: a long, thin, sharp-ended piece lying on the deck."""
    bm = bmesh.new()
    l, w, h = size, size * rnd.uniform(0.35, 0.55), size * rnd.uniform(0.3, 0.5)
    pts = [(-l, 0, 0), (0, -w, 0), (l * 0.8, 0, 0), (0, w, 0), (0.1 * l, 0, h)]
    vs = [bm.verts.new(p) for p in pts]
    for f in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 3, 2, 1)):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    from mathutils import Matrix
    m = Matrix.Translation(k.to3(e, s, u)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ \
        Matrix.Rotation(math.radians(tilt), 4, "X") @ Matrix.Scale(2.0, 4)
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return k._obj("shard", bm, mat, False, 0.0)


def build(k):
    k.material("lamp_base", (186, 104, 30), 0.7, 0.35)
    k.material("lamp_base_dark", (158, 94, 49), 0.7, 0.45)
    k.material("lamp_amber", (207, 131, 0), 0.6, 0.3)
    k.material("lamp_light", (247, 91, 0), 0.0, 0.4, 0.6)
    k.material("crystal", (240, 236, 60), 0.1, 0.15, 0.4)
    k.material("crystal_dull", (163, 155, 103), 0.1, 0.3)
    k.material("crystal_core", (255, 255, 199), 0.0, 0.2, 1.0)
    e, s = 0.5, 0.5
    base = k.turned(e, s, [(0.0, 0.3), (0.025, 0.305), (0.045, 0.28), (0.06, 0.2), (0.075, 0.12), (0.085, 0.0)],
                    "lamp_base", name="base")
    base.rotation_euler = (math.radians(4), math.radians(-3), 0.0) # knocked askew
    for i in range(12):
        if i in (2, 3, 7):
            continue # lights broken out
        t = 2 * math.pi * (i + 0.5) / 12
        k.ball(e + 0.24 * math.cos(t), s + 0.24 * math.sin(t), 0.048, 0.02, "lamp_light", 0.6, name="light")
    # The stem snapped off, its broken top jagged.
    k.turned(e, s, [(0.07, 0.085), (0.1, 0.07), (0.28, 0.065), (0.28, 0.0)], "lamp_amber", name="stem")
    for i in range(4):
        t = math.pi / 2 * i + 0.4
        k.prism([(e + 0.03 * math.cos(t), s + 0.03 * math.sin(t)), (e + 0.065 * math.cos(t - 0.5), s + 0.065 * math.sin(t - 0.5)),
                 (e + 0.065 * math.cos(t + 0.5), s + 0.065 * math.sin(t + 0.5))], 0.27, 0.33 + 0.04 * (i % 2),
                "lamp_amber", 0.0, "stem_break")
    # The crystal in shards round it.
    rnd = random.Random(38)
    for i in range(34): # heaped on the base, a few thrown off it
        t = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.08, 0.3) if i < 28 else rnd.uniform(0.32, 0.42)
        se, ss = e + r * math.cos(t), s + r * math.sin(t)
        u = (0.06 + 0.05 * (1 - r / 0.3) + (0.03 if i % 3 == 0 else 0.0)) if r < 0.3 else 0.0
        mat = ("crystal_core", "crystal", "crystal", "crystal_dull")[i % 4]
        shard(k, se, ss, u, rnd.uniform(0.05, 0.095), rnd.uniform(0, 360), rnd.uniform(-25, 25), mat, rnd)
