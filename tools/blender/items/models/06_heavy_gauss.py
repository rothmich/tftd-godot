"""Heavy Gauss: the big gun of the Gauss family, light blue moulding. A broad steel top plate with a dark muzzle slot
and cooling cuts, a pale rounded edge down its left; on the housing's face a steel trim frame round three deep
accelerator windows, each holding a heat-glowing coil (orange at the top to brown below) with a chrome reflector
strip; a finned heat sink of stacked plates on a dark core down its right side, fed by a pipe. Under the windows a
dark feed port with grille bars and a white collar. At the left a carrying tube runs down into a big ribbed
fore-grip drum with steel end caps and a white foot. In the middle a twin-window power cell (two glowing yellow
cores in a brown sleeve, a steel spine between them), a navy grip block and a ribbed dark blue pistol grip reaching
out right, and a tapered butt with a rubber pad. Seams and screws throughout."""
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
    d = 7.0
    f = d / 2

    # the housing
    housing = k.box(8.0, 3.4, 23.6, 24.0, d, "aqua", 1.5, name="housing")
    top = k.box(8.4, 2.8, 23.2, 7.6, d + 0.5, "trim", 0.7, name="top")
    recess(k, top, 10.2, 2.0, 21.4, 3.4, 0.0, 1.4)
    for x in (11.2, 13.8, 16.4, 19.0):
        recess(k, top, x, 4.0, x + 1.5, 6.4, (d + 0.5) / 2, 0.5)
    k.box(10.2, 2.6, 21.4, 3.1, 1.2, "black", 0.0, name="bore")
    k.groove(8.6, 7.3, 23.0, 7.55, (d + 0.5) / 2, "steel_dark", name="top_seam")
    k.cyl(7.4, 3.6, 9.8, 22.0, "aqua_light", axis="y", depth=d + 0.4, verts=24, name="edge")
    k.box(7.9, 4.0, 8.6, 21.4, 0.3, "white", 0.1, z=(d + 0.4) / 2 + 0.02, name="edge_shine")
    k.box(10.0, 7.6, 22.4, 8.6, d + 0.4, "aqua_dark", 0.3, name="band")
    for x0 in (11.4, 15.4, 19.4):
        recess(k, housing, x0, 9.2, x0 + 2.6, 21.0, f, 1.2)
    tz = f + 0.1
    for x0, x1 in ((10.6, 11.4), (14.0, 15.4), (18.0, 19.4), (22.0, 22.7)):
        k.box(x0, 8.6, x1, 21.8, 0.4, "trim", 0.15, z=tz, name="trim_v")
    k.box(10.6, 21.0, 22.7, 21.8, 0.4, "trim", 0.15, z=tz, name="trim_h")
    for x in (11.0, 22.35):
        for y in (9.2, 21.4):
            k.screw(x, y, tz + 0.15, 0.28, "steel_dark")
    for x0 in (11.4, 15.4, 19.4):
        k.box(x0, 9.2, x0 + 2.6, 21.0, 0.4, "black", 0.0, z=f - 1.1, name="window_back")
        glow_rod(k, "coil", x0 + 0.25, 9.4, x0 + 1.65, 20.8, (245, 140, 10), (60, 22, 8), 1.3, 0.6, depth=1.4, z=f - 0.5)
        for y in (10.4, 13.8, 17.2, 20.2):
            k.torus(x0 + 0.95, y, 0.72, 0.1, "trim", axis="y", z=f - 0.5, verts=16, tube_verts=6, name="winding")
        k.box(x0 + 1.85, 9.4, x0 + 2.5, 20.8, 0.8, "white", 0.2, z=f - 0.5, name="reflector")
    # the heat sink
    k.box(22.4, 7.8, 24.4, 22.6, d - 1.8, "navy", 0.3, name="sink_core")
    for i in range(8):
        y = 8.2 + i * 1.85
        k.box(22.6, y, 26.2, y + 0.8, d - 2.4, "aqua_light" if i % 2 == 0 else "aqua", 0.25, name="fin")
    k.tube([(24.0, 7.6, 1.6), (25.2, 6.4, 1.4), (24.6, 4.6, 1.0)], 0.38, "steel_dark", name="sink_pipe")
    # the lower band, feed port and collar
    lower = k.box(9.4, 21.9, 25.6, 25.6, d + 0.3, "aqua", 0.8, name="lower_band")
    lz = (d + 0.3) / 2
    recess(k, lower, 10.8, 22.4, 13.4, 25.2, lz, 0.8)
    for y in (22.8, 23.8, 24.8):
        k.box(11.0, y, 13.2, y + 0.5, 0.5, "steel_dark", 0.1, z=lz - 0.5, name="port_bar")
    k.box(16.4, 22.4, 24.8, 23.4, 0.3, "aqua_dark", 0.1, z=lz, name="band_shade")
    k.box(14.2, 22.4, 15.8, 25.0, 0.4, "navy", 0.15, z=lz + 0.05, name="latch")
    for x in (18.0, 21.0, 24.0):
        k.screw(x, 24.4, lz, 0.26, "trim")
    k.box(9.4, 25.4, 15.2, 26.8, d - 0.2, "white", 0.4, name="collar")

    # the carrying tube and fore-grip drum at the left
    k.cyl(4.8, 19.4, 10.0, 29.0, "aqua", axis="y", depth=5.0, verts=28, name="tube")
    for y in (21.6, 26.4):
        k.torus(7.4, y, 2.6, 0.22, "trim", axis="y", verts=28, tube_verts=8, squash=0.96, name="tube_ring")
    k.box(5.8, 18.6, 9.0, 19.8, 3.4, "trim", 0.3, name="tube_cap")
    k.cyl(4.4, 28.2, 11.0, 29.8, "white", axis="y", depth=5.4, verts=28, name="drum_collar")
    k.cyl(1.8, 29.4, 10.2, 41.0, "aqua", axis="y", depth=7.4, verts=32, name="drum")
    for y in (31.0, 33.8, 36.6, 39.2):
        k.torus(6.0, y, 4.2, 0.28, "aqua_light", axis="y", verts=32, tube_verts=8, squash=0.88, name="drum_rib")
    k.cyl(2.4, 40.6, 9.6, 41.8, "trim", axis="y", depth=6.6, verts=32, name="drum_cap")
    k.box(5.0, 41.4, 10.6, 42.6, 3.6, "white", 0.4, name="drum_foot")

    # the body, power cell and butt
    body = k.box(9.6, 24.6, 17.8, 41.0, d - 1.4, "aqua", 1.1, name="body")
    bz = (d - 1.4) / 2
    recess(k, body, 10.6, 28.6, 16.6, 40.0, bz, 1.6)
    k.box(10.6, 28.6, 16.6, 40.0, 0.4, "cellcase", 0.1, z=bz - 1.5, name="cell_back")
    for x in (10.9, 13.9):
        k.cyl(x, 29.4, x + 2.4, 39.6, "cellcase", axis="y", depth=2.4, z=bz - 1.2, verts=20, name="cell_sleeve")
        glow_rod(k, "cellcore", x + 0.35, 30.0, x + 2.05, 39.0, (130, 140, 20), (255, 245, 60), 1.3, 1.0, depth=1.9, z=bz - 0.7)
        for y in (31.6, 34.6, 37.6):
            k.torus(x + 1.2, y, 0.9, 0.12, "trim", axis="y", z=bz - 0.7, verts=16, tube_verts=6, name="cell_ring")
    k.box(12.6, 26.6, 14.0, 41.2, 0.6, "trim", 0.15, z=bz + 0.3, name="spine")
    for y in (27.6, 33.0, 39.0):
        k.screw(13.3, y, bz + 0.6, 0.28, "steel_dark")
    k.shape([(10.0, 40.4), (16.8, 40.4), (16.8, 42.8), (14.6, 46.4), (11.4, 46.4), (10.0, 43.0)], d - 2.4, "aqua", 1.0,
            name="butt")
    k.box(11.2, 41.4, 12.2, 45.2, 0.3, "aqua_light", 0.1, z=(d - 2.4) / 2 + 0.02, name="butt_shine")
    k.shape([(11.2, 46.0), (14.8, 46.0), (14.2, 47.4), (11.6, 47.4)], d - 3.2, "rubber", 0.4, name="butt_pad")

    # the grip
    k.box(15.6, 25.0, 20.8, 28.8, 4.6, "navy", 0.5, name="grip_root")
    k.screw(19.6, 26.0, 2.45, 0.3, "trim")
    k.shape([(16.0, 28.0), (20.4, 28.0), (22.4, 29.6), (24.4, 30.6), (24.4, 38.4), (22.0, 38.4), (16.0, 35.0)], 4.4,
            "grip_blue", 0.9, name="grip")
    for x in (17.4, 19.6, 21.8):
        k.cyl(x, 28.8 + (x - 17.4) * 0.3, x + 1.3, 37.6 - max(0.0, 19.6 - x) * 0.8, "aqua", axis="y", depth=5.4, verts=12,
              bevel=0.1, name="grip_rib")
    k.box(21.6, 37.8, 24.6, 38.8, 3.8, "navy", 0.3, name="grip_cap")
