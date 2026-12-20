"""Modelling kit for X-COM's own craft (the interceptors and transports seen in the base's sub pens), built in Blender
from scratch.

Each craft has a script of its own, craft/<Name>.py (Barracuda.py, Manta.py), with NAME = "BARRACUDA" (the craft's
name in the game's rules) and a build(k) that models it from this kit. build_craft.py runs them, exports
Craft_<NAME>.glb and renders pictures to compare with the UFOpaedia painting. The scripts are original work: shapes and
colours chosen from looking at the paintings, nothing taken from the game's files.

Coordinates are metres at the craft's real size: x to starboard, +y the bow (forward), z up. A script models the craft
standing wherever it likes in z and calls k.waterline(z) with the height where the sea's surface cuts the hull (the
craft floats about a third out of the water); finish() moves that height to z = 0. The script models the craft's
centreline on x = 0 itself (finish() does not move it in x, so a craft with something on one side only, as the
Manta's single pod, keeps its centreline at the origin). (glTF makes that +Y up with the bow at -Z in Godot.)

What the export holds: one top node "Craft_<NAME>" (an empty; NAME as the game's rules spell the craft's type, so a
loader finds cache/base/models/Craft_<type>.glb from the craft's "type" as it is) with custom properties exported as
glTF node extras:
  type        the model's key, always the script's NAME: for X-COM's craft the rules' craft type (BARRACUDA,
              MANTA), for the others the file name (USO_SURVEY_SHIP, USO_ESCORT, WPN_AJAX, PRJ_DUP ...)
  name        (the alien subs and weapons) the project's own name for the thing, as geo_state.gd and
              base_rules.gd spell it ("Survey Ship", "Escort", "Ajax Launcher", "Ajax Torpedoes" ...); the rules'
              STR_ names, where there are any, are in further extras (uso, weapon, round)
  length, width, height   the craft's overall size in metres, at its real size
  dock_scale  the scale that fits the craft in the Sub Pen's moon pool (its "Craft_Dock": 11 x 7 m) with a margin
              of DOCK_MARGIN metres all round, 1.0 if it fits as it is. The craft are modelled at their real size,
              larger than the pool; whoever places one at a Craft_Dock scales it by this (or by the dock's own
              length and width extras against length and width here).
  bow, waterline  notes on the axes.
A free-swimming craft (an alien sub in the interception) calls k.centre_origin() instead of k.waterline(): finish()
then puts the origin at the hull's centre of volume (x included) and writes origin = "centre of volume" in place of
waterline and dock_scale. k.marker(name, point) adds an empty there (in the current frame) under the top node, moved
with the hull (weapon emitters, damage points, engines); k.extras[key] = value adds more extras to the top node.
Under it one mesh "<NAME>_hull" with one material per surface. Materials are plain Principled BSDF values (colour,
metal, roughness, emission, alpha), named "<Name>_<finish>" (Barracuda_hull, Manta_hull) so that two craft, or a craft
built into a room's .blend, never share a name; lights are emissive materials, no lamps, at the strengths GLOW (a
light) and GLOW_SOFT (a dim glow, a halo) so that every craft blooms alike in the same scene.

Shapes:
  loft(rings, mat)              a skin through rings of 3D points (all the same count), closed round each ring, the
                                ends capped; mats may differ per span. The tool for hulls (rings across the length)
                                and wings (rings across the span).
  section(half)                 a ring from half a cross-section (x >= 0 points, top centre round to bottom centre),
                                mirrored to port.
  box / boxc / ball / cyl / bar plain parts.
  mirror=True on any shape      also builds it mirrored to port (x -> -x).
"""
import bpy, bmesh, math, contextlib, os
from mathutils import Vector, Matrix


GLOW = 3.0          # emission strength of a craft's lights
GLOW_SOFT = 1.5     # and of its dim glows (halos, exhausts)
DOCK = (11.0, 7.0)  # the Sub Pen's pool, length and width in metres (tools/blender/base/rooms/Sub_Pen.py)
DOCK_MARGIN = 0.3


def srgb(c):
    """0..255 sRGB to linear."""
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ramp(t, t0, t1, a, b):
    """a before t0, b after t1, eased between."""
    if t1 == t0:
        return a if t < t0 else b
    return lerp(a, b, smooth((t - t0) / (t1 - t0)))


def section(half, y):
    """A closed ring at length y from half a cross-section: (x, z) points from the top centre (x = 0) round the
    starboard side to the bottom centre (x = 0); the points between are mirrored to port."""
    ring = [Vector((x, y, z)) for x, z in half]
    return ring + [Vector((-x, y, z)) for x, z in reversed(half[1:-1])]


def ring_materials(half_face_mats):
    """Materials per point of a ring made by section() from materials per face of the half section (face i runs
    from half[i] to half[i + 1]): the port side gets the same as the starboard. For loft(ring_mats=...)."""
    hf = list(half_face_mats)
    n = len(hf) + 1
    return hf + [hf[n - 2]] + [hf[n - 3 - m] for m in range(n - 3)] + [hf[0]]


def foil_ring(le, te, thick, up, sharp_te=0.02):
    """A ring of seven points round a lens-shaped foil section from its leading edge le to trailing edge te (3D
    points), thick across, the thickness along the unit vector up: the thickest at 30% of the chord."""
    le, te, up = Vector(le), Vector(te), Vector(up).normalized()
    a, b = le.lerp(te, 0.3), le.lerp(te, 0.75)
    return [le, a + up * thick / 2, b + up * thick * 0.36, te + up * sharp_te,
            te - up * sharp_te, b - up * thick * 0.36, a - up * thick / 2]


class Kit:
    def __init__(self, name):
        self.name = name
        self._mats = {}
        self.parts = []
        self.frame = Matrix.Identity(4)
        self.water_z = 0.0
        self.top = None
        self.hull = None
        self.origin = "waterline"
        self.markers = []        # (name, point in the craft's axes)
        self.marker_obs = []
        self.extras = {}

    # --- materials -------------------------------------------------------------------------------------------------
    def material(self, name, colour, metal=0.0, rough=0.4, glow=0.0, alpha=1.0):
        """Defines a material: colour 0..255 sRGB, glow the emission strength (lights), alpha < 1 for glass. The
        scripts name it by its finish ("hull"); Blender and the export call it "<Name>_hull"."""
        if name in self._mats:
            return self._mats[name]
        m = bpy.data.materials.new(self.name.title() + "_" + name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = srgb(colour)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        if glow > 0:
            b.inputs["Emission Color"].default_value = srgb(colour)
            b.inputs["Emission Strength"].default_value = glow
        if alpha < 1.0:
            b.inputs["Alpha"].default_value = alpha
            try:
                m.surface_render_method = "BLENDED"
            except Exception:
                m.blend_method = "BLEND"
            m.use_backface_culling = False
        self._mats[name] = m
        return m

    def mat(self, name):
        if isinstance(name, bpy.types.Material):
            return name
        if name not in self._mats:
            return self.material(name, (255, 0, 255))
        return self._mats[name]

    def waterline(self, z):
        """The height (in the script's own z) where the sea's surface cuts the hull; becomes z = 0."""
        self.water_z = z

    def centre_origin(self):
        """For a craft that swims freely (not moored): finish() puts the origin at the hull's centre of volume."""
        self.origin = "volume"

    def marker(self, name, point):
        """An empty named name at point (in the current frame), exported under the top node."""
        self.markers.append((name, self.frame @ Vector(point)))

    # --- frames ----------------------------------------------------------------------------------------------------
    @contextlib.contextmanager
    def xform(self, m):
        """Builds inside a frame given as a 4x4 matrix in the current one."""
        old = self.frame
        self.frame = old @ m
        try:
            yield
        finally:
            self.frame = old

    @contextlib.contextmanager
    def at(self, x, y, z=0.0, yaw=0.0, pitch=0.0, roll=0.0):
        """A frame at (x, y, z), turned yaw about z, then pitch about x, then roll about y (degrees)."""
        m = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
             @ Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y"))
        with self.xform(m):
            yield

    # --- building --------------------------------------------------------------------------------------------------
    def mesh(self, name, verts, faces, mats, face_mats=None, sharp=32.0, mirror=False, flat=False):
        """A part from vertices and faces; mats a material name or a list, face_mats each face's index into it."""
        if isinstance(mats, (str, bpy.types.Material)):
            mats = [mats]
        out = []
        for side in ((1, -1) if mirror else (1,)):
            vs = [Vector(v) for v in verts]
            fs = [tuple(f) for f in faces]
            me = bpy.data.meshes.new(name)
            me.from_pydata([tuple(v) for v in vs], [], fs)
            me.validate()
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)   # outward, however the faces were wound
            bm.to_mesh(me)
            bm.free()
            for m in mats:
                me.materials.append(self.mat(m))
            if face_mats is not None:
                for p, i in zip(me.polygons, face_mats):
                    p.material_index = i
            if flat:
                me.shade_flat()
            else:
                me.shade_smooth()
                try:
                    me.set_sharp_from_angle(angle=math.radians(sharp))
                except Exception:
                    pass
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            # the port copy is mirrored in the craft's own axes (x -> -x), whatever frame the part was built in
            ob.matrix_world = self.frame if side == 1 else Matrix.Scale(-1, 4, (1, 0, 0)) @ self.frame
            self.parts.append(ob)
            out.append(ob)
        return out[0]

    def loft(self, rings, mat="hull", mats=None, cap0=True, cap1=True, name="loft", sharp=32.0, mirror=False,
             cap_mat=None, ring_mats=None):
        """A skin through rings (lists of 3D points, all the same count, each ordered the same way round).
        mats: a material per span between rings (names) instead of one mat; ring_mats: a material per point index
        round the ring (for stripes running the length) - a face takes the material of its first point.
        Caps close the first and last rings (as fans round their centre); cap_mat for both caps."""
        n = len(rings[0])
        verts, faces, fm = [], [], []
        names = [mat]
        def idx(m):
            if m not in names:
                names.append(m)
            return names.index(m)
        for r in rings:
            verts += [tuple(p) for p in r]
        for i in range(len(rings) - 1):
            a, b = i * n, (i + 1) * n
            span = idx(mats[i]) if mats else 0
            for j in range(n):
                k2 = (j + 1) % n
                faces.append((a + j, a + k2, b + k2, b + j))
                fm.append(idx(ring_mats[j]) if ring_mats and ring_mats[j] else span)
        for which, ring_i, flip in ((cap0, 0, True), (cap1, len(rings) - 1, False)):
            if not which:
                continue
            c = Vector((0, 0, 0))
            for p in rings[ring_i]:
                c += Vector(p)
            c /= n
            ci = len(verts)
            verts.append(tuple(c))
            base = ring_i * n
            for j in range(n):
                k2 = (j + 1) % n
                f = (base + j, base + k2, ci)
                faces.append(tuple(reversed(f)) if flip else f)
                if cap_mat:
                    fm.append(idx(cap_mat))
                else:
                    fm.append(idx(mats[0 if ring_i == 0 else -1]) if mats else 0)
        return self.mesh(name, verts, faces, names, fm, sharp, mirror)

    def foil(self, sections, mat="hull", mats=None, mirror=False, name="foil", under=None):
        """A wing, fin or vane: a loft through foil sections, each (le, te, thickness, up) as foil_ring takes them,
        from root to tip; mats per span between sections; under a material for the side away from up."""
        rm = [mat, mat, mat, under, under, under, under] if under else None
        return self.loft([foil_ring(*s) for s in sections], mat, mats=mats, name=name, mirror=mirror, sharp=40,
                         ring_mats=rm)

    def box(self, x0, y0, z0, x1, y1, z1, mat="hull", bevel=0.0, mirror=False, name="box", segments=1):
        lo = Vector((min(x0, x1), min(y0, y1), min(z0, z1)))
        hi = Vector((max(x0, x1), max(y0, y1), max(z0, z1)))
        vs = [(x, y, z) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        ob = self.mesh(name, vs, fs, mat, mirror=False, flat=True)
        bevel = min(bevel, 0.45 * min(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z))
        if bevel >= 0.003:
            mod = ob.modifiers.new("bevel", "BEVEL")
            mod.width = bevel
            mod.segments = segments
            ob.data.shade_smooth()
            try:
                ob.data.set_sharp_from_angle(angle=math.radians(32))
            except Exception:
                pass
        if mirror:
            ob2 = ob.copy()
            ob2.data = ob.data.copy()
            bpy.context.scene.collection.objects.link(ob2)
            ob2.matrix_world = Matrix.Scale(-1, 4, (1, 0, 0)) @ ob.matrix_world
            self.parts.append(ob2)
        return ob

    def boxc(self, cx, cy, cz, sx, sy, sz, mat="hull", bevel=0.0, mirror=False, name="box", segments=1):
        return self.box(cx - sx / 2, cy - sy / 2, cz - sz / 2, cx + sx / 2, cy + sy / 2, cz + sz / 2, mat, bevel,
                        mirror, name, segments)

    def ball(self, cx, cy, cz, r, mat="hull", scale=(1, 1, 1), segs=16, rings=8, mirror=False, name="ball",
             zcut=None):
        """An ellipsoid; zcut (-1..1) drops the part below that fraction of its height (a dome)."""
        vs, fs = [], []
        lat0 = -math.pi / 2 if zcut is None else math.asin(max(-1.0, min(1.0, zcut)))
        rows = []
        for i in range(rings + 1):
            lat = lerp(lat0, math.pi / 2, i / rings)
            row = []
            for j in range(segs):
                lon = 2 * math.pi * j / segs
                if i == rings:
                    row.append(len(vs)); vs.append((cx, cy, cz + r * scale[2])); break
                row.append(len(vs))
                vs.append((cx + r * scale[0] * math.cos(lat) * math.cos(lon),
                           cy + r * scale[1] * math.cos(lat) * math.sin(lon),
                           cz + r * scale[2] * math.sin(lat)))
            rows.append(row)
        for i in range(rings):
            a, b = rows[i], rows[i + 1]
            for j in range(segs):
                k2 = (j + 1) % segs
                if len(b) == 1:
                    fs.append((a[j], a[k2], b[0]))
                else:
                    fs.append((a[j], a[k2], b[k2], b[j]))
        fs.append(tuple(reversed(rows[0])))
        ob = self.mesh(name, vs, fs, mat, sharp=60, mirror=mirror)
        return ob

    def cyl(self, a, b, r, mat="hull", segs=12, r_b=None, mirror=False, name="cyl"):
        """A round bar (or cone, with r_b) from point a to point b, capped."""
        pa, pb = Vector(a), Vector(b)
        d = pb - pa
        q = d.normalized().to_track_quat("Z", "Y").to_matrix()
        rings = []
        for p, rr in ((pa, r), (pb, r if r_b is None else r_b)):
            rings.append([p + q @ Vector((rr * math.cos(2 * math.pi * j / segs), rr * math.sin(2 * math.pi * j / segs),
                                          0)) for j in range(segs)])
        return self.loft(rings, mat, name=name, mirror=mirror, sharp=50)

    # --- finishing -------------------------------------------------------------------------------------------------
    def finish(self):
        """Applies modifiers, joins every part into one mesh "<NAME>_hull" under the top empty "Craft_<NAME>", moves
        the waterline to z = 0, and records length, width and height on the top node. Returns (length, width, height)."""
        dg = bpy.context.evaluated_depsgraph_get()
        bm = bmesh.new()
        mats = []
        for ob in self.parts:
            ev = ob.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(ev)
            me.transform(ob.matrix_world)
            if ob.matrix_world.determinant() < 0:
                me.flip_normals()
            remap = []
            for m in me.materials:
                if m not in mats:
                    mats.append(m)
                remap.append(mats.index(m))
            for p in me.polygons:
                p.material_index = remap[p.material_index] if remap else 0
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
        for ob in self.parts:
            bpy.data.objects.remove(ob)
        self.parts = []
        if self.origin == "volume":
            shift = volume_centre(bm)
            for v in bm.verts:
                v.co -= shift
        else:
            shift = Vector((0.0, 0.0, self.water_z))
            for v in bm.verts:
                v.co.z -= self.water_z
        me = bpy.data.meshes.new(self.name + "_hull")
        bm.to_mesh(me)
        bm.free()
        for m in mats:
            me.materials.append(m)
        hull = bpy.data.objects.new(self.name + "_hull", me)
        bpy.context.scene.collection.objects.link(hull)
        top = bpy.data.objects.new("Craft_" + self.name, None)
        top.empty_display_type = "ARROWS"
        bpy.context.scene.collection.objects.link(top)
        hull.parent = top
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        dims = (round(max(ys) - min(ys), 3), round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3))
        top["type"] = self.name
        top["length"], top["width"], top["height"] = dims
        if self.origin == "volume":
            top["bow"] = "+Y in Blender (-Z in Godot)"
            top["origin"] = "centre of volume"
        else:
            top["dock_scale"] = round(min(1.0, (DOCK[0] - 2 * DOCK_MARGIN) / dims[0],
                                          (DOCK[1] - 2 * DOCK_MARGIN) / dims[1]), 4)
            top["bow"] = "+Y in Blender (-Z in Godot)"
            top["waterline"] = "z = 0 (y = 0 in Godot)"
        for key, value in self.extras.items():
            top[key] = value
        for name, p in self.markers:
            e = bpy.data.objects.new(name, None)
            e.empty_display_type = "PLAIN_AXES"
            e.empty_display_size = 0.3
            bpy.context.scene.collection.objects.link(e)
            e.parent = top
            e.location = p - shift
            self.marker_obs.append(e)
        self.top, self.hull = top, hull
        self.bounds = ((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))
        return dims

    def triangles(self):
        me = self.hull.data
        return sum(len(p.vertices) - 2 for p in me.polygons)

    def export(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        self.top.select_set(True)
        self.hull.select_set(True)
        for e in self.marker_obs:
            e.select_set(True)
        bpy.context.view_layer.objects.active = self.top
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_format="GLB",
                                  export_extras=True, export_yup=True, export_lights=False, export_cameras=False)


def volume_centre(bm):
    """The centre of volume of a closed mesh (signed tetrahedra from the origin; parts that overlap count twice)."""
    vol, c = 0.0, Vector((0.0, 0.0, 0.0))
    for f in bm.faces:
        vs = [v.co for v in f.verts]
        for i in range(1, len(vs) - 1):
            a, b, d = vs[0], vs[i], vs[i + 1]
            v6 = a.dot(b.cross(d))
            vol += v6
            c += v6 * (a + b + d) / 4.0
    return c / vol if abs(vol) > 1e-9 else Vector((0.0, 0.0, 0.0))


# --- previews ------------------------------------------------------------------------------------------------------

def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def stage(scene, bounds, samples=48, size=(960, 600)):
    """Cycles on the processor, a deep-sea background, the sea's light from above and a soft fill from below."""
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"    # keeps the lights' colours (AgX bleaches them)
    scene.view_settings.exposure = 0.2
    world = bpy.data.worlds.new("sea")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.008, 0.035, 0.05, 1.0)
    bg.inputs["Strength"].default_value = 0.9
    scene.world = world
    sun = bpy.data.objects.new("sea_light", bpy.data.lights.new("sea_light", "SUN"))
    sun.data.energy = 3.0
    sun.data.color = (0.7, 0.92, 1.0)
    sun.data.angle = math.radians(15)
    sun.rotation_euler = (math.radians(30), math.radians(-20), math.radians(40))
    scene.collection.objects.link(sun)
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN"))
    fill.data.energy = 0.6
    fill.data.color = (0.4, 0.8, 0.9)
    fill.rotation_euler = (math.radians(150), 0, math.radians(-60))
    scene.collection.objects.link(fill)


def camera(scene, target, dist, azimuth, elevation, lens=50.0, ortho=None):
    """A camera looking at target from dist metres; azimuth degrees from the bow (+y) toward starboard (+x),
    elevation degrees up. ortho = view width in metres for a straight-on picture."""
    cam = scene.camera
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens
    cam.data.clip_start, cam.data.clip_end = 0.05, 1000.0
    az, el = math.radians(azimuth), math.radians(elevation)
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    cam.location = Vector(target) + d * dist
    up = "Y"
    cam.rotation_euler = (-d).to_track_quat("-Z", up).to_euler()
    if abs(elevation) > 89.0:
        cam.rotation_euler = (0, 0, math.radians(90 if elevation > 0 else -90))   # top view: bow to the right


def render(scene, path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
