"""Bombardment Shield: the field generator that stops the base being shelled. In the middle, on a plinth ringed in
hazard stripes, a long core glows yellow inside a cage of steel bars, wound with copper field coils and held in
cradles; a capacitor tower stands at each end, finned and lit, heavy green and orange cables looping from them to
the walls; the shield's control console and a breaker panel with big lever switches on the south wall, coolant
tanks and a transformer on the north wall (as the game's picture has it: a big barred machine with a yellow core,
green and orange cables). On the roof: the field projector, a glowing ring on a drum with four electrode prongs."""
import importlib.util, math, os, random

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_Bombardment_Shield", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)

ZC = 1.2        # the core's axis height


def materials(k):
    k.material("shield_core", (255, 170, 10), 0.0, 0.3, 1.6)
    k.material("copper", (196, 110, 60), 0.9, 0.3, 0.0)
    k.material("cable_orange", (236, 120, 24), 0.0, 0.55, 0.0)
    k.material("cable_green", (60, 150, 60), 0.0, 0.55, 0.0)


def tower(k, sx):
    """A capacitor tower at the origin (the core to its -sx side): a teal stack, cooling fins, a lit window, a
    hazard band, insulators on its top where the cables leave."""
    k.box(-0.45, -0.85, 0.3, 0.45, 0.85, 2.25, "teal", 0.03, "tower")
    k.box(-0.47, -0.87, 0.35, 0.47, 0.87, 0.5, "hazard", 0.0, "tower_band")
    for i in range(9):
        z = 0.75 + i * 0.13
        k.box(-0.5, -0.8, z, 0.5, 0.8, z + 0.04, "steel", 0.0, "tower_fin")
    for sy in (-1, 1):
        k.box(-0.25, sy * 0.87 - 0.01, 1.95, 0.25, sy * 0.87 + 0.01, 2.15, "glow_amber", 0.0, "tower_window")
    k.box(sx * 0.46 - 0.01, -0.3, 1.9, sx * 0.46 + 0.01, 0.3, 2.15, "glow_amber", 0.0, "tower_window")
    k.box(-0.4, -0.8, 2.25, 0.4, 0.8, 2.32, "hull_dark", 0.0, "tower_cap")
    for y in (-0.45, 0.0, 0.45):
        k.turned(0, y, [(2.32, 0.09), (2.38, 0.11), (2.42, 0.07), (2.47, 0.11), (2.51, 0.07), (2.56, 0.09), (2.6, 0.0)],
                 "white", 10, "insulator")
    k.box(-0.47, -0.3, 0.55, -0.46, 0.3, 0.68, "yellow", 0.0, "tower_label")


def core(k):
    """The core between the towers: cradles, the glowing yellow cylinder along x, copper coils, end flanges."""
    for x in (-0.75, 0.75):
        k.box(x - 0.12, -0.5, 0.3, x + 0.12, 0.5, ZC - 0.35, "hull_dark", 0.01, "cradle")
        k.cyl((x, -0.5, ZC - 0.35), (x, 0.5, ZC - 0.35), 0.12, "gunmetal", 12, "cradle_saddle")
    k.cyl((-1.2, 0, ZC), (1.2, 0, ZC), 0.38, "shield_core", 24, "core")
    for x in (-1.15, 1.15):
        k.cyl((x - 0.06, 0, ZC), (x + 0.06, 0, ZC), 0.5, "steel_dark", 24, "core_flange")
    for i in range(7):
        x = -0.9 + i * 0.3
        k.ring(x, 0, ZC, 0.45, 0.055, "copper", "x", 24, 8, "field_coil")
    # bus bars from the flanges into the towers
    for sx in (-1, 1):
        for dz in (-0.2, 0.2):
            k.box(sx * 1.2, -0.06, ZC + dz - 0.04, sx * 1.42, 0.06, ZC + dz + 0.04, "copper", 0.0, "bus_bar")


def cage(k, x0=-1.32, x1=1.32, y=0.92, z0=0.3, z1=2.2):
    """The cage of bars round the core: posts along both long sides, rails at the top and middle, a roof grid."""
    n = 12
    for sy in (-1, 1):
        for i in range(n + 1):
            x = x0 + i * (x1 - x0) / n
            k.column(x, sy * y, 0.028, z0, z1, "steel", 8, name="cage_bar")
        k.box(x0, sy * y - 0.05, z1 - 0.06, x1, sy * y + 0.05, z1, "hull_dark", 0.0, "cage_rail")
        k.box(x0, sy * y - 0.04, z0, x1, sy * y + 0.04, z0 + 0.1, "hull_dark", 0.0, "cage_sill")
    for i in range(7):
        x = x0 + i * (x1 - x0) / 6
        k.box(x - 0.03, -y, z1 - 0.06, x + 0.03, y, z1 - 0.01, "steel", 0.0, "cage_top")
    k.box(x0, -0.03, z1 - 0.06, x1, 0.03, z1 - 0.01, "steel", 0.0, "cage_top")


def breaker_panel(k, w=1.5):
    """A breaker panel backed onto a wall (+y): a grey cabinet, three big lever switches, warning lamps, a sign."""
    k.box(-w / 2, -0.3, 0.0, w / 2, 0.0, 2.0, "hull_light", 0.02, "breaker")
    k.box(-w / 2 + 0.05, -0.31, 0.1, w / 2 - 0.05, -0.3, 1.9, "steel", 0.0, "breaker_door")
    for i in range(3):
        x = -w / 2 + 0.3 + i * (w - 0.6) / 2
        k.box(x - 0.12, -0.36, 1.0, x + 0.12, -0.31, 1.45, "gunmetal", 0.01, "switch_box")
        th = math.radians(40.0 if i != 1 else 140.0)          # on: the lever up; off: down
        d = (0.0, -math.sin(th), math.cos(th))
        p = (x, -0.37, 1.22)
        k.cyl(p, (p[0], p[1] + d[1] * 0.32, p[2] + d[2] * 0.32), 0.02, "steel", 8, "switch_lever")
        k.ball(p[0], p[1] + d[1] * 0.35, p[2] + d[2] * 0.35, 0.045, "red", 1.0, 8, "switch_knob")
        k.ball(x, -0.33, 1.6, 0.045, "glow_green" if i != 1 else "glow_red", 1.0, 8, "switch_lamp")
    k.box(-0.35, -0.315, 1.7, 0.35, -0.3, 1.85, "hazard", 0.0, "breaker_sign")
    k.box(-w / 2 + 0.1, -0.315, 0.3, w / 2 - 0.1, -0.3, 0.7, "gunmetal", 0.0, "breaker_vent")


def coolant_tank(k, L=1.6, r=0.42):
    """A coolant tank lying along x on saddles, backed onto a wall (+y): a gauge, a pipe up the wall."""
    k.cyl((-L / 2, -0.45, 0.65), (L / 2, -0.45, 0.65), r, "white", 20, "tank")
    for x in (-L / 2, L / 2):
        k.ball(x, -0.45, 0.65, r, "white", 1.0, 16, "tank_end")
    for x in (-L / 3, L / 3):
        k.box(x - 0.08, -0.85, 0.0, x + 0.08, -0.05, 0.4, "hull_dark", 0.0, "tank_saddle")
    k.box(-0.3, -0.89, 0.6, 0.3, -0.84, 0.72, "aqua", 0.0, "tank_stripe")
    k.cyl((0.3, -0.45, 0.65 + r), (0.3, -0.45, 0.65 + r + 0.15), 0.05, "steel", 8, "tank_valve")
    k.pipe([(0.3, -0.45, 0.65 + r + 0.1), (0.3, -0.45, 2.3), (0.3, -0.05, 2.3)], 0.05, "aqua", "tank_pipe")
    k.disc(-0.4, -0.45 - r - 0.01, 0.75, 0.08, "white", "y", 14, 0.02, "tank_gauge")
    k.ring(-0.4, -0.45 - r - 0.02, 0.75, 0.08, 0.012, "steel", "y", 14, 4, "tank_gauge_rim")


def transformer(k):
    """A transformer backed onto a wall (+y): a dark tank with cooling fins on both ends, insulators on its top."""
    k.box(-0.55, -0.7, 0.0, 0.55, -0.05, 1.5, "hull_dark", 0.02, "xfmr")
    for sx in (-1, 1):
        for i in range(6):
            y = -0.65 + i * 0.11
            k.box(sx * 0.55, y, 0.2, sx * 0.75, y + 0.03, 1.3, "steel_dark", 0.0, "xfmr_fin")
    for x in (-0.3, 0.0, 0.3):
        k.turned(x, -0.4, [(1.5, 0.08), (1.56, 0.1), (1.6, 0.06), (1.65, 0.1), (1.7, 0.06), (1.75, 0.08), (1.8, 0.0)], "white", 10, "xfmr_insulator")
    k.box(-0.3, -0.71, 0.9, 0.3, -0.7, 1.2, "hazard", 0.0, "xfmr_sign")


def build(k):
    materials(k)
    I = k.shell(1, floor="floor_cream", lining="liner", roof_hatch=False)
    z, h = k.roof_z, k.roof_half
    # --- the roof: the field projector: a drum, a glowing ring, four electrode prongs leaning out, a lens
    with k.group("Shell_Roof"):
        k.turned(0, 0, [(z, 1.25), (z + 0.35, 1.25), (z + 0.45, 1.05), (z + 0.45, 0.0)], "hull_dark", 32, "proj_drum")
        k.column(0, 0, 1.27, z + 0.1, z + 0.25, "hazard", 32, name="proj_band")
        k.ring(0, 0, z + 0.5, 0.85, 0.09, "shield_core", "z", 32, 8, "proj_ring")
        k.turned(0, 0, [(z + 0.45, 0.6), (z + 0.6, 0.6), (z + 0.75, 0.45), (z + 0.85, 0.0)], "copper", 24, "proj_hub")
        k.dome(0, 0, z + 0.8, 0.3, 0.25, "shield_core", 16, "proj_lens")
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4
            b = (0.95 * math.cos(a), 0.95 * math.sin(a), z + 0.45)
            t = (1.55 * math.cos(a), 1.55 * math.sin(a), z + 1.6)
            k.cyl(b, t, 0.08, "steel", 10, "prong", r_b=0.04)
            k.ball(*t, 0.09, "shield_core", 1.0, 10, "prong_tip")
            k.ring(b[0] + (t[0] - b[0]) * 0.3, b[1] + (t[1] - b[1]) * 0.3, b[2] + (t[2] - b[2]) * 0.3, 0.1, 0.03, "white", "z", 12, 4, "prong_insulator")
        k.column(h * 0.8, -h * 0.8, 0.05, z, z + 0.9, "steel", 8, name="mast")
        k.ball(h * 0.8, -h * 0.8, z + 0.95, 0.09, "glow_amber", 1.0, 10, "beacon")
    # --- the machine in the middle
    k.box(-2.45, -1.2, 0.0, 2.45, 1.2, 0.3, "hull_dark", 0.02, "plinth")
    k.box(-2.47, -1.22, 0.08, 2.47, 1.22, 0.22, "hazard", 0.0, "plinth_band")
    k.box(-2.4, -1.15, 0.3, 2.4, 1.15, 0.31, "grating", 0.0, "plinth_deck")
    core(k)
    cage(k)
    for sx in (-1, 1):
        with k.at(sx * 1.85, 0.0, 0.0):
            tower(k, -sx)
    k.light(0.0, 0.0, 1.9, (255, 220, 120), 80.0, 5.0)
    k.light(0.0, 0.0, 0.6, (255, 220, 120), 30.0, 3.0)
    # --- the cables: from the towers' insulators, looping over to junction boxes high on the east and west walls
    for sx in (-1, 1):
        for y, m in ((-0.45, "cable_green"), (0.0, "cable_orange"), (0.45, "cable_green")):
            x0 = sx * 1.85
            xw = sx * (I - 0.12)
            yw = y * 1.6 + (1.85 if y >= 0 else -1.85)
            k.pipe([(x0, y, 2.58), (x0, y, 2.7), (x0 + sx * 0.6, y + (yw - y) * 0.3, 2.72), (xw - sx * 0.3, yw, 2.4), (xw, yw, 2.3)],
                   0.06 if m == "cable_orange" else 0.05, m, "shield_cable", 8)
        for yw0 in (-1, 1):
            yc = yw0 * 2.2
            x, y, yaw = k.on_wall("E" if sx > 0 else "W", yc)
            with k.at(x, y, yaw):
                k.box(-0.55, -0.22, 1.7, 0.55, 0.0, 2.5, "hull_light", 0.02, "jbox")
                k.box(-0.5, -0.23, 1.75, 0.5, -0.22, 2.45, "steel", 0.0, "jbox_door")
                k.box(-0.2, -0.235, 2.25, 0.2, -0.225, 2.35, "hazard", 0.0, "jbox_sign")
                k.ball(0.35, -0.24, 1.85, 0.04, "glow_green", 1.0, 8, "jbox_lamp")
                k.column(0.0, -0.1, 0.06, 0.0, 1.7, "steel_dark", 8, name="jbox_conduit")
    # floor cables from the plinth to the console, under a cover where they cross the south door's lane
    k.pipe([(-1.0, -1.2, 0.08), (-1.0, -1.6, 0.08), (-1.6, -2.3, 0.08), (-1.95, -3.0, 0.08), (-1.95, -3.35, 0.15)],
           0.05, "cable_orange", "floor_cable", 8)
    k.pipe([(-0.8, -1.2, 0.06), (-0.85, -1.7, 0.06), (-1.45, -2.4, 0.06), (-1.7, -3.0, 0.06), (-1.7, -3.35, 0.12)],
           0.04, "cable_green", "floor_cable", 8)
    # --- staff round the machine
    k.spot(2.95, 0.5, toward=(2.3, 0.5))
    k.spot(-2.95, -0.5, toward=(-2.3, -0.5))
    k.spot(0.4, 1.75, toward=(0.4, 0.9))
    k.spot(-0.6, -1.75, toward=(-0.6, -0.9))
    # --- south wall: the shield's control console (west) and the breaker panel (east)
    x, y, yaw = k.on_wall("S", -2.0)
    with k.at(x, y + 0.35, yaw):
        kb.console(k, 1.8, ("graph", "text", "scan"))
    with k.at(x - 0.4, y + 1.05, yaw + 180.0):
        kb.chair(k, "fabric_red")
    k.spot(x + 0.45, y + 1.0, toward=(x + 0.45, y))
    kb.ceiling_lamp(k, -2.0, -2.9, 2.6, 1.2)
    x, y, yaw = k.on_wall("S", 2.0)
    with k.at(x, y, yaw):
        breaker_panel(k, 1.5)
    k.spot(2.0, -3.25, yaw=0.0)
    # --- north wall: coolant tanks (west), the transformer (east)
    x, y, yaw = k.on_wall("N", -2.0)
    with k.at(x, y, yaw):
        coolant_tank(k, 1.7, 0.42)
    k.spot(-2.0, 2.65, yaw=180.0)
    x, y, yaw = k.on_wall("N", 2.0)
    with k.at(x, y, yaw):
        transformer(k)
    kb.ceiling_lamp(k, 2.0, 2.9, 2.6, 1.2)
    # --- gas bottles against the east wall, south of the door
    for i in range(3):
        kb.gas_bottle(k, 3.75, -2.6 + i * 0.3, 0.12, 1.4, "red" if i == 1 else "yellow")
    k.focus = (0.3, -0.6, 1.2)
