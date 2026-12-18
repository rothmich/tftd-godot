"""Gas Cannon: a long polished gold barrel standing the full height of the frame on its left half, a crowned muzzle with
two bolted steel-blue bands under it and shallow flutes down its length; a second, slimmer gold gas line along its
right side, held to it by steel clamps. On its left a gold carrying handle bent out from the barrel in a C, wrapped in
grip tape, and three pale cyan clamp blocks with screws and small sight windows. On its right, halfway down, a
steel-blue breech with stacked olive cooling fins, carrying a ribbed glassy cyan gas canister in steel clamp rings, a
glowing cyan dome valve on its top and a small dial gauge; below it a ribbed pistol grip with a trigger and guard,
a red and a green lamp in steel bezels by the trigger, and an olive butt plate under the barrel's foot."""

BX = 10.1  # the barrel's axis


def build(k):
    blue = k.material("housing_blue", (70, 104, 160), 0.55, 0.35)
    blue_d = k.material("housing_dark", (34, 52, 96), 0.6, 0.4)
    olive = k.material("olive", (156, 146, 64), 0.7, 0.35)
    gold = k.material("barrel_gold", (255, 226, 44), 0.15, 0.16, 0.12)
    gold_l = k.material("line_gold", (255, 236, 90), 0.5, 0.2, 0.25)
    gold_d = k.material("barrel_gold_dark", (196, 150, 20), 0.85, 0.35)
    can = k.material("canister", (96, 200, 244), 0.1, 0.12, 0.15)
    cyan = k.material("fitting_cyan", (130, 220, 246), 0.3, 0.25)

    # --- the barrel -----------------------------------------------------------------------------------------------
    k.lathe([(0.8, 2.2), (0.9, 2.9), (1.3, 3.1), (2.4, 3.1), (2.7, 2.95), (44.6, 2.95), (45.0, 2.6)], BX, gold,
            verts=40, name="barrel")
    k.cyl(BX - 1.3, 0.6, BX + 1.3, 1.0, "black", axis="y", verts=24, bevel=0.0, name="bore")
    k.torus(BX, 2.5, 3.0, 0.14, gold_d, axis="y", name="crown")
    for y0, y1 in ((3.4, 5.0), (7.4, 9.0)):
        k.lathe([(y0, 3.0), (y0, 3.25), (y0 + 0.2, 3.4), (y1 - 0.2, 3.4), (y1, 3.25), (y1, 3.0)], BX, blue, verts=40,
                name="band")
        for x in (BX - 1.8, BX + 0.4):
            k.screw(x + 0.6, (y0 + y1) / 2, 2.85 if x < BX else 3.25, 0.3, "steel")
    # flutes down the barrel (dark grooves on the surface)
    for dx in (-1.9, -0.7, 0.5):
        z = (2.95 ** 2 - dx ** 2) ** 0.5
        k.tube([(BX + dx, 10.6, z - 0.05), (BX + dx, 17.4, z - 0.05)], 0.16, gold_d, name="flute")
        k.tube([(BX + dx, 35.6, z - 0.05), (BX + dx, 38.0, z - 0.05)], 0.16, gold_d, name="flute")
    # the gas line along its right, clamped to it
    k.lathe([(12.4, 0.0), (12.4, 1.2), (12.6, 1.4), (44.2, 1.4)], 14.0, gold_l, verts=24, z=1.2, name="gas_line")
    k.lathe([(11.4, 0.0), (11.4, 1.3), (11.6, 1.6), (12.8, 1.6), (13.0, 1.3)], 14.0, "steel", verts=24, z=1.2, name="union")
    k.tube([(14.0, 11.6, 1.2), (13.6, 10.4, 1.4), (12.4, 10.2, 2.0)], 0.6, "steel", name="elbow")
    for y in (16.0, 22.0, 42.0):
        k.torus(14.0, y, 1.45, 0.3, "steel", axis="y", z=1.2, verts=24, tube_verts=8, name="clamp")
        k.box(12.4, y - 0.3, 13.4, y + 0.3, 1.0, "steel", 0.1, z=2.6, name="clamp_strap")
        k.screw(14.0, y, 2.6, 0.24, "steel_dark")

    # --- left fittings: carrying handle and clamp blocks -----------------------------------------------------------
    k.tube([(BX - 2.6, 20.6, 0.6), (5.6, 21.0, 0.8), (5.0, 23.0, 1.0), (5.0, 27.4, 1.0), (5.6, 29.2, 0.8),
            (BX - 2.6, 29.6, 0.6)], 0.75, gold, name="handle")
    for y in (23.4, 24.4, 25.4, 26.4):
        k.torus(5.0, y, 0.8, 0.12, olive, axis="y", z=1.0, verts=16, tube_verts=6, name="wrap")
    for y0, y1 in ((18.8, 22.6), (30.6, 34.0), (38.6, 42.2)):
        k.box(6.8, y0, 10.4, y1, 7.0, cyan, 0.6, name="fitting")
        k.box(7.4, y0 + 0.7, 9.6, y1 - 0.7, 0.4, blue_d, 0.1, z=3.55, name="fitting_window")
        k.box(7.6, y0 + 0.9, 8.4, y1 - 0.9, 0.5, "aqua_light", 0.1, z=3.6, name="window_glint")
        k.screw(9.9, y0 + 0.6, 3.5, 0.24, "steel")
        k.screw(9.9, y1 - 0.6, 3.5, 0.24, "steel")

    # --- the breech and gas canister ------------------------------------------------------------------------------
    k.box(14.6, 17.4, 24.6, 36.4, 6.0, blue, 1.0, z=-0.4, name="breech")
    for i in range(8):
        y = 18.9 + i * 2.0
        k.box(15.0, y, 21.0, y + 0.9, 7.0, olive, 0.3, z=-0.4, name="cooling_fin")
    k.groove(14.8, 34.6, 24.4, 34.75, 2.6, name="seam")
    k.screw(15.6, 35.5, 2.6, 0.3, "steel")
    k.screw(23.6, 35.5, 2.6, 0.3, "steel")
    # the canister: a glassy ribbed cylinder in clamp rings
    CX, R = 23.1, 3.2
    k.lathe([(17.2, R - 0.5), (17.6, R), (30.4, R), (30.8, R - 0.5)], CX, can, verts=40, z=0.4, name="canister")
    for y in (19.6, 21.2, 22.8, 24.4, 26.0, 27.6):
        k.torus(CX, y, R, 0.22, "aqua_light", axis="y", z=0.4, verts=40, tube_verts=8, name="rib")
    for y in (18.2, 29.4):
        k.lathe([(y - 0.5, R + 0.05), (y - 0.4, R + 0.3), (y + 0.4, R + 0.3), (y + 0.5, R + 0.05)], CX, "steel", verts=40,
                z=0.4, name="clamp_ring")
    k.cyl(CX - 3.7, 30.4, CX + 3.7, 32.2, blue, axis="y", depth=7.0, verts=40, z=0.4, name="canister_foot")
    # the dome valve on its top
    k.lathe([(16.6, 2.1), (17.2, 2.4), (17.4, 2.4)], CX - 0.5, "steel", verts=32, z=0.4, name="dome_collar")
    k.lathe([(12.2, 0.0), (12.4, 0.8), (13.0, 1.4), (14.2, 1.8), (16.6, 1.9)], CX - 0.5, "glow_blue", verts=32, z=0.4,
            name="dome")
    k.sphere(CX - 1.1, 13.6, 0.35, "white", z=1.4, name="dome_glint")
    # a dial gauge on the breech
    k.cyl(15.6, 31.2, 18.4, 34.0, "steel", axis="z", depth=0.6, z=2.7, verts=24, bevel=0.1, name="dial")
    k.cyl(16.0, 31.6, 18.0, 33.6, "white", axis="z", depth=0.2, z=3.0, verts=24, bevel=0.0, name="dial_face")
    k.box(16.9, 32.0, 17.1, 32.7, 0.1, "red", 0.0, z=3.15, name="needle")
    k.tube([(18.4, 32.4, 2.6), (19.6, 32.2, 3.2), (20.6, 31.0, 3.4)], 0.22, "steel_dark", name="gauge_line")

    # --- the grip -------------------------------------------------------------------------------------------------
    k.shape([(15, 36), (24.6, 36), (25.6, 38), (25.6, 45), (23.8, 46.4), (17.2, 46.4), (15, 44)], 4.6, blue, 0.9,
            name="grip")
    for x in (18.2, 20.4, 22.6, 24.4):
        k.tube([(x, 39.6, 2.25), (x + 0.1, 42.6, 2.45), (x, 45.6, 2.25)], 0.38, olive, name="grip_rib")
    k.box(15.4, 36.6, 25.0, 38.4, 0.4, blue_d, 0.1, z=2.3, name="grip_plate")
    k.screw(16.4, 37.5, 2.5, 0.28, "steel")
    k.screw(24.0, 37.5, 2.5, 0.28, "steel")
    k.tube([(16.6, 39.0, 2.0), (17.0, 41.2, 2.3), (16.2, 42.6, 2.3)], 0.3, "steel_dark", name="trigger")
    # lamps by the trigger
    k.cyl(11.7, 40.0, 14.1, 44.2, "steel", axis="z", depth=0.5, z=2.8, verts=20, bevel=0.1, name="bezel")
    k.cyl(12.1, 40.4, 13.7, 43.8, "glow_red", axis="z", depth=0.6, z=3.0, verts=20, bevel=0.15, name="light_red")
    for y, m in ((41.3, "glow_green"), (43.1, "navy")):
        k.torus(15.2, y, 0.62, 0.14, "steel", axis="z", z=2.75, verts=20, tube_verts=6, name="bezel")
        k.sphere(15.2, y, 0.55, m, z=2.6, squash=0.6, name="lamp")
    # the butt plate
    k.lathe([(44.2, 3.3), (44.6, 3.6), (46.8, 3.6), (47.2, 3.2)], 13.4, olive, verts=40, squash=0.75, name="butt")
    k.groove(9.8, 45.6, 17.0, 45.7, 2.75, name="butt_seam")
