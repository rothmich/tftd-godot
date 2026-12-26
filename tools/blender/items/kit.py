"""Modelling kit for the items' inventory pictures, built in Blender from scratch.

Every item is modelled by a script of its own in models/ (NN_name.py, NN = its picture's number in UNITS/BIGOBS.PCK),
with a build(k) that makes its parts from this kit. The scripts are original work: shapes and colours chosen to look
like the game's items, not taken from the game's files, so nothing of the game is needed to build or render them.

Coordinates are those of the game's 32 x 48 picture frame, in its pixels: x to the right, y DOWN from the top, so the
numbers can be read straight off an enlarged picture. Depth (z) is toward the viewer, the item's middle at z = 0.
Items stand as the game draws them: a gun muzzle up, its top (sights, carrying handle) to the left, grip to the right.

The camera looks straight at the frame (orthographic, the whole 32 x 48 frame), so the render lies where the game's
picture lies and the inventory places it as the game places its pictures.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix

W, H = 32, 48


def srgb(c):
    """0..255 sRGB to linear."""
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


# name: (sRGB colour, metallic, roughness, emission strength). Colours close to those the game's items are painted in.
MATERIALS = {
    "aqua": ((110, 214, 250), 0.2, 0.32, 0.0),       # the X-COM guns' light blue casing
    "aqua_light": ((190, 244, 255), 0.15, 0.25, 0.0),
    "aqua_dark": ((30, 110, 210), 0.2, 0.35, 0.0),
    "navy": ((16, 40, 110), 0.3, 0.45, 0.0),
    "steel": ((150, 160, 172), 0.85, 0.30, 0.0),
    "steel_dark": ((70, 78, 90), 0.8, 0.40, 0.0),
    "gunmetal": ((44, 48, 58), 0.7, 0.45, 0.0),
    "gold": ((255, 214, 40), 0.75, 0.28, 0.0),       # the alien and harpoon yellow
    "gold_dark": ((176, 120, 10), 0.75, 0.35, 0.0),
    "white": ((236, 240, 244), 0.0, 0.35, 0.0),
    "grey": ((150, 150, 156), 0.0, 0.5, 0.0),
    "black": ((14, 14, 18), 0.0, 0.5, 0.0),
    "red": ((220, 30, 24), 0.1, 0.35, 0.0),
    "green": ((90, 200, 40), 0.1, 0.35, 0.0),
    "orange": ((240, 130, 20), 0.1, 0.35, 0.0),
    "brown": ((120, 70, 30), 0.0, 0.6, 0.0),
    "glow_orange": ((240, 120, 10), 0.0, 0.4, 0.9),  # lit vents and cells
    "glow_yellow": ((250, 220, 40), 0.0, 0.4, 1.0),
    "glow_red": ((240, 40, 20), 0.0, 0.4, 1.0),
    "glow_green": ((110, 230, 50), 0.0, 0.4, 1.0),
    "glow_blue": ((90, 200, 255), 0.0, 0.4, 1.0),
    "glass": ((150, 220, 255), 0.0, 0.05, 0.3),
}


class Kit:
    def __init__(self):
        self._mats = {}
        self.parts = []

    # --- materials -------------------------------------------------------------------------------------------------
    def mat(self, name):
        if isinstance(name, bpy.types.Material):
            return name
        if name in self._mats:
            return self._mats[name]
        colour, metal, rough, glow = MATERIALS[name] if name in MATERIALS else ((255, 0, 255), 0, 0.5, 0)
        return self.material(name, colour, metal, rough, glow)

    def material(self, name, colour, metal=0.0, rough=0.4, glow=0.0):
        """A material of one's own: colour 0..255 sRGB."""
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = srgb(colour)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        # Made things, not flat paint: the roughness varies a little, the surface has a faint grain, and every edge
        # catches the light as a small rounded chamfer (the Bevel node: drawn by Cycles, it costs no geometry).
        nodes, links = m.node_tree.nodes, m.node_tree.links
        coords = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.9
        noise.inputs["Detail"].default_value = 6.0
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        vary = nodes.new("ShaderNodeMapRange")
        vary.inputs["To Min"].default_value = max(0.02, rough - 0.08)
        vary.inputs["To Max"].default_value = min(1.0, rough + 0.10)
        links.new(noise.outputs["Fac"], vary.inputs["Value"])
        links.new(vary.outputs["Result"], b.inputs["Roughness"])
        edge = nodes.new("ShaderNodeBevel")
        edge.samples = 8
        edge.inputs["Radius"].default_value = 0.16
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.06
        bump.inputs["Distance"].default_value = 0.05
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(edge.outputs["Normal"], bump.inputs["Normal"])
        links.new(bump.outputs["Normal"], b.inputs["Normal"])
        if glow > 0:
            b.inputs["Emission Color"].default_value = srgb(colour)
            b.inputs["Emission Strength"].default_value = glow
        self._mats[name] = m
        return m

    # --- placing ---------------------------------------------------------------------------------------------------
    @staticmethod
    def to3(x, y, z=0.0):
        return Vector((x, H - y, z))

    def _obj(self, name, bm, mat, smooth, bevel, segments=3):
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
            mod.harden_normals = False
        if smooth:
            mesh.shade_smooth()
            try:
                mesh.set_sharp_from_angle(angle=math.radians(40))
            except Exception:
                pass
        self.parts.append(obj)
        return obj

    # --- shapes (picture pixels; y down) ---------------------------------------------------------------------------
    def box(self, x0, y0, x1, y1, depth=4.0, mat="aqua", bevel=0.4, z=0.0, name="box"):
        """A block covering picture pixels x0..x1, y0..y1 (x1, y1 the far edges), depth thick, its middle at z."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((x0 + (v.co.x + 0.5) * (x1 - x0), H - (y0 + (0.5 - v.co.y) * (y1 - y0)), z + v.co.z * depth))
        bevel = min(bevel, 0.45 * min(abs(x1 - x0), abs(y1 - y0), depth))
        return self._obj(name, bm, mat, bevel >= 0.3, bevel, 4)

    def shape(self, points, depth=4.0, mat="aqua", bevel=0.4, z=0.0, name="shape", smooth=False):
        """A flat outline (picture pixels, any order around) pushed out depth thick: grips, fins, odd plates."""
        bm = bmesh.new()
        front = [bm.verts.new(self.to3(x, y, z + depth / 2)) for x, y in points]
        back = [bm.verts.new(self.to3(x, y, z - depth / 2)) for x, y in points]
        n = len(points)
        f = bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((front[i], back[i], back[j], front[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._obj(name, bm, mat, smooth or bevel >= 0.3, bevel, 4)

    def cyl(self, x0, y0, x1, y1, mat="aqua", axis="y", depth=None, z=0.0, verts=24, bevel=0.3, name="cyl"):
        """A cylinder filling the rectangle x0..x1, y0..y1 as seen, its axis along the picture's y (up the item) or x.
        Its round side faces the viewer; depth (the size toward the viewer) is its width unless given."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=0.5, radius2=0.5, depth=1.0)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for v in bm.verts:
            a, b, c = v.co.x, v.co.y, v.co.z # c along the axis, -0.5..0.5
            if axis == "z": # its round face toward the viewer: screw heads, lenses, buttons, dials
                d = depth if depth is not None else 1.0
                v.co = Vector((cx + a * (x1 - x0), H - (cy - b * (y1 - y0)), z + c * d))
                continue
            if axis == "y":
                w = x1 - x0
                d = depth if depth is not None else w
                v.co = Vector((cx + a * w, H - (cy - c * (y1 - y0)), z + b * d))
            else:
                h = y1 - y0
                d = depth if depth is not None else h
                v.co = Vector((cx + c * (x1 - x0), H - (cy + a * h), z + b * d))
        return self._obj(name, bm, mat, True, bevel)

    def lathe(self, profile, cx, mat="aqua", verts=32, z=0.0, name="lathe", squash=1.0, bevel=0.0):
        """Turned round the picture's vertical line x = cx: profile is (y, radius) from top to bottom.
        Torpedoes, grenades, canisters. squash < 1 makes it flatter toward the viewer."""
        bm = bmesh.new()
        rings = []
        for y, r in profile:
            ring = []
            for i in range(verts):
                a = 2 * math.pi * i / verts
                if r <= 1e-4:
                    ring = [bm.verts.new(self.to3(cx, y, z))]
                    break
                ring.append(bm.verts.new(self.to3(cx + r * math.cos(a), y, z + r * math.sin(a) * squash)))
            rings.append(ring)
        for ra, rb in zip(rings, rings[1:]):
            if len(ra) == 1 and len(rb) == 1:
                continue
            if len(ra) == 1:
                for i in range(verts):
                    bm.faces.new((ra[0], rb[(i + 1) % verts], rb[i]))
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
        return self._obj(name, bm, mat, True, bevel)

    def sphere(self, cx, cy, r, mat="aqua", z=0.0, squash=1.0, name="ball", rings=16):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=rings * 2, v_segments=rings, radius=r)
        for v in bm.verts:
            v.co = self.to3(cx + v.co.x, cy - v.co.y, z + v.co.z * squash)
        return self._obj(name, bm, mat, True, 0.0)

    def tube(self, points, r, mat="steel_dark", name="tube", sides=12):
        """A pipe, cable or hose through picture points (x, y) or (x, y, z), rounded at its bends."""
        curve = bpy.data.curves.new(name, "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = r
        curve.bevel_resolution = max(2, sides // 4)
        curve.use_fill_caps = True
        spline = curve.splines.new("BEZIER")
        spline.bezier_points.add(len(points) - 1)
        for bp, p in zip(spline.bezier_points, points):
            bp.co = self.to3(p[0], p[1], p[2] if len(p) > 2 else 0.0)
            bp.handle_left_type = bp.handle_right_type = "AUTO"
        obj = bpy.data.objects.new(name, curve)
        bpy.context.scene.collection.objects.link(obj)
        curve.materials.append(self.mat(mat))
        # as a mesh, like every other part (and so it goes into the game's model)
        bpy.context.view_layer.objects.active = obj
        dg = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
        bpy.data.objects.remove(obj)
        out = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(out)
        mesh.shade_smooth()
        self.parts.append(out)
        return out

    def torus(self, cx, cy, R, r, mat="steel", axis="y", z=0.0, name="ring", verts=32, tube_verts=12, squash=1.0):
        """A ring of radius R, its tube r thick: round the picture's vertical line (axis y: a band round a barrel),
        or facing the viewer (axis z: a lens rim, a dial)."""
        bm = bmesh.new()
        rows = []
        for i in range(verts):
            a = 2 * math.pi * i / verts
            row = []
            for j in range(tube_verts):
                b = 2 * math.pi * j / tube_verts
                rr = R + r * math.cos(b)
                if axis == "y":
                    p = self.to3(cx + rr * math.cos(a), cy - r * math.sin(b), z + rr * math.sin(a) * squash)
                else:
                    p = self.to3(cx + rr * math.cos(a), cy - rr * math.sin(a), z + r * math.sin(b))
                row.append(bm.verts.new(p))
            rows.append(row)
        for i in range(verts):
            ra, rb = rows[i], rows[(i + 1) % verts]
            for j in range(tube_verts):
                bm.faces.new((ra[j], rb[j], rb[(j + 1) % tube_verts], ra[(j + 1) % tube_verts]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._obj(name, bm, mat, True, 0.0)

    def screw(self, cx, cy, z, r=0.45, mat="steel", name="screw"):
        """A small screw head facing the viewer at depth z, with its slot."""
        k = self.cyl(cx - r, cy - r, cx + r, cy + r, mat, axis="z", depth=0.3, z=z + 0.15, verts=12, bevel=0.08, name=name)
        self.box(cx - r * 0.8, cy - 0.08, cx + r * 0.8, cy + 0.08, 0.12, "black", 0.0, z=z + 0.32, name=name + "_slot")
        return k

    def groove(self, x0, y0, x1, y1, z, mat="black", name="groove"):
        """A panel line: a thin dark seam on a face at depth z (its front)."""
        return self.box(x0, y0, x1, y1, 0.1, mat, 0.0, z=z + 0.02, name=name)

    def slots(self, x0, y0, x1, y1, n, mat="black", depth=None, z=None, along="x", gap=0.5, inset=0.3, name="slot"):
        """n stripes across a face (vents, cell windows): along x (side by side) or y (one over another).
        They stand a little out of the face at z (default: just in front of z = depth of the part they sit on)."""
        out = []
        for i in range(n):
            if along == "x":
                w = (x1 - x0 - gap * (n - 1)) / n
                a, b = x0 + i * (w + gap), x0 + i * (w + gap) + w
                out.append(self.box(a, y0, b, y1, depth or 0.6, mat, 0.1, z if z is not None else 0.0, name))
            else:
                h = (y1 - y0 - gap * (n - 1)) / n
                a, b = y0 + i * (h + gap), y0 + i * (h + gap) + h
                out.append(self.box(x0, a, x1, b, depth or 0.6, mat, 0.1, z if z is not None else 0.0, name))
        return out

    def turn(self, obj, degrees, about=None, axis="Z"):
        """Turns a part in the picture's plane (axis Z) about a picture point."""
        px, py = about if about else (0.0, 0.0)
        p = self.to3(px, py)
        obj.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(-degrees if axis == "Z" else degrees), 4, axis) \
            @ Matrix.Translation(-p) @ obj.matrix_world
        return obj


# --- scene and render ---------------------------------------------------------------------------------------------

VIEW_YAW = 22.0
VIEW_PITCH = 10.0


def new_scene(scale=8):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES" # path traced: soft light, real shadows in the seams, edges that catch the light
    scene.cycles.device = "CPU"
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.render.resolution_x, scene.render.resolution_y = W * scale, H * scale
    scene.render.film_transparent = True
    scene.render.filter_size = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.45
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.62, 0.7, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
    scene.world = world
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = H
    cam.data.clip_start, cam.data.clip_end = 1.0, 400.0
    # Turned a little to the right and down, so the item's thickness shows on its right side as in the pictures.
    yaw, pitch = math.radians(VIEW_YAW), math.radians(VIEW_PITCH)
    centre = Vector((W / 2, H / 2, 0.0))
    cam.location = centre + Vector((math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch))) * 200.0
    back = (cam.location - centre).normalized() # the camera's +Z
    right = Vector((0.0, 1.0, 0.0)).cross(back).normalized()
    up = back.cross(right)
    cam.matrix_world = Matrix((right, up, back)).transposed().to_4x4()
    cam.matrix_world.translation = centre + back * 200.0
    scene.collection.objects.link(cam)
    scene.camera = cam
    # The game's pictures are lit from the top left and the front: a big soft key there, a fill from the right, a rim
    # from behind on the right, all large and soft (area lights) as in a photographer's studio.
    for name, energy, size, direction in (("key", 9000.0, 40.0, (-0.8, 0.75, 0.8)), ("fill", 2200.0, 60.0, (1.0, -0.2, 0.7)),
                                          ("rim", 7000.0, 25.0, (0.7, 0.5, -0.9))):
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
        light.data.energy = energy
        light.data.size = size
        d = Vector(direction).normalized()
        light.location = Vector((W / 2, H / 2, 0.0)) + d * 70.0
        light.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(light)
    return scene


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def flatten_for_gltf(parts):
    """glTF has no colour ramps: a paint shaded by one (the lacquers, pale to dark across the part) was written as
    plain white, and its glow made it whiter still. Give such a paint the ramp's colour where the part faces the
    viewer and a little away from the light (three quarters along) as a plain colour, for its base and its glow. Run after the picture is
    rendered: the picture keeps the shaded paint."""
    done = set()
    for p in parts:
        for slot in p.material_slots:
            m = slot.material
            if m is None or m.name in done or not m.use_nodes:
                continue
            done.add(m.name)
            b = m.node_tree.nodes.get("Principled BSDF")
            if b is None:
                continue
            for socket in ("Base Color", "Emission Color"):
                inp = b.inputs[socket]
                if inp.is_linked and inp.links[0].from_node.bl_idname == "ShaderNodeValToRGB":
                    colour = inp.links[0].from_node.color_ramp.evaluate(0.75)
                    m.node_tree.links.remove(inp.links[0])
                    inp.default_value = colour


def export_glb(path, parts):
    """The model for the battlescape: picture pixels as they are (the game scales them)."""
    flatten_for_gltf(parts)
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_format="GLB")
