"""Modelling kit for the battlescape's terrain parts, built in Blender from scratch.

Every MCD record (a floor, a west wall, a north wall or an object, as the game's tile sets have them) that is
modelled has a script of its own, models/SET/NN_name.py, with a build(k) that makes its parts from this kit. The
scripts are original work: shapes and colours chosen to look like the game's art, nothing taken from its files.

Coordinates are a tile's: e east, s south, as fractions of the tile (0..1), and u up as a fraction of a level
(0..1; a part may reach higher). The tile's north-west bottom corner is (0, 0, 0). As the game has them:
  - a floor lies on u = 0 (most are a thin plate, its top a little above 0);
  - a west wall stands along the tile's west edge (e near 0), a north wall along its north edge (s near 0);
  - an object stands anywhere in the tile.
The game's picture of a part is drawn from the south-east, 30 degrees down: the tile's north-west corner at the top,
its south-east corner at the bottom. render() draws a model the same way, at the same scale, so it lies on the
game's picture pixel for pixel (a 32 x 40 frame: the floor's north-west corner at x 16, y 24, a level 24 pixels).
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

import importlib.util
_spec = importlib.util.spec_from_file_location(
    "item_kit", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "items", "kit.py"))
item_kit = importlib.util.module_from_spec(_spec) # the materials and the renderer's settings
_spec.loader.exec_module(item_kit)

TX, TZ = 2.0, 2.4 # a tile's size in the map's units: 2 across, a level 2.4 high
FRAME_W, FRAME_H = 32, 40
PX = 32.0 / (2.0 * math.sqrt(2.0)) # picture pixels per map unit


class Kit(item_kit.Kit):
    """Shapes in tile coordinates (e, s, u). Materials as the item kit has them: k.mat(name), k.material(...)."""

    def material(self, name, colour, metal=0.0, rough=0.4, glow=0.0):
        """As the item kit's, with its edge highlight and grain sized for a tile (2 units), not a picture pixel."""
        m = super().material(name, colour, metal, rough, glow)
        for node in m.node_tree.nodes:
            if node.type == "BEVEL":
                node.inputs["Radius"].default_value = 0.012
            elif node.type == "TEX_NOISE":
                node.inputs["Scale"].default_value = 9.0
        return m

    @staticmethod
    def to3(e, s, u=0.0):
        return Vector((e * TX, -s * TX, u * TZ))

    def block(self, e0, s0, u0, e1, s1, u1, mat="steel", bevel=0.02, name="block"):
        """A box from corner (e0, s0, u0) to (e1, s1, u1)."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        lo, hi = self.to3(e0, s0, u0), self.to3(e1, s1, u1)
        for v in bm.verts:
            v.co = Vector((lo.x + (v.co.x + 0.5) * (hi.x - lo.x), lo.y + (v.co.y + 0.5) * (hi.y - lo.y),
                           lo.z + (v.co.z + 0.5) * (hi.z - lo.z)))
        size = min(abs(hi.x - lo.x), abs(hi.y - lo.y), abs(hi.z - lo.z))
        bevel = min(bevel, 0.45 * size)
        return self._obj(name, bm, mat, bevel >= 0.01, bevel, 3)

    def prism(self, points, u0, u1, mat="steel", bevel=0.02, name="prism", smooth=False):
        """An outline on the ground (e, s points, either way round) standing from u0 to u1: wall pieces, plates."""
        bm = bmesh.new()
        lo = [bm.verts.new(self.to3(e, s, u0)) for e, s in points]
        hi = [bm.verts.new(self.to3(e, s, u1)) for e, s in points]
        bm.faces.new(lo)
        bm.faces.new(hi)
        n = len(points)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._obj(name, bm, mat, smooth or bevel >= 0.01, bevel, 3)

    def column(self, e, s, r, u0, u1, mat="steel", verts=32, bevel=0.01, name="column", r_top=None):
        """An upright cylinder (or cone, with r_top) at (e, s), radius r in tiles, from u0 to u1."""
        bm = bmesh.new()
        rt = r if r_top is None else r_top
        bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r * TX, radius2=rt * TX, depth=(u1 - u0) * TZ)
        c = self.to3(e, s, (u0 + u1) / 2)
        for v in bm.verts:
            v.co += c
        return self._obj(name, bm, mat, True, bevel, 2)

    def bar(self, a, b, r, mat="steel", verts=16, name="bar"):
        """A round bar from point a to point b (each (e, s, u)), r thick in tiles."""
        pa, pb = self.to3(*a), self.to3(*b)
        d = pb - pa
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r * TX, radius2=r * TX, depth=d.length)
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        for v in bm.verts:
            v.co = (rot @ v.co.to_4d()).to_3d() + (pa + pb) / 2
        return self._obj(name, bm, mat, True, 0.0)

    def turned(self, e, s, profile, mat="steel", verts=32, name="turned"):
        """Turned round the upright line at (e, s): profile is (u, r) from the bottom up, r in tiles."""
        bm = bmesh.new()
        c = self.to3(e, s, 0.0)
        rings = []
        for u, r in profile:
            if r <= 1e-5:
                rings.append([bm.verts.new(Vector((c.x, c.y, u * TZ)))])
                continue
            rings.append([bm.verts.new(Vector((c.x + r * TX * math.cos(2 * math.pi * i / verts),
                                               c.y + r * TX * math.sin(2 * math.pi * i / verts), u * TZ)))
                          for i in range(verts)])
        for ra, rb in zip(rings, rings[1:]):
            if len(ra) == 1 and len(rb) == 1:
                continue
            if len(ra) == 1:
                for i in range(verts):
                    bm.faces.new((ra[0], rb[i], rb[(i + 1) % verts]))
            elif len(rb) == 1:
                for i in range(verts):
                    bm.faces.new((ra[i], ra[(i + 1) % verts], rb[0]))
            else:
                for i in range(verts):
                    j = (i + 1) % verts
                    bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
        if len(rings[0]) > 1:
            bm.faces.new(list(reversed(rings[0])))
        if len(rings[-1]) > 1:
            bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._obj(name, bm, mat, True, 0.0)

    def ball(self, e, s, u, r, mat="steel", squash=1.0, name="ball"):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r * TX)
        c = self.to3(e, s, u)
        for v in bm.verts:
            v.co = Vector((v.co.x + c.x, v.co.y + c.y, v.co.z * squash + c.z))
        return self._obj(name, bm, mat, True, 0.0)

    def pipe(self, points, r, mat="steel_dark", name="pipe"):
        """A pipe or cable through points (e, s, u), rounded at its bends, r thick in tiles."""
        curve = bpy.data.curves.new(name, "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = r * TX
        curve.bevel_resolution = 3
        curve.use_fill_caps = True
        spline = curve.splines.new("BEZIER")
        spline.bezier_points.add(len(points) - 1)
        for bp, p in zip(spline.bezier_points, points):
            bp.co = self.to3(*p)
            bp.handle_left_type = bp.handle_right_type = "AUTO"
        obj = bpy.data.objects.new(name, curve)
        bpy.context.scene.collection.objects.link(obj)
        curve.materials.append(self.mat(mat))
        dg = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
        bpy.data.objects.remove(obj)
        out = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(out)
        mesh.shade_smooth()
        self.parts.append(out)
        return out

    def panel(self, e0, s0, e1, s1, u, mat="black", depth=0.004, name="panel"):
        """A thin plate lying on a top face at height u: a seam, a hatch outline, a painted mark."""
        return self.block(e0, s0, u, e1, s1, u + depth, mat, 0.0, name)

    def spin(self, obj, degrees, e, s):
        """Turns a part about the upright line at (e, s)."""
        c = self.to3(e, s, 0.0)
        obj.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(degrees), 4, "Z") @ \
            Matrix.Translation(-c) @ obj.matrix_world
        return obj


def new_scene(scale=8):
    """A scene set up as the item kit's (Cycles, studio lights), its camera the game's view of one tile."""
    scene = item_kit.new_scene(scale)
    scene.render.resolution_x, scene.render.resolution_y = FRAME_W * scale, FRAME_H * scale
    cam = scene.camera
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = FRAME_H / PX
    # From the south-east (east +x, south -y in Blender), 30 degrees down.
    el = math.radians(30.0)
    back = Vector((math.cos(el) / math.sqrt(2.0), -math.cos(el) / math.sqrt(2.0), math.sin(el)))
    right = Vector((0.0, 0.0, 1.0)).cross(back).normalized()
    up = back.cross(right)
    # The floor's middle is at picture (16, 32), 12 pixels below the frame's middle (16, 20).
    target = Vector((TX / 2, -TX / 2, 0.0)) + up * (12.0 / PX)
    cam.matrix_world = Matrix((right, up, back)).transposed().to_4x4()
    cam.matrix_world.translation = target + back * 50.0
    cam.data.clip_start, cam.data.clip_end = 1.0, 200.0
    # The lights come from the item kit, set for an item standing in the picture's plane: turn them with the view.
    for ob in scene.objects:
        if ob.type == "LIGHT":
            d = ob.location - Vector((16.0, 24.0, 0.0))
            local = Vector((d.x, d.y, d.z)).normalized()
            world = (right * local.x + up * local.y + back * local.z).normalized()
            ob.location = Vector((TX / 2, -TX / 2, TZ / 3)) + world * 40.0
            ob.rotation_euler = (-world).to_track_quat("-Z", "Y").to_euler()
    return scene


render = item_kit.render
export_glb = item_kit.export_glb
