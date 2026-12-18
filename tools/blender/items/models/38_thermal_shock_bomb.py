"""Thermal Shock Bomb: a small blue alien globe at the top left of the frame, cyan-white where the light catches its
left and deep blue on its right, with fine panel lines on both halves. A red armoured belt runs round its middle:
two rounded red lips either side of a sunken glowing red slot, and on its face a round pink-white thermal core window
in a steel rim. A steel arming cap with a glowing cyan button sits on top, a small blue foot boss underneath."""
import math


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


CX, CY, R, SQ = 8.6, 7.6, 4.4, 0.9


def surf(a, y, grow=0.0):
    r = (R + grow) * math.sqrt(max(0.0, 1 - ((y - CY) / (R + grow)) ** 2))
    t = math.radians(a)
    return (CX + r * math.cos(t), y, r * math.sin(t) * SQ)


def build(k):
    ramp_mat(k, "globe_blue", [(0.0, (0, 215, 245)), (0.14, (200, 255, 255)), (0.26, (0, 232, 250)),
                               (0.46, (0, 190, 240)), (0.58, (16, 120, 220)), (0.7, (26, 76, 190)), (1.0, (22, 42, 128))], 0.1, 0.32, 0.4)
    ramp_mat(k, "belt_red", [(0.0, (255, 120, 110)), (0.25, (240, 36, 26)), (0.6, (190, 20, 16)),
                             (1.0, (110, 8, 8))], 0.35, 0.3, 0.2)
    k.material("slot_glow", (235, 40, 30), 0.0, 0.4, 1.2)
    k.material("core_glow", (255, 110, 140), 0.0, 0.1, 1.6)
    k.material("seam_dark", (14, 22, 50), 0.3, 0.6)
    k.material("button", (60, 240, 255), 0.0, 0.2, 2.0)

    n = 24
    prof = [(CY - R * math.cos(math.pi * i / n), R * math.sin(math.pi * i / n)) for i in range(n + 1)]
    prof[0], prof[-1] = (CY - R, 0.0), (CY + R, 0.0)
    k.lathe(prof, CX, "globe_blue", 48, squash=SQ, name="globe")
    for a in (50, 95, 135): # panel lines
        for sgn in (-1, 1):
            pts = [surf(a, CY + sgn * f, 0.03) for f in (1.7, 2.6, 3.5, 4.1)]
            k.tube(pts, 0.06, "seam_dark", name="line", sides=6)

    # the belt: two lips and a glowing slot between them
    for y0, y1 in ((6.0, 7.2), (8.1, 9.3)):
        r0 = R * math.sqrt(1 - ((y0 + y1) / 2 - CY) ** 2 / R ** 2) + 0.35
        k.lathe([(y0, r0 - 0.35), (y0 + 0.15, r0 - 0.05), (y0 + 0.4, r0), (y1 - 0.4, r0), (y1 - 0.15, r0 - 0.05),
                 (y1, r0 - 0.35)], CX, "belt_red", 48, squash=SQ, name="belt_lip")
    k.lathe([(7.1, R + 0.05), (8.2, R + 0.05)], CX, "slot_glow", 48, squash=SQ, name="belt_slot")
    for a in (20, 75, 160): # bolts across the slot
        p = surf(a, 7.65, 0.1)
        k.cyl(p[0] - 0.25, 7.2, p[0] + 0.25, 8.1, "steel_dark", axis="y", depth=0.5, z=p[2], verts=10, bevel=0.05)
    # the thermal core window on its face
    p = surf(118, 7.65, 0.4)
    k.torus(p[0], p[1], 0.85, 0.2, "steel", axis="z", z=p[2] + 0.1, name="core_rim")
    k.sphere(p[0], p[1], 0.72, "core_glow", z=p[2], squash=0.55, name="core")
    # arming cap and foot
    k.lathe([(2.6, 0.0), (2.6, 1.1), (2.8, 1.45), (3.6, 1.55), (3.9, 1.7)], CX, "steel", 32, squash=SQ, name="cap")
    k.lathe([(2.35, 0.0), (2.35, 0.65), (2.6, 0.8)], CX, "button", 24, squash=SQ, name="button")
    k.torus(CX, 3.75, 1.65, 0.14, "steel_dark", axis="y", squash=SQ)
    k.lathe([(11.4, 1.7), (12.3, 1.5), (12.6, 1.0), (12.6, 0.0)], CX, "globe_blue", 32, squash=SQ, name="foot")
