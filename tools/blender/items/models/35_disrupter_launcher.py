"""Disrupter Pulse Launcher: an alien launcher stood muzzle up. A long polished pale-steel barrel, banded by steel
rings and with a clipped steel rail down its right side, runs down its middle from a domed blue emitter head (lit cyan
down its left, a red trim ring round its crown about a glowing cyan emitter in a dark well, a glass sensor eye in a
steel rim on its face, vents on its right and a seam round its belly) through a ribbed steel neck, down to a power base of
two rounded blue capacitor modules. Each module carries a recessed window of ten glowing cells in two columns, cyan
outside and orange-and-cyan next to the barrel, behind steel dividers, with screws at its corners and an orange foot
under it. A pale armour plate with a seam and screws backs the barrel on the left; a layered grey-blue vane with seams
sweeps out to the right; a cyan feed hose with steel ferrules climbs from the head to an orange carrying hook on top."""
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


def build(k):
    ramp_mat(k, "head_blue", [(0.0, (0, 215, 245)), (0.14, (200, 255, 255)), (0.26, (0, 232, 250)),
                               (0.46, (0, 190, 240)), (0.58, (16, 120, 220)), (0.7, (26, 76, 190)), (1.0, (22, 42, 128))], 0.1, 0.32, 0.4)
    ramp_mat(k, "case_blue", [(0.0, (90, 200, 250)), (0.3, (40, 120, 225)), (0.6, (30, 76, 190)),
                              (1.0, (20, 40, 120))], 0.25, 0.32, 0.15)
    ramp_mat(k, "barrel", [(0.0, (225, 240, 250)), (0.45, (255, 255, 255)), (0.62, (214, 230, 242)),
                           (0.85, (170, 192, 214)), (1.0, (120, 140, 170))], 0.25, 0.22, 0.2)
    ramp_mat(k, "vane", [(0.0, (230, 242, 250)), (0.5, (176, 200, 218)), (1.0, (110, 136, 166))], 0.4, 0.35, 0.1)
    k.material("pale_plate", (225, 242, 252), 0.15, 0.3)
    k.material("cell_cyan", (40, 235, 255), 0.0, 0.25, 2.2)
    k.material("cell_orange", (255, 130, 20), 0.0, 0.3, 2.2)
    k.material("rim_red", (220, 24, 18), 0.35, 0.3)
    k.material("hook", (250, 140, 24), 0.55, 0.3)
    k.material("hose", (40, 220, 245), 0.1, 0.3, 0.5)
    k.material("well", (10, 16, 40), 0.3, 0.6)

    # --- the power base: two rounded capacitor modules either side of the barrel --------------------------------------
    d = 7.0
    f = d / 2
    k.box(12.0, 31.0, 20.0, 45.0, d - 1.6, "well", 0.4, z=-0.6, name="base_core") # dark between them
    for x0, x1, outer_left in ((7.4, 13.6, True), (18.6, 24.8, False)):
        k.box(x0, 30.6, x1, 45.6, d, "case_blue", 1.0, name="module")
        k.box(x0 + 0.3, 29.8, x1 - 0.3, 31.4, d - 0.6, "case_blue", 0.5, name="module_cap")
        k.groove(x0 + 0.6, 31.2, x1 - 0.6, 31.4, f - 0.1, "well")
        # the recessed cell window: a dark well with a steel frame, ten cells behind dividers
        wx0, wx1 = x0 + 0.7, x1 - 0.7
        k.box(wx0, 32.0, wx1, 44.6, 0.6, "well", 0.15, z=f - 0.15, name="cell_well")
        for xa, xb in ((wx0 - 0.15, wx0 + 0.2), (wx1 - 0.2, wx1 + 0.15)):
            k.box(xa, 31.8, xb, 44.8, 0.5, "steel", 0.1, z=f + 0.1, name="frame")
        mid = (wx0 + wx1) / 2
        k.box(mid - 0.12, 32.0, mid + 0.12, 44.6, 0.35, "steel_dark", 0.05, z=f + 0.15, name="divider")
        for i in range(5):
            y = 32.35 + i * 2.48
            a, b = (wx0 + 0.25, mid - 0.2), (mid + 0.2, wx1 - 0.25)
            outer, inner = (a, b) if outer_left else (b, a)
            k.box(outer[0], y, outer[1], y + 1.8, 0.5, "cell_cyan", 0.2, z=f + 0.05, name="cell")
            k.box(inner[0], y, inner[1], y + 1.8, 0.5, "cell_orange" if i % 2 == 0 else "cell_cyan", 0.2,
                  z=f + 0.05, name="cell")
            if i < 4:
                k.box(wx0, y + 1.9, wx1, y + 2.38, 0.35, "steel_dark", 0.05, z=f + 0.15, name="rib")
        for sx in (x0 + 0.55, x1 - 0.55):
            k.screw(sx, 45.0, f - 0.1, 0.28, "steel")
        # a foot under it
        k.box(x0 + 1.4, 45.2, x1 - 1.6, 47.3, 4.2, "hook", 0.6, name="foot")
        k.box(x0 + 1.0, 45.3, x1 - 1.2, 45.9, 4.8, "steel_dark", 0.2, name="foot_plate")

    # --- the pale armour plate behind the barrel, left ---------------------------------------------------------------
    k.box(8.9, 19.4, 13.6, 31.0, 4.4, "pale_plate", 0.8, z=0.4, name="plate")
    k.groove(9.3, 25.0, 12.4, 25.2, 2.6, "steel_dark")
    k.screw(10.3, 21.0, 2.6, 0.3, "steel")
    k.screw(10.3, 29.0, 2.6, 0.3, "steel")

    # --- the vane out to the right ------------------------------------------------------------------------------------
    k.shape([(16, 19.4), (21.2, 19.0), (26.0, 21.8), (26.6, 28.6), (23.8, 28.6), (21.0, 25.8), (16, 25.8)], 2.4,
            "vane", 0.5, z=-0.9, name="vane")
    k.shape([(19.6, 20.4), (21.0, 20.2), (24.8, 22.4), (25.4, 27.4), (24.2, 27.4), (21.4, 24.6), (19.6, 24.6)], 0.6,
            "vane", 0.2, z=0.55, name="vane_inset")
    k.box(21.6, 23.2, 24.4, 23.45, 0.2, "steel_dark", 0.0, z=0.9, name="vane_seam")
    k.screw(25.0, 26.6, 0.85, 0.28, "steel")
    k.screw(20.6, 21.2, 0.85, 0.28, "steel")

    # --- the barrel ----------------------------------------------------------------------------------------------------
    BX = 15.2
    k.lathe([(17.0, 2.8), (17.6, 3.2), (43.4, 3.2), (44.2, 2.9), (45.4, 2.9)], BX, "barrel", 40, z=1.2,
            squash=0.95, name="barrel")
    for y in (20.6, 26.0, 30.0):
        k.torus(BX, y, 3.22, 0.22, "steel", axis="y", z=1.2, squash=0.95)
    k.tube([(18.5, 19.6, 1.9), (18.6, 30.0, 2.0), (18.5, 41.6, 1.9)], 0.36, "steel", name="rail")
    for y in (22.0, 28.0, 34.0, 40.0):
        k.box(17.6, y, 19.1, y + 0.7, 1.4, "steel_dark", 0.2, z=2.0, name="rail_clip")
    k.lathe([(42.0, 3.45), (42.3, 3.55), (44.4, 3.55), (44.8, 3.3)], BX, "vane", 40, z=1.2, squash=0.95,
            name="barrel_shoe")
    k.torus(BX, 42.2, 3.5, 0.2, "steel_dark", axis="y", z=1.2, squash=0.95)

    # --- the neck: a ribbed steel collar --------------------------------------------------------------------------------
    k.lathe([(15.0, 3.6), (15.4, 4.3), (18.2, 4.3), (18.6, 3.4)], 15.6, "steel", 40, squash=0.85, name="neck")
    for y in (16.0, 16.8, 17.6):
        k.torus(15.6, y, 4.32, 0.14, "steel_dark", axis="y", squash=0.85, tube_verts=8)

    # --- the emitter head -----------------------------------------------------------------------------------------------
    HX = 16.0
    prof = [(8.8, 0.0)]
    for i in range(1, 9):
        t = i / 8 * math.pi / 2
        prof.append((8.8 + 5.0 * (1 - math.cos(t)), 6.8 * math.sin(t) ** 0.8))
    prof += [(14.6, 6.9), (15.6, 6.4), (16.4, 5.0), (16.6, 0.0)]
    k.lathe(prof, HX, "head_blue", 48, squash=0.8, name="head")
    k.torus(HX, 9.6, 3.9, 0.45, "rim_red", axis="y", squash=0.8, name="crown_ring")
    k.lathe([(9.0, 0.0), (9.0, 2.6), (9.3, 3.2)], HX, "well", 32, squash=0.8, name="crown_well")
    k.lathe([(8.5, 0.0), (8.5, 0.9), (8.8, 1.2), (9.1, 1.25)], HX, "cell_cyan", 24, squash=0.8, name="crown_emitter")
    k.torus(HX, 9.0, 1.4, 0.16, "steel", axis="y", squash=0.8, name="emitter_rim")
    k.torus(HX, 14.1, 6.88, 0.2, "steel_dark", axis="y", squash=0.8, name="head_seam")
    # sensor eye on its face, left of centre
    ex, ey = 14.2, 12.2
    ez = 0.8 * math.sqrt(max(0.0, 6.9 ** 2 - (ex - HX) ** 2)) + 0.1
    k.torus(ex, ey, 1.05, 0.22, "steel", axis="z", z=ez + 0.3, name="eye_rim")
    k.cyl(ex - 1.0, ey - 1.0, ex + 1.0, ey + 1.0, "well", axis="z", depth=0.6, z=ez, verts=20, bevel=0.05)
    k.sphere(ex, ey, 0.8, "glass", z=ez + 0.25, squash=0.6, name="eye")
    k.sphere(ex - 0.3, ey - 0.3, 0.22, "white", z=ez + 0.7, name="eye_glint")
    # vents on its right shoulder
    for i in range(3):
        y = 11.4 + i * 0.9
        vx0, vx1 = 18.6, 21.0
        vz = 0.8 * math.sqrt(max(0.0, 6.4 ** 2 - (20.0 - HX) ** 2))
        k.box(vx0, y, vx1, y + 0.45, 0.6, "well", 0.1, z=vz - 0.1, name="vent")

    # --- the feed hose and the carrying hook ------------------------------------------------------------------------------
    k.tube([(20.6, 7.0, 0.0), (21.1, 9.0, 0.6), (21.6, 11.4, 1.6), (21.2, 13.2, 3.0)], 0.85, "hose", name="hose")
    for i in range(4):
        k.torus(20.7 + 0.15 * i, 7.6 + i * 0.75, 0.9, 0.09, "steel_dark", axis="y", z=0.05 + 0.2 * i, tube_verts=6)
    k.torus(21.25, 13.0, 1.0, 0.22, "steel", axis="y", z=2.9, name="hose_ferrule")
    k.tube([(16.9, 7.0), (16.9, 3.0), (17.6, 1.4), (19.6, 1.4), (20.5, 3.0), (20.6, 7.4)], 0.8, "hook", name="hook")
    k.torus(16.9, 6.4, 0.95, 0.2, "steel", axis="y", name="hook_ferrule")
    k.torus(20.6, 6.6, 0.95, 0.2, "steel", axis="y", name="hook_ferrule")
