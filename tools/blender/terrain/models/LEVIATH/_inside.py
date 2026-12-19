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
    """The deck's paint as the game's: a dark, fine grating of the palette's violet ramp (steps 9 to 11) with small
    sea-green flecks of the sub ramp, walked very little (a deck lies flat)."""
    k.paint("deck", "violet", 10, walk=0.5, foot=0) # the grating's plate
    k.paint("deck_bar", "violet", 9, walk=0.5, foot=0) # a fleck a step paler
    k.paint("deck_fleck", "sub", 9, walk=0.5, foot=0) # a sea-green fleck (the game's sub 9 and 7)
    k.paint("deck_hole", "violet", 11, walk=0.5, foot=0) # a hole in the mesh
    k.paint("sill", "sub", 13, walk=1, foot=0.5) # the door's threshold, the hull's deep blue
    k.paint("sill_tread", "sub", 2, walk=2, foot=1)
    k.paint("deck_rivet", "violet", 9, walk=0.5, foot=0)


GRID = 16 # the mesh's cells a tile: one cell an original picture's pixel


def grating(k):
    """A tile of the bay's deck: a fine mesh, a cell to the original pictures' pixel, as the game's is: a grey-violet
    plate with the mesh's holes a step darker at every other cell of every other row, and between them, on a
    diagonal lattice, a sea-green fleck and a paler violet one. Dark and low in contrast: it reads as a weave."""
    k.block(0.0, 0.0, -0.03, 1.0, 1.0, 0.0, "deck", 0.0, "plate")
    c = 1.0 / GRID
    for i in range(GRID):
        for j in range(GRID):
            e0, s0 = i * c, j * c
            if i % 2 == 1 and j % 2 == 1:
                mat, top = "deck_hole", 0.002
            elif (i % 4 == 0 and j % 4 == 0) or (i % 4 == 2 and j % 4 == 2):
                mat, top = "deck_fleck", 0.003
            elif (i % 4 == 2 and j % 4 == 0) or (i % 4 == 0 and j % 4 == 2):
                mat, top = "deck_bar", 0.0025
            else:
                continue
            k.block(e0, s0, -0.01, e0 + c, s0 + c, top, mat, 0.0, "cell")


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
