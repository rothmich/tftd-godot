"""Gauss Rifle: a light blue moulded rifle, muzzle up. A steel muzzle shroud with cooling slots and a dark bore crown
at its top; a pale rounded guide rail clamped down its left edge; on its face a steel-trimmed panel with two deep
accelerator windows, each holding a heat-glowing coil (orange at the top cooling to brown) behind a bright chrome
reflector strip; a finned heat sink of stacked plates on a dark core down its right side; a dark feed port with a
grille and a navy catch plate below the windows, a white collar, then the stock with its steel spine. A brown power
cell sleeve with a glowing yellow core and steel caps sits ahead of the stock, a ribbed dark blue pistol grip reaches
out right, and a tapered butt with a rubber pad ends it. Panel seams and screws throughout."""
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
    k.material("navy", (14, 40, 120), 0.3, 0.4)
    k.material("trim", (176, 190, 202), 0.8, 0.28)
    k.material("grip_blue", (16, 56, 150), 0.25, 0.4)
    k.material("rubber", (30, 34, 44), 0.0, 0.7)
    k.material("cellcase", (110, 66, 30), 0.3, 0.45)
    d = 6.0
    f = d / 2

    # the muzzle shroud: a steel block with a crown and cooling slots
    shroud = k.box(0.4, 2.2, 12.4, 5.2, 7.0, "trim", 0.6, name="muzzle")
    for x in (3.2, 5.4, 7.6, 9.8):
        recess(k, shroud, x, 3.0, x + 1.2, 4.5, 3.5, 0.5)
    k.box(2.0, 1.6, 10.6, 2.6, 5.2, "steel_dark", 0.3, name="crown")
    k.cyl(5.0, 1.2, 7.6, 2.0, "gunmetal", axis="y", depth=2.6, name="bore")
    k.groove(0.6, 5.0, 12.2, 5.3, 3.5, "steel_dark", name="shroud_seam")

    # the body and its trimmed face
    body = k.box(1.6, 4.6, 12.2, 27.2, d, "aqua", 1.2, name="body")
    k.box(2.0, 5.2, 12.0, 6.6, d + 0.4, "aqua_light", 0.5, name="top_band")
    k.box(3.6, 6.6, 12.0, 7.4, d + 0.5, "aqua_dark", 0.25, name="dark_band")
    for x0, x1 in ((4.6, 7.2), (8.6, 11.2)):
        recess(k, body, x0, 8.0, x1, 20.4, f, 1.2)
    # the trim frame: steel strips round the windows
    tz = f + 0.12
    for x0, x1 in ((3.8, 4.6), (7.2, 8.6), (11.2, 11.9)):
        k.box(x0, 7.4, x1, 21.2, 0.4, "trim", 0.15, z=tz, name="trim_v")
    k.box(3.8, 20.4, 11.9, 21.2, 0.4, "trim", 0.15, z=tz, name="trim_h")
    for x in (4.2, 11.55):
        for y in (8.2, 20.8):
            k.screw(x, y, tz + 0.15, 0.28, "steel_dark")
    # the windows: a glowing coil wound with steel, a chrome reflector on the right, a dark back
    for x0 in (4.6, 8.6):
        k.box(x0, 8.0, x0 + 2.6, 20.4, 0.4, "black", 0.0, z=f - 1.1, name="window_back")
        glow_rod(k, "coil", x0 + 0.3, 8.2, x0 + 1.7, 20.2, (245, 140, 10), (60, 22, 8), 1.3, 0.6, depth=1.4, z=f - 0.5)
        for y in (9.4, 12.6, 15.8, 19.0):
            k.torus(x0 + 1.0, y, 0.72, 0.1, "trim", axis="y", z=f - 0.5, verts=16, tube_verts=6, name="winding")
        k.box(x0 + 1.85, 8.2, x0 + 2.5, 20.2, 0.8, "white", 0.2, z=f - 0.5, name="reflector")
        k.box(x0, 7.9, x0 + 2.6, 8.5, 0.3, "aqua_light", 0.0, z=f + 0.25, name="window_lip")

    # the guide rail down the left, clamped
    k.cyl(0.0, 3.0, 2.2, 27.0, "aqua_light", axis="y", depth=d + 0.6, verts=24, name="rail")
    k.box(0.5, 3.4, 1.3, 26.6, 0.3, "white", 0.1, z=(d + 0.6) / 2 + 0.05, name="rail_shine")
    for y in (7.8, 14.0, 20.2, 25.0):
        k.cyl(-0.15, y, 2.35, y + 0.9, "trim", axis="y", depth=d + 0.9, verts=24, bevel=0.15, name="rail_clamp")

    # the heat sink: stacked fins on a dark core
    k.box(11.6, 7.8, 13.6, 23.4, 4.4, "navy", 0.3, name="sink_core")
    for i in range(8):
        y = 8.1 + i * 1.95
        k.box(11.8, y, 15.4, y + 0.85, 3.8, "aqua_light" if i % 2 == 0 else "aqua", 0.25, name="fin")
    k.tube([(13.2, 7.6, 1.2), (14.6, 6.4, 1.0), (14.2, 4.8, 0.6)], 0.32, "steel_dark", name="sink_pipe")

    # under the windows: the feed port, the catch plate, the collar
    recess(k, body, 2.6, 21.8, 5.6, 26.0, f, 0.8)
    for y in (22.4, 23.6, 24.8):
        k.box(2.8, y, 5.4, y + 0.6, 0.5, "steel_dark", 0.1, z=f - 0.5, name="port_bar")
    k.box(7.6, 21.8, 10.4, 26.2, 0.6, "navy", 0.2, z=f + 0.15, name="catch_plate")
    k.screw(9.0, 22.6, f + 0.45, 0.3, "trim")
    k.box(8.0, 24.2, 10.0, 25.6, 0.5, "aqua_dark", 0.1, z=f + 0.45, name="catch_button")
    k.groove(1.8, 21.4, 12.0, 21.6, f, "aqua_dark", name="seam")
    k.box(3.6, 26.6, 9.8, 28.2, d + 0.6, "white", 0.4, name="collar")
    k.groove(3.6, 27.35, 9.8, 27.45, (d + 0.6) / 2, "steel_dark", name="collar_seam")

    # the stock, with its steel spine
    stock = k.shape([(3.8, 27.6), (10.4, 27.6), (10.4, 40.0), (9.2, 42.6), (3.8, 42.6)], d - 0.6, "aqua", 1.0,
                    name="stock")
    sz = (d - 0.6) / 2
    k.box(7.5, 27.8, 8.7, 41.0, 0.5, "trim", 0.15, z=sz + 0.05, name="spine")
    for y in (30.0, 34.0, 38.0):
        k.screw(8.1, y, sz + 0.3, 0.26, "steel_dark")
    k.box(8.8, 36.8, 9.6, 40.6, 0.3, "aqua_light", 0.1, z=sz + 0.02, name="stock_shine")
    k.groove(4.0, 33.0, 7.5, 33.15, sz, "aqua_dark", name="stock_seam")

    # the power cell ahead of the stock: a brown sleeve, its window on a glowing core
    k.cyl(1.2, 28.4, 4.8, 38.8, "cellcase", axis="y", depth=4.8, verts=24, name="cell")
    glow_rod(k, "cellcore", 1.8, 30.4, 4.2, 37.6, (180, 170, 20), (255, 245, 60), 1.4, 1.0, depth=5.2)
    for y in (28.2, 30.0, 37.4, 38.4):
        k.cyl(1.0, y, 5.0, y + 0.6, "trim", axis="y", depth=5.0, verts=24, bevel=0.1, name="cell_band")
    for y in (32.2, 34.0, 35.8):
        k.torus(3.0, y, 1.24, 0.15, "trim", axis="y", verts=24, tube_verts=6, squash=2.15, name="cell_ring")

    # the pistol grip, finger ribs down it
    k.shape([(10.0, 29.6), (13.0, 30.6), (16.0, 32.2), (16.2, 38.6), (13.4, 38.4), (10.0, 36.6)], 4.0, "grip_blue", 0.9,
            name="grip")
    k.tube([(3.0, 28.4, 1.6), (3.6, 27.2, 2.6), (5.0, 26.2, 3.2)], 0.3, "rubber", name="cell_lead")
    for x in (11.0, 12.8, 14.6):
        k.cyl(x, 31.0 + (x - 11.0) * 0.5, x + 1.2, 37.6, "aqua", axis="y", depth=5.4, verts=12, bevel=0.1, name="grip_rib")
    k.box(13.6, 38.0, 16.4, 39.0, 3.4, "navy", 0.3, name="grip_cap")

    # the butt and its pad
    k.shape([(1.8, 38.2), (8.4, 38.2), (8.4, 42.0), (6.4, 45.0), (1.8, 45.0)], d - 0.8, "aqua", 1.0, name="butt")
    k.box(2.6, 39.4, 3.6, 43.6, 0.3, "aqua_light", 0.1, z=(d - 0.8) / 2 + 0.02, name="butt_shine")
    k.shape([(1.6, 44.6), (6.6, 44.6), (5.2, 46.4), (1.6, 46.4)], d - 1.4, "rubber", 0.5, name="butt_pad")
    for y in (45.1, 45.8):
        k.groove(1.8, y, 5.6, y + 0.12, (d - 1.4) / 2, "black", name="pad_line")
