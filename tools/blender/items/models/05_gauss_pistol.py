"""Gauss Pistol: the rifle's short sister in light blue moulding. A steel top plate with a dark muzzle slot and
cooling cuts, a pale bevelled edge down its left; on the housing's face a steel T-trim, its upright running the whole
pistol as a spine, between two deep accelerator windows, each with a heat-glowing coil (orange at the top to brown
below) and a chrome reflector strip; a dark blue side plate with a steel heat block on the right. Under the housing a
narrower body: a small feed hatch with a white latch, a brown power cell sleeve with a glowing yellow core and steel
caps at the left, a ribbed dark blue pistol grip reaching out right, and a short butt with a rubber pad. Seams and
screws throughout."""
import bpy


# --- helpers of this file ----------------------------------------------------------------------------------------
def recess(k, target, x0, y0, x1, y1, zf, deep):
    """Cuts a pocket deep into target's face at zf (a real hole, its walls catch the shadow)."""
    c = k.box(x0, y0, x1, y1, deep * 2, "black", 0.0, z=zf, name="cutter")
    k.parts.remove(c)
    c.hide_render = True
    c.display_type = "WIRE"
    m = target.modifiers.new("cut", "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", c, "EXACT"
    return c


def glow_rod(k, name, x0, y0, x1, y1, ctop, cbot, glow=1.3, mid=1.0, depth=None, z=0.0, n=8):
    """A glowing rod standing from y0 to y1 whose colour runs from ctop at its top to cbot (reached at mid of the
    way down), made of n short lengths each of one colour, so the game's model keeps the colours too."""
    for i in range(n):
        t = min(1.0, (i + 0.5) / n / mid)
        c = tuple(round(a + (b - a) * t) for a, b in zip(ctop, cbot))
        mat = f"{name}_{i}"
        if mat not in k._mats:
            k.material(mat, c, 0.0, 0.4, glow)
        ya, yb = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
        k.cyl(x0, ya, x1, yb, mat, axis="y", depth=depth, z=z, verts=16, bevel=0.0, name=name)


def build(k):
    k.material("aqua", (130, 225, 255), 0.1, 0.3)
    k.material("aqua_light", (225, 252, 255), 0.05, 0.25)
    k.material("aqua_dark", (30, 110, 215), 0.15, 0.35)
    k.material("grip_blue", (16, 56, 150), 0.25, 0.4)
    k.material("trim", (176, 190, 202), 0.8, 0.28)
    k.material("rubber", (30, 34, 44), 0.0, 0.7)
    k.material("cellcase", (110, 66, 30), 0.3, 0.45)
    d = 5.0
    f = d / 2

    # the housing
    housing = k.box(0.2, 2.4, 13.0, 16.0, d, "aqua", 1.1, name="housing")
    top = k.box(0.6, 2.0, 12.6, 5.0, d + 0.5, "trim", 0.5, name="top")
    recess(k, top, 2.0, 1.4, 10.4, 2.6, 0.0, 1.0) # the muzzle slot, seen from above
    for x in (3.4, 5.6, 7.8, 10.0):
        recess(k, top, x, 2.9, x + 1.1, 4.2, (d + 0.5) / 2, 0.45)
    k.box(2.2, 1.8, 10.2, 2.3, 0.8, "black", 0.0, name="bore")
    k.box(-0.1, 2.8, 1.3, 15.0, d + 0.3, "aqua_light", 0.45, name="edge")
    k.box(0.2, 3.2, 0.7, 14.4, 0.3, "white", 0.1, z=(d + 0.3) / 2, name="edge_shine")
    k.box(12.2, 3.0, 14.2, 15.0, d - 1.0, "aqua_dark", 0.4, name="side")
    k.box(12.0, 10.6, 13.8, 14.2, d - 0.4, "trim", 0.3, name="heat_block")
    for y in (11.4, 12.4, 13.4):
        k.groove(12.1, y, 13.7, y + 0.15, (d - 0.4) / 2, "steel_dark", name="block_cut")
    for x0, x1 in ((3.8, 6.6), (8.6, 11.4)):
        recess(k, housing, x0, 8.2, x1, 15.4, f, 1.0)
    tz = f + 0.1
    k.box(2.6, 5.8, 11.6, 7.4, 0.4, "trim", 0.15, z=tz, name="trim_bar")
    k.box(7.0, 5.8, 8.2, 28.0, 0.5, "trim", 0.15, z=tz + 0.05, name="spine")
    for x in (3.3, 10.9):
        k.screw(x, 6.6, tz + 0.2, 0.3, "steel_dark")
    for x0 in (3.8, 8.6):
        k.box(x0, 8.2, x0 + 2.8, 15.4, 0.4, "black", 0.0, z=f - 0.9, name="window_back")
        glow_rod(k, "coil", x0 + 0.3, 8.4, x0 + 1.6, 15.2, (245, 140, 10), (60, 22, 8), 1.3, 0.6, depth=1.3, z=f - 0.45)
        for y in (9.6, 12.2, 14.6):
            k.torus(x0 + 0.95, y, 0.66, 0.1, "trim", axis="y", z=f - 0.45, verts=16, tube_verts=6, name="winding")
        k.box(x0 + 1.8, 8.4, x0 + 2.6, 15.2, 0.7, "white", 0.2, z=f - 0.45, name="reflector")
        k.box(x0 - 0.2, 7.8, x0 + 3.0, 8.3, 0.3, "aqua_dark", 0.0, z=f + 0.05, name="window_lip")
    k.groove(0.4, 15.6, 13.0, 15.8, f, "aqua_dark", name="seam")

    # the body under it
    lower = k.shape([(1.6, 15.4), (11.4, 15.4), (11.4, 25.0), (9.0, 27.4), (5.0, 28.4), (1.6, 28.4)], d - 0.8, "aqua",
                    0.9, name="body")
    bz = (d - 0.8) / 2
    recess(k, lower, 2.6, 16.4, 6.4, 18.4, bz, 0.5)
    k.box(2.8, 16.6, 4.4, 18.2, 0.4, "steel_dark", 0.1, z=bz - 0.3, name="hatch")
    k.box(4.4, 16.8, 6.2, 17.8, 0.6, "white", 0.2, z=bz - 0.1, name="latch")
    k.box(8.8, 17.2, 10.6, 25.4, 0.4, "aqua_dark", 0.2, z=bz + 0.02, name="side_panel")
    for y in (18.2, 24.4):
        k.screw(9.7, y, bz + 0.2, 0.26, "trim")
    for y in (19.4, 23.0, 26.6):
        k.screw(7.6, y, tz + 0.3, 0.22, "steel_dark")
    k.box(5.0, 20.0, 6.6, 26.2, 0.3, "aqua_light", 0.1, z=bz, name="shine")
    # the power cell
    k.cyl(1.4, 18.8, 4.8, 25.8, "cellcase", axis="y", depth=d - 0.2, verts=24, name="cell")
    glow_rod(k, "cellcore", 1.9, 19.8, 4.3, 24.8, (150, 150, 20), (255, 245, 60), 1.3, 1.0, depth=d + 0.2)
    for y in (18.6, 19.6, 24.6, 25.6):
        k.cyl(1.2, y, 5.0, y + 0.5, "trim", axis="y", depth=d + 0.1, verts=24, bevel=0.1, name="cell_band")
    for y in (21.5, 23.1):
        k.torus(3.1, y, 1.24, 0.14, "trim", axis="y", verts=24, tube_verts=6, squash=2.15, name="cell_ring")
    # the grip
    k.shape([(10.2, 17.4), (12.4, 18.2), (14.2, 19.2), (16.0, 20.2), (16.0, 27.6), (13.6, 27.4), (10.2, 25.6)], 3.6,
            "grip_blue", 0.8, name="grip")
    for x in (11.2, 12.9, 14.6):
        k.cyl(x, 19.0 + (x - 11.2) * 0.5, x + 1.1, 26.8, "aqua", axis="y", depth=4.6, verts=12, bevel=0.1, name="grip_rib")
    k.box(13.4, 27.0, 16.2, 27.9, 3.0, "navy", 0.3, name="grip_cap")
    # the butt
    k.shape([(1.8, 27.0), (6.4, 27.0), (6.4, 28.6), (4.6, 30.4), (2.0, 30.4)], d - 1.4, "aqua", 0.8, name="butt")
    k.box(2.2, 28.0, 3.0, 29.8, 0.3, "aqua_light", 0.1, z=(d - 1.4) / 2 + 0.02, name="butt_shine")
    k.shape([(1.9, 30.0), (4.8, 30.0), (4.0, 31.2), (1.9, 31.2)], d - 2.0, "rubber", 0.4, name="butt_pad")
