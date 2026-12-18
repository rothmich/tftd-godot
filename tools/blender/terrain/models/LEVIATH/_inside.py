"""Shared by the Leviathan's deck pieces: the troop bay's grated deck, whole or cut across a tile's diagonal where the
bay's corners are cut off, and a merge that joins a piece's parts into a mesh per material.
Not a part itself (no number in its name): each piece loads it with load(__file__)."""
import importlib.util, os


def load(here):
    spec = importlib.util.spec_from_file_location("leviath_inside", os.path.join(os.path.dirname(here), "_inside.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def materials(k):
    k.material("deck", (92, 88, 118), 0.4, 0.5) # the grating's grey-violet frame
    k.material("deck_bar", (126, 110, 134), 0.4, 0.45)
    k.material("deck_pad", (88, 178, 186), 0.45, 0.42) # its sea-green treads
    k.material("deck_pad_dark", (64, 140, 160), 0.45, 0.45)
    k.material("deck_hole", (30, 36, 76), 0.2, 0.7)
    k.material("deck_seam", (28, 30, 62), 0.3, 0.6)
    k.material("deck_rivet", (150, 176, 190), 0.7, 0.3)
    k.material("sill", (8, 44, 138), 0.3, 0.45)
    k.material("sill_tread", (216, 222, 190), 0.3, 0.42)


def grating(k):
    """A tile of the bay's deck: a grey-violet frame of bars over a dark well, in it an 8 x 8 checker of raised
    sea-green treads (every other square), the squares between open grille, a seam round the plate's north and west
    edges."""
    k.block(0.0, 0.0, -0.05, 1.0, 1.0, -0.03, "deck_hole", 0.0, "well")
    for e0, s0, e1, s1 in ((0, 0, 1, 0.01), (0, 0, 0.01, 1)):
        k.block(e0, s0, -0.03, e1, s1, 0.004, "deck_seam", 0.0, "seam")
    n = 8
    c = 1.0 / n
    w = 0.012 # the bars between the squares
    for i in range(n + 1):
        a = i * c
        k.block(max(0.0, a - w / 2), 0.0, -0.03, min(1.0, a + w / 2), 1.0, 0.0, "deck_bar", 0.0, "bar")
        k.block(0.0, max(0.0, a - w / 2), -0.03, 1.0, min(1.0, a + w / 2), 0.0, "deck", 0.0, "bar")
    for i in range(n):
        for j in range(n):
            e0, s0 = i * c + w / 2, j * c + w / 2
            e1, s1 = (i + 1) * c - w / 2, (j + 1) * c - w / 2
            if (i + j) % 2 == 0: # a raised tread, its top cross-scored
                k.block(e0 + 0.004, s0 + 0.004, -0.03, e1 - 0.004, s1 - 0.004, 0.01, "deck_pad", 0.004, "pad")
                k.block(e0 + 0.02, (s0 + s1) / 2 - 0.004, 0.01, e1 - 0.02, (s0 + s1) / 2 + 0.004, 0.012,
                        "deck_pad_dark", 0.0, "score")
            else: # a grille: a grey-violet plate a little down, two fine slots through it
                k.block(e0, s0, -0.03, e1, s1, -0.003, "deck_bar", 0.0, "grille")
                for t in (0.33, 0.67):
                    a = e0 + (e1 - e0) * t
                    k.block(a - 0.005, s0 + 0.02, -0.003, a + 0.005, s1 - 0.02, -0.0025, "deck_hole", 0.0, "slot")
    for e, s in ((0.03, 0.03), (0.97, 0.03), (0.03, 0.97), (0.97, 0.97), (0.5, 0.03), (0.03, 0.5)):
        k.ball(e, s, 0.0, 0.008, "deck_rivet", 0.5, "rivet")


def clip(k, keep):
    """Cuts the piece's parts to half the tile across a diagonal: keep one of 'NE', 'NW', 'SE', 'SW' (the half on
    that side of the diagonal through the other two corners)."""
    import bmesh, bpy
    tri = {"NE": ((0, 0), (1, 0), (1, 1)), "SW": ((0, 0), (1, 1), (0, 1)),
           "NW": ((0, 0), (1, 0), (0, 1)), "SE": ((1, 0), (1, 1), (0, 1))}[keep]
    bm = bmesh.new()
    lo = [bm.verts.new(k.to3(e, s, -0.5)) for e, s in tri]
    hi = [bm.verts.new(k.to3(e, s, 0.5)) for e, s in tri]
    bm.faces.new(lo)
    bm.faces.new(hi)
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("clip")
    bm.to_mesh(mesh)
    bm.free()
    cutter = bpy.data.objects.new("clip", mesh)
    bpy.context.scene.collection.objects.link(cutter)
    cutter.hide_render = True
    for ob in k.parts:
        mod = ob.modifiers.new("clip", "BOOLEAN")
        mod.operation = "INTERSECT"
        mod.solver = "EXACT"
        mod.object = cutter
    merge(k)
    bpy.data.objects.remove(cutter)


def merge(k):
    """Joins the parts made so far into one mesh per material, their modifiers applied: a piece drawn on many tiles
    then costs the game a few meshes, not a few hundred."""
    import bpy, bmesh
    dg = bpy.context.evaluated_depsgraph_get()
    groups = {}
    for ob in k.parts:
        mat = ob.data.materials[0] if ob.data.materials else None
        groups.setdefault(mat.name if mat else "", (mat, []))[1].append(ob)
    out = []
    for name, (mat, obs) in groups.items():
        bm = bmesh.new()
        for ob in obs:
            mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            mesh.transform(ob.matrix_world)
            bm.from_mesh(mesh)
            bpy.data.meshes.remove(mesh)
        for ob in obs:
            bpy.data.objects.remove(ob)
        if len(bm.faces) == 0:
            bm.free()
            continue
        mesh = bpy.data.meshes.new(name or "part")
        bm.to_mesh(mesh)
        bm.free()
        joined = bpy.data.objects.new(name or "part", mesh)
        bpy.context.scene.collection.objects.link(joined)
        if mat:
            mesh.materials.append(mat)
        out.append(joined)
    k.parts[:] = out
