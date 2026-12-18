"""Sonic Cannon: the heavy sonic gun: two round blue drums with gold rims and a gold-tipped nub on top, a broad pale
grey-blue carrying handle under them reaching out to the right, a thin gold rod down its left, and below it all a big
round-bellied blue drum, the cannon's body, closed by a gold rim at the bottom."""
import math


# --- shared by the sonic weapons (copied into each of their files) ----------------------------------------------------
def ramp_mat(k, name, stops, metal, rough):
    """A paint shaded across the part as the game paints it: pale on the left-facing side, dark on the right.
    stops: (position 0..1 from facing left to facing right, sRGB colour)."""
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
    bsdf.inputs["Emission Strength"].default_value = 0.25 # the paint reads through the shading
    bsdf.inputs["Specular IOR Level"].default_value = 0.25 # no glare on the dark side
    return m


def k_srgb(c):
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


def sonic_mats(k):
    ramp_mat(k, "sonic_blue", [(0.0, (120, 240, 255)), (0.2, (225, 255, 255)), (0.32, (0, 228, 245)),
                               (0.5, (0, 150, 205)), (0.7, (30, 74, 172)), (1.0, (30, 50, 128))], 0.1, 0.3)
    ramp_mat(k, "gold", [(0.0, (255, 250, 200)), (0.3, (250, 226, 40)), (0.7, (200, 180, 80)), (1.0, (130, 120, 80))],
             0.2, 0.35)
    ramp_mat(k, "sonic_grip", [(0.0, (230, 240, 245)), (0.3, (160, 186, 206)), (1.0, (100, 130, 160))], 0.2, 0.4)


def drum(k, cx, y0, y1, r, mat="sonic_blue", squash=0.8, round_=0.5, name="drum"):
    """A round drum up the picture from y0 to y1, its rims rounded off."""
    e = min(round_, (y1 - y0) / 3)
    prof = [(y0, r - e)]
    for i in range(1, 5):
        a = math.pi / 2 * i / 4
        prof.append((y0 + e - e * math.cos(a), r - e + e * math.sin(a)))
    for i in range(1, 5):
        a = math.pi / 2 * i / 4
        prof.append((y1 - e + e * math.sin(a), r - e * (1 - math.cos(a))))
    prof[-1] = (y1, r - e)
    return k.lathe(prof, cx, mat, 40, squash=squash, name=name)


def rim(k, cx, y0, y1, r, squash=0.8, name="rim"):
    return drum(k, cx, y0, y1, r, "gold", squash, 0.3, name)


def nub(k, cx, y_tip, squash=0.8):
    """The small gold-tipped knob on top: a tip, a gold collar, a blue neck."""
    k.sphere(cx, y_tip + 0.8, 0.8, "gold", name="tip")
    rim(k, cx, y_tip + 1.2, y_tip + 2.2, 2.0, squash, "collar")


def grip(k, x, y, depth=5.0):
    """The pale grip hanging under the drums, kicking out to the right; (x, y) its top left corner."""
    pts = [(1, 0), (8, 0), (8, 4.5), (10, 6), (13, 6.5), (13, 13), (10, 12.6), (8, 11.2), (6.4, 13), (4.4, 13),
           (1.6, 9.4), (0, 5), (0, 1.6)]
    k.shape([(x + a, y + b) for a, b in pts], depth, "sonic_grip", 1.0, name="grip")
    f = depth / 2 + 0.05
    k.box(x + 7, y + 7.2, x + 12, y + 8, 0.4, "steel_dark", 0.1, z=f, name="grip_seam")
    k.sphere(x + 4.5, y + 9.4, 0.7, "glow_orange", z=f - 0.2, squash=0.6, name="light")
    k.sphere(x + 4.5, y + 11.4, 0.7, "glow_green", z=f - 0.2, squash=0.6, name="light")


def rod(k, pts, name="rod"):
    """The thin gold rod down the left side: a bent line of round pieces."""
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        ln = math.hypot(xb - xa, yb - ya)
        c = k.cyl(xa - 0.7, ya, xa + 0.7, ya + ln, "gold", axis="y", depth=1.4, verts=12, bevel=0.0, name=name)
        k.turn(c, -math.degrees(math.atan2(xb - xa, yb - ya)), about=(xa, ya))
        k.sphere(xb, yb, 0.7, "gold", name=name)
# -----------------------------------------------------------------------------------------------------------------------




def build(k):
    sonic_mats(k)
    cx = 12.5
    nub(k, cx, 0.4)
    k.cyl(10.9, 2.2, 14.1, 3.8, "sonic_blue", axis="y", depth=2.6, name="neck")
    rim(k, cx, 3.2, 4.4, 5.8)
    drum(k, cx, 4.0, 9.0, 7.5)
    rim(k, 13.0, 8.6, 9.9, 6.8)
    drum(k, 13.0, 9.5, 15.6, 7.0)
    rim(k, 12.0, 15.2, 16.6, 3.6)
    pts = [(9.2, 16.2), (19, 15.8), (23, 16.6), (25, 18.2), (25, 24), (21.6, 24.4), (19.4, 22.2), (16.6, 21.8),
           (15, 26.6), (10.4, 26.6), (9, 22)]
    k.shape(pts, 6.0, "sonic_grip", 1.2, name="handle")
    k.box(10.6, 18, 18, 18.8, 0.4, "steel_dark", 0.1, z=3.05, name="handle_seam")
    k.box(13.6, 23.6, 15.6, 27.4, 4.0, "sonic_blue", 0.4, name="joint")
    rod(k, [(6.6, 15.4), (6.6, 21.6), (8.6, 23.6), (8.6, 26.4)])
    prof = [(26.2, 0.0), (26.3, 6.6), (26.8, 7.6), (28, 9.8), (30, 12.4), (32, 13.9), (34, 14.5), (38, 14.5),
            (40, 13.9), (42, 12.3), (43.6, 10.2), (44.6, 8.4), (45.0, 0.0)]
    k.lathe(prof, 16.5, "sonic_blue", 48, squash=0.55, name="belly")
    rim(k, 16.5, 44.2, 45.6, 8.2, squash=0.55)
    rim(k, 16.5, 26.0, 27.0, 6.8, squash=0.55)
