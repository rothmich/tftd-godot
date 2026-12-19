"""Modelling kit for the rooms of the 3D base, built in Blender from scratch.

Every base facility has a script of its own, rooms/Name.py, with a build(k) that makes the room from this kit. The
scripts are original work: shapes and colours chosen to suit the game's underwater bases, nothing taken from its files.

Coordinates are metres, as the 3D base has them: one base cell is 10 x 10 m, centred on the origin (x and y in
-5..5), x east, y north, z up, the floor at z = 0. (glTF makes that +Y up with north at -Z in Godot.) The walls keep
inside a 0.6 m margin, a 1.2 m door frame at floor level in the middle of each side, where the corridors join.

What a room is made of:
  - parts (meshes), each in a group: "Room" for the room itself, "Shell_Roof" for everything above ~2.8 m that hides
    the inside when seen from above (the base view hides that node when it zooms in), and any group of its own (a
    door leaf "Door_S", a body on a table) that the base view may want to show or hide by itself;
  - empties: where the staff stand ("Spot_n", their -Y axis turned to the work), where the light panels are
    ("Light_n"), and any marks of the room's own ("Autopsy_Table").
finish() joins each group's parts by material (one mesh per material, for the renderer) under a top-level empty named
as the group, and export() writes that and the empties as glTF binary.

Materials are plain Principled BSDF values (colour, metal, roughness, emission, alpha) so the glTF carries them as
they are; images made here from code (screens, a caustic) go in as textures on UV mapped quads.
"""
import bpy, bmesh, math, contextlib
import numpy as np
from mathutils import Vector, Matrix

ROOF_Z = 2.8 # above this, a part that hides the room seen from above belongs in Shell_Roof


def srgb(c):
    """0..255 sRGB to linear."""
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


# name: (sRGB colour, metallic, roughness, emission strength[, alpha]). A cold steel and teal underwater base.
MATERIALS = {
    "deck": ((74, 86, 94), 0.65, 0.48, 0.0),
    "deck_dark": ((30, 36, 42), 0.5, 0.6, 0.0),
    "deck_grate": ((54, 64, 70), 0.75, 0.42, 0.0),
    "wall": ((92, 110, 120), 0.4, 0.5, 0.0),
    "wall_panel": ((74, 94, 106), 0.4, 0.48, 0.0),
    "wall_dark": ((48, 60, 70), 0.4, 0.55, 0.0),
    "rib": ((70, 86, 96), 0.6, 0.42, 0.0),
    "trim": ((34, 112, 124), 0.3, 0.42, 0.0),          # the base's teal
    "pipe": ((92, 102, 110), 0.85, 0.35, 0.0),
    "pipe_teal": ((26, 96, 108), 0.4, 0.38, 0.0),
    "pipe_red": ((150, 40, 32), 0.3, 0.45, 0.0),
    "hazard": ((214, 172, 34), 0.2, 0.45, 0.0),
    "steel": ((168, 178, 186), 0.9, 0.26, 0.0),
    "steel_dark": ((70, 78, 88), 0.8, 0.38, 0.0),
    "rubber": ((22, 24, 28), 0.0, 0.7, 0.0),
    "black": ((12, 14, 18), 0.1, 0.5, 0.0),
    "white": ((184, 196, 200), 0.0, 0.36, 0.0),       # lab resin, enamel
    "cabinet": ((52, 70, 82), 0.45, 0.45, 0.0),
    "cabinet_light": ((112, 130, 140), 0.4, 0.42, 0.0),
    "plastic": ((150, 162, 168), 0.0, 0.4, 0.0),
    "glass": ((170, 215, 228), 0.0, 0.05, 0.0, 0.22),
    "led_green": ((90, 240, 120), 0.0, 0.4, 4.0),
    "led_red": ((255, 60, 40), 0.0, 0.4, 4.0),
    "led_amber": ((255, 170, 40), 0.0, 0.4, 4.0),
    "light_panel": ((228, 244, 255), 0.0, 0.3, 7.0),
    "lamp_glow": ((255, 250, 238), 0.0, 0.3, 12.0),
    "fluid_green": ((60, 230, 160), 0.0, 0.2, 2.2, 0.45),
    "fluid_teal": ((50, 200, 230), 0.0, 0.2, 2.2, 0.45),
    "fluid_amber": ((230, 180, 60), 0.0, 0.2, 1.2),
    "fluid_violet": ((160, 90, 220), 0.0, 0.2, 1.2),
    "sheet": ((196, 212, 214), 0.0, 0.8, 0.0),        # a surgical drape, pale green-grey
    "drape_green": ((84, 132, 120), 0.0, 0.8, 0.0),
}


class Kit:
    def __init__(self):
        self._mats = {}
        self.parts = []
        self.empties = []
        self.frame = Matrix.Identity(4)
        self.group = "Room"

    # --- materials -------------------------------------------------------------------------------------------------
    def mat(self, name):
        if isinstance(name, bpy.types.Material):
            return name
        if name in self._mats:
            return self._mats[name]
        spec = MATERIALS.get(name, ((255, 0, 255), 0.0, 0.5, 0.0))
        return self.material(name, *spec)

    def material(self, name, colour, metal=0.0, rough=0.4, glow=0.0, alpha=1.0, image=None, glow_image=None):
        """A material: colour 0..255 sRGB; image a bpy image for the base colour, glow_image one for the emission."""
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nodes, links = m.node_tree.nodes, m.node_tree.links
        b = nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = srgb(colour)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        if image is not None:
            t = nodes.new("ShaderNodeTexImage")
            t.image = image
            links.new(t.outputs["Color"], b.inputs["Base Color"])
        if glow > 0:
            b.inputs["Emission Color"].default_value = srgb(colour)
            b.inputs["Emission Strength"].default_value = glow
            if glow_image is not None:
                t = nodes.new("ShaderNodeTexImage")
                t.image = glow_image
                links.new(t.outputs["Color"], b.inputs["Emission Color"])
        if alpha < 1.0:
            b.inputs["Alpha"].default_value = alpha
            try:
                m.surface_render_method = "BLENDED"
            except Exception:
                m.blend_method = "BLEND"
            m.use_backface_culling = False
        self._mats[name] = m
        return m

    # --- frames and groups -----------------------------------------------------------------------------------------
    @contextlib.contextmanager
    def at(self, x, y, yaw=0.0, z=0.0):
        """Builds inside a local frame: its origin at (x, y, z) of the current one, turned yaw degrees about z."""
        old = self.frame
        self.frame = old @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        try:
            yield
        finally:
            self.frame = old

    @contextlib.contextmanager
    def xform(self, m):
        """Builds inside a frame given as a 4x4 matrix in the current one (tilts, turns about other axes)."""
        old = self.frame
        self.frame = old @ m
        try:
            yield
        finally:
            self.frame = old

    @contextlib.contextmanager
    def in_group(self, name):
        old = self.group
        self.group = name
        try:
            yield
        finally:
            self.group = old

    def _place(self, obj, smooth=True):
        obj.matrix_world = self.frame @ obj.matrix_world
        obj["group"] = self.group
        self.parts.append(obj)
        return obj

    def _obj(self, name, bm, mat, smooth=True, bevel=0.0, segments=1):
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(self.mat(mat))
        if bevel > 0:
            mod = obj.modifiers.new("bevel", "BEVEL")
            mod.width = bevel
            mod.segments = segments
            mod.limit_method = "ANGLE"
        if smooth:
            mesh.shade_smooth()
            try:
                mesh.set_sharp_from_angle(angle=math.radians(35))
            except Exception:
                pass
        return self._place(obj)

    # --- shapes (metres) -------------------------------------------------------------------------------------------
    def box(self, x0, y0, z0, x1, y1, z1, mat="steel", bevel=0.0, name="box"):
        """A box from corner (x0, y0, z0) to (x1, y1, z1)."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        lo = Vector((min(x0, x1), min(y0, y1), min(z0, z1)))
        hi = Vector((max(x0, x1), max(y0, y1), max(z0, z1)))
        for v in bm.verts:
            v.co = Vector((lo.x + (v.co.x + 0.5) * (hi.x - lo.x), lo.y + (v.co.y + 0.5) * (hi.y - lo.y),
                           lo.z + (v.co.z + 0.5) * (hi.z - lo.z)))
        bevel = min(bevel, 0.45 * min(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z))
        return self._obj(name, bm, mat, True, bevel if bevel >= 0.003 else 0.0)

    def boxc(self, cx, cy, cz, sx, sy, sz, mat="steel", bevel=0.0, yaw=0.0, name="box"):
        """A box of size (sx, sy, sz) about its centre, turned yaw degrees about z."""
        if yaw:
            with self.at(cx, cy, yaw, cz):
                return self.box(-sx / 2, -sy / 2, -sz / 2, sx / 2, sy / 2, sz / 2, mat, bevel, name)
        return self.box(cx - sx / 2, cy - sy / 2, cz - sz / 2, cx + sx / 2, cy + sy / 2, cz + sz / 2, mat, bevel, name)

    def prism(self, points, z0, z1, mat="steel", bevel=0.0, name="prism"):
        """An outline on the ground (x, y points, either way round) standing from z0 to z1."""
        bm = bmesh.new()
        lo = [bm.verts.new((x, y, z0)) for x, y in points]
        hi = [bm.verts.new((x, y, z1)) for x, y in points]
        bm.faces.new(lo)
        bm.faces.new(hi)
        n = len(points)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._obj(name, bm, mat, True, bevel)

    def cyl(self, cx, cy, z0, z1, r, mat="steel", verts=16, r_top=None, bevel=0.0, name="cyl"):
        """An upright cylinder (or cone, with r_top) at (cx, cy) from z0 to z1."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r_top is None else r_top,
                              depth=z1 - z0)
        for v in bm.verts:
            v.co += Vector((cx, cy, (z0 + z1) / 2))
        return self._obj(name, bm, mat, True, bevel)

    def bar(self, a, b, r, mat="steel", verts=10, r_b=None, name="bar"):
        """A round bar from point a to point b."""
        pa, pb = Vector(a), Vector(b)
        d = pb - pa
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r_b is None else r_b,
                              depth=d.length)
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        for v in bm.verts:
            v.co = (rot @ v.co.to_4d()).to_3d() + (pa + pb) / 2
        return self._obj(name, bm, mat, True, 0.0)

    def lathe(self, cx, cy, profile, mat="steel", verts=24, name="lathe"):
        """Turned round the upright line at (cx, cy): profile is (z, r) from the bottom up."""
        bm = bmesh.new()
        rings = []
        for z, r in profile:
            if r <= 1e-5:
                rings.append([bm.verts.new((cx, cy, z))])
                continue
            rings.append([bm.verts.new((cx + r * math.cos(2 * math.pi * i / verts),
                                        cy + r * math.sin(2 * math.pi * i / verts), z)) for i in range(verts)])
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

    def ball(self, cx, cy, cz, r, mat="steel", scale=(1.0, 1.0, 1.0), segs=12, name="ball"):
        """A sphere, or an ellipsoid with scale."""
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(4, segs // 2), radius=r)
        for v in bm.verts:
            v.co = Vector((cx + v.co.x * scale[0], cy + v.co.y * scale[1], cz + v.co.z * scale[2]))
        return self._obj(name, bm, mat, True, 0.0)

    def pipe(self, points, r, mat="pipe", res=2, name="pipe"):
        """A pipe or cable through points, rounded at its bends (straight runs stay straight: vector handles with
        a short rounded corner where it turns)."""
        pts = [Vector(p) for p in points]
        curve = bpy.data.curves.new(name, "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = r
        curve.bevel_resolution = res
        curve.resolution_u = 4
        curve.use_fill_caps = True
        spline = curve.splines.new("POLY")
        # Round each corner: two points either side of it, a few along a quadratic between them.
        out = [pts[0]]
        bend = max(0.06, 2.5 * r)
        for i in range(1, len(pts) - 1):
            a, c, b = pts[i - 1], pts[i], pts[i + 1]
            ia = min(bend, (c - a).length / 2)
            ib = min(bend, (b - c).length / 2)
            p0 = c + (a - c).normalized() * ia
            p2 = c + (b - c).normalized() * ib
            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                out.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t * t * p2)
        out.append(pts[-1])
        spline.points.add(len(out) - 1)
        for sp, p in zip(spline.points, out):
            sp.co = (p.x, p.y, p.z, 1.0)
        obj = bpy.data.objects.new(name, curve)
        bpy.context.scene.collection.objects.link(obj)
        curve.materials.append(self.mat(mat))
        dg = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
        bpy.data.objects.remove(obj)
        out_obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(out_obj)
        if not mesh.materials:
            mesh.materials.append(self.mat(mat))
        mesh.shade_smooth()
        return self._place(out_obj)

    def quad(self, corners, mat, uv=(0.0, 0.0, 1.0, 1.0), name="quad"):
        """A single face through four corners (counter-clockwise seen from its front: bottom-left, bottom-right,
        top-right, top-left), UV mapped onto the rectangle uv = (u0, v0, u1, v1) of its image."""
        bm = bmesh.new()
        vs = [bm.verts.new(c) for c in corners]
        f = bm.faces.new(vs)
        layer = bm.loops.layers.uv.new("UVMap")
        u0, v0, u1, v1 = uv
        for loop, (u, v) in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
            loop[layer].uv = (u, v)
        return self._obj(name, bm, mat, False, 0.0)

    def screen(self, cx, cy, cz, w, h, yaw=0.0, tilt=0.0, mat="screen", uv=(0, 0, 1, 1), name="screen"):
        """A flat picture w x h facing -y of a frame at (cx, cy, cz) turned yaw about z, leaned back tilt degrees."""
        with self.at(cx, cy, yaw, cz):
            r = Matrix.Rotation(math.radians(-tilt), 3, "X")
            c = [r @ Vector(p) for p in ((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2))]
            return self.quad(c, mat, uv, name)

    def sheet(self, x0, x1, y0, y1, height, nx, ny, mat, name="sheet"):
        """A draped cloth: a grid over x0..x1, y0..y1 whose height is height(x, y)."""
        bm = bmesh.new()
        grid = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, 0.0)) for j in range(ny + 1)]
                for i in range(nx + 1)]
        for row in grid:
            for v in row:
                v.co.z = height(v.co.x, v.co.y)
        for i in range(nx):
            for j in range(ny):
                bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.006) if hasattr(bmesh.ops, "solidify") else None
        o = self._obj(name, bm, mat, True, 0.0)
        o.data.shade_smooth()
        return o

    # --- marks -----------------------------------------------------------------------------------------------------
    def empty(self, name, x, y, z=0.0, yaw=0.0, info=None):
        """A mark: an empty at (x, y, z) of the current frame, turned yaw degrees about z."""
        o = bpy.data.objects.new(name, None)
        o.empty_display_type = "ARROWS"
        o.empty_display_size = 0.3
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = self.frame @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        self.empties.append((o, info or {}))
        return o

    def spot(self, name, x, y, z, toward, kind):
        """A staff place at (x, y, z) facing toward a point (x, y) or along a world direction given as ('dir', dx, dy):
        the empty's -Y axis turned to the work."""
        p = self.frame @ Vector((x, y, z))
        if toward[0] == "dir":
            d = Vector((toward[1], toward[2], 0.0))
        else:
            d = Vector((toward[0], toward[1], 0.0)) - Vector((p.x, p.y, 0.0))
        d.normalize()
        yaw = math.degrees(math.atan2(d.x, -d.y)) # local -Y = (sin yaw, -cos yaw)
        old = self.frame
        self.frame = Matrix.Identity(4)
        o = self.empty(name, p.x, p.y, p.z, yaw, {"kind": kind, "facing": (d.x, d.y)})
        self.frame = old
        return o

    # --- finishing -------------------------------------------------------------------------------------------------
    def finish(self):
        """Joins each group's parts by material, under a top-level empty for the group. Returns {group: empty}."""
        dg = bpy.context.evaluated_depsgraph_get()
        buckets = {}
        for obj in self.parts:
            key = (obj["group"], obj.data.materials[0].name if obj.data.materials else "none")
            buckets.setdefault(key, []).append(obj)
        groups = {}
        for (group, matname), objs in sorted(buckets.items()):
            if group not in groups:
                g = bpy.data.objects.new(group, None)
                bpy.context.scene.collection.objects.link(g)
                groups[group] = g
            bm = bmesh.new()
            for obj in objs:
                me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
                me.transform(obj.matrix_world)
                if obj.matrix_world.determinant() < 0:
                    me.flip_normals()
                tmp = bmesh.new()
                tmp.from_mesh(me)
                # bmesh has no append: go through a mesh joined by hand
                bm_from(bm, tmp)
                tmp.free()
                bpy.data.meshes.remove(me)
            mesh = bpy.data.meshes.new("%s_%s" % (group, matname))
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(bpy.data.materials[matname])
            out = bpy.data.objects.new("%s_%s" % (group, matname), mesh)
            bpy.context.scene.collection.objects.link(out)
            out.parent = groups[group]
            for obj in objs:
                bpy.data.objects.remove(obj)
        self.parts = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.parent in groups.values()]
        self.groups = groups
        return groups

    def empties_by_name(self):
        return {o.name: i for o, i in self.empties}

    def triangles(self):
        n = 0
        for o in self.parts:
            o.data.calc_loop_triangles()
            n += len(o.data.loop_triangles)
        return n

    def export(self, path):
        bpy.ops.object.select_all(action="DESELECT")
        for o in self.parts:
            o.select_set(True)
        for g in self.groups.values():
            g.select_set(True)
        for o, _ in self.empties:
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_format="GLB",
                                  export_yup=True, export_extras=False)


def bm_from(dst, src):
    """Appends bmesh src into dst: vertices, faces, smooth flags, UVs, material slots kept at 0."""
    uv_src = src.loops.layers.uv.active
    uv_dst = dst.loops.layers.uv.active or (dst.loops.layers.uv.new("UVMap") if uv_src else None)
    if uv_src and uv_dst is None:
        uv_dst = dst.loops.layers.uv.new("UVMap")
    vmap = {v: dst.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            nf = dst.faces.new([vmap[v] for v in f.verts])
        except ValueError:
            continue
        nf.smooth = f.smooth
        if uv_src and uv_dst:
            for la, lb in zip(f.loops, nf.loops):
                lb[uv_dst].uv = la[uv_src].uv
    for e in src.edges:
        if not e.smooth:
            ne = dst.edges.get([vmap[e.verts[0]], vmap[e.verts[1]]])
            if ne:
                ne.smooth = False


# --- images made from code ----------------------------------------------------------------------------------------

def image(name, pixels):
    """A packed bpy image from an (h, w, 4) float array, rows from the bottom (as Blender stores them)."""
    h, w = pixels.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.pixels.foreach_set(np.ascontiguousarray(pixels, dtype=np.float32).ravel())
    img.file_format = "PNG"
    img.pack()
    return img


def caustic(size=256, seed=3):
    """A tiling caustic web: the bright lines where waves on the surface above focus the light."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size] / size * 2 * math.pi
    f = np.zeros_like(x)
    for _ in range(7):
        kx, ky = rng.integers(-4, 5, 2)
        if kx == 0 and ky == 0:
            kx = 1
        f += np.cos(kx * x + ky * y + rng.uniform(0, 6.3))
    g = np.zeros_like(x)
    for _ in range(7):
        kx, ky = rng.integers(-5, 6, 2)
        if kx == 0 and ky == 0:
            ky = 2
        g += np.cos(kx * x + ky * y + rng.uniform(0, 6.3))
    web = np.exp(-np.abs(f) * 2.2) * 0.6 + np.exp(-np.abs(g) * 2.6) * 0.5
    web = np.clip(web, 0, 1) ** 1.6
    deep = np.array([0.004, 0.025, 0.07])
    lit = np.array([0.18, 0.55, 0.75])
    rows = np.linspace(1.0, 0.45, size)[:, None, None] # brighter toward the top, where the light comes from
    rgb = deep + (lit - deep) * web[..., None] * rows
    return np.concatenate([rgb, np.ones((size, size, 1))], axis=2)


class Canvas:
    """A small raster to paint screens on: (0, 0) at the top left, x right, y down, colours sRGB 0..255."""

    def __init__(self, w, h, bg=(0, 0, 0)):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 3))
        self.a[:] = np.array(bg) / 255.0

    def rect(self, x0, y0, x1, y1, c):
        x0, x1 = int(max(0, min(x0, x1))), int(min(self.w, max(x0, x1)))
        y0, y1 = int(max(0, min(y0, y1))), int(min(self.h, max(y0, y1)))
        self.a[y0:y1, x0:x1] = np.array(c) / 255.0

    def frame(self, x0, y0, x1, y1, c, t=1):
        self.rect(x0, y0, x1, y0 + t, c)
        self.rect(x0, y1 - t, x1, y1, c)
        self.rect(x0, y0, x0 + t, y1, c)
        self.rect(x1 - t, y0, x1, y1, c)

    def line(self, x0, y0, x1, y1, c, t=1.0):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 2
        for i in range(n):
            s = i / (n - 1)
            x, y = x0 + (x1 - x0) * s, y0 + (y1 - y0) * s
            self.rect(x - t / 2, y - t / 2, x + t / 2 + 1, y + t / 2 + 1, c)

    def poly(self, pts, c, t=1.0, closed=False):
        for a, b in zip(pts, pts[1:] + (pts[:1] if closed else [])):
            self.line(a[0], a[1], b[0], b[1], c, t)

    def ellipse(self, cx, cy, rx, ry, c, t=1.0, fill=False):
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        m = d <= 1.0 if fill else np.abs(np.sqrt(d) - 1.0) * min(rx, ry) <= t / 2
        self.a[m] = np.array(c) / 255.0

    def text(self, x, y, w, rows, c, rng, gap=5, size=2):
        """Lines of 'text': short bars of random length."""
        for r in range(rows):
            xx = x
            while xx < x + w:
                ln = rng.integers(3, 12) * size
                self.rect(xx, y + r * gap, min(xx + ln, x + w), y + r * gap + size, c)
                xx += ln + 2 * size

    def pixels(self):
        lin = np.where(self.a <= 0.04045, self.a / 12.92, ((self.a + 0.055) / 1.055) ** 2.4)
        return np.concatenate([lin[::-1], np.ones((self.h, self.w, 1))], axis=2)


# --- preview -------------------------------------------------------------------------------------------------------

def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.004, 0.02, 0.035, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 4.0
    scene.world = world
    return scene


def camera(scene, eye, target, lens=28.0, w=1600, h=1100):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_start, cam.data.clip_end = 0.1, 100.0
    d = Vector(target) - Vector(eye)
    cam.location = eye
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = w, h
    return cam


def area_light(scene, name, at, size, energy, colour=(1.0, 1.0, 1.0), sy=None, aim=(0, 0, -1)):
    light = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
    light.data.energy = energy
    light.data.color = colour
    if sy is None:
        light.data.size = size
    else:
        light.data.shape = "RECTANGLE"
        light.data.size, light.data.size_y = size, sy
    light.location = at
    light.rotation_euler = Vector(aim).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(light)
    return light


def point_light(scene, name, at, energy, colour=(1.0, 1.0, 1.0), radius=0.1):
    light = bpy.data.objects.new(name, bpy.data.lights.new(name, "POINT"))
    light.data.energy = energy
    light.data.color = colour
    light.data.shadow_soft_size = radius
    light.location = at
    scene.collection.objects.link(light)
    return light


def mannequin(k, x, y, z, facing, coat="coat", seed=0):
    """A stand-in person for the preview only (not exported): 1.8 m, facing (dx, dy)."""
    rng = np.random.default_rng(seed)
    yaw = math.degrees(math.atan2(-facing[0], facing[1])) # local +y along facing
    parts = []
    with k.at(x, y, yaw, z):
        parts.append(k.boxc(-0.09, 0, 0.42, 0.13, 0.16, 0.84, "trousers", 0.04))
        parts.append(k.boxc(0.09, 0, 0.42, 0.13, 0.16, 0.84, "trousers", 0.04))
        parts.append(k.lathe(0, 0, [(0.55, 0.0), (0.55, 0.2), (0.9, 0.2), (1.25, 0.22), (1.45, 0.23), (1.5, 0.12),
                                     (1.52, 0.0)], coat, 12))
        parts.append(k.cyl(0, 0.0, 1.5, 1.58, 0.05, "skin", 8))
        parts.append(k.ball(0, 0.01, 1.68, 0.11, "skin", (0.9, 1.0, 1.1), 12))
        parts.append(k.ball(0, -0.015, 1.72, 0.112, "hair%d" % (seed % 3), (0.92, 1.0, 0.8), 12))
        reach = rng.uniform(0.15, 0.32)
        for s in (-1, 1):
            parts.append(k.bar((0.24 * s, 0, 1.42), (0.22 * s, reach * 0.5, 1.12), 0.045, coat, 8))
            parts.append(k.bar((0.22 * s, reach * 0.5, 1.12), (0.12 * s, reach + 0.12, 1.08), 0.04, coat, 8))
            parts.append(k.ball(0.1 * s, reach + 0.16, 1.07, 0.04, "skin", segs=8))
    for p in parts:
        p["group"] = "Preview"
    return parts
