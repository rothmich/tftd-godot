"""Thermal Shock Cannon: two blue alien globes one above the other, painted cyan-white where the light catches their
left and deep blue on their right, each with a raised steel seam round its middle, fine panel lines down its face,
rivets along the seam and a glowing cyan port in a steel rim; orange collars cap both globes top and bottom. Grey pipework joins them: a fat
crossbar with banded steel ends under the upper globe, a riser pipe up to an angled grey-blue grip with a seam, inset
panel and screws that reaches out to the upper right, and a polished pale barrel with steel bands, hung from the crossbar by a
screwed clamp, dropping down the front of the lower, wider globe to an orange muzzle in the bottom collar."""
import math
from mathutils import Matrix, Vector


def k_srgb(c):
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


def ramp_mat(k, name, stops, metal, rough, glow=0.25):
    """A paint shaded across the part as the game paints it: pale on the left-facing side, dark on the right."""
    m = k.material(name, stops[len(stops) // 2][1], metal, rough)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1.0, 0.8
    cr = nt.nodes.new("ShaderNodeValToRGB")
    els = cr.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for el, (pos, col) in zip(els, stops):
        el.position, el.color = pos, k_srgb(col)
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = glow
    bsdf.inputs["Specular IOR Level"].default_value = 0.3
    return m


def ellipsoid(k, cx, cy, rx, ry, squash, mat, name, n=24):
    prof = [(cy - ry * math.cos(math.pi * i / n), rx * math.sin(math.pi * i / n)) for i in range(n + 1)]
    prof[0], prof[-1] = (cy - ry, 0.0), (cy + ry, 0.0)
    return k.lathe(prof, cx, mat, 48, squash=squash, name=name)


def on_globe(cx, cy, rx, ry, squash, a, y):
    """The point of the globe's surface at height y, turned a degrees round (0 right, 90 facing the viewer)."""
    r = rx * math.sqrt(max(0.0, 1 - ((y - cy) / ry) ** 2))
    t = math.radians(a)
    return (cx + r * math.cos(t), y, r * math.sin(t) * squash)


def globe(k, cx, cy, rx, ry, squash, name):
    ellipsoid(k, cx, cy, rx, ry, squash, "globe_blue", name)
    k.torus(cx, cy, rx + 0.02, 0.24, "steel", axis="y", squash=squash, name=name + "_seam")
    for a in range(30, 160, 22): # rivets along the seam
        p = on_globe(cx, cy, rx + 0.2, ry, squash, a, cy)
        k.sphere(p[0], p[1] - 0.42, 0.16, "steel", z=p[2], name=name + "_rivet", rings=6)
        k.sphere(p[0], p[1] + 0.42, 0.16, "steel", z=p[2], name=name + "_rivet", rings=6)
    for a in (60, 115): # panel lines down its face
        pts = [on_globe(cx, cy, rx + 0.03, ry, squash, a, cy - ry * f) for f in (0.78, 0.5, 0.2, 0.02)]
        k.tube(pts, 0.07, "seam_dark", name=name + "_line", sides=6)
        pts = [on_globe(cx, cy, rx + 0.03, ry, squash, a, cy + ry * f) for f in (0.02, 0.2, 0.5, 0.78)]
        k.tube(pts, 0.07, "seam_dark", name=name + "_line", sides=6)


def collar(k, cx, y0, y1, r, squash, name):
    k.lathe([(y0, r - 0.4), (y0 + 0.1, r - 0.1), (y0 + 0.4, r), (y1 - 0.4, r), (y1 - 0.1, r - 0.1), (y1, r - 0.4)],
            cx, "collar", 40, squash=squash, name=name)


def capsule_x(k, x0, x1, cy, r, mat, z, name, squash=1.0, e=0.5):
    """A cylinder lying across from x0 to x1, its ends rounded."""
    prof = [(x0, 0.0)]
    for i in range(1, 5):
        a = math.pi / 2 * i / 4
        prof.append((x0 + e - e * math.cos(a), r - e + e * math.sin(a)))
    for i in range(0, 5):
        a = math.pi / 2 * i / 4
        prof.append((x1 - e + e * math.sin(a), r - e + e * math.cos(a)))
    prof.append((x1, 0.0))
    obj = k.lathe(prof, 0.0, mat, 32, squash=squash, name=name)
    obj.data.transform(Matrix.Translation(Vector((0, -48.0, 0))))
    obj.data.transform(Matrix.Rotation(math.radians(90), 4, "Z"))
    obj.data.transform(Matrix.Translation(Vector((0, 48.0 - cy, z))))
    return obj


def build(k):
    ramp_mat(k, "globe_blue", [(0.0, (0, 215, 245)), (0.14, (200, 255, 255)), (0.26, (0, 232, 250)),
                               (0.46, (0, 190, 240)), (0.58, (16, 120, 220)), (0.7, (26, 76, 190)), (1.0, (22, 42, 128))], 0.1, 0.32, 0.4)
    ramp_mat(k, "pipe", [(0.0, (235, 245, 250)), (0.4, (215, 230, 240)), (0.68, (165, 188, 206)),
                         (1.0, (100, 122, 150))], 0.45, 0.32, 0.12)
    ramp_mat(k, "barrel", [(0.0, (225, 240, 250)), (0.45, (255, 255, 255)), (0.62, (214, 230, 242)),
                           (0.85, (170, 192, 214)), (1.0, (120, 140, 170))], 0.25, 0.22, 0.2)
    ramp_mat(k, "collar", [(0.0, (255, 230, 120)), (0.3, (255, 170, 30)), (0.65, (225, 110, 20)),
                           (1.0, (150, 70, 20))], 0.5, 0.3, 0.2)
    k.material("seam_dark", (14, 22, 50), 0.3, 0.6)
    k.material("port", (60, 240, 255), 0.0, 0.2, 2.0)

    # --- the grip out to the upper right, and its riser ----------------------------------------------------------------
    k.shape([(18, 4.0), (23.6, 4.0), (27.4, 6.8), (27.4, 12.4), (24.4, 12.4), (22, 9.6), (18, 9.2)], 3.0, "pipe",
            0.6, z=-0.8, name="grip")
    k.shape([(22.4, 5.0), (23.4, 5.0), (26.4, 7.2), (26.4, 11.6), (25.0, 11.6), (22.4, 8.8)], 0.5, "pipe", 0.15,
            z=0.85, name="grip_inset")
    k.groove(23.0, 9.4, 26.0, 9.6, 1.05, "seam_dark")
    k.screw(25.8, 6.4 + 0.6, 1.15, 0.26, "steel")
    k.screw(25.7, 10.8, 1.15, 0.26, "steel")
    k.tube([(20.0, 5.0, -0.4), (20.0, 10.0, -0.2), (19.8, 15.4, 0.0)], 1.05, "pipe", name="riser")
    for y in (9.6, 11.0):
        k.torus(20.0, y, 1.08, 0.14, "steel_dark", axis="y", z=-0.3, tube_verts=6)

    # --- upper globe -----------------------------------------------------------------------------------------------------
    GX, GY, RX, RY, SQ = 12.6, 6.9, 6.6, 5.8, 0.8
    globe(k, GX, GY, RX, RY, SQ, "globe_top")
    collar(k, GX, 0.9, 2.0, 3.6, SQ, "collar_top")
    k.lathe([(0.3, 0.0), (0.3, 1.7), (0.5, 2.0), (1.0, 2.1)], GX, "steel", 32, squash=SQ, name="top_boss")
    collar(k, GX, 11.8, 13.2, 3.4, SQ, "collar_low")
    p = on_globe(GX, GY, RX, RY, SQ, 118, GY - 2.6)
    k.torus(p[0], p[1], 0.7, 0.18, "steel", axis="z", z=p[2] + 0.45, name="port_rim")
    k.sphere(p[0], p[1], 0.6, "port", z=p[2] + 0.2, squash=0.5, name="port")
    for a, y in ((75, GY + 2.6), (100, GY - 3.2)):
        p = on_globe(GX, GY, RX, RY, SQ, a, y)
        k.screw(p[0], p[1], p[2] - 0.15, 0.24, "steel")

    # --- the crossbar ------------------------------------------------------------------------------------------------
    capsule_x(k, 6.8, 20.8, 15.6, 1.9, "pipe", 0.0, "crossbar", 0.9, 0.6)
    for x in (8.6, 9.2, 18.4, 19.0):
        k.torus(x, 15.6, 1.93, 0.13, "steel_dark", axis="y", z=0.0, squash=0.9, tube_verts=6)
        k.turn(k.parts[-1], 90, about=(x, 15.6))

    # --- lower globe, its collars and the barrel down its front ------------------------------------------------------
    LX, LY, LRX, LRY, LSQ = 17.4, 25.4, 8.2, 6.4, 0.7
    globe(k, LX, LY, LRX, LRY, LSQ, "globe_low")
    collar(k, LX - 0.6, 18.6, 20.2, 4.6, LSQ, "collar_top")
    collar(k, LX - 0.8, 29.8, 31.8, 5.4, LSQ, "collar_bottom")
    p = on_globe(LX, LY, LRX, LRY, LSQ, 45, LY + 2.2)
    k.torus(p[0], p[1], 0.8, 0.16, "steel", axis="z", z=p[2] + 0.05, name="port_rim")
    k.sphere(p[0], p[1], 0.62, "port", z=p[2] - 0.05, squash=0.5, name="port")
    BX, BZ = 15.4, 3.7
    k.lathe([(16.4, 2.2), (16.8, 2.45), (30.4, 2.45), (30.8, 2.2)], BX, "barrel", 40, z=BZ, squash=0.9, name="barrel")
    for y in (19.4, 22.6, 27.8):
        k.torus(BX, y, 2.47, 0.18, "steel", axis="y", z=BZ, squash=0.9)
    k.lathe([(29.6, 2.6), (29.9, 2.75), (31.2, 2.75), (31.5, 2.4), (31.5, 1.3), (31.0, 1.3)], BX, "collar", 40,
            z=BZ, squash=0.9, name="muzzle")
    # the clamp that hangs the barrel from the crossbar
    k.box(12.6, 13.4, 18.2, 17.6, 3.6, "pipe", 0.7, z=1.6, name="clamp")
    k.box(13.0, 15.3, 17.8, 15.7, 0.3, "steel_dark", 0.05, z=3.45, name="clamp_seam")
    k.screw(13.6, 14.3, 3.4, 0.26, "steel")
    k.screw(17.2, 14.3, 3.4, 0.26, "steel")
    k.screw(13.6, 16.7, 3.4, 0.26, "steel")
    k.screw(17.2, 16.7, 3.4, 0.26, "steel")
