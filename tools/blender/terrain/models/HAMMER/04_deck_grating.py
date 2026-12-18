"""The Hammerhead's cabin deck: a grating, an 8 x 8 checker of raised teal treads on a violet-grey plate, the squares
between them open to the dark bilge below, each tread with its edges chamfered and a stud at its middle; seams along
the plate's north and west edges where the deck plates meet."""


def build(k):
    k.material("deck", (116, 102, 130), 0.4, 0.5)
    k.material("deck_hole", (60, 68, 124), 0.3, 0.65)
    k.material("tread", (74, 170, 182), 0.45, 0.4)
    k.material("tread_top", (92, 186, 194), 0.45, 0.38)
    k.material("stud", (128, 112, 140), 0.5, 0.4)
    k.material("seam", (46, 50, 90), 0.3, 0.6)
    k.block(0.0, 0.0, -0.04, 1.0, 1.0, 0.0, "deck", 0.004, name="plate")
    for e0, s0, e1, s1 in ((0, 0, 1, 0.008), (0, 0, 0.008, 1)):
        k.panel(e0, s0, e1, s1, 0.0, "seam", 0.002)
    n = 8
    c = 1.0 / n
    g = 0.012 # the plate's web round each square
    for i in range(n):
        for j in range(n):
            e0, s0 = i * c, j * c
            if (i + j) % 2 == 0: # a raised tread
                k.block(e0 + g, s0 + g, 0.0, e0 + c - g, s0 + c - g, 0.016, "tread", 0.012, "tread")
                k.block(e0 + 2.2 * g, s0 + 2.2 * g, 0.016, e0 + c - 2.2 * g, s0 + c - 2.2 * g, 0.019, "tread_top", 0.0,
                        "tread_top")
                k.column(e0 + c / 2, s0 + c / 2, 0.012, 0.019, 0.026, "stud", 12, 0.0, "stud")
            else: # an open square
                k.panel(e0 + g, s0 + g, e0 + c - g, s0 + c - g, 0.0, "deck_hole", 0.0015)
    # one mesh per material, as the game draws this on every tile of the deck
    import bpy, bmesh
    dg = bpy.context.evaluated_depsgraph_get()
    groups = {}
    for ob in k.parts:
        groups.setdefault(ob.data.materials[0].name, []).append(ob)
    out = []
    for name, obs in groups.items():
        bm = bmesh.new()
        for ob in obs:
            mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            mesh.transform(ob.matrix_world)
            bm.from_mesh(mesh)
            bpy.data.meshes.remove(mesh)
        mat = obs[0].data.materials[0]
        for ob in obs:
            bpy.data.objects.remove(ob)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        joined = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(joined)
        mesh.materials.append(mat)
        out.append(joined)
    k.parts[:] = out
