"""Modelling kit for the base's rooms in 3D, built in Blender from scratch.

Every room (a facility of the 6 x 6 base grid) is modelled by a script of its own, rooms/<Name_With_Underscores>.py,
with a build(k) that makes it from this kit; build_rooms.py builds them, exports <out>/models/<Name>.glb and renders
<out>/renders/<Name>.png. The scripts and the pictures they draw (textures included) are original work: nothing of
the game's files is used or needed.

Coordinates are metres, Blender's axes: x east, y NORTH, z up (the glTF exporter turns them into Godot's: Blender +y
= Godot -z). A room is centred on the origin in its own footprint, one grid cell 10 m x 10 m (x, y in -5..5; a 2 x 2
room -10..10), its floor's top at z = 0. Its walls stand inside the footprint less a 0.6 m margin (so 1.2 m between
two rooms' walls, where Godot puts the connecting tunnel), a doorway 1.2 m wide, 2.2 m high in the middle of each side.

Parts go into named groups, each joined into one top-level node of the glTF:
  "Room"        (the default) the floor, the walls up to the cut-away height (2.8 m) and everything inside;
  "Shell_Roof"  everything that hides the inside when seen from above (upper walls, roof): Godot hides it to look in;
  "Door_N" .. "Door_W"  the closed door leaves of each side's doorway (Godot hides those where a tunnel joins);
                         a room with several doorways on a side (the 2 x 2 Sub Pen) has Door_N_1, Door_N_2 ...;
  "Water_<n>"   a water surface (a flat sheet facing up): Godot gives it its own moving-water shader.
Markers are empties: "Spot_<n>" where a worker stands (its -y axis toward the work: put the worker model with the
spot's transform and it faces the work), "Light_<n>" where Godot puts a small light (colour and energy in its extras).

A prop is built facing -y (its user stands on its -y side) at the origin, then placed with `with k.at(x, y, yaw):`.
yaw turns it counter-clockwise seen from above: 0 its front to the south (backed onto a north wall), 90 to the east
(backed onto a west wall), 180 to the north, -90 to the west.  k.on_wall(side, along) gives (x, y, yaw) for a prop
backed onto a side's inner wall face.
"""
import bpy, bmesh, math, os, random
from contextlib import contextmanager
from mathutils import Vector, Matrix
import importlib.util

_spec = importlib.util.spec_from_file_location(
    "base_item_kit", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "items", "kit.py"))
item_kit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(item_kit)
srgb = item_kit.srgb

CELL = 10.0          # a grid cell's side
MARGIN = 0.6         # between a cell's edge and its room's outer wall face
WALL_T = 0.25        # wall thickness (hull plate + inner lining)
CUT = 2.8            # the cut-away height: above it everything is "Shell_Roof"
DOOR_W, DOOR_H = 1.2, 2.2
CHAMFER = 1.3        # the octagonal module's cut corners (along each wall)

# --- textures: drawn here, by code (pixel art of our own), packed into the .glb --------------------------------------


def _img(name, w, h, fn):
    """An image of w x h drawn by fn(x, y) -> (r, g, b) in 0..255 sRGB (y up from the bottom)."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    img = bpy.data.images.new(name, w, h, alpha=False)
    px = [0.0] * (w * h * 4)
    for y in range(h):
        for x in range(w):
            r, g, b = fn(x, y)
            i = (y * w + x) * 4
            px[i], px[i + 1], px[i + 2], px[i + 3] = r / 255.0, g / 255.0, b / 255.0, 1.0
    img.pixels[:] = px
    img.pack()
    return img


def _rnd(x, y, seed=0):
    """A steady hash noise 0..1 for pixel (x, y)."""
    n = (x * 374761393 + y * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return (n & 0xFFFF) / 65535.0


def _mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _shade(c, f):
    return tuple(max(0, min(255, v * f)) for v in c)


def tex_hazard():
    """Yellow and black diagonal stripes, a little worn. One repeat = 2 stripe pairs."""
    Y, K = (236, 190, 30), (24, 24, 26)
    def f(x, y):
        c = Y if ((x + y) // 32) % 2 == 0 else K
        return _shade(c, 0.88 + 0.12 * _rnd(x // 2, y // 2, 1) - (0.25 if _rnd(x // 3, y // 3, 2) > 0.985 else 0))
    return _img("tx_hazard", 128, 128, f)


def tex_tiles(name, colour, grout=(40, 44, 48), n=2, size=128, vary=0.06):
    """Floor tiles: n x n per repeat, each a shade of its own, dark grout lines."""
    cell = size // n
    def f(x, y):
        tx, ty = x // cell, y // cell
        lx, ly = x % cell, y % cell
        if lx < 2 or ly < 2:
            return grout
        c = _shade(colour, 1.0 - vary + 2 * vary * _rnd(tx, ty, 7))
        if lx < 4 or ly < 4:
            c = _shade(c, 1.12)           # a light bevel on the tile's edge
        return _shade(c, 0.96 + 0.06 * _rnd(x, y, 3))
    return _img(name, size, size, f)


def tex_grating():
    """Steel deck plate: raised diamond tread on a dark steel ground."""
    def f(x, y):
        base = (88, 96, 104)
        a, b = (x + y) % 16, (x - y) % 16
        if (a < 3 and (x // 8 + y // 8) % 2 == 0) or (b < 3 and (x // 8 + y // 8) % 2 == 1):
            base = (150, 158, 166)
        if x % 64 < 2 or y % 64 < 2:
            base = (40, 44, 50)
        return _shade(base, 0.92 + 0.1 * _rnd(x, y, 5))
    return _img("tx_grating", 128, 128, f)


def tex_panel(name, colour, seam=(0.62), rivets=True, size=128):
    """Wall lining or hull plating: a plate with dark seams on its edges, a seam across its middle, rivet rows."""
    dark = _shade(colour, seam)
    def f(x, y):
        c = _shade(colour, 0.95 + 0.07 * _rnd(x // 4, y // 4, 11))
        if x < 2 or y < 2 or y in (size // 2, size // 2 + 1):
            return dark
        if x < 4 or y < 4:
            c = _shade(c, 1.1)
        if rivets and ((5 <= x <= 7) or (size - 6 <= x <= size - 4)) and (y % 12) in (5, 6, 7):
            return _shade(colour, 1.25)
        return _shade(c, 1.0 - 0.15 * (1.0 - y / size) * 0.4)        # a little grime toward the bottom
    return _img(name, size, size, f)


def tex_screen(kind):
    """A screen's picture (drawn glowing): text lines, a graph, a sonar sweep, a chart of the sea or a specimen scan."""
    W, H = 128, 96
    bg = (6, 26, 34)
    def f(x, y):
        c = bg
        if x < 3 or y < 3 or x > W - 4 or y > H - 4:
            return (30, 90, 100)
        if kind == "text":
            row = (H - 1 - y) // 8
            ln = int(20 + 90 * _rnd(row, 0, 21))
            if (H - 1 - y) % 8 in (2, 3, 4) and 8 <= x < ln and _rnd(x // 4, row, 22) > 0.22:
                c = (120, 240, 200) if row % 5 else (250, 210, 90)
        elif kind == "graph":
            if x % 16 == 0 or y % 16 == 0:
                c = (14, 60, 66)
            v = int(48 + 22 * math.sin(x * 0.11) + 12 * math.sin(x * 0.37 + 1.0))
            w = int(30 + 14 * math.sin(x * 0.07 + 2.0))
            if abs(y - v) <= 1:
                c = (90, 250, 150)
            elif abs(y - w) <= 1:
                c = (250, 180, 60)
        elif kind == "sonar":
            dx, dy = x - W / 2, y - H / 2
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            if r < 44:
                c = (8, 40, 30)
                if abs(r - 14) < 0.8 or abs(r - 28) < 0.8 or abs(r - 42) < 0.8 or abs(dx) < 0.6 or abs(dy) < 0.6:
                    c = (40, 140, 90)
                sweep = (a - 0.6) % (2 * math.pi)
                if sweep < 0.9:
                    c = _mix(c, (120, 255, 160), 1.0 - sweep / 0.9)
                if _rnd(x // 3, y // 3, 31) > 0.985:
                    c = (250, 240, 120)
        elif kind == "map":
            h = math.sin(x * 0.08) * math.cos(y * 0.1) + 0.5 * math.sin(x * 0.21 + y * 0.13)
            c = (10, 40, 90) if h < 0.3 else (30, 150, 90) if h < 0.6 else (200, 190, 120)
            if abs(h - 0.3) < 0.03 or x % 24 == 0 or y % 24 == 0:
                c = (90, 200, 230)
        elif kind == "scan":
            dx, dy = (x - W / 2) / 30.0, (y - H / 2) / 38.0
            r = dx * dx + dy * dy
            if r < 1:
                c = _mix((20, 120, 60), (140, 250, 120), 0.5 + 0.5 * math.sin(r * 9 + x * 0.2))
            if (y // 2) % 2 == 0:
                c = _shade(c, 0.8)
        return c
    return _img("tx_screen_" + kind, W, H, f)


# name: (sRGB colour, metallic, roughness, emission strength, texture maker or None, metres per texture repeat, alpha)
# The palette is the game's spirit: teal and cyan metal, cream panels, yellow-black hazard trim, warm lights.
BASE_MATERIALS = {
    "hull": ((70, 150, 160), 0.55, 0.45, 0, lambda: tex_panel("tx_hull", (70, 150, 160), 0.55), 2.0, 1),
    "hull_dark": ((34, 82, 96), 0.6, 0.5, 0, None, 1, 1),
    "hull_light": ((120, 196, 204), 0.5, 0.4, 0, None, 1, 1),
    "rib": ((40, 98, 112), 0.65, 0.4, 0, None, 1, 1),
    "liner": ((214, 206, 180), 0.0, 0.6, 0, lambda: tex_panel("tx_liner", (214, 206, 180), 0.7), 1.5, 1),
    "liner_blue": ((120, 170, 200), 0.0, 0.55, 0, lambda: tex_panel("tx_liner_blue", (120, 170, 200), 0.7), 1.5, 1),
    "liner_green": ((150, 176, 140), 0.0, 0.6, 0, lambda: tex_panel("tx_liner_green", (150, 176, 140), 0.7), 1.5, 1),
    "cream": ((226, 218, 192), 0.0, 0.5, 0, None, 1, 1),
    "concrete": ((92, 96, 92), 0.0, 0.9, 0, lambda: tex_tiles("tx_concrete", (92, 96, 92), (70, 72, 70), 1, 64, 0.1), 3.0, 1),
    "floor_green": ((120, 150, 120), 0.0, 0.55, 0, lambda: tex_tiles("tx_floor_green", (120, 150, 120)), 1.0, 1),
    "floor_cream": ((196, 196, 180), 0.0, 0.45, 0, lambda: tex_tiles("tx_floor_cream", (196, 196, 180)), 1.0, 1),
    "floor_blue": ((110, 140, 160), 0.0, 0.5, 0, lambda: tex_tiles("tx_floor_blue", (110, 140, 160)), 1.0, 1),
    "grating": ((120, 128, 136), 0.8, 0.45, 0, tex_grating, 0.6, 1),
    "hazard": ((236, 190, 30), 0.1, 0.5, 0, tex_hazard, 0.6, 1),
    "steel": ((150, 160, 172), 0.85, 0.3, 0, None, 1, 1),
    "steel_dark": ((70, 78, 90), 0.8, 0.4, 0, None, 1, 1),
    "gunmetal": ((44, 48, 58), 0.7, 0.45, 0, None, 1, 1),
    "rubber": ((22, 22, 24), 0.0, 0.8, 0, None, 1, 1),
    "black": ((14, 14, 18), 0.0, 0.5, 0, None, 1, 1),
    "white": ((236, 240, 244), 0.0, 0.35, 0, None, 1, 1),
    "yellow": ((236, 190, 30), 0.2, 0.4, 0, None, 1, 1),
    "orange": ((236, 120, 24), 0.1, 0.4, 0, None, 1, 1),
    "red": ((200, 36, 30), 0.1, 0.4, 0, None, 1, 1),
    "teal": ((40, 150, 150), 0.3, 0.4, 0, None, 1, 1),
    "aqua": ((110, 214, 250), 0.2, 0.32, 0, None, 1, 1),
    "navy": ((24, 44, 90), 0.2, 0.5, 0, None, 1, 1),
    "wood": ((140, 96, 60), 0.0, 0.55, 0, None, 1, 1),
    "fabric_blue": ((50, 90, 150), 0.0, 0.85, 0, None, 1, 1),
    "fabric_teal": ((40, 120, 120), 0.0, 0.85, 0, None, 1, 1),
    "fabric_red": ((150, 50, 40), 0.0, 0.85, 0, None, 1, 1),
    "mattress": ((228, 224, 210), 0.0, 0.8, 0, None, 1, 1),
    "plant": ((60, 150, 60), 0.0, 0.6, 0, None, 1, 1),
    "skin": ((222, 170, 130), 0.0, 0.55, 0, None, 1, 1),
    "coverall": ((40, 70, 110), 0.0, 0.75, 0, None, 1, 1),
    "coverall_hi": ((236, 130, 30), 0.0, 0.6, 0, None, 1, 1),
    "glass": ((150, 220, 230), 0.0, 0.05, 0, None, 1, 0.3),
    "glass_green": ((60, 230, 110), 0.0, 0.05, 1.2, None, 1, 0.4),
    "glass_blue": ((140, 210, 255), 0.0, 0.15, 0.8, None, 1, 0.5),   # frosted, lit from inside (cryo doors)
    "specimen": ((196, 120, 96), 0.0, 0.35, 0, None, 1, 1),       # alien tissue
    "alien_skin": ((110, 150, 120), 0.0, 0.4, 0, None, 1, 1),
    "water": ((20, 70, 80), 0.0, 0.05, 0, None, 1, 0.85),
    "lamp": ((255, 226, 170), 0.0, 0.4, 6.0, None, 1, 1),        # a lit lamp's face
    "lamp_cool": ((190, 236, 255), 0.0, 0.4, 5.0, None, 1, 1),
    "porthole": ((255, 200, 120), 0.0, 0.1, 2.5, None, 1, 1),     # a window lit from inside
    "glow_green": ((110, 240, 80), 0.0, 0.4, 3.0, None, 1, 1),
    "glow_red": ((250, 50, 30), 0.0, 0.4, 3.0, None, 1, 1),
    "glow_amber": ((250, 170, 30), 0.0, 0.4, 3.0, None, 1, 1),
    "glow_blue": ((90, 200, 255), 0.0, 0.4, 3.0, None, 1, 1),
    "screen_text": ((255, 255, 255), 0.0, 0.3, 1.6, lambda: tex_screen("text"), 0, 1),
    "screen_graph": ((255, 255, 255), 0.0, 0.3, 1.6, lambda: tex_screen("graph"), 0, 1),
    "screen_sonar": ((255, 255, 255), 0.0, 0.3, 1.6, lambda: tex_screen("sonar"), 0, 1),
    "screen_map": ((255, 255, 255), 0.0, 0.3, 1.6, lambda: tex_screen("map"), 0, 1),
    "screen_scan": ((255, 255, 255), 0.0, 0.3, 1.6, lambda: tex_screen("scan"), 0, 1),
}


class Kit(item_kit.Kit):
    """Shapes in metres (x east, y north, z up). See the module's notes for groups, markers and placing."""

    def __init__(self):
        super().__init__()
        self._group = "Room"
        self.markers = []            # Spot_n / Light_n empties
        self.groups = {}             # name -> joined object, after finish()
        self.origins = {}            # group -> pivot point
        self.cells = 1               # the room's size in cells (set by shell)
        self.focus = Vector((0, 0, 1.0))   # where the close-up render looks
        self._spots = 0
        self._lights = 0
        self._cutters = []

    # --- materials -------------------------------------------------------------------------------------------------
    def mat(self, name):
        if isinstance(name, bpy.types.Material):
            return name
        if name in self._mats:
            return self._mats[name]
        if name in BASE_MATERIALS:
            c, metal, rough, glow, tex, rep, alpha = BASE_MATERIALS[name]
            return self.material(name, c, metal, rough, glow, tex() if tex else None, rep, alpha)
        if name in item_kit.MATERIALS:
            c, metal, rough, glow = item_kit.MATERIALS[name]
            return self.material(name, c, metal, rough, glow * 3)
        return self.material(name, (255, 0, 255))

    def material(self, name, colour, metal=0.0, rough=0.5, glow=0.0, image=None, repeat=1.0, alpha=1.0):
        """A plain PBR material the glTF exporter carries over whole: colour 0..255 sRGB, an optional image (from the
        tex_ makers) repeated every `repeat` metres (0: the part's own 0..1 UVs, as screens have), glow = emission
        strength (the colour, or the image, glows), alpha < 1 = see-through (glass, water)."""
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = srgb(colour)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        if image is not None:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = image
            t.interpolation = "Linear"
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
            if glow > 0:
                nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        elif glow > 0:
            b.inputs["Emission Color"].default_value = srgb(colour)
        if glow > 0:
            b.inputs["Emission Strength"].default_value = glow
        if alpha < 1.0:
            b.inputs["Alpha"].default_value = alpha
            for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
                try:
                    setattr(m, attr, val)
                except Exception:
                    pass
        m["repeat"] = float(repeat)
        self._mats[name] = m
        return m

    # --- groups, placing, markers ----------------------------------------------------------------------------------
    @contextmanager
    def group(self, name, origin=None):
        """Parts made inside go into the named group (one node of the glTF). origin: the node's pivot (x, y, z)."""
        old = self._group
        self._group = name
        if origin is not None:
            self.origins[name] = Vector(origin)
        try:
            yield
        finally:
            self._group = old

    @contextmanager
    def at(self, x, y, yaw=0.0, z=0.0):
        """Parts and markers made inside are built about the origin (front to -y) and then turned by yaw degrees
        (counter-clockwise from above) and moved to (x, y, z). Nests."""
        n_parts, n_marks = len(self.parts), len(self.markers)
        try:
            yield
        finally:
            M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
            if any(o.location.length > 0 or tuple(o.scale) != (1, 1, 1) for o in self.parts[n_parts:]):
                bpy.context.view_layer.update()    # a part moved or scaled by hand: bring its matrix up to date
            for o in self.parts[n_parts:] + self.markers[n_marks:]:
                o.matrix_world = M @ o.matrix_world

    def _obj(self, name, bm, mat, smooth, bevel, segments=2):
        obj = super()._obj(name, bm, mat, smooth, bevel, segments)
        obj["group"] = self._group
        if bevel > 0:
            obj.modifiers["bevel"].segments = segments
        return obj

    def _tag(self, obj):
        obj["group"] = self._group
        return obj

    def spot(self, x, y, toward=None, yaw=None):
        """A place where a worker stands: at (x, y) on the floor, facing the point toward (x, y) or yaw degrees
        (0 = facing -y as props' users do... i.e. a spot with yaw 0 faces SOUTH)."""
        self._spots += 1
        e = bpy.data.objects.new("Spot_%d" % self._spots, None)
        e.empty_display_type = "SINGLE_ARROW"
        if toward is not None:
            dx, dy = toward[0] - x, toward[1] - y
            yaw = math.degrees(math.atan2(-dx, dy)) + 180.0   # turn -y onto (dx, dy)
        e.matrix_world = Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(yaw or 0.0), 4, "Z")
        bpy.context.scene.collection.objects.link(e)
        self.markers.append(e)
        return e

    def light(self, x, y, z, colour=(255, 214, 160), energy=60.0, rng=6.0):
        """Where Godot puts a small omni light: colour sRGB, energy (Blender watts; the preview render uses it),
        range metres. Stored as the node's extras: {"colour": [r, g, b], "energy": W, "range": m}."""
        self._lights += 1
        e = bpy.data.objects.new("Light_%d" % self._lights, None)
        e.empty_display_type = "SPHERE"
        e.location = (x, y, z)
        e["colour"] = [c / 255.0 for c in colour]
        e["energy"] = float(energy)
        e["range"] = float(rng)
        bpy.context.scene.collection.objects.link(e)
        self.markers.append(e)
        return e

    def spin(self, objs, degrees, x=0.0, y=0.0):
        """Turns parts about the upright line at (x, y)."""
        if not isinstance(objs, (list, tuple)):
            objs = [objs]
        M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(degrees), 4, "Z") @ Matrix.Translation((-x, -y, 0))
        for o in objs:
            o.matrix_world = M @ o.matrix_world
        return objs

    # --- shapes (metres) -------------------------------------------------------------------------------------------
    @staticmethod
    def to3(x, y, z=0.0):
        return Vector((x, y, z))

    def box(self, x0, y0, z0, x1, y1, z1, mat="steel", bevel=0.0, name="box"):
        """A box from corner (x0, y0, z0) to (x1, y1, z1). bevel: rounded edges (metres; keep small, it costs polys)."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        lo, hi = Vector((min(x0, x1), min(y0, y1), min(z0, z1))), Vector((max(x0, x1), max(y0, y1), max(z0, z1)))
        for v in bm.verts:
            v.co = Vector((lo.x + (v.co.x + 0.5) * (hi.x - lo.x), lo.y + (v.co.y + 0.5) * (hi.y - lo.y),
                           lo.z + (v.co.z + 0.5) * (hi.z - lo.z)))
        size = min(hi - lo)
        bevel = min(bevel, 0.45 * size)
        return self._obj(name, bm, mat, False, bevel if bevel >= 0.004 else 0.0, 2)

    def obox(self, centre, size, yaw=0.0, mat="steel", bevel=0.0, name="obox", pitch=0.0):
        """A box of size (sx, sy, sz) about centre (x, y, z), turned yaw degrees about z (and pitch about its x)."""
        sx, sy, sz = size
        o = self.box(-sx / 2, -sy / 2, -sz / 2, sx / 2, sy / 2, sz / 2, mat, bevel, name)
        o.matrix_world = Matrix.Translation(centre) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ \
            Matrix.Rotation(math.radians(pitch), 4, "X")
        return o

    def prism(self, points, z0, z1, mat="steel", bevel=0.0, name="prism", smooth=False):
        """An outline on the ground ((x, y) points, either way round) standing from z0 to z1."""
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
        return self._obj(name, bm, mat, smooth, bevel, 2)

    def column(self, x, y, r, z0, z1, mat="steel", verts=16, r_top=None, name="column"):
        """An upright cylinder (or a cone, with r_top) at (x, y), radius r, from z0 to z1."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r_top is None else r_top,
                              depth=z1 - z0)
        for v in bm.verts:
            v.co += Vector((x, y, (z0 + z1) / 2))
        return self._obj(name, bm, mat, True, 0.0)

    def cyl(self, a, b, r, mat="steel", verts=16, name="cyl", r_b=None):
        """A cylinder (or cone, r_b at b's end) from point a to point b, radius r: tanks lying down, rails, rods."""
        pa, pb = Vector(a), Vector(b)
        d = pb - pa
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r_b is None else r_b,
                              depth=d.length)
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        for v in bm.verts:
            v.co = (rot @ v.co.to_4d()).to_3d() + (pa + pb) / 2
        return self._obj(name, bm, mat, True, 0.0)

    def turned(self, x, y, profile, mat="steel", verts=24, name="turned", caps=True):
        """Turned round the upright line at (x, y): profile is (z, r) from the bottom up. Vats, lamps, bottles.
        caps=False leaves the ends open (a tube, a shaft's lining)."""
        bm = bmesh.new()
        rings = []
        for z, r in profile:
            if r <= 1e-5:
                rings.append([bm.verts.new((x, y, z))])
                continue
            rings.append([bm.verts.new((x + r * math.cos(2 * math.pi * i / verts), y + r * math.sin(2 * math.pi * i / verts), z))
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
        if len(rings[0]) > 1 and caps:
            bm.faces.new(list(reversed(rings[0])))
        if len(rings[-1]) > 1 and caps:
            bm.faces.new(rings[-1])
        if caps:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._obj(name, bm, mat, True, 0.0)

    def water(self, x, y, z, r=None, size=None, verts=48):
        """A water surface at height z, facing up, in a group of its own ("Water_<n>"): a disc of radius r at (x, y),
        or a rectangle size (sx, sy) centred there. Godot gives it its moving-water shader. Returns the part."""
        n = 1 + sum(1 for g in {o.get("group", "") for o in self.parts} if g.startswith("Water_"))
        bm = bmesh.new()
        if r is not None:
            vs = [bm.verts.new((x + r * math.cos(2 * math.pi * i / verts), y + r * math.sin(2 * math.pi * i / verts), z)) for i in range(verts)]
        else:
            sx, sy = size
            vs = [bm.verts.new((x + a * sx / 2, y + b * sy / 2, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        bm.faces.new(vs)      # counter-clockwise seen from above: it faces up
        with self.group("Water_%d" % n):
            return self._obj("water", bm, "water", False, 0.0)

    def ball(self, x, y, z, r, mat="steel", squash=1.0, segs=16, name="ball"):
        """A sphere (squash < 1: flattened upright) at (x, y, z)."""
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(6, segs // 2), radius=r)
        for v in bm.verts:
            v.co = Vector((v.co.x + x, v.co.y + y, v.co.z * squash + z))
        return self._obj(name, bm, mat, True, 0.0)

    def dome(self, x, y, z, r, h=None, mat="glass", segs=24, name="dome"):
        """A half sphere (h: its height, default r) standing on z: a skylight, a helmet's top."""
        h = r if h is None else h
        prof = [(z + h * math.sin(math.radians(a)), r * math.cos(math.radians(a))) for a in range(0, 91, 15)]
        prof[-1] = (z + h, 0.0)
        return self.turned(x, y, prof, mat, segs, name)

    def pipe(self, points, r, mat="steel_dark", name="pipe", sides=8):
        """A pipe or cable through points (x, y, z), rounded at its bends."""
        curve = bpy.data.curves.new(name, "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = r
        curve.bevel_resolution = max(1, sides // 4 - 1)
        curve.resolution_u = 4
        curve.use_fill_caps = True
        spline = curve.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for sp, p in zip(spline.points, points):
            sp.co = (p[0], p[1], p[2], 1.0)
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
        return self._tag(out)

    def ring(self, x, y, z, R, r, mat="steel", axis="z", verts=24, tube_verts=8, name="ring"):
        """A torus of radius R, tube r: lying flat (axis z), or standing facing x or y (a porthole rim, a wheel)."""
        bm = bmesh.new()
        rows = []
        for i in range(verts):
            a = 2 * math.pi * i / verts
            row = []
            for j in range(tube_verts):
                b = 2 * math.pi * j / tube_verts
                rr = R + r * math.cos(b)
                u, v, w = rr * math.cos(a), rr * math.sin(a), r * math.sin(b)
                p = (x + u, y + v, z + w) if axis == "z" else (x + w, y + u, z + v) if axis == "x" else (x + u, y + w, z + v)
                row.append(bm.verts.new(p))
            rows.append(row)
        for i in range(verts):
            ra, rb = rows[i], rows[(i + 1) % verts]
            for j in range(tube_verts):
                bm.faces.new((ra[j], rb[j], rb[(j + 1) % tube_verts], ra[(j + 1) % tube_verts]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._obj(name, bm, mat, True, 0.0)

    def disc(self, x, y, z, r, mat="porthole", axis="z", verts=24, thick=0.02, name="disc"):
        """A thin round plate: lying flat (axis z) or standing facing x or y."""
        if axis == "z":
            return self.column(x, y, r, z - thick / 2, z + thick / 2, mat, verts, name=name)
        d = Vector((thick / 2, 0, 0)) if axis == "x" else Vector((0, thick / 2, 0))
        c = Vector((x, y, z))
        return self.cyl(c - d, c + d, r, mat, verts, name)

    def quad(self, centre, w, h, yaw=0.0, mat="screen_text", tilt=0.0, name="quad"):
        """A flat upright picture w x h facing -y (turned by yaw; tilt leans its top back, degrees), its UVs 0..1:
        a screen's face, a poster, a sign."""
        bm = bmesh.new()
        vs = [bm.verts.new((sx * w / 2, 0.0, sz * h / 2)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        f = bm.faces.new(vs)
        uv = bm.loops.layers.uv.new("UVMap")
        for loop, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[uv].uv = (u, v)
        o = self._obj(name, bm, mat, False, 0.0)   # wound so its face looks to -y
        o["keep_uv"] = 1
        o.matrix_world = Matrix.Translation(centre) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ \
            Matrix.Rotation(math.radians(-tilt), 4, "X")
        return o

    def hazard_band(self, x0, y0, z0, x1, y1, z1, name="hazard"):
        """A box painted in yellow-black stripes (sills, coamings, kerbs)."""
        return self.box(x0, y0, z0, x1, y1, z1, "hazard", 0.0, name)

    # --- walls and the room's shell --------------------------------------------------------------------------------
    def half(self):
        """The outer wall face's distance from the middle."""
        return CELL * self.cells / 2 - MARGIN

    def outline(self, inset=0.0, chamfer=CHAMFER):
        """The module's octagon ((x, y) points counter-clockwise) inset metres in from the outer wall face."""
        h = self.half() - inset
        c = chamfer - inset * (math.sqrt(2) - 1)
        return [(h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c), (-h + c, -h), (h - c, -h)]

    def on_wall(self, side, along=0.0, depth=0.0):
        """(x, y, yaw) for a prop backed onto a side's inner wall face ("N", "E", "S", "W"), along metres from the
        side's middle (to the east on N/S sides, to the north on E/W sides), depth metres further into the room."""
        d = self.half() - WALL_T - depth
        return {"N": (along, d, 0.0), "S": (along, -d, 180.0), "E": (d, along, -90.0), "W": (-d, along, 90.0)}[side]

    def wall_segment(self, a, b, z0, z1, outer="hull", inner="liner", name="wall"):
        """A straight wall from a to b (points on the outer face, (x, y); the room on its left going a -> b),
        WALL_T thick: a hull plate outside and a lining inside."""
        a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
        d = b - a
        L = d.length
        yaw = math.degrees(math.atan2(d.y, d.x))
        n_in = Vector((-d.y, d.x, 0)).normalized()
        mid = (a + b) / 2
        hull_t = WALL_T - 0.06
        o1 = self.obox(mid + n_in * (hull_t / 2) + Vector((0, 0, (z0 + z1) / 2)), (L, hull_t, z1 - z0), yaw, outer, 0.0, name)
        o2 = self.obox(mid + n_in * (hull_t + 0.03) + Vector((0, 0, (z0 + z1) / 2)), (L - 0.02, 0.06, z1 - z0), yaw, inner, 0.0, name + "_in")
        return o1, o2

    def flip(self, obj):
        """Turns a part's faces inside out (to see a tube, a shaft or a vat from inside: Godot draws front faces only)."""
        obj.data.flip_normals()
        return obj

    def cut(self, obj, x, y, r, z0=-5.0, z1=5.0, verts=32):
        """Cuts a round hole through a part (an upright cylinder at (x, y), radius r, z0..z1), applied at finish."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=z1 - z0)
        for v in bm.verts:
            v.co += Vector((x, y, (z0 + z1) / 2))
        me = bpy.data.meshes.new("cutter")
        bm.to_mesh(me)
        bm.free()
        cutter = bpy.data.objects.new("cutter", me)
        bpy.context.scene.collection.objects.link(cutter)
        cutter.hide_render = True
        self._cutters.append(cutter)
        mod = obj.modifiers.new("hole", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cutter
        mod.solver = "EXACT"
        return obj

    def shell(self, cells=1, floor="floor_cream", lining="liner", portholes=True, roof=True, deck_lights=True, holes=(),
              roof_hatch=True, doors_at=(0.0,)):
        """The pressure module: a concrete pad on the sea bed, the floor (top at z = 0), the octagonal walls to the cut
        height with a doorway in each side, door frames and short tunnel collars, closed door leaves (Door_N/E/S/W),
        wall lamps, portholes on the cut corners; and in Shell_Roof the upper walls and the ribbed roof.
        holes: [(x, y, r)] round holes through the floor (a moon pool). doors_at: where along each side (metres from
        its middle) its doorways are: the middle for one cell; a 2 x 2 room has one at each cell's edge, (-5, 5), where
        the tunnels from its one-cell neighbours meet it; each then has its own leaves, Door_<side>_<n> (n from 1,
        numbered from the west on the N and S sides, from the south on the E and W sides).
        roof_hatch=False leaves the roof's flat cap
        bare for the room's own roof features (k.roof_z: the cap's height, k.roof_half: its half-width; build them
        inside `with k.group("Shell_Roof"):`).
        Returns the inner half-width (the clear floor is |x|, |y| < that, less the cut corners)."""
        self.cells = cells
        H = self.half()
        I = H - WALL_T
        # the sea-bed pad and the floor
        pad = self.prism(self.outline(-0.25, CHAMFER + 0.1), -0.7, -0.12, "concrete", 0.0, "pad")
        fl = self.prism(self.outline(0.0), -0.12, 0.0, floor, 0.0, "floor")
        for hx, hy, hr in holes:       # moon pools, lift shafts: round holes through the floor and the pad
            self.cut(pad, hx, hy, hr)
            self.cut(fl, hx, hy, hr)
        oct_ = self.outline(0.0)
        for i in range(8):
            a, b = oct_[i], oct_[(i + 1) % 8]
            straight = i % 2 == 0          # sides 0, 2, 4, 6 are E, N, W, S
            if straight:
                va, vb = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
                d = (vb - va).normalized()
                mid = (va + vb) / 2
                half_gap = DOOR_W / 2 + 0.12
                side = {0: "E", 2: "N", 4: "W", 6: "S"}[i]
                # the doorways along this side, as the outline runs (a -> b); an offset is east on N/S, north on E/W
                along = Vector((1, 0, 0)) if side in "NS" else Vector((0, 1, 0))
                ats = sorted(((mid + along * o) - va).dot(d) for o in doors_at)
                p = Vector(va)
                for t in ats:
                    c = va + d * t
                    p1, p2 = c - d * half_gap, c + d * half_gap
                    self.wall_segment(tuple(p), tuple(p1), 0.0, CUT, "hull", lining)
                    self.wall_segment(tuple(p1), tuple(p2), DOOR_H + 0.12, CUT, "hull", lining, "lintel")
                    p = p2
                self.wall_segment(tuple(p), b, 0.0, CUT, "hull", lining)
                for n, o in enumerate(sorted(doors_at)):
                    self._doorway(side, mid + along * o, d, side if len(doors_at) == 1 else "%s_%d" % (side, n + 1))
                with self.group("Shell_Roof"):
                    self.wall_segment(a, b, CUT, CUT + 0.5, "hull", lining, "upper")
            else:
                self.wall_segment(a, b, 0.0, CUT, "hull", lining)
                with self.group("Shell_Roof"):
                    self.wall_segment(a, b, CUT, CUT + 0.5, "hull", lining, "upper")
                if portholes:
                    va, vb = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
                    mid = (va + vb) / 2
                    n_out = Vector((mid.x, mid.y, 0)).normalized()
                    self._porthole(mid, n_out, 1.55)
            # the dark skirt along the outside foot of the wall and a rib at every corner
            va, vb = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
            d = vb - va
            n_out = Vector((d.y, -d.x, 0)).normalized()
            yaw = math.degrees(math.atan2(d.y, d.x))
            segs = [(0.0, 1.0)]
            if straight:
                g = (DOOR_W / 2 + 0.35) / d.length
                side = {0: "E", 2: "N", 4: "W", 6: "S"}[i]
                along = Vector((1, 0, 0)) if side in "NS" else Vector((0, 1, 0))
                mid = (va + vb) / 2
                cuts = sorted(((mid + along * o) - va).dot(d) / d.length_squared for o in doors_at)  # fractions of the side
                segs, s0 = [], 0.0
                for t in cuts:
                    segs.append((s0, t - g))
                    s0 = t + g
                segs.append((s0, 1.0))
            for s0, s1 in segs:
                p = va + d * ((s0 + s1) / 2) + n_out * 0.04
                self.obox(p + Vector((0, 0, 0.25)), (d.length * (s1 - s0), 0.1, 0.5), yaw, "hull_dark", 0.0, "skirt")
            self.obox(Vector((a[0], a[1], CUT / 2)) + Vector((a[0], a[1], 0)).normalized() * 0.04, (0.28, 0.28, CUT),
                      math.degrees(math.atan2(a[1], a[0])) + 45, "rib", 0.02, "rib")
            with self.group("Shell_Roof"):
                self.obox(Vector((a[0], a[1], CUT + 0.25)) + Vector((a[0], a[1], 0)).normalized() * 0.04, (0.28, 0.28, 0.5),
                          math.degrees(math.atan2(a[1], a[0])) + 45, "rib", 0.02, "rib")
        # a lamp bar high on each cut corner's inner face, and a hand rail round the inside
        if deck_lights:
            for i in (1, 3, 5, 7):
                a, b = Vector((*oct_[i], 0.0)), Vector((*oct_[(i + 1) % 8], 0.0))
                mid = (a + b) / 2
                n_in = -Vector((mid.x, mid.y, 0)).normalized()
                yaw = math.degrees(math.atan2((b - a).y, (b - a).x))
                p = mid + n_in * (WALL_T + 0.06)
                self.obox(p + Vector((0, 0, 2.5)), (0.9, 0.1, 0.12), yaw, "steel_dark", 0.0, "lamp_box")
                self.obox(p + n_in * 0.05 + Vector((0, 0, 2.47)), (0.8, 0.02, 0.06), yaw, "lamp", 0.0, "lamp")
                q = p + n_in * 0.6
                self.light(q.x, q.y, 2.35, (255, 214, 160), 70.0, 6.0)
        if roof:
            with self.group("Shell_Roof"):
                self._roof(roof_hatch)
        return I

    def _doorway(self, side, mid, d, name=None):
        """A doorway's frame (a heavy teal frame round it, a hazard sill), its tunnel collar out to the margin, and its
        closed leaves in the group Door_<name> (name: the side, or the side and the doorway's number on it)."""
        mid = Vector((mid.x, mid.y, 0))
        n_out = Vector((d.y, -d.x, 0)).normalized()
        yaw = math.degrees(math.atan2(d.y, d.x))
        w = DOOR_W
        # the frame, standing proud of both faces
        for s in (-1, 1):
            c = mid + d * s * (w / 2 + 0.09) - n_out * (WALL_T / 2)
            self.obox(c + Vector((0, 0, (DOOR_H + 0.1) / 2)), (0.18, WALL_T + 0.2, DOOR_H + 0.1), yaw, "hull_dark", 0.02, "jamb")
        self.obox(mid - n_out * (WALL_T / 2) + Vector((0, 0, DOOR_H + 0.09)), (w + 0.36, WALL_T + 0.2, 0.18), yaw, "hull_dark", 0.02, "head")
        self.obox(mid - n_out * (WALL_T / 2) + Vector((0, 0, 0.012)), (w, WALL_T + 0.3, 0.024), yaw, "hazard", 0.0, "sill")
        # the collar: a short square tube out to 0.25 m beyond the wall, which the tunnel meets
        c = mid + n_out * 0.125
        for s in (-1, 1):
            self.obox(c + d * s * (w / 2 + 0.15) + Vector((0, 0, (DOOR_H + 0.3) / 2)), (0.3, 0.25, DOOR_H + 0.3), yaw, "hull", 0.0, "collar")
        self.obox(c + Vector((0, 0, DOOR_H + 0.15)), (w + 0.6, 0.25, 0.3), yaw, "hull", 0.0, "collar_top")
        self.obox(c + Vector((0, 0, -0.06)), (w, 0.25, 0.12), yaw, "grating", 0.0, "collar_floor")
        # the floor through the doorway
        self.obox(mid - n_out * (WALL_T / 2) + Vector((0, 0, -0.06)), (w, WALL_T + 0.02, 0.12), yaw, "grating", 0.0, "threshold")
        # the leaves: two halves, shut, each with a small window and a hazard band
        with self.group("Door_" + (name or side)):
            for s in (-1, 1):
                c = mid - n_out * (WALL_T / 2) + d * s * (w / 4)
                self.obox(c + Vector((0, 0, DOOR_H / 2)), (w / 2 - 0.01, 0.08, DOOR_H), yaw, "hull_light", 0.01, "leaf")
                self.obox(c + Vector((0, 0, 0.25)), (w / 2 - 0.02, 0.1, 0.22), yaw, "hazard", 0.0, "leaf_band")
                self.obox(c + Vector((0, 0, 1.55)), (0.22, 0.1, 0.32), yaw, "porthole", 0.0, "leaf_window")
        # a status lamp over the door, inside
        self.obox(mid - n_out * (WALL_T + 0.05) + Vector((0, 0, DOOR_H + 0.35)), (0.2, 0.06, 0.1), yaw, "glow_green", 0.0, "door_lamp")

    def _porthole(self, mid, n_out, z):
        """A round window in a cut corner, lit from inside: its rim outside and in."""
        p = Vector((mid.x, mid.y, z))
        for off, R in ((0.03, 0.34), (-(WALL_T + 0.02), 0.3)):
            q = p + n_out * off
            o = self.ring(0, 0, 0, R, 0.06, "steel", "y", 20, 6, "porthole_rim")
            yaw = math.degrees(math.atan2(n_out.y, n_out.x)) - 90
            o.matrix_world = Matrix.Translation(q) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
            g = self.disc(0, 0, 0, R - 0.02, "porthole", "y", 20, 0.02, "porthole_glass")
            g.matrix_world = Matrix.Translation(q - n_out * 0.01) @ Matrix.Rotation(math.radians(yaw), 4, "Z")

    def _roof(self, hatch=True):
        """The upper part: a ribbed octagonal frustum from the top of the upper walls to a flat cap, a hatch and vents on
        the cap, a beacon. Built in the current group (Shell_Roof)."""
        H = self.half()
        z0 = CUT + 0.5
        rise = 1.2 + 0.6 * (self.cells - 1)
        z1 = z0 + rise
        inset = min(2.2, H * 0.45)
        bm = bmesh.new()
        lo = [bm.verts.new((x, y, z0)) for x, y in self.outline(0.0)]
        hi = [bm.verts.new((x, y, z1)) for x, y in self.outline(inset, CHAMFER * 0.8)]
        bm.faces.new(hi)
        for i in range(8):
            j = (i + 1) % 8
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        if getattr(self, "hydraulic", False):
            # Close the roof at its eave with a recessed, stepped ceiling.
            # The whole assembly stays in the original cut-away roof group.
            last = lo
            for scale, offset in ((.967, .0), (.954, .023), (.949, .037), (.91, .037),
                                  (.903, .026), (.885, .026), (.75, .108), (.732, .12)):
                row = [bm.verts.new((x*scale, y*scale, z0+offset)) for x, y in self.outline(0.0)]
                for i in range(8):
                    j = (i+1) % 8
                    bm.faces.new((last[j], last[i], row[i], row[j]))
                last = row
            bm.faces.new(last[::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self._obj("roof", bm, "hull", False, 0.0)
        self.roof_z, self.roof_half = z1, H - inset
        # ribs along the slope's corners and round its foot
        outer, inner = self.outline(0.0), self.outline(inset, CHAMFER * 0.8)
        for (ax, ay), (bx, by) in zip(outer, inner):
            self.cyl((ax, ay, z0), (bx, by, z1), 0.1, "rib", 8, "roof_rib")
        for i in range(8):
            ax, ay = outer[i]
            bx, by = outer[(i + 1) % 8]
            self.cyl((ax, ay, z0), (bx, by, z0), 0.11, "rib", 8, "roof_ring")
        # the cap: a hatch, two vents, a lit beacon mast
        if not hatch:
            return
        self.column(0, 0, 0.75, z1, z1 + 0.18, "hull_dark", 20, name="hatch_ring")
        self.column(0, 0, 0.6, z1 + 0.18, z1 + 0.26, "hull_light", 20, name="hatch")
        self.ring(0, 0, z1 + 0.3, 0.3, 0.035, "yellow", "z", 16, 6, "hatch_wheel")
        for s in (-1, 1):
            vx = s * (H - inset) * 0.55
            self.obox((vx, -(H - inset) * 0.4, z1 + 0.2), (0.9, 0.5, 0.4), 0, "hull_dark", 0.03, "vent")
            for k in range(4):
                self.obox((vx - 0.3 + k * 0.2, -(H - inset) * 0.4 - 0.26, z1 + 0.2), (0.08, 0.02, 0.3), 0, "black", 0.0, "vent_slot")
        bx, by = (H - inset) * 0.6, (H - inset) * 0.55
        self.column(bx, by, 0.05, z1, z1 + 0.9, "steel", 8, name="mast")
        self.ball(bx, by, z1 + 0.95, 0.09, "glow_amber", 1.0, 10, "beacon")

    # --- finishing ---------------------------------------------------------------------------------------------------
    def finish(self):
        """Joins every group's parts into one object named after the group (modifiers applied, UVs projected so the
        textures lie the right size in metres), and sets each group's pivot. Returns {group: object}."""
        bpy.context.view_layer.update()
        for o in self.parts:
            if o.type == "MESH" and not o.get("keep_uv"):
                _box_uv(o)
                o.data.update()
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        by_group = {}
        for o in self.parts:
            by_group.setdefault(o.get("group", "Room"), []).append(o)
        for name, objs in by_group.items():
            meshes = []
            for o in objs:
                if o.type != "MESH":
                    continue
                ev = o.evaluated_get(dg)
                m = bpy.data.meshes.new_from_object(ev)
                m.transform(o.matrix_world)
                meshes.append(m)
            bm = bmesh.new()
            mats = []
            joined = bpy.data.meshes.new(name)
            for m in meshes:
                base = len(mats)
                for mt in m.materials:
                    mats.append(mt)
                for p in m.polygons:
                    p.material_index += base
                bm.from_mesh(m)
            bm.to_mesh(joined)
            bm.free()
            # merge the duplicate material slots
            uniq = []
            for mt in mats:
                if mt not in uniq:
                    uniq.append(mt)
            for mt in uniq:
                joined.materials.append(mt)
            for p in joined.polygons:
                p.material_index = uniq.index(mats[p.material_index]) if p.material_index < len(mats) else 0
            for m in meshes:
                bpy.data.meshes.remove(m)
            for o in objs:
                bpy.data.objects.remove(o)
            obj = bpy.data.objects.new(name, joined)
            bpy.context.scene.collection.objects.link(obj)
            if name in self.origins:
                p = self.origins[name]
                joined.transform(Matrix.Translation(-p))
                obj.location = p
            self.groups[name] = obj
        self.parts = list(self.groups.values())
        for c in self._cutters:
            bpy.data.objects.remove(c)
        self._cutters = []
        return self.groups

    def triangles(self):
        n = 0
        for o in self.groups.values():
            o.data.calc_loop_triangles()
            n += len(o.data.loop_triangles)
        return n


def _box_uv(o):
    """Box-projected UVs in world metres, scaled by each face's material's repeat (texture repeats every N m)."""
    me = o.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    M = o.matrix_world
    R = M.to_3x3()
    for p in me.polygons:
        mt = me.materials[p.material_index] if me.materials else None
        rep = float(mt.get("repeat", 1.0)) if mt else 1.0
        rep = rep if rep > 0 else 1.0
        n = R @ p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            co = M @ me.vertices[me.loops[li].vertex_index].co
            if ax == 2:
                u, v = co.x, co.y
            elif ax == 0:
                u, v = co.y * (1 if n.x > 0 else -1), co.z
            else:
                u, v = co.x * (-1 if n.y > 0 else 1), co.z
            uv[li].uv = (u / rep, v / rep)


# --- props: each built about the origin, its user on its -y side; place with `with k.at(x, y, yaw):` --------------


def chair(k, mat="fabric_teal"):
    """A swivel chair (0.5 m), its seat's front to -y (a person sits facing -y... i.e. put it at a desk's -y side
    turned 180 to face the desk)."""
    k.column(0, 0, 0.25, 0.0, 0.04, "gunmetal", 5, name="chair_foot")
    k.column(0, 0, 0.03, 0.04, 0.42, "steel", 8, name="chair_post")
    k.box(-0.23, -0.23, 0.42, 0.23, 0.23, 0.5, mat, 0.03, "chair_seat")
    k.box(-0.22, 0.19, 0.5, 0.22, 0.26, 0.95, mat, 0.03, "chair_back")


def stool(k, mat="fabric_red"):
    k.column(0, 0, 0.03, 0.0, 0.6, "steel", 8, name="stool_post")
    k.column(0, 0, 0.18, 0.0, 0.03, "gunmetal", 12, name="stool_foot")
    k.column(0, 0, 0.19, 0.6, 0.68, mat, 14, name="stool_seat")


def desk(k, w=1.4, d=0.7, top="cream", body="hull_light"):
    """A desk w wide, d deep, 0.75 high; its user on the -y side."""
    k.box(-w / 2, -d / 2, 0.71, w / 2, d / 2, 0.76, top, 0.01, "desk_top")
    k.box(w / 2 - 0.45, -d / 2 + 0.04, 0.0, w / 2 - 0.02, d / 2 - 0.02, 0.71, body, 0.01, "desk_drawers")
    for i in range(3):
        k.box(w / 2 - 0.42, -d / 2 + 0.02, 0.08 + i * 0.21, w / 2 - 0.05, -d / 2 + 0.05, 0.25 + i * 0.21, "steel", 0.0, "drawer")
    k.box(-w / 2 + 0.02, -d / 2 + 0.04, 0.0, -w / 2 + 0.06, d / 2 - 0.02, 0.71, "steel_dark", 0.0, "desk_leg")
    k.box(-w / 2 + 0.06, d / 2 - 0.06, 0.2, w / 2 - 0.45, d / 2 - 0.02, 0.7, body, 0.0, "desk_modesty")


def monitor(k, x, y, z, w=0.55, h=0.38, kind="text", yaw=0.0):
    """A flat screen on a foot standing at (x, y, z), its face to -y (turned by yaw about its own foot)."""
    parts_before = len(k.parts)
    with k.at(x, y, yaw, z):
        k.box(-0.1, -0.06, 0.0, 0.1, 0.08, 0.02, "gunmetal", 0.0, "mon_foot")
        k.box(-0.025, 0.02, 0.0, 0.025, 0.05, 0.16, "gunmetal", 0.0, "mon_neck")
        k.box(-w / 2 - 0.02, -0.02, 0.12, w / 2 + 0.02, 0.04, 0.12 + h + 0.04, "gunmetal", 0.008, "mon_case")
        k.quad((0, -0.021, 0.14 + h / 2), w, h, 0.0, "screen_" + kind, 0.0, "mon_screen")


def console(k, w=1.6, screens=("text", "graph"), body="hull_light"):
    """A control desk w wide: a sloped panel of buttons and lamps, screens on a riser behind; user on -y."""
    k.box(-w / 2, -0.35, 0.0, w / 2, 0.35, 0.78, body, 0.02, "con_body")
    k.box(-w / 2, -0.4, 0.0, w / 2, -0.33, 0.1, "black", 0.0, "con_kick")
    slope = k.obox((0, -0.12, 0.86), (w - 0.04, 0.5, 0.06), 0, "gunmetal", 0.0, "con_slope", pitch=-14)
    rnd = random.Random(int(w * 100) + len(screens))
    for i in range(int(w / 0.12)):
        for j in range(3):
            mat = rnd.choice(("glow_green", "glow_amber", "glow_red", "black", "steel", "glow_blue"))
            o = k.obox((-w / 2 + 0.1 + i * 0.12, -0.28 + j * 0.13, 0.86 + 0.035 + (j - 1) * 0.032), (0.07, 0.07, 0.025), 0, mat, 0.0, "con_key")
    k.box(-w / 2, 0.15, 0.78, w / 2, 0.35, 1.5, body, 0.02, "con_riser")
    n = len(screens)
    sw = (w - 0.12 * (n + 1)) / n
    for i, s in enumerate(screens):
        x = -w / 2 + 0.12 + sw / 2 + i * (sw + 0.12)
        k.box(x - sw / 2 - 0.03, 0.12, 0.92, x + sw / 2 + 0.03, 0.16, 1.44, "gunmetal", 0.0, "con_bezel")
        k.quad((x, 0.115, 1.18), sw, 0.46, 0.0, "screen_" + s, 0.0, "con_screen")
    k.box(-w / 2 + 0.05, 0.2, 1.5, -w / 2 + 0.2, 0.3, 1.58, "glow_red", 0.0, "con_lamp")


def locker_row(k, n=3, w=0.5, h=2.0, d=0.5, mat="hull_light"):
    """n tall lockers side by side (centred), doors to -y, each with vents and a label."""
    x0 = -n * w / 2
    for i in range(n):
        x = x0 + i * w
        k.box(x + 0.01, -d / 2, 0.0, x + w - 0.01, d / 2, h, mat, 0.01, "locker")
        k.box(x + 0.04, -d / 2 - 0.01, 0.06, x + w - 0.04, -d / 2 + 0.01, h - 0.06, "steel" if i % 2 else "hull", 0.0, "locker_door")
        for j in range(3):
            k.box(x + 0.12, -d / 2 - 0.02, h - 0.3 - j * 0.06, x + w - 0.12, -d / 2, h - 0.27 - j * 0.06, "black", 0.0, "locker_vent")
        k.box(x + w - 0.12, -d / 2 - 0.03, h * 0.5, x + w - 0.08, -d / 2, h * 0.5 + 0.15, "steel_dark", 0.0, "locker_handle")
        k.box(x + 0.1, -d / 2 - 0.02, h - 0.12, x + 0.3, -d / 2, h - 0.08, "yellow", 0.0, "locker_label")


def shelf(k, w=1.2, d=0.4, h=1.9, levels=4, fill=True, seed=1):
    """A steel shelving unit, things on its shelves (boxes, bottles); front to -y."""
    rnd = random.Random(seed)
    for sx in (-w / 2, w / 2 - 0.04):
        for sy in (-d / 2, d / 2 - 0.04):
            k.box(sx, sy, 0, sx + 0.04, sy + 0.04, h, "steel_dark", 0.0, "shelf_post")
    for i in range(levels):
        z = 0.1 + i * (h - 0.15) / (levels - 1)
        k.box(-w / 2, -d / 2, z, w / 2, d / 2, z + 0.03, "steel", 0.0, "shelf_board")
        if fill and i < levels - 1:
            x = -w / 2 + 0.06
            while x < w / 2 - 0.2:
                kind = rnd.random()
                if kind < 0.5:
                    bw = rnd.uniform(0.15, 0.3)
                    k.box(x, -d / 2 + 0.05, z + 0.03, x + bw, d / 2 - 0.05, z + 0.03 + rnd.uniform(0.12, 0.3),
                          rnd.choice(("cream", "orange", "hull_light", "navy", "white")), 0.0, "shelf_box")
                    x += bw + 0.03
                else:
                    r = rnd.uniform(0.04, 0.07)
                    k.turned(x + r, 0, [(z + 0.03, r), (z + 0.03 + r * 3, r), (z + 0.03 + r * 3.6, r * 0.5), (z + 0.03 + r * 4.2, r * 0.5), (z + 0.03 + r * 4.2, 0)],
                             rnd.choice(("glass", "glass_green", "white", "red")), 10, "bottle")
                    x += 2 * r + 0.04


def crate(k, w=0.8, d=0.6, h=0.6, mat="hull_dark"):
    k.box(-w / 2, -d / 2, 0, w / 2, d / 2, h, mat, 0.02, "crate")
    k.box(-w / 2 - 0.01, -d / 2 - 0.01, h * 0.42, w / 2 + 0.01, d / 2 + 0.01, h * 0.58, "hazard", 0.0, "crate_band")


def gas_bottle(k, x, y, r=0.11, h=1.3, mat="yellow"):
    """An upright gas bottle at (x, y): body, shoulder, valve."""
    k.turned(x, y, [(0, r * 0.9), (0.03, r), (h - r, r), (h - r * 0.3, r * 0.45), (h, r * 0.3), (h, 0)], mat, 14, "bottle")
    k.column(x, y, 0.025, h, h + 0.1, "steel", 6, name="valve")
    k.ring(x, y, h + 0.1, 0.05, 0.012, "steel_dark", "z", 10, 4, "valve_wheel")


def wall_pipes(k, x0, x1, z, n=2, r=0.06, gap=0.16, mats=("steel_dark", "teal")):
    """A run of pipes along a wall (x0 to x1 at y = 0, the wall behind at +y), brackets every metre."""
    for i in range(n):
        k.cyl((x0, 0.1, z + i * gap), (x1, 0.1, z + i * gap), r, mats[i % len(mats)], 10, "wall_pipe")
    x = x0 + 0.2
    while x < x1:
        k.box(x - 0.03, 0.0, z - 0.1, x + 0.03, 0.2, z + (n - 1) * gap + 0.1, "steel", 0.0, "pipe_bracket")
        x += 1.0


def plant(k, r=0.25, h=0.9):
    """A potted plant (hydroponic greens in a white tub)."""
    k.turned(0, 0, [(0, r * 0.8), (0.4, r), (0.42, r * 1.05), (0.42, 0)], "white", 14, "pot")
    rnd = random.Random(int(r * 100))
    for i in range(7):
        a = i * 2.4
        k.ball(math.cos(a) * r * 0.5, math.sin(a) * r * 0.5, 0.45 + rnd.uniform(0.1, h - 0.4), rnd.uniform(0.12, 0.2), "plant", 0.8, 8, "leaf")


def railing(k, points, h=1.0, mat="yellow"):
    """A hand rail through (x, y) points at height h, posts at each point."""
    for x, y in points:
        k.column(x, y, 0.025, 0, h, mat, 8, name="rail_post")
    k.pipe([(x, y, h) for x, y in points], 0.03, mat, "rail")
    k.pipe([(x, y, h * 0.5) for x, y in points], 0.02, mat, "rail_mid")


def ceiling_lamp(k, x, y, z=2.6, w=1.2):
    """A strip light hung below the cut height (seen lit from above when the roof is off)."""
    k.box(x - w / 2, y - 0.1, z, x + w / 2, y + 0.1, z + 0.08, "steel_dark", 0.0, "strip_case")
    k.box(x - w / 2 + 0.04, y - 0.07, z - 0.01, x + w / 2 - 0.04, y + 0.07, z, "lamp", 0.0, "strip")
    k.box(x - w / 2 + 0.04, y - 0.07, z + 0.08, x + w / 2 - 0.04, y + 0.07, z + 0.09, "lamp", 0.0, "strip_top")


# --- the worker -------------------------------------------------------------------------------------------------------


def worker(k, suit="coverall", trim="coverall_hi"):
    """A stylised diver-technician in coveralls, 1.75 m, facing -y, feet at the origin. Groups: Body (legs, torso,
    belt, boots), Head (pivot at the neck), Arm_L and Arm_R (pivots at the shoulders: swing them about x)."""
    with k.group("Body"):
        for s in (-1, 1):
            x = s * 0.1
            k.box(x - 0.07, -0.13, 0.0, x + 0.07, 0.08, 0.1, "rubber", 0.02, "boot")
            k.turned(x, 0, [(0.08, 0.075), (0.45, 0.075), (0.5, 0.08), (0.9, 0.095), (0.92, 0.0)], suit, 10, "leg")
            k.column(x, 0, 0.092, 0.42, 0.5, trim, 12, name="knee_band")
        k.turned(0, 0, [(0.86, 0.17), (0.95, 0.19), (1.2, 0.2), (1.38, 0.22), (1.45, 0.17), (1.47, 0.0)], suit, 14, "torso")
        for o in k.parts[-1:]:
            o.scale = (1.0, 0.7, 1.0)
        k.column(0, 0, 0.2, 0.9, 0.97, "gunmetal", 14, name="belt")
        k.parts[-1].scale = (1.0, 0.72, 1.0)
        k.box(-0.06, -0.16, 0.9, 0.06, -0.12, 0.97, "steel", 0.0, "buckle")
        k.box(-0.2, -0.165, 1.22, 0.2, -0.13, 1.3, trim, 0.0, "chest_stripe")
        k.box(-0.12, 0.12, 1.0, 0.12, 0.24, 1.35, "yellow", 0.03, "air_pack")
        k.column(0, 0, 0.07, 1.44, 1.52, suit, 10, name="neck")
    with k.group("Head", origin=(0, 0, 1.5)):
        k.ball(0, 0, 1.62, 0.115, "skin", 1.12, 14, "head")
        k.ball(0, 0.01, 1.66, 0.125, "coverall_hi", 0.8, 14, "cap")
        k.box(-0.08, -0.15, 1.62, 0.08, -0.08, 1.66, "aqua", 0.01, "visor")
    for s, name in ((1, "Arm_L"), (-1, "Arm_R")):
        # Arm_L is the figure's own left: +x when it faces -y.
        sx = s * 0.26
        with k.group(name, origin=(sx, 0, 1.38)):
            k.ball(sx, 0, 1.38, 0.075, suit, 1.0, 10, "shoulder")
            k.cyl((sx, 0, 1.38), (sx + s * 0.02, 0, 1.08), 0.06, suit, 10, "upper_arm")
            k.cyl((sx + s * 0.02, 0, 1.08), (sx + s * 0.03, -0.04, 0.8), 0.05, trim, 10, "fore_arm")
            k.ball(sx + s * 0.03, -0.045, 0.76, 0.055, "rubber", 1.2, 10, "glove")
