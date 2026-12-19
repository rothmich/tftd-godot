"""Gauss Defences: an electromagnetic gun battery. Inside, the power it needs: a bank of nine big capacitors with
copper coils and glowing blue insulators on a hazard-kerbed plinth (north-west), a transformer with cooling fins and
switchgear cabinets (south-west), the slug magazine and an autoloader trunk that feeds the gun through the ceiling
(north-east), heavy cables on trays overhead, the fire-control desk (south-east), and in the middle the gun's
power trunk, wound with glowing field coils, rising into the turret's training gear. On the roof, as the game's
picture has it: a cross-shaped mount with a turret and two long rail barrels ringed with coils."""
import importlib.util, math, os

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("base_kit_for_Gauss_Defences", os.path.join(_here, "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)
_spec = importlib.util.spec_from_file_location("defence_for_Gauss_Defences", os.path.join(_here, "_defence.py"))
df = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(df)


def capacitor(k, x, y, h=1.55, r=0.26):
    """A big capacitor can: a navy body, copper coil bands, a glowing blue insulator stack on top, a terminal."""
    k.turned(x, y, [(0.0, r), (h, r), (h + 0.04, r * 0.85), (h + 0.04, 0.0)], "navy", 18, "cap_body")
    for i in range(4):
        z = 0.3 + i * 0.3
        k.column(x, y, r + 0.025, z, z + 0.12, "copper", 18, name="cap_coil")
    k.column(x, y, r + 0.03, h - 0.12, h - 0.06, "hazard", 18, name="cap_band")
    prof = []
    for i in range(3):
        z0 = h + 0.04 + i * 0.1
        prof += [(z0, 0.07), (z0 + 0.03, 0.12), (z0 + 0.07, 0.07)]
    prof += [(h + 0.34, 0.06), (h + 0.34, 0.0)]
    k.turned(x, y, prof, "glow_blue", 12, "insulator")
    k.column(x, y, 0.03, h + 0.34, h + 0.42, "copper", 8, name="terminal")


def capacitor_bank(k):
    """Nine capacitors on a plinth in the north-west, busbars between them, a hazard kerb and a rail round it."""
    x0, y0, x1, y1 = -3.5, 1.25, -1.25, 3.5
    k.box(x0, y0, 0.0, x1, y1, 0.16, "hull_dark", 0.02, "plinth")
    k.box(x0 - 0.02, y0 - 0.02, 0.04, x1 + 0.02, y1 + 0.02, 0.13, "hazard", 0.0, "plinth_kerb")
    h0 = 0.16
    xs = [x0 + 0.42 + i * 0.7 for i in range(3)]
    ys = [y0 + 0.42 + i * 0.7 for i in range(3)]
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            with k.at(x, y, 0.0, h0):
                capacitor(k, 0, 0)
    zt = h0 + 1.55 + 0.42
    for y in ys:
        k.box(xs[0] - 0.05, y - 0.03, zt - 0.02, xs[-1] + 0.05, y + 0.03, zt + 0.03, "copper", 0.0, "busbar")
    k.box(xs[-1] - 0.03, ys[0] - 0.05, zt + 0.03, xs[-1] + 0.03, ys[-1] + 0.05, zt + 0.08, "copper", 0.0, "busbar")
    # the main feed up into the cable tray
    k.cyl((xs[-1], ys[1], zt + 0.08), (xs[-1], ys[1], 2.45), 0.05, "black", 8, "feed_cable")
    # a rail on the two open sides with a gap to step in
    kb.railing(k, [(x1 + 0.25, y0 + 1.0), (x1 + 0.25, y0 - 0.25), (x0 + 0.4, y0 - 0.25)], 1.0, "yellow")
    k.quad(((x0 + x1) / 2 + 0.4, y0 - 0.27, 0.6), 0.45, 0.3, 0.0, "hazard", 0.0, "danger_sign")


def transformer(k):
    """A transformer against a wall (+y): a tank with cooling fins, three bushings, a gauge."""
    k.box(-0.8, -0.45, 0.0, 0.8, 0.35, 1.3, "olive", 0.03, "trans_tank")
    for i in range(9):
        x = -0.72 + i * 0.18
        k.box(x - 0.03, -0.62, 0.15, x + 0.03, -0.45, 1.15, "olive", 0.0, "trans_fin")
    for i in range(3):
        x = -0.45 + i * 0.45
        k.turned(x, -0.05, [(1.3, 0.09), (1.36, 0.13), (1.42, 0.09), (1.48, 0.13), (1.54, 0.09), (1.6, 0.12), (1.66, 0.06), (1.72, 0.0)],
                 "white", 12, "bushing")
        k.pipe([(x, -0.05, 1.72), (x, -0.05, 2.0), (x, 0.3, 2.3)], 0.025, "copper", "lead")
    k.box(-0.8, -0.46, 1.0, -0.4, -0.45, 1.12, "hazard", 0.0, "trans_band")
    k.disc(0.5, -0.46, 1.05, 0.09, "white", "y", 14, 0.02, "trans_gauge")
    k.box(-0.85, -0.5, 0.0, 0.85, 0.4, 0.06, "hull_dark", 0.0, "trans_base")


def switch_cabinets(k, n=3):
    """A row of switchgear cabinets (+y the wall): doors, lamp rows, a meter, a big switch handle."""
    w = 0.6
    for i in range(n):
        x = -n * w / 2 + i * w + w / 2
        k.box(x - w / 2 + 0.01, -0.3, 0.0, x + w / 2 - 0.01, 0.3, 2.0, "hull_light", 0.01, "cabinet")
        k.box(x - w / 2 + 0.05, -0.31, 0.1, x + w / 2 - 0.05, -0.3, 1.9, "cream", 0.0, "cabinet_door")
        for j, m in enumerate(("glow_green", "glow_amber", "glow_red", "glow_green")):
            k.box(x - 0.2 + j * 0.11, -0.32, 1.7, x - 0.14 + j * 0.11, -0.31, 1.76, m, 0.0, "cab_lamp")
        k.quad((x, -0.315, 1.4), 0.36, 0.22, 0.0, "screen_graph", 0.0, "cab_meter")
        k.box(x + 0.15, -0.38, 0.95, x + 0.2, -0.31, 1.15, "red", 0.0, "switch_handle")
        for j in range(4):
            k.box(x - 0.2, -0.32, 0.3 + j * 0.08, x + 0.2, -0.31, 0.33 + j * 0.08, "black", 0.0, "cab_vent")


def autoloader(k):
    """The slug magazine and the feed trunk to the gun (built against the NE corner): a rack of slug drums, a
    conveyor rising into a square trunk through the ceiling, a hazard-striped guard."""
    # the trunk: a square column of plate from floor to ceiling, a hatch with a window
    tx, ty = 2.75, 2.75
    k.box(tx - 0.5, ty - 0.5, 0.0, tx + 0.5, ty + 0.5, 2.8, "hull", 0.02, "trunk")
    k.box(tx - 0.52, ty - 0.52, 0.0, tx + 0.52, ty + 0.52, 0.3, "hazard", 0.0, "trunk_band")
    with k.at(tx, ty, -45.0):
        k.box(-0.32, -0.53, 0.45, 0.32, -0.5, 1.9, "hull_dark", 0.0, "trunk_hatch")
        k.quad((0, -0.535, 1.45), 0.36, 0.5, 0.0, "glass_blue", 0.0, "trunk_window")
        k.box(-0.36, -0.56, 1.0, -0.3, -0.5, 1.3, "steel", 0.0, "hatch_handle")
    # a hand cart of slug drums waiting by the hatch
    with k.at(1.75, 2.25, -45.0):
        k.box(-0.35, -0.25, 0.12, 0.35, 0.25, 0.2, "yellow", 0.01, "cart_bed")
        for cx in (-0.25, 0.25):
            for cy in (-0.18, 0.18):
                k.column(cx, cy, 0.06, 0.0, 0.12, "rubber", 8, name="cart_wheel")
        for i in range(2):
            for j in range(2):
                x, y = -0.14 + i * 0.28, -0.11 + j * 0.22
                k.turned(x, y, [(0.2, 0.1), (0.5, 0.1), (0.5, 0.0)], "gunmetal", 12, "drum")
                k.column(x, y, 0.105, 0.4, 0.46, "copper", 12, name="drum_band")
        k.cyl((0.35, 0, 0.2), (0.6, 0, 0.9), 0.02, "steel", 6, "cart_handle")


def slug_rack(k, w=1.5):
    """A rack of gauss slug drums against a wall (+y): three shelves of copper-capped drums."""
    for x in (-w / 2, w / 2 - 0.05):
        k.box(x, -0.25, 0.0, x + 0.05, 0.25, 1.7, "hull_dark", 0.0, "rack_post")
    for i in range(3):
        z = 0.1 + i * 0.55
        k.box(-w / 2, -0.25, z, w / 2, 0.25, z + 0.04, "steel", 0.0, "rack_shelf")
        n = int((w - 0.1) / 0.26)
        for j in range(n):
            x = -w / 2 + 0.16 + j * 0.26
            k.turned(x, 0, [(z + 0.04, 0.11), (z + 0.34, 0.11), (z + 0.34, 0.07), (z + 0.38, 0.07), (z + 0.38, 0.0)],
                     "gunmetal", 12, "drum")
            k.column(x, 0, 0.115, z + 0.24, z + 0.3, "copper", 12, name="drum_band")


def power_trunk(k):
    """The gun's power trunk in the middle of the room, up into the turret's training base through the ceiling: a
    hazard-ringed plinth, a column wound with copper and glowing blue field coils, the big training gear at its head
    with a lit ring on top (it reads from above), an access panel facing south, feed cables from the plinth over the
    floor to the capacitor bank and the transformer."""
    k.column(0, 0, 1.05, 0.0, 0.008, "hazard", 40, name="trunk_hazard")
    k.column(0, 0, 0.9, 0.0, 0.012, "steel_dark", 40, name="trunk_well")
    k.turned(0, 0, [(0.0, 0.72), (0.18, 0.72), (0.25, 0.6), (0.3, 0.0)], "hull_dark", 32, "trunk_plinth")
    k.column(0, 0, 0.4, 0.3, 2.45, "hull", 28, name="trunk")
    for i in range(4):
        zz = 0.7 + i * 0.42
        k.column(0, 0, 0.45, zz, zz + 0.2, "glow_blue", 28, name="field_coil")
        for j in range(3):
            k.ring(0, 0, zz + 0.03 + j * 0.07, 0.465, 0.022, "copper", "z", 28, 4, "coil_turn")
    k.column(0, 0, 0.72, 2.45, 2.6, "hull_dark", 40, name="training_gear")
    for i in range(24):
        a = i * math.pi / 12
        k.obox((0.74 * math.cos(a), 0.74 * math.sin(a), 2.525), (0.07, 0.05, 0.13), math.degrees(a), "steel", 0.0, "gear_tooth")
    k.column(0, 0, 0.6, 2.6, 2.74, "steel_dark", 32, name="trunk_head")
    k.ring(0, 0, 2.74, 0.42, 0.04, "glow_blue", "z", 32, 6, "head_glow")
    k.column(0, 0, 0.3, 2.74, 2.76, "grating", 24, name="head_grille")
    # the access panel on the south face: a hatch, a screen, status lamps, a warning plate
    if True:
        k.box(-0.24, -0.47, 0.35, 0.24, -0.38, 0.65, "gunmetal", 0.01, "trunk_hatch")
        k.box(-0.18, -0.48, 0.42, 0.18, -0.47, 0.58, "hazard", 0.0, "trunk_plate")
    for a, kind in ((-90.0, "graph"), (150.0, "text")):
        with k.at(0, 0, a + 90.0):
            k.box(-0.2, -0.6, 1.0, 0.2, -0.4, 1.5, "hull_light", 0.01, "trunk_panel")
            k.quad((0, -0.605, 1.3), 0.3, 0.2, 0.0, "screen_" + kind, 0.0, "trunk_screen")
            for j, m in enumerate(("glow_green", "glow_amber", "glow_blue")):
                k.box(-0.15 + j * 0.1, -0.612, 1.08, -0.09 + j * 0.1, -0.6, 1.12, m, 0.0, "trunk_lamp")
    # heavy feed cables over the floor in a hazard-edged cover from the capacitor bank and the transformer
    for pts in ([(-0.55, 0.45), (-1.2, 1.1)], [(-0.55, -0.45), (-1.5, -1.4), (-2.9, -1.4)]):
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            d = math.hypot(bx - ax, by - ay)
            yaw = math.degrees(math.atan2(by - ay, bx - ax))
            k.obox(((ax + bx) / 2, (ay + by) / 2, 0.04), (d + 0.3, 0.3, 0.08), yaw, "steel_dark", 0.01, "cable_cover")
            k.obox(((ax + bx) / 2, (ay + by) / 2, 0.085), (d + 0.3, 0.08, 0.01), yaw, "hazard", 0.0, "cover_stripe")


def roof_gun(k):
    """The gun on the roof: a cross-shaped mount with a grid deck, a turret, two rail barrels with coil rings."""
    z = k.roof_z
    with k.group("Shell_Roof"):
        with k.at(0, 0, 45.0, z):
            for yaw in (0.0, 90.0):
                k.obox((0, 0, 0.12), (4.2, 0.7, 0.24), yaw, "hull_dark", 0.02, "cross_arm")
                k.obox((0, 0, 0.245), (4.0, 0.5, 0.02), yaw, "grating", 0.0, "cross_deck")
                for s in (-1, 1):
                    p = (s * 1.95, 0, 0.12) if yaw == 0 else (0, s * 1.95, 0.12)
                    k.obox(p, (0.18, 0.74, 0.26) if yaw == 0 else (0.74, 0.18, 0.26), 0, "hazard", 0.0, "arm_end")
        k.column(0, 0, 1.0, z + 0.25, z + 0.45, "hazard", 28, name="ring_band")
        k.column(0, 0, 0.95, z + 0.45, z + 0.6, "steel_dark", 28, name="race")
        with k.at(0, 0, -45.0, z + 0.6):
            k.prism([(-0.85, -0.9), (0.85, -0.9), (1.0, -0.2), (0.8, 0.9), (-0.8, 0.9), (-1.0, -0.2)], 0.0, 0.85, "hull", 0.03, "turret")
            k.box(-0.7, -0.92, 0.25, 0.7, -0.9, 0.55, "hazard", 0.0, "turret_band")
            k.box(-0.3, 0.88, 0.45, 0.3, 0.92, 0.75, "glass_blue", 0.0, "turret_window")
            for sx in (-0.38, 0.38):
                a = df.Vector((sx, 0.6, 0.5))
                d = df.Vector((0, 1.0, 0.22)).normalized()
                L = 3.2
                b = a + d * L
                # two rails (top and bottom) with coil rings round them
                for dz in (-0.1, 0.1):
                    k.cyl(a + df.Vector((0, 0, dz)), b + df.Vector((0, 0, dz)), 0.06, "steel_dark", 8, "rail")
                k.cyl(a, b, 0.05, "gunmetal", 8, "rail_core")
                k.obox(a + d * (L / 2) - df.Vector((0, 0, 0.2)), (0.3, L, 0.16), 0.0, "hull_light", 0.02, "barrel_spine",
                       pitch=math.degrees(math.atan2(d.z, d.y)))
                for i in range(7):
                    p = a + d * (0.3 + i * 0.42)
                    df.along(k, p, p + d * 0.12, [(0, 0.24), (0.12, 0.24)], "copper" if i % 2 else "navy", 14, "coil")
                    df.along(k, p + d * 0.12, p + d * 0.14, [(0, 0.2), (0.02, 0.2)], "glow_blue", 14, "coil_glow")
                df.along(k, b, b + d * 0.15, [(0, 0.16), (0.15, 0.13), (0.15, 0.0)], "hull_dark", 14, "muzzle")
        h = k.roof_half
        k.column(0, -h * 0.8, 0.05, z, z + 1.0, "steel", 8, name="mast")
        k.ball(0, -h * 0.8, z + 1.05, 0.09, "glow_blue", 1.0, 10, "beacon")
        for s in (-1, 1):
            k.obox((s * h * 0.72, 0, z + 0.15), (0.6, 0.6, 0.3), 0, "hull_dark", 0.02, "cooler")
            k.obox((s * h * 0.72, 0, z + 0.31), (0.5, 0.5, 0.02), 0, "grating", 0.0, "cooler_grille")


def build(k):
    df.extra_materials(k)
    I = k.shell(1, floor="grating", lining="liner_blue", roof_hatch=False)
    roof_gun(k)
    capacitor_bank(k)
    k.spot(-1.0, 0.95, toward=(-1.6, 1.6))
    # south-west: the transformer on the west wall, switchgear on the south wall
    x, y, yaw = k.on_wall("W", -1.95)
    with k.at(x + 0.45, y, yaw):
        transformer(k)
    x, y, yaw = k.on_wall("S", -1.95)
    with k.at(x, y + 0.3, yaw):
        switch_cabinets(k, 3)
    k.spot(-1.95, -2.95, yaw=0.0)
    k.spot(-2.75, -1.95, toward=(-3.7, -1.95))
    # north-east: the autoloader trunk in the corner, the slug racks on the north and east walls
    autoloader(k)
    x, y, yaw = k.on_wall("N", 1.55)
    with k.at(x, y - 0.25, yaw):
        slug_rack(k, 1.2)
    x, y, yaw = k.on_wall("E", 1.55)
    with k.at(x - 0.25, y, yaw):
        slug_rack(k, 1.2)
    k.spot(1.65, 1.35, toward=(2.75, 2.75))
    k.spot(1.55, 3.1, yaw=180.0)
    k.spot(3.1, 1.55, toward=(4.15, 1.55))
    # south-east: fire control on the south wall, a coolant pump on the east wall
    df.fire_control(k, kb, "S", 1.95, ("scan", "graph", "text"), chair="fabric_blue")
    x, y, yaw = k.on_wall("E", -1.75)
    with k.at(x - 0.45, y, yaw):
        k.turned(0, 0, [(0.0, 0.42), (1.3, 0.42), (1.45, 0.3), (1.5, 0.0)], "aqua", 20, "coolant_tank")
        k.column(0, 0, 0.43, 0.9, 1.0, "hazard", 20, name="coolant_band")
        k.quad((0, -0.44, 0.6), 0.3, 0.2, 0.0, "screen_text", 0.0, "coolant_screen")
        k.pipe([(0.0, 0.0, 1.5), (0.0, 0.0, 2.0), (0.0, 0.42, 2.0)], 0.06, "teal", "coolant_pipe")
        k.pipe([(0.3, -0.3, 0.3), (0.6, -0.3, 0.3), (0.6, 0.42, 0.3)], 0.05, "teal", "coolant_pipe")
    k.spot(2.85, -0.95, toward=(3.7, -1.75))
    # the middle: the power trunk up into the turret
    power_trunk(k)
    k.spot(0.0, -1.3, toward=(0.0, 0.0))
    # the cable trays overhead (capacitors -> autoloader, transformer -> capacitors) hang from the ceiling: they go
    # with the roof so they fade with it when the camera flies in
    with k.group("Shell_Roof"):
        df.cable_tray(k, [(-2.0, 2.3), (-0.3, 2.3), (-0.3, 2.75), (2.2, 2.75)], 2.45)
        df.cable_tray(k, [(-3.4, -1.95), (-3.4, 0.0), (-2.4, 1.0)], 2.35)
    # lights: cool working light, blue glow by the bank
    kb.ceiling_lamp(k, 1.4, 0.0, 2.6, 1.0)
    kb.ceiling_lamp(k, -1.4, -0.4, 2.6, 1.0)
    k.light(-2.4, 2.4, 2.3, (120, 190, 255), 40.0, 4.0)
    k.light(0.9, -0.9, 2.3, (235, 240, 255), 60.0, 6.0)
    k.light(0.0, -0.9, 1.0, (120, 190, 255), 25.0, 2.5)
    k.focus = (-0.8, 0.6, 1.0)
