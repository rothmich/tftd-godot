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

# --- the game's paint ---------------------------------------------------------------------------------------------
# The colour ramps the battlescape's palette paints X-COM's craft with, light to dark, 16 steps each, sRGB 0..255
# (colour numbers typed in, the same as src/bridge/tftd_map_terrain_models.cpp has them: keep the two alike). Every
# ramp ends in the sea's deep blue. A surface is painted with one ramp; the game (shaders/terrain_model.gdshader)
# walks it down its ramp as the face turns from the light, in hard steps with a checkerboard between two.
RAMPS = {
    "sub": [(255, 255, 199), (239, 239, 187), (223, 223, 179), (195, 207, 179), (171, 195, 179), (143, 183, 179),
            (111, 171, 175), (79, 163, 171), (69, 149, 163), (60, 134, 154), (50, 120, 146), (40, 104, 145),
            (30, 88, 143), (20, 72, 142), (10, 56, 140), (0, 40, 139)],          # Hammerhead/Leviathan hull
    "steel": [(203, 211, 215), (184, 199, 206), (165, 186, 197), (146, 174, 187), (127, 161, 178), (108, 149, 169),
              (98, 139, 161), (88, 130, 153), (79, 120, 146), (69, 111, 138), (59, 101, 130), (47, 89, 132),
              (35, 77, 134), (24, 64, 135), (12, 52, 137), (0, 40, 139)],        # the Triton's blue-grey
    "ice": [(255, 255, 255), (223, 247, 251), (195, 239, 247), (171, 235, 247), (143, 227, 243), (119, 219, 239),
            (87, 211, 231), (59, 195, 223), (52, 177, 208), (45, 158, 193), (38, 140, 178), (30, 120, 170),
            (23, 100, 162), (15, 80, 155), (8, 60, 147), (0, 40, 139)],          # cyan couplers, end caps
    "gold": [(255, 251, 15), (239, 235, 35), (223, 219, 55), (211, 207, 71), (195, 191, 83), (179, 171, 95),
             (163, 155, 103), (151, 143, 103), (127, 131, 107), (107, 119, 119), (87, 107, 127), (70, 94, 129),
             (52, 80, 132), (35, 67, 134), (17, 53, 137), (0, 40, 139)],         # yellow trim and stripes
    "lemon": [(255, 219, 0), (228, 202, 0), (201, 185, 0), (173, 169, 0), (146, 152, 0), (119, 135, 0),
              (103, 123, 0), (87, 111, 11), (71, 95, 27), (79, 87, 23), (63, 79, 55), (50, 71, 72),
              (38, 63, 89), (25, 56, 105), (13, 48, 122), (0, 40, 139)],         # screens, warning marks
    "seagreen": [(51, 255, 179), (47, 239, 179), (43, 223, 179), (39, 207, 179), (35, 195, 179), (31, 191, 179),
                 (27, 183, 175), (23, 175, 171), (20, 159, 163), (18, 143, 154), (15, 127, 146), (12, 110, 145),
                 (9, 92, 143), (6, 75, 142), (3, 57, 140), (0, 40, 139)],        # seats, console lights
    "violet": [(235, 163, 127), (219, 151, 119), (207, 143, 115), (191, 131, 115), (179, 123, 119), (163, 123, 127),
               (147, 116, 125), (131, 108, 122), (115, 101, 120), (99, 93, 118), (83, 86, 116), (66, 77, 121),
               (50, 68, 125), (33, 58, 130), (17, 49, 134), (0, 40, 139)],       # deck grating (use 8..11)
    "mauve": [(243, 163, 187), (227, 151, 175), (211, 143, 163), (199, 135, 155), (195, 123, 155), (175, 123, 155),
              (155, 119, 155), (138, 111, 149), (121, 103, 144), (104, 95, 138), (87, 87, 132), (70, 78, 133),
              (52, 68, 135), (35, 59, 136), (17, 49, 138), (0, 40, 139)],        # seat backs (use 6..11)
    "night": [(0, 0, 7), (0, 0, 11), (0, 0, 19), (0, 0, 27), (0, 7, 35), (0, 7, 39), (0, 11, 47), (0, 15, 55),
              (0, 19, 61), (1, 23, 67), (0, 27, 79), (0, 30, 91), (0, 32, 103), (0, 35, 115), (0, 37, 127),
              (0, 40, 139)],                                                     # glass, slots, deep recesses
    "khaki": [(155, 123, 55), (143, 119, 63), (135, 111, 67), (127, 103, 75), (119, 99, 87), (111, 95, 87),
              (99, 91, 91), (91, 99, 87), (80, 93, 89), (69, 86, 91), (58, 80, 93), (46, 72, 102), (35, 64, 111),
              (23, 56, 121), (12, 48, 130), (0, 40, 139)],
    "leaf": [(191, 255, 71), (179, 239, 71), (167, 223, 75), (155, 207, 79), (143, 195, 83), (123, 179, 91),
             (99, 163, 99), (88, 150, 100), (77, 137, 100), (67, 125, 101), (56, 112, 101), (45, 98, 109),
             (34, 83, 116), (22, 69, 124), (11, 54, 131), (0, 40, 139)],
}
PAINT_LIGHT = Vector((-0.25, -0.15, 1.0)).normalized() # the painter's light in Blender's axes: up, a little west, a little south
PX_TILE = 1.0 / 16.0 # one of the original pictures' pixels along a tile's edge, in tiles (a voxel)


def pal(ramp, i):
    """The colour (sRGB 0..255) at step i (0 lightest .. 15 the deep blue; a fraction lies between two) of a ramp."""
    r = RAMPS[ramp]
    i = max(0.0, min(15.0, float(i)))
    a, t = int(i), i - int(i)
    b = min(a + 1, 15)
    return tuple(round(r[a][c] + (r[b][c] - r[a][c]) * t) for c in range(3))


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

    # --- the game's paint (see RAMPS) ------------------------------------------------------------------------------
    def paint(self, name, ramp, step, walk=3.0, foot=1.5, dither=0.25, rough=0.7, metal=0.0, flat=False):
        """A material painted from a ramp as the game paints its tiles: `step` is the colour on a face lit from straight
        above (a flat top); the game walks it `walk` steps down the ramp as a face turns upright away from the light,
        and `foot` steps more at the foot of an upright face; where the shade falls between two steps, the middle
        `dither` of the span (0..1) is a checkerboard of the two, one check a voxel (the art's 50% dither). flat=True:
        no walk (glass, paint that must stay as it is). Found again by k.mat(name). The material's own name carries
        the numbers for the game: name@w3@f1.5@d0.25."""
        colour = pal(ramp, step)
        tag = "@flat" if flat else "@w%g@f%g@d%g" % (walk, foot, dither)
        m = self.material(name + tag, colour, metal, rough)
        self._mats[name] = m
        m["paint_ramp"], m["paint_step"] = ramp, float(step)
        m["paint_walk"], m["paint_foot"] = (0.0, 0.0) if flat else (float(walk), float(foot))
        m["paint_dither"] = float(dither)
        self._paint_preview(m)
        return m

    def _paint_preview(self, m):
        """Cycles nodes that walk the colour down its ramp as the game will, for the renders only (export_glb takes
        them off again: the model keeps the one colour, the game does the walk)."""
        nodes, links = m.node_tree.nodes, m.node_tree.links
        b = nodes["Principled BSDF"]
        for node in list(nodes):
            if node.type in ("BUMP", "TEX_NOISE"):
                nodes.remove(node) # paint, no grain
        for node in nodes:
            if node.type == "BEVEL":
                links.new(node.outputs["Normal"], b.inputs["Normal"])

        def op(kind, a, c=None, vector=False):
            n = nodes.new("ShaderNodeVectorMath" if vector else "ShaderNodeMath")
            n.operation = kind
            for slot, v in ((0, a), (1, c)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[slot].default_value = v
                elif isinstance(v, (tuple, Vector)):
                    n.inputs[slot].default_value = v
                else:
                    links.new(v, n.inputs[slot])
            return n.outputs["Value"] if (not vector or kind == "DOT_PRODUCT") else n.outputs["Vector"]

        geo = nodes.new("ShaderNodeNewGeometry")
        top = PAINT_LIGHT.z
        d = op("DOT_PRODUCT", geo.outputs["Normal"], tuple(PAINT_LIGHT), vector=True)
        shade = op("MULTIPLY", op("SUBTRACT", top, d), m["paint_walk"] / top)
        sep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(geo.outputs["Position"], sep.inputs[0])
        nsep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(geo.outputs["Normal"], nsep.inputs[0])
        up = op("MINIMUM", op("MAXIMUM", op("DIVIDE", sep.outputs["Z"], TZ), 0.0), 1.0)
        mr = nodes.new("ShaderNodeMapRange")
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.7, 0.95
        links.new(op("SUBTRACT", 1.0, op("ABSOLUTE", nsep.outputs["Z"])), mr.inputs["Value"])
        upright = mr.outputs["Result"] # upright faces only
        shade = op("ADD", shade, op("MULTIPLY", op("MULTIPLY", op("SUBTRACT", 1.0, up), upright), m["paint_foot"]))
        pos = op("MINIMUM", op("MAXIMUM", op("ADD", op("MAXIMUM", shade, 0.0), m["paint_step"]), 0.0), 15.0)
        # The checkerboard between two steps, a voxel a check.
        c = 0.125
        # On the face's plane: the two axes that lie most along it (as the game does).
        cx, cy, cz = (op("FLOOR", op("ADD", op("DIVIDE", sep.outputs[a], c), 0.001)) for a in ("X", "Y", "Z"))
        ax, ay, az = (op("ABSOLUTE", nsep.outputs[a]) for a in ("X", "Y", "Z"))
        on_z = op("MULTIPLY", op("GREATER_THAN", az, op("SUBTRACT", ax, 1e-4)), op("GREATER_THAN", az, op("SUBTRACT", ay, 1e-4)))
        on_x = op("MULTIPLY", op("SUBTRACT", 1.0, on_z), op("GREATER_THAN", ax, op("SUBTRACT", ay, 1e-4)))
        on_y = op("SUBTRACT", op("SUBTRACT", 1.0, on_z), on_x)
        par = lambda a, b: op("FLOORED_MODULO", op("ADD", a, b), 2.0)
        checker = op("ADD", op("ADD", op("MULTIPLY", on_z, par(cx, cy)), op("MULTIPLY", on_x, par(cy, cz))),
                     op("MULTIPLY", on_y, par(cx, cz)))
        lo = op("FLOOR", pos)
        f = op("SUBTRACT", pos, lo)
        half = 0.5 * m["paint_dither"]
        solid_hi = op("GREATER_THAN", f, 0.5 + half - 1e-4)
        middle = op("MULTIPLY", op("GREATER_THAN", f, 0.5 - half - 1e-4), op("LESS_THAN", f, 0.5 + half - 1e-4))
        idx = op("ADD", lo, op("ADD", solid_hi, op("MULTIPLY", middle, checker)))
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        els = ramp.color_ramp.elements
        els[0].position, els[1].position = 0.0, 15.0 / 16.0
        for i in range(1, 15):
            els.new(i / 16.0)
        for i, e in enumerate(sorted(els, key=lambda e: e.position)):
            e.color = item_kit.srgb(RAMPS[m["paint_ramp"]][i])
        links.new(op("DIVIDE", op("ADD", idx, 0.5), 16.0), ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], b.inputs["Base Color"])

    # --- painted details: sizes in tiles (1/16 tile = one of the original pictures' pixels along an edge) ----------
    def seam(self, e0, s0, e1, s1, u, mat, width=1.0 / 24, depth=0.003, name="seam"):
        """A painted panel line on a top face at height u, from (e0, s0) to (e1, s1), `width` wide (tiles), lying
        `depth` (levels) over the face so it does not fight it (coincident faces go black in Cycles)."""
        dx, dy = e1 - e0, s1 - s0
        length = math.hypot(dx, dy)
        if length < 1e-6:
            return None
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        pts = [(e0 + nx, s0 + ny), (e1 + nx, s1 + ny), (e1 - nx, s1 - ny), (e0 - nx, s0 - ny)]
        return self.prism(pts, u, u + depth, mat, 0.0, name)

    def wall_seam(self, a, b, face, mat, width=1.0 / 24, proud=0.003, name="seam"):
        """A painted line on an upright face: from a to b (each (e, s, u)), on the face that looks `face` ("e", "-e",
        "s" or "-s"), standing `proud` tiles off it."""
        axis = {"e": (1, 0), "-e": (-1, 0), "s": (0, 1), "-s": (0, -1)}[face]
        (e0, s0, u0), (e1, s1, u1) = a, b
        o = (axis[0] * proud, axis[1] * proud)
        if abs(u1 - u0) < 1e-6: # along the face
            w = width * TX / TZ / 2
            return self.block(min(e0, e1) + min(0, o[0]), min(s0, s1) + min(0, o[1]), u0 - w,
                              max(e0, e1) + max(0, o[0]), max(s0, s1) + max(0, o[1]), u0 + w, mat, 0.0, name)
        w = width / 2 # upright
        de, ds = (0 if axis[0] else w), (0 if axis[1] else w)
        return self.block(min(e0, e1) - de + min(0, o[0]), min(s0, s1) - ds + min(0, o[1]), min(u0, u1),
                          max(e0, e1) + de + max(0, o[0]), max(s0, s1) + ds + max(0, o[1]), max(u0, u1), mat, 0.0, name)

    def rivets(self, a, b, n, mat, size=1.0 / 24, face="u", proud=0.006, name="rivet"):
        """n rivets evenly from a to b (each (e, s, u)), little square heads `size` tiles across, standing `proud`
        tiles off a top face (face "u") or an upright one ("e", "-e", "s", "-s")."""
        out = []
        for i in range(n):
            t = 0.5 if n == 1 else i / (n - 1)
            e, s, u = (a[c] + (b[c] - a[c]) * t for c in range(3))
            h, v = size / 2, size / 2 * TX / TZ
            if face == "u":
                out.append(self.block(e - h, s - h, u, e + h, s + h, u + proud * TX / TZ, mat, 0.0, name))
                continue
            ax = {"e": (1, 0), "-e": (-1, 0), "s": (0, 1), "-s": (0, -1)}[face]
            e0, e1 = (min(e, e + ax[0] * proud), max(e, e + ax[0] * proud)) if ax[0] else (e - h, e + h)
            s0, s1 = (min(s, s + ax[1] * proud), max(s, s + ax[1] * proud)) if ax[1] else (s - h, s + h)
            out.append(self.block(e0, s0, u - v, e1, s1, u + v, mat, 0.0, name))
        return out

    def shade_of(self, name, steps):
        """The material `steps` down (or up, negative) the ramp from a painted one: its panel line, its highlight.
        Named e.g. "hull_+3"; same ramp, walk, foot and dither. Only for materials made by paint()."""
        m = self.mat(name)
        key = "%s_%+g" % (name, steps)
        if key in self._mats:
            return self._mats[key]
        return self.paint(key, m["paint_ramp"], max(0.0, min(15.0, m["paint_step"] + steps)), m["paint_walk"],
                          m["paint_foot"], m.get("paint_dither", 0.25), flat=m["paint_walk"] == 0 and m["paint_foot"] == 0)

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


def export_glb(path, parts):
    """As the item kit's; a painted material (Kit.paint) goes out as its one colour - the walk down its ramp is
    the game's (its preview nodes come off first: the model is built anew for every part)."""
    for m in bpy.data.materials:
        if m.get("paint_ramp") is None or not m.use_nodes:
            continue
        b = m.node_tree.nodes.get("Principled BSDF")
        if b is not None:
            for link in list(b.inputs["Base Color"].links):
                m.node_tree.links.remove(link)
    item_kit.export_glb(path, parts)
