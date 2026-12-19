"""Shared helpers for the defence rooms (Torpedo, Gauss, Sonic, PWT) and the Sub Pen. Not a room itself (its name
starts with "_", so build_rooms.py skips it); the room scripts load it by importlib under a name of their own.

  along(k, a, b, profile, mat)   a turned profile laid along the line a -> b (3D points): barrels, tubes, torpedoes
  torpedo(k, a, b, r, ...)       a torpedo lying from its tail a to its nose b
  marker(k, name, x, y, z, yaw, extras)  a named empty exported with the markers (Craft_Dock)
  cut_box(k, obj, x0, y0, x1, y1)        a rectangular hole through a part (applied at finish, like k.cut)
  extra_materials(k)             copper, glow_violet, lamp_red, glass_dark
  fire_control(k, side, along, screens)  the defence's fire-control console, its chair and a spot
  cable_tray(k, pts, z)          an overhead tray of cables through (x, y) points at height z
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix


def extra_materials(k):
    """Materials of these rooms not in the kit's table."""
    table = {
        "copper": ((196, 112, 56), 0.9, 0.32, 0.0),
        "glow_violet": ((170, 110, 255), 0.0, 0.4, 3.0),
        "lamp_red": ((255, 60, 40), 0.0, 0.4, 4.0),
        "warhead": ((220, 40, 30), 0.2, 0.35, 0.0),
        "olive": ((112, 128, 96), 0.4, 0.45, 0.0),
    }
    for name, (c, metal, rough, glow) in table.items():
        if name not in k._mats:
            k.material(name, c, metal, rough, glow)


def along(k, a, b, profile, mat="steel", verts=20, name="along", caps=True):
    """k.turned laid along a -> b: profile [(t, r)...] with t metres from a toward b."""
    a, b = Vector(a), Vector(b)
    o = k.turned(0.0, 0.0, profile, mat, verts, name, caps)
    d = (b - a).normalized()
    rot = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    o.matrix_world = Matrix.Translation(a) @ rot
    return o


def torpedo(k, a, b, r=0.2, body="hull_light", nose="orange", band="yellow", verts=16):
    """A torpedo from its tail at a to its nose at b: tail cone, fins, a band, the body, an ogive nose."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    along(k, a, b, [(0.0, 0.0), (0.0, r * 0.35), (L * 0.12, r * 0.9), (L * 0.16, r), (L * 0.78, r), (L * 0.78, 0.0)],
          body, verts, "torpedo_body")
    along(k, a, b, [(L * 0.78, r * 1.01), (L * 0.84, r * 1.01), (L * 0.84, 0.0)], band, verts, "torpedo_band")
    along(k, a, b, [(L * 0.84, r), (L * 0.92, r * 0.8), (L * 0.98, r * 0.4), (L, 0.0)], nose, verts, "torpedo_nose")
    along(k, a, b, [(-0.08, 0.0), (-0.08, r * 0.3), (0.0, r * 0.3)], "steel_dark", 8, "propeller_hub")
    # four fins on the tail, crossed
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    s1 = d.cross(up).normalized()
    s2 = d.cross(s1).normalized()
    for s in (s1, s2):
        c = a + d * (L * 0.07)
        k.cyl(c - s * r * 1.35, c + s * r * 1.35, 0.012, "steel_dark", 4, "fin")


def marker(k, name, x, y, z=0.0, yaw=0.0, extras=None):
    """A named empty at (x, y, z) turned yaw degrees, exported with the room's markers; extras go to its node."""
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "ARROWS"
    e.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    for key, val in (extras or {}).items():
        e[key] = val
    bpy.context.scene.collection.objects.link(e)
    k.markers.append(e)
    return e


def cut_box(k, obj, x0, y0, x1, y1, z0=-6.0, z1=6.0):
    """Cuts a rectangular hole through a part (an upright box x0..x1, y0..y1), applied at finish."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((x0 + (v.co.x + 0.5) * (x1 - x0), y0 + (v.co.y + 0.5) * (y1 - y0), z0 + (v.co.z + 0.5) * (z1 - z0)))
    me = bpy.data.meshes.new("cutter")
    bm.to_mesh(me)
    bm.free()
    cutter = bpy.data.objects.new("cutter", me)
    bpy.context.scene.collection.objects.link(cutter)
    cutter.hide_render = True
    k._cutters.append(cutter)
    mod = obj.modifiers.new("hole", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    mod.solver = "EXACT"
    return obj


def fire_control(k, kb, side, along_, screens=("sonar", "map", "text"), w=1.9, chair="fabric_red"):
    """The defence's fire-control desk backed onto a side, its chair, a red alert lamp over it, its operator's spot."""
    x, y, yaw = k.on_wall(side, along_)
    off = {"N": (0, -1), "S": (0, 1), "E": (-1, 0), "W": (1, 0)}[side]
    with k.at(x + off[0] * 0.35, y + off[1] * 0.35, yaw):
        kb.console(k, w, screens, "hull_light")
        # a big status screen above the console on the wall, a red rotating alert lamp
        k.box(-w / 2 + 0.1, 0.32, 1.62, w / 2 - 0.1, 0.36, 2.22, "gunmetal", 0.0, "wall_screen_case")
        k.quad((0, 0.315, 1.92), w - 0.3, 0.52, 0.0, "screen_graph", 0.0, "wall_screen")
        k.column(w / 2 - 0.05, 0.25, 0.08, 2.3, 2.4, "steel_dark", 10, name="alert_base")
        k.dome(w / 2 - 0.05, 0.25, 2.4, 0.08, 0.1, "lamp_red", 12, "alert_lamp")
    with k.at(x + off[0] * 1.05, y + off[1] * 1.05, yaw + 180.0):
        kb.chair(k, chair)
    sx, sy = x + off[0] * 1.0, y + off[1] * 1.0
    k.spot(sx, sy, toward=(x, y))


def cable_tray(k, pts, z=2.45, w=0.36):
    """A tray of cables under the ceiling through (x, y) points: a steel channel, three cables, hangers."""
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        a, b = Vector((ax, ay, z)), Vector((bx, by, z))
        d = b - a
        yaw = math.degrees(math.atan2(d.y, d.x))
        c = (a + b) / 2
        k.obox(c, (d.length + w, w, 0.04), yaw, "steel_dark", 0.0, "tray")
        n = Vector((-d.y, d.x, 0)).normalized()
        for i, m in enumerate(("black", "red", "black")):
            o = n * ((i - 1) * 0.1)
            k.cyl(a + o + Vector((0, 0, 0.06)), b + o + Vector((0, 0, 0.06)), 0.04, m, 6, "cable")
        t = 0.5
        while t < d.length:
            p = a + d.normalized() * t
            k.obox(p + Vector((0, 0, (2.8 - z) / 2)), (0.04, 0.04, 2.8 - z), yaw, "steel", 0.0, "hanger")
            t += 1.5
