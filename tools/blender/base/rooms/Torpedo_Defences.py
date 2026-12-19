"""Torpedo Defences: the base's first line against alien subs. Two heavy launch tubes lie across the room toward its
north-east and south-west corners (as the game's picture has them: two long grey-green tubes with orange breeches),
each with its round breech door, a hazard ring, lamps and a loading tray. A magazine of torpedoes on racks fills the
north-west corner, a hoist rail carries one slung in chains toward the tubes, a loaded trolley waits by the south-west
tube; the fire-control desk is in the south-east. On the roof: a twin-tube launcher on a turntable."""
import importlib.util, math, os

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("base_kit_for_Torpedo_Defences", os.path.join(_here, "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)
_spec = importlib.util.spec_from_file_location("defence_for_Torpedo_Defences", os.path.join(_here, "_defence.py"))
df = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(df)

TUBE_R = 0.36
TUBE_Z = 1.0
TUBE_L = 2.95


def launch_tube(k):
    """A launch tube built along local +y from its breech at y = 0 (the loader stands on -y) to the wall fitting."""
    z, r, L = TUBE_Z, TUBE_R, TUBE_L
    df.along(k, (0, 0, z), (0, L, z), [(0.0, r), (L, r)], "olive", 24, "tube")
    for t in (0.35, 1.2, 2.05, L - 0.2):
        df.along(k, (0, t, z), (0, t + 0.12, z), [(0.0, r + 0.05), (0.12, r + 0.05)], "hull_dark", 24, "tube_band")
    # the wall fitting at the far end: a square flange plate, bolts
    k.box(-0.55, L - 0.08, z - 0.55, 0.55, L + 0.04, z + 0.55, "hull_dark", 0.02, "tube_flange")
    for sx in (-0.45, 0.45):
        for sz in (-0.45, 0.45):
            k.cyl((sx, L - 0.12, z + sz), (sx, L - 0.08, z + sz), 0.035, "steel", 6, "flange_bolt")
    # the breech: a heavy ring, the round door in orange, its locking wheel, a hinge
    df.along(k, (0, -0.02, z), (0, 0.18, z), [(0.0, r + 0.1), (0.2, r + 0.1)], "steel_dark", 24, "breech_ring")
    k.ring(0, -0.03, z, r + 0.06, 0.035, "yellow", "y", 24, 6, "breech_hazard")
    df.along(k, (0, -0.14, z), (0, -0.02, z), [(0.0, r - 0.02), (0.12, r)], "orange", 24, "breech_door")
    k.ring(0, -0.22, z, 0.2, 0.025, "steel", "y", 20, 6, "breech_wheel")
    k.cyl((0, -0.14, z), (0, -0.24, z), 0.05, "steel", 8, "breech_hub")
    for i in range(3):
        a = i * math.pi / 3
        k.cyl((-0.2 * math.cos(a), -0.22, z - 0.2 * math.sin(a)), (0.2 * math.cos(a), -0.22, z + 0.2 * math.sin(a)), 0.014, "steel", 6, "wheel_spoke")
    k.box(r + 0.02, -0.16, z - 0.12, r + 0.16, 0.05, z + 0.12, "steel_dark", 0.0, "breech_hinge")
    # the cradles under it and the hydraulic rams that open the breech
    for t in (0.7, 2.3):
        k.box(-0.42, t - 0.15, 0.0, 0.42, t + 0.15, z - r + 0.04, "hull_dark", 0.02, "cradle")
        k.box(-0.44, t - 0.16, 0.0, 0.44, t + 0.16, 0.08, "hazard", 0.0, "cradle_foot")
    k.cyl((-r - 0.05, 0.25, z + 0.1), (-r - 0.05, 1.4, z + 0.25), 0.04, "steel", 8, "ram")
    k.cyl((-r - 0.05, 0.9, z + 0.18), (-r - 0.05, 1.4, z + 0.25), 0.06, "yellow", 8, "ram_body")
    # the ready lamps and a small panel by the breech
    k.box(-0.85, -0.05, 0.9, -0.55, 0.15, 1.55, "hull_light", 0.01, "tube_panel")
    k.box(-0.74, 0.0, 0.0, -0.66, 0.1, 0.9, "steel_dark", 0.0, "panel_post")
    k.box(-0.82, -0.06, 0.0, -0.58, 0.16, 0.04, "steel_dark", 0.0, "panel_foot")
    for i, m in enumerate(("glow_green", "glow_amber", "glow_red")):
        k.box(-0.8 + i * 0.09, -0.06, 1.42, -0.74 + i * 0.09, -0.05, 1.48, m, 0.0, "tube_lamp")
    k.quad((-0.7, -0.06, 1.15), 0.22, 0.16, 0.0, "screen_text", 0.0, "tube_screen")
    # the loading tray in front of the breech
    k.box(-0.24, -0.95, z - 0.32, 0.24, -0.3, z - 0.26, "steel", 0.0, "tray")
    for sx in (-0.24, 0.2):
        k.box(sx, -0.95, z - 0.32, sx + 0.04, -0.3, z - 0.16, "steel", 0.0, "tray_side")
    k.box(-0.04, -0.9, 0.0, 0.04, -0.82, z - 0.32, "steel_dark", 0.0, "tray_leg")
    # pipes from the tube into the wall
    k.pipe([(r * 0.6, 1.6, z + r * 0.8), (r * 0.6, 1.6, 2.3), (r * 0.6, L - 0.1, 2.3)], 0.04, "teal", "tube_pipe")
    k.pipe([(-r * 0.6, 2.1, z + r * 0.8), (-r * 0.6, 2.1, 2.1), (-r * 0.6, L - 0.1, 2.1)], 0.03, "steel_dark", "tube_pipe")


def rack(k, length=1.95, levels=3):
    """A torpedo rack against a wall (+y), along local x: a steel frame, a torpedo on each level, nose to +x."""
    for x in (-length / 2, length / 2 - 0.06):
        for y in (-0.28, 0.2):
            k.box(x, y, 0.0, x + 0.06, y + 0.06, 1.75, "hull_dark", 0.0, "rack_post")
    for i in range(levels):
        z = 0.22 + i * 0.52
        for x in (-length * 0.3, length * 0.3):
            k.box(x - 0.05, -0.3, z - 0.18, x + 0.05, 0.28, z - 0.14, "steel", 0.0, "rack_arm")
        df.torpedo(k, (-length / 2 + 0.06, -0.02, z + 0.04), (length / 2 - 0.02, -0.02, z + 0.04), 0.17,
                   "hull_light", "orange" if i != 1 else "warhead", "yellow")
    k.box(-length / 2, -0.32, 1.72, length / 2, 0.3, 1.78, "steel", 0.0, "rack_top")
    k.box(-0.3, -0.33, 1.5, 0.3, -0.31, 1.66, "yellow", 0.0, "rack_label")


def trolley(k):
    """A low loading trolley with a torpedo on it, along local x."""
    k.box(-0.8, -0.3, 0.14, 0.8, 0.3, 0.22, "yellow", 0.01, "trolley_bed")
    k.box(-0.82, -0.31, 0.18, 0.82, 0.31, 0.2, "hazard", 0.0, "trolley_edge")
    for x in (-0.6, 0.6):
        for y in (-0.24, 0.24):
            k.cyl((x, y - 0.04, 0.08), (x, y + 0.04, 0.08), 0.08, "rubber", 10, "wheel")
        k.box(x - 0.06, -0.22, 0.22, x + 0.06, 0.22, 0.34, "steel_dark", 0.0, "trolley_chock")
    k.cyl((0.8, 0, 0.2), (1.25, 0, 0.75), 0.025, "steel", 6, "trolley_handle")
    k.cyl((1.25, -0.2, 0.75), (1.25, 0.2, 0.75), 0.025, "rubber", 6, "trolley_grip")
    df.torpedo(k, (-0.95, 0, 0.53), (0.95, 0, 0.53), 0.19, "hull_light", "orange", "yellow")


def loading_turntable(k):
    """The loading turntable in the middle: a hazard-ringed floor plate, a turning deck, a cradle with a torpedo
    across it (NW-SE, clear of the loaders who stand NE and SW), a rammer, a control pedestal on the south-east."""
    k.column(0, 0, 1.0, 0.0, 0.008, "hazard", 40, name="tt_ring")
    k.column(0, 0, 0.86, 0.0, 0.012, "steel_dark", 40, name="tt_well")
    k.column(0, 0, 0.76, 0.012, 0.1, "gunmetal", 40, name="tt_deck")
    k.ring(0, 0, 0.1, 0.74, 0.022, "steel", "z", 40, 6, "tt_rim")
    for i in range(12):
        a = i * math.pi / 6
        k.column(0.66 * math.cos(a), 0.66 * math.sin(a), 0.03, 0.1, 0.13, "steel", 6, name="tt_bolt")
    with k.at(0, 0, -45.0):
        # the cradle: two saddles on a beam along local x, the torpedo on them, straps, the rammer at its tail
        k.box(-0.7, -0.16, 0.1, 0.7, 0.16, 0.26, "yellow", 0.01, "tt_beam")
        k.box(-0.71, -0.17, 0.14, 0.71, 0.17, 0.2, "hazard", 0.0, "tt_beam_band")
        for x in (-0.4, 0.4):
            k.box(x - 0.1, -0.24, 0.26, x + 0.1, 0.24, 0.42, "hull_dark", 0.01, "tt_saddle")
            k.ring(x, 0, 0.6, 0.21, 0.018, "orange", "x", 16, 4, "tt_strap")
        df.torpedo(k, (-0.66, 0, 0.6), (0.76, 0, 0.6), 0.2, "hull_light", "warhead", "yellow")
        k.box(-0.76, -0.12, 0.26, -0.68, 0.12, 0.5, "steel_dark", 0.0, "tt_ram_post")
    # the control pedestal on the south-east edge of the plate, its operator on its far side
    with k.at(0.67, -0.67, 45.0):
        k.box(-0.14, -0.1, 0.0, 0.14, 0.1, 0.95, "hull_light", 0.01, "tt_pedestal")
        k.obox((0, -0.05, 1.0), (0.4, 0.26, 0.08), 0, "gunmetal", 0.01, "tt_panel", pitch=-25)
        for i, m in enumerate(("glow_green", "glow_amber", "glow_red", "glow_green")):
            k.box(-0.15 + i * 0.09, -0.17, 1.0, -0.1 + i * 0.09, -0.13, 1.03, m, 0.0, "tt_key")
        k.cyl((0.0, -0.08, 1.04), (0.0, -0.08, 1.16), 0.012, "steel", 6, "tt_lever")
        k.ball(0.0, -0.08, 1.17, 0.025, "red", 1.0, 8, "tt_knob")
    # its power cable in a floor channel to the east wall
    k.box(1.0, -0.12, 0.0, 4.1, 0.12, 0.02, "steel_dark", 0.0, "floor_channel")
    k.box(1.05, -0.06, 0.02, 4.1, 0.06, 0.025, "hazard", 0.0, "channel_stripe")


def roof_launcher(k):
    """The twin-tube launcher on the roof: a hazard turntable, a mount, two tubes raised toward local +y."""
    z = k.roof_z
    with k.group("Shell_Roof"):
        k.column(0, 0, 1.55, z, z + 0.18, "hull_dark", 32, name="turntable_base")
        k.column(0, 0, 1.5, z + 0.18, z + 0.3, "hazard", 32, name="turntable_band")
        k.column(0, 0, 1.35, z + 0.3, z + 0.42, "steel_dark", 32, name="turntable")
        for i in range(16):
            a = i * math.pi / 8
            k.column(1.42 * math.cos(a), 1.42 * math.sin(a), 0.05, z + 0.3, z + 0.37, "steel", 6, name="turntable_bolt")
        with k.at(0, 0, -45.0, z + 0.42):
            k.box(-1.0, -0.9, 0.0, 1.0, 0.6, 0.55, "hull", 0.03, "mount")
            k.box(-0.9, -0.92, 0.12, 0.9, -0.9, 0.42, "hazard", 0.0, "mount_band")
            for sx in (-1, 1):
                k.box(sx * 0.95 - 0.12, -0.3, 0.4, sx * 0.95 + 0.12, 0.3, 1.35, "hull_dark", 0.02, "trunnion")
                k.cyl((sx * 1.1, 0, 1.1), (sx * 0.8, 0, 1.1), 0.14, "steel", 12, "trunnion_pin")
            for sx in (-0.42, 0.42):
                a, b = (sx, -1.35, 0.7), (sx, 1.8, 1.75)
                df.along(k, a, b, [(0.0, 0.34), (3.3, 0.34)], "olive", 20, "launch_tube")
                for t in (0.2, 1.4, 2.7):
                    df.along(k, df.Vector(a) + (df.Vector(b) - df.Vector(a)).normalized() * t,
                             df.Vector(a) + (df.Vector(b) - df.Vector(a)).normalized() * (t + 0.12),
                             [(0.0, 0.38), (0.12, 0.38)], "hull_dark", 20, "launch_band")
                d = (df.Vector(b) - df.Vector(a)).normalized()
                tip = df.Vector(a) + d * 3.3
                df.along(k, tip, tip + d * 0.08, [(0.0, 0.36), (0.08, 0.36), (0.08, 0.0)], "orange", 20, "muzzle_cap")
                k.ball(sx, -1.38, 0.68, 0.3, "hull_dark", 1.0, 14, "tube_back")
            k.box(-0.15, -1.0, 0.55, 0.15, -0.5, 1.2, "steel_dark", 0.0, "elevating_ram")
        # a sonar dome for the fire control and a mast with a red lamp
        h = k.roof_half
        k.dome(-h * 0.7, h * 0.65, z, 0.45, 0.4, "hull_light", 20, "sonar_dome")
        k.column(h * 0.75, -h * 0.75, 0.05, z, z + 0.9, "steel", 8, name="mast")
        k.ball(h * 0.75, -h * 0.75, z + 0.95, 0.09, "glow_red", 1.0, 10, "beacon")


def build(k):
    df.extra_materials(k)
    I = k.shell(1, floor="grating", lining="liner", portholes=False, roof_hatch=False)
    roof_launcher(k)
    # the two tubes, breech toward the middle, out to the NE and SW corners
    s = 1.9 / math.sqrt(2)
    with k.at(s, s, -45.0):
        launch_tube(k)
    with k.at(-s, -s, 135.0):
        launch_tube(k)
    k.spot(0.55, 0.85, toward=(s, s))
    k.spot(-0.85, -0.55, toward=(-s, -s))
    # the magazine: torpedo racks on the north wall (west part) and the west wall (north part)
    x, y, yaw = k.on_wall("N", -1.95)
    with k.at(x, y - 0.32, yaw):
        rack(k, 1.95)
    x, y, yaw = k.on_wall("W", 1.95)
    with k.at(x + 0.32, y, yaw):
        rack(k, 1.95)
    k.spot(-2.0, 2.75, yaw=180.0)
    k.spot(-2.75, 2.0, toward=(-3.8, 2.0))
    # the hoist rail from the magazine to the NE tube runs under the ceiling: it goes with the roof (Shell_Roof), so it
    # fades with it when the camera flies in and does not cross the close view
    with k.group("Shell_Roof"):
        k.box(-3.3, 2.15, 2.5, 3.0, 2.27, 2.56, "yellow", 0.0, "rail_web")
        k.box(-3.3, 2.08, 2.44, 3.0, 2.34, 2.5, "yellow", 0.0, "rail_flange")
        k.box(-3.3, 2.08, 2.56, 3.0, 2.34, 2.62, "yellow", 0.0, "rail_flange")
        for x in (-3.0, 0.0, 2.7):
            k.box(x - 0.04, 2.17, 2.62, x + 0.04, 2.25, 2.8, "steel", 0.0, "rail_hanger")
        hx = -1.85
        k.box(hx - 0.2, 2.0, 2.2, hx + 0.2, 2.42, 2.44, "hull_dark", 0.02, "hoist_block")
        k.box(hx - 0.21, 2.05, 2.26, hx + 0.21, 2.37, 2.34, "hazard", 0.0, "hoist_band")
        k.column(hx, 2.21, 0.012, 2.0, 2.2, "black", 6, name="hoist_chain")
        k.box(hx - 0.08, 2.13, 1.86, hx + 0.08, 2.29, 2.0, "yellow", 0.01, "hook_block")
        k.ring(hx, 2.21, 1.78, 0.07, 0.02, "steel", "x", 12, 4, "hook")
    # the middle: the loading turntable between the two breeches, a torpedo on its cradle turned across the room
    # ready to be swung onto either tube's tray
    loading_turntable(k)
    k.spot(0.95, -0.95, toward=(0.0, 0.0))
    # a loaded trolley by the SW tube
    with k.at(-3.2, -1.85, -90.0):
        trolley(k)
    k.spot(-2.45, -1.0, toward=(-3.2, -1.3))
    # fire control in the south-east: the console on the south wall, a plotting table by the east wall
    df.fire_control(k, kb, "S", 2.0, ("sonar", "map", "text"))
    x, y, yaw = k.on_wall("E", -1.9)
    with k.at(x - 0.45, y, yaw):
        k.box(-0.7, -0.4, 0.0, 0.7, 0.4, 0.85, "hull_light", 0.02, "plot_body")
        k.box(-0.72, -0.42, 0.85, 0.72, 0.42, 0.9, "gunmetal", 0.0, "plot_rim")
        o = k.quad((0, 0, 0.91), 1.3, 0.72, 0.0, "screen_sonar", 90.0, "plot_screen")
    k.spot(2.75, -1.9, toward=(3.7, -1.9))
    # the NE and SW quadrants' walls: pipes; the NW: a fire extinguisher and a red lamp
    with k.at(*k.on_wall("E", 1.9)):
        kb.wall_pipes(k, -1.0, 1.0, 2.05, 2, 0.05, 0.15)
    with k.at(*k.on_wall("S", -1.9)):
        kb.wall_pipes(k, -1.0, 1.0, 2.05, 2, 0.05, 0.15, ("steel_dark", "orange"))
    x, y, yaw = k.on_wall("E", 1.0)
    with k.at(x, y, yaw):
        kb.gas_bottle(k, 0, -0.15, 0.09, 0.6, "red")
    # lights: the working lamps, red battle lamps by the tubes
    kb.ceiling_lamp(k, -1.5, 0.0, 2.6, 1.0)
    kb.ceiling_lamp(k, 1.5, 0.0, 2.6, 1.0)
    k.light(1.9, 1.9, 2.2, (255, 90, 60), 30.0, 4.0)
    k.light(-1.9, -1.9, 2.2, (255, 90, 60), 30.0, 4.0)
    k.light(0.0, 0.0, 2.3, (255, 220, 170), 60.0, 6.0)
    k.focus = (1.3, 1.2, 0.9)
