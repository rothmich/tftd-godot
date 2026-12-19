"""The Hammerhead's cabin deck: a fine, dark grating, as the game paints HAMMER_04 and shows it in play: a dense
violet-navy mesh a sixteenth of a tile to the cell (the original picture's pixel), its wires violet, lighter knots
where they cross, dark holes between them, a few teal glints in the holes. Flat: no raised treads, at the game's
distance it reads as a mesh, not a quilt."""


def cell(i, j):
    """The paint of cell (i, j) of the tile's 16 x 16: wires on the even rows and columns, holes between."""
    if i % 2 == 0 and j % 2 == 0:
        return "knot"
    if i % 2 == 0 or j % 2 == 0:
        return None # the wire: the plate itself
    return "glint" if (i // 2 + 2 * (j // 2)) % 5 == 0 else "hole"


def build(k):
    # the game's grating colours: violet 9..11 with a teal glint (sub 9); flat, so the walk barely touches it
    k.paint("deck", "violet", 10, walk=0.5, foot=0, dither=0) # the wires
    k.paint("deck_knot", "violet", 9, walk=0.5, foot=0, dither=0)
    k.paint("deck_hole", "violet", 11.5, walk=0.5, foot=0, dither=0)
    k.paint("deck_glint", "sub", 9, walk=0.5, foot=0, dither=0)
    k.block(0.0, 0.0, -0.04, 1.0, 1.0, 0.0, "deck", 0.004, name="plate")
    n = 16
    c = 1.0 / n
    for i in range(n):
        for j in range(n):
            key = cell(i, j)
            if key:
                k.panel(i * c, j * c, (i + 1) * c, (j + 1) * c, 0.0, "deck_" + key, 0.0015)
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
