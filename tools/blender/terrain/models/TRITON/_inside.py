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
    k.material("plate", (100, 152, 192), 0.45, 0.42) # the bulkheads' grey-blue
    k.material("plate_dark", (76, 124, 166), 0.45, 0.45)
    k.material("plate_light", (136, 184, 210), 0.45, 0.38)
    k.material("plate_pale", (196, 216, 228), 0.4, 0.36) # copings, the edges that catch the light
    k.material("navy", (0, 40, 139), 0.35, 0.45) # kick strips, slots
    k.material("navy_deep", (2, 18, 70), 0.3, 0.5)
    k.material("seam", (24, 52, 86), 0.3, 0.55)
    k.material("rivet", (150, 176, 192), 0.7, 0.3)
    k.material("bulk", (176, 216, 212), 0.35, 0.42) # the bay's pale green-grey partitions
    k.material("bulk_light", (212, 226, 232), 0.35, 0.38)
    k.material("bulk_seam", (92, 128, 132), 0.3, 0.5)
    k.material("cream", (228, 234, 206), 0.25, 0.45) # lockers' and cabinets' enamel
    k.material("cream_dark", (166, 192, 176), 0.25, 0.45)
    k.material("teal", (84, 186, 194), 0.4, 0.4)
    k.material("teal_dark", (60, 150, 170), 0.4, 0.45)
    k.material("yellow", (226, 212, 50), 0.3, 0.4)
    k.material("hull_pale", (212, 224, 230), 0.4, 0.38)
    k.material("hull_cream", (244, 242, 200), 0.3, 0.42)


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
