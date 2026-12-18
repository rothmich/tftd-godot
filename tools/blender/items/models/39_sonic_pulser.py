"""Sonic Pulser: an alien sonic grenade shaped like a small saucer at the top left of the frame. A blue dome, lit
cyan-white on its left as the sonic guns are, ribbed by fine radial vanes and crowned by a glowing cyan emitter lens in
a gold rim; a gold trim ring at its foot; two thick red resonator flanges round its waist with a dark sunken groove
between them, each carrying a glowing orange stud in a gold bezel on its face; and under it all a small blue cap with a
glowing cyan ring."""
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


CX, SQ = 8.6, 0.8


def build(k):
    ramp_mat(k, "sonic_blue", [(0.0, (120, 240, 255)), (0.2, (225, 255, 255)), (0.32, (0, 228, 245)),
                               (0.5, (0, 150, 205)), (0.7, (30, 74, 172)), (1.0, (30, 50, 128))], 0.1, 0.3)
    ramp_mat(k, "gold", [(0.0, (255, 250, 200)), (0.3, (250, 226, 40)), (0.7, (200, 180, 80)), (1.0, (130, 120, 80))],
             0.2, 0.35)
    ramp_mat(k, "flange_red", [(0.0, (255, 110, 100)), (0.22, (245, 36, 26)), (0.6, (200, 22, 16)),
                               (1.0, (110, 8, 8))], 0.35, 0.3, 0.2)
    k.material("groove_dark", (70, 6, 6), 0.3, 0.5)
    k.material("emitter", (70, 240, 255), 0.0, 0.15, 2.2)
    k.material("stud", (255, 140, 20), 0.0, 0.3, 2.6)

    # the dome
    dome = [(3.0, 0.0)]
    for i in range(1, 10):
        t = i / 9 * math.pi / 2
        dome.append((3.0 + 3.8 * (1 - math.cos(t)), 1.3 + 2.9 * math.sin(t)))
    dome.append((7.0, 4.2))
    k.lathe(dome, CX, "sonic_blue", 48, squash=SQ, name="dome")
    for i in range(10): # radial vanes over its shoulder
        a = math.radians(i * 36 + 18)
        pts = []
        for y, r in ((4.0, 2.2), (5.0, 3.3), (6.0, 3.95)):
            pts.append((CX + (r + 0.05) * math.cos(a), y, (r + 0.05) * math.sin(a) * SQ))
        k.tube(pts, 0.11, "sonic_blue", name="vane", sides=6)
    k.lathe([(2.6, 0.0), (2.6, 1.1), (2.85, 1.35)], CX, "emitter", 32, squash=SQ, name="lens")
    k.torus(CX, 2.95, 1.45, 0.2, "gold", axis="y", squash=SQ, name="lens_rim")
    k.torus(CX, 6.75, 4.2, 0.25, "gold", axis="y", squash=SQ, name="dome_trim")

    # the flanges and the groove between them
    k.lathe([(7.0, 5.4), (8.9, 5.4)], CX, "groove_dark", 48, squash=SQ, name="groove")
    for y0, y1, r in ((6.9, 8.1, 6.1), (8.7, 9.9, 6.1)):
        k.lathe([(y0, r - 1.0), (y0 + 0.12, r - 0.35), (y0 + 0.45, r), (y1 - 0.45, r), (y1 - 0.12, r - 0.35),
                 (y1, r - 1.0)], CX, "flange_red", 56, squash=SQ, name="flange")
    k.lathe([(9.9, 5.0), (10.4, 4.6), (10.6, 3.6)], CX, "groove_dark", 48, squash=SQ, name="underside")
    # glowing studs on the flanges' face, left of centre
    for y in (7.5, 9.3):
        x = 7.6
        z = math.sqrt(6.1 ** 2 - (x - CX) ** 2) * SQ
        k.torus(x, y, 0.5, 0.13, "gold", axis="z", z=z + 0.05, name="stud_bezel")
        k.sphere(x, y, 0.42, "stud", z=z, squash=0.6, name="stud")

    # the cap underneath
    k.lathe([(10.4, 2.6), (10.8, 2.55), (11.5, 2.2), (12.0, 1.5), (12.2, 0.0)], CX, "sonic_blue", 40, squash=SQ,
            name="cap")
    k.torus(CX, 11.25, 2.32, 0.12, "emitter", axis="y", squash=SQ, name="cap_ring")
