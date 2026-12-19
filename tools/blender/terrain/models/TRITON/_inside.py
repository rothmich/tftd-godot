"""Shared by the Triton's inside pieces (the troop bay's deck, its walls and fittings): the colours of X-COM's craft
(grey-blue plate, navy kick strips, pale bulkheads, teal fittings) and a wall laid out in its own terms.
Not a part itself (no number in its name): each piece loads it with load(__file__)."""
import importlib.util, os


def load(here):
    spec = importlib.util.spec_from_file_location("triton_inside", os.path.join(os.path.dirname(here), "_inside.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def materials(k):
    # the hull's walls with doors and slots, pale steel as the game paints them (steel 4..8 once the walk has them)
    k.paint("plate", "steel", 2)
    k.paint("plate_dark", "steel", 3)    # a door's leaf, a step under its wall, outlined by its pale frame
    k.paint("plate_light", "steel", 1)
    k.paint("plate_pale", "steel", 0)   # copings, the edges that catch the light
    k.paint("navy", "steel", 15, walk=0.5, foot=0)  # kick strips, slots
    k.paint("navy_deep", "night", 9, flat=True)
    k.paint("seam", "steel", 5)          # panel lines: three steps under the plate
    k.paint("rivet", "steel", 1, walk=2)
    k.paint("bulk", "sub", 4, walk=1, foot=0.5)  # the bay's pale green-grey partitions (sub 5 on their faces)
    k.paint("bulk_light", "steel", 1)  # their copings: the hull's pale steel
    k.paint("bulk_seam", "sub", 5.5)
    k.paint("cream", "sub", 3, walk=1, foot=1)  # lockers' and cabinets' enamel: sage-cream tops and fronts
    k.paint("cream_dark", "sub", 5, walk=1, foot=1)
    k.paint("teal", "sub", 6, walk=1, foot=1)  # their teal sides
    k.paint("teal_dark", "sub", 8.5, walk=1, foot=1)
    k.paint("yellow", "gold", 2, walk=2)
    k.paint("hull_pale", "steel", 0)
    k.paint("hull_cream", "sub", 0.5)


class Wall:
    """A wall in its own terms: a along it from the tile's north-west corner, d out from the tile's edge into the
    tile, u up. A west wall runs south (a = s, d = e), a north wall east (a = e, d = s)."""

    def __init__(self, k, north):
        self.k, self.north = k, north

    def es(self, a, d):
        return (a, d) if self.north else (d, a)

    def box(self, a0, d0, u0, a1, d1, u1, mat, bevel=0.0, name="part"):
        e0, s0 = self.es(a0, d0)
        e1, s1 = self.es(a1, d1)
        return self.k.block(min(e0, e1), min(s0, s1), min(u0, u1), max(e0, e1), max(s0, s1), max(u0, u1),
                            mat, bevel, name)

    def rivet(self, a, d, u, r=0.011, mat="rivet"):
        """A dome-headed rivet on a face looking out along d."""
        e, s = self.es(a, d)
        return self.k.ball(e, s, u, r, mat, 1.0, "rivet")

    def rivets(self, a0, a1, d, u, n, r=0.011, mat="rivet"):
        for i in range(n):
            self.rivet(a0 + (a1 - a0) * (i + 0.5) / n, d, u, r, mat)


def merge(k):
    """Joins the parts made so far into one mesh per material, their modifiers (the bevels) applied: a piece drawn
    on many tiles then costs the game a few meshes, not a few hundred."""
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
        mesh = bpy.data.meshes.new(name or "part")
        bm.to_mesh(mesh)
        bm.free()
        joined = bpy.data.objects.new(name or "part", mesh)
        bpy.context.scene.collection.objects.link(joined)
        if mat:
            mesh.materials.append(mat)
        out.append(joined)
    k.parts[:] = out
