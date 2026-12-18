"""Sonic Pistol: an alien hand gun built as a short stack of round blue drums, gold rims between them and a small
gold-tipped nub on top; under the stack a pale grey-blue grip that kicks out to the right, an orange and a green
light on its face, and a thin gold rod running down its left side."""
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
    cx = 7.5
    nub(k, cx, 2.6)
    k.cyl(5.9, 4.4, 9.1, 5.6, "sonic_blue", axis="y", depth=2.6, name="neck")
    rim(k, cx, 5.0, 6.2, 5.6)
    drum(k, cx, 5.8, 11.2, 7.5)
    rim(k, 7.2, 10.8, 12.2, 6.4)
    drum(k, 7.0, 11.8, 16.8, 6.0)
    rim(k, 7.4, 16.4, 17.6, 2.8)
    grip(k, 3, 17.2)
    rod(k, [(1.5, 16.6), (1.5, 22.6), (3.0, 24.6)])
