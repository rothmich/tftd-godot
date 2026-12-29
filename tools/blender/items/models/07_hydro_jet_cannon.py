"""Hydro-Jet Cannon: a big light blue water drum standing upright in the top half: a glassy aqua cylinder held between a
gold top cap and a gold foot, girded by two more flanged gold rings, four slim steel tie rods running down its front
between the bolted flanges, and a stubby nozzle with a flared mouth and a small valve on its top right. Below it a
steel-blue pump housing with panel seams, screws and a vent grille on its right, two white cooling fins with gold
edges and fins of their own sticking out to the left from dark sockets, and a slanted grip out to the right, wrapped
in gold ribs, with a trigger and guard under it. At the front a yellow-framed panel: a column of red lamps in rimmed
sockets down its left, a glass gauge tube of red fluid and a smaller one with a green float beside it; under it all a
pale steel pressure tank with welded bands, a valve and a hose up into the housing."""

import math

DX = 15.2  # the drum's axis
DR = 6.6   # its radius
SQ = 0.75  # how flat it is toward the viewer


def ring(k, y0, y1, r, mat, name):
    """A gold flange round the drum: a flat band with rounded lips."""
    k.lathe([(y0, r - 0.2), (y0, r), (y0 + 0.15, r + 0.25), (y1 - 0.15, r + 0.25), (y1, r), (y1, r - 0.2)], DX, mat,
            verts=48, squash=SQ, name=name)


def build(k, *, original_bolts=False):
    blue = k.material("housing_blue", (70, 104, 160), 0.55, 0.35)
    blue_dark = k.material("housing_dark", (34, 52, 96), 0.6, 0.4)
    pale = k.material("tank_pale", (176, 204, 222), 0.75, 0.25)
    fin = k.material("fin_white", (236, 236, 246), 0.05, 0.3)
    water = k.material("drum_water", (120, 224, 255), 0.1, 0.15, 0.12)
    gold = k.material("hj_gold", (255, 206, 40), 0.85, 0.25)
    gold_d = k.material("hj_gold_dark", (190, 130, 16), 0.85, 0.35)

    # --- the drum ------------------------------------------------------------------------------------------------
    k.lathe([(3.6, DR - 0.4), (3.8, DR), (22.6, DR), (22.8, DR - 0.4)], DX, water, verts=48, squash=SQ, name="drum")
    # a bright glint down its left front and a darker band on its right, as on a glass of water
    deep = k.material("drum_deep", (20, 90, 200), 0.1, 0.2)
    for a, r, m in ((-34, 0.8, "aqua_light"), (-24, 0.3, "white"), (60, 0.9, "aqua_dark"), (74, 1.0, deep)):
        t = math.radians(a)
        x, z = DX + (DR - 0.62 * r) * math.sin(t), (DR - 0.62 * r) * math.cos(t) * SQ
        for y0, y1 in ((5.3, 7.3), (9.1, 15.3), (17.2, 21.1)):
            k.tube([(x, y0, z), (x, y1, z)], r, m, name="glint")
    # cap and foot
    ring(k, 3.2, 5.0, DR, gold, "cap")
    k.lathe([(2.4, 0.0), (2.5, 2.4), (2.8, 4.6), (3.3, DR - 0.2)], DX, gold, verts=48, squash=SQ, name="lid")
    k.lathe([(1.9, 0.0), (2.0, 1.5), (2.5, 1.7)], DX - 0.5, "steel", verts=32, squash=SQ, name="lid_boss")
    ring(k, 21.4, 23.6, DR + 0.1, gold, "foot")
    ring(k, 7.6, 8.8, DR, gold, "band")
    ring(k, 15.6, 16.9, DR, gold, "band")
    # bolts round the flanges, on the front half
    for y in (4.1, 8.2, 16.25, 22.5):
        # Keep the heads on the camera-facing arc so they remain visible as
        # fasteners seated into the flange instead of reading as loose beads.
        angles = (-60, -25, 10, 45) if original_bolts else (-40, -15, 10, 35)
        for a in angles:
            t = math.radians(a)
            x = DX + (DR + 0.25) * math.sin(t)
            z = (DR + 0.25) * math.cos(t) * SQ
            k.sphere(x, y, 0.32, "steel", z=z, squash=0.7, name="bolt", rings=8)
    # tie rods down the front, flange to flange
    for a in (-42, 28):
        t = math.radians(a)
        x = DX + (DR + 0.45) * math.sin(t)
        z = (DR + 0.45) * math.cos(t) * SQ
        k.tube([(x, 4.6, z), (x, 22.0, z)], 0.18, "steel", name="tie_rod")
    # a level mark scale on the glass
    for y in (10.0, 11.4, 12.8, 14.2):
        k.box(DX + 2.6, y, DX + 3.8, y + 0.25, 0.15, "navy", 0.0, z=(DR * SQ) - 0.35, name="level_mark")
    # the nozzle and its valve
    k.cyl(18.8, 1.2, 21.0, 3.2, "steel", axis="y", depth=2.2, z=0.6, verts=20, bevel=0.1, name="nozzle")
    k.lathe([(0.2, 1.4), (0.5, 1.25), (1.4, 0.9)], 19.9, "aqua_light", verts=24, z=0.6, name="mouth")
    k.torus(19.9, 0.25, 1.3, 0.15, "steel", axis="y", z=0.6, name="mouth_rim")
    k.torus(19.9, 2.2, 1.2, 0.18, gold, axis="y", z=0.6, name="nozzle_ring")
    k.tube([(18.8, 2.2, 0.9), (17.8, 2.2, 1.9)], 0.22, "steel_dark", name="valve_stem")
    k.torus(17.6, 2.2, 0.6, 0.15, "red", axis="z", z=2.1, name="valve_wheel")

    # --- the housing ----------------------------------------------------------------------------------------------
    k.box(9.0, 22.8, 23.6, 33.2, 8.0, blue, 1.0, name="housing")
    k.box(16.6, 23.4, 23.0, 32.4, 1.0, blue_dark, 0.3, z=3.7, name="side_plate")
    for y in range(0, 5):
        k.box(17.4, 24.4 + y * 1.55, 22.0, 25.2 + y * 1.55, 0.6, "black", 0.15, z=4.1, name="vent")
    for x, y in ((17.0, 23.9), (22.5, 23.9), (17.0, 31.9), (22.5, 31.9)):
        k.screw(x, y, 4.2, 0.3, "steel")
    k.groove(9.2, 27.6, 16.4, 27.75, 4.0, name="seam")
    k.groove(16.3, 23.0, 16.45, 32.8, 4.0, name="seam")
    # cooling fins out to the left, from sockets in the housing
    for y in (24.2, 28.2):
        k.cyl(12.2, y + 0.2, 15.0, y + 2.4, "black", axis="z", depth=1.0, z=4.0, verts=16, bevel=0.1, name="fin_socket")
        k.torus(13.6, y + 1.3, 1.25, 0.2, "steel", axis="z", z=4.3, name="socket_rim")
        k.shape([(5.4, y + 0.3), (6.2, y - 0.3), (14.0, y - 0.3), (14.0, y + 2.6), (6.2, y + 2.6), (5.4, y + 2.0)],
                5.4, fin, 0.5, z=1.8, name="fin")
        k.box(5.6, y - 0.55, 14.0, y + 0.1, 5.7, gold, 0.25, z=1.8, name="fin_edge")
        for x in (7.0, 8.4, 9.8, 11.2):
            k.box(x, y + 0.5, x + 0.35, y + 2.3, 5.5, "steel_dark", 0.1, z=1.8, name="fin_slot")
        k.box(16.8, y - 0.4, 23.2, y + 0.4, 0.5, gold_d, 0.15, z=4.25, name="band")

    # --- the grip -------------------------------------------------------------------------------------------------
    k.shape([(19, 31.4), (24.6, 31.6), (27.8, 33.0), (27.8, 37.4), (26.0, 38.6), (22.4, 38.2), (19.6, 36.2)], 4.4,
            blue, 0.9, z=-0.6, name="grip")
    for x in (21.6, 23.6, 25.6):
        k.tube([(x - 0.2, 32.4, 1.65), (x, 34.6, 1.85), (x + 0.2, 37.2, 1.65)], 0.38, gold, name="grip_rib")
    k.screw(25.0, 32.6, 1.6, 0.28, "steel")
    k.tube([(19.6, 33.8, 0.4), (20.2, 35.8, 0.4), (21.6, 36.6, 0.4)], 0.28, "steel_dark", name="trigger")
    k.tube([(19.2, 33.0, 0.4), (18.9, 36.0, 0.4), (20.4, 37.8, 0.4), (22.6, 38.0, 0.4)], 0.22, "steel", name="guard")

    # --- the panel ------------------------------------------------------------------------------------------------
    k.box(8.4, 32.0, 19.6, 41.6, 7.0, blue, 0.6, name="panel_back")
    f = 3.5
    k.box(8.2, 32.2, 11.8, 43.2, 0.7, "glow_yellow", 0.2, z=f, name="light_frame")
    k.box(8.2, 32.2, 8.9, 43.2, 0.8, "white", 0.1, z=f + 0.05, name="frame_shine")
    for y in (34.0, 36.0, 38.0, 40.0, 42.0):
        k.cyl(9.4, y - 0.9, 11.4, y + 0.9, "black", axis="z", depth=0.4, z=f + 0.4, verts=16, bevel=0.05, name="lamp_socket")
        k.sphere(10.4, y, 0.72, "glow_red", z=f + 0.6, squash=0.6, name="lamp")
    # the gauges: glass tubes of fluid in yellow and gold frames
    k.box(13.6, 32.4, 16.4, 40.6, 0.8, "glow_yellow", 0.25, z=f, name="gauge")
    k.box(14.3, 33.0, 15.7, 40.0, 0.6, "black", 0.1, z=f + 0.3, name="gauge_well")
    k.cyl(14.4, 34.6, 15.6, 38.8, "glow_red", axis="y", depth=1.0, z=f + 0.6, verts=16, bevel=0.1, name="gauge_red")
    k.cyl(14.4, 33.2, 15.6, 34.6, "glass", axis="y", depth=1.0, z=f + 0.6, verts=16, bevel=0.1, name="gauge_glass")
    for y in (33.4, 39.6):
        k.screw(15.0, y, f + 0.4, 0.25, "steel")
    k.box(16.9, 32.4, 18.9, 40.6, 0.8, gold, 0.25, z=f, name="gauge2")
    k.box(17.4, 33.4, 18.4, 39.6, 0.6, "black", 0.1, z=f + 0.3, name="gauge2_well")
    k.sphere(17.9, 36.4, 0.6, "glow_green", z=f + 0.55, squash=0.7, name="gauge_green")
    for y in (34.0, 35.0, 37.8, 38.8):
        k.box(17.3, y, 17.7, y + 0.12, 0.1, "white", 0.0, z=f + 0.7, name="tick")

    # --- the tank -------------------------------------------------------------------------------------------------
    k.lathe([(40.2, 4.4), (40.8, 5.1), (41.6, 5.3), (46.0, 5.3), (46.8, 4.9)], 14.1, pale, verts=40, squash=0.8, name="tank")
    for y in (42.4, 44.8):
        k.torus(14.1, y, 5.32, 0.16, "steel", axis="y", squash=0.8, name="weld_band")
    k.lathe([(46.4, 3.9), (47.0, 4.0), (47.6, 3.8)], 14.1, "steel", verts=40, squash=0.8, name="tank_foot")
    k.cyl(16.6, 42.8, 18.0, 44.2, "steel_dark", axis="z", depth=0.6, z=4.3, verts=16, name="valve")
    k.torus(17.3, 43.5, 0.7, 0.14, "red", axis="z", z=4.6, name="valve_wheel")
    k.tube([(18.8, 41.6, 1.2), (20.6, 40.4, 1.4), (20.8, 37.0, 1.2), (19.6, 33.6, 1.0)], 0.4, "gunmetal", name="hose")
