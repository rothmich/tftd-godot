"""PWT Defences: the Pulse Wave Torpedo battery, the strongest of the base's guns. As the game's picture has it, three
big launch tubes stand in a row across the north-west corner: upright silos from the floor up through the roof, each
with a hazard collar, ribs, a loading hatch with a window on its warhead (lit violet), and status lamps. The PWT
torpedoes wait on racks in the north-east; one lies on a loading cradle by the silos. In the south-west, the pulse
charger: a glass column round a glowing violet core, wound in copper, that primes the warheads. Fire control and the
guidance computers fill the south-east; in the middle a warhead stands in its violet-lit arming ring. On the roof: the three silo heads with their hatches (one open) and a
targeting mast."""
import importlib.util, math, os

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("base_kit_for_PWT_Defences", os.path.join(_here, "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)
_spec = importlib.util.spec_from_file_location("defence_for_PWT_Defences", os.path.join(_here, "_defence.py"))
df = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(df)

SILO_R = 0.42
SILOS = [(-3.3, 1.9), (-2.6, 2.6), (-1.9, 3.3)]


def pwt(k, a, b, r=0.17):
    """A pulse wave torpedo from tail a to nose b: dark body, violet glowing bands and nose cone, fins."""
    df.torpedo(k, a, b, r, "gunmetal", "glow_violet", "glow_violet", 16)
    a, b = df.Vector(a), df.Vector(b)
    d = (b - a).normalized()
    L = (b - a).length
    p = a + d * (L * 0.45)
    df.along(k, p, p + d * 0.06, [(0, r * 1.02), (0.06, r * 1.02)], "glow_violet", 16, "pwt_band")
    p = a + d * (L * 0.3)
    df.along(k, p, p + d * 0.12, [(0, r * 1.03), (0.12, r * 1.03)], "hazard", 16, "pwt_hazard")


def silo(k, x, y, open_hatch=False):
    """An upright launch tube at (x, y) from the floor to the ceiling (in Room) and on up through the roof (in
    Shell_Roof); its loading hatch faces the middle of the room."""
    r = SILO_R
    k.column(x, y, r + 0.16, 0.0, 0.18, "hull_dark", 24, name="silo_foot")
    k.column(x, y, r + 0.12, 0.18, 0.32, "hazard", 24, name="silo_collar")
    k.column(x, y, r, 0.32, 2.8, "hull_light", 24, name="silo")
    for z in (0.7, 1.9, 2.5):
        k.column(x, y, r + 0.04, z, z + 0.08, "hull_dark", 24, name="silo_rib")
    # the hatch toward the room's middle: a frame, a window onto the violet warhead inside, a wheel; status lamps
    yaw = math.degrees(math.atan2(x, -y)) + 180.0      # its -y toward the middle
    with k.at(x, y, yaw):
        k.box(-0.3, -r - 0.08, 0.75, 0.3, -r + 0.12, 1.75, "hull_dark", 0.02, "hatch_frame")
        k.box(-0.24, -r - 0.1, 0.81, 0.24, -r - 0.07, 1.69, "hull", 0.0, "hatch")
        k.quad((0, -r - 0.105, 1.35), 0.26, 0.4, 0.0, "glass_blue", 0.0, "hatch_window")
        k.box(-0.11, -r - 0.09, 1.17, 0.11, -r - 0.085, 1.53, "glow_violet", 0.0, "warhead_seen")
        k.ring(0, -r - 0.16, 1.0, 0.1, 0.018, "yellow", "y", 14, 4, "hatch_wheel")
        k.box(0.22, -r - 0.12, 0.95, 0.27, -r - 0.08, 1.6, "steel", 0.0, "hatch_hinge")
        for i, m in enumerate(("glow_green", "glow_green", "glow_amber" if open_hatch else "glow_green")):
            k.box(-0.32 + i * 0.1 + 0.05, -r - 0.09, 1.95, -0.27 + i * 0.1 + 0.05, -r + 0.0, 2.0, m, 0.0, "silo_lamp")
        k.quad((0, -r - 0.02, 2.2), 0.3, 0.16, 0.0, "hazard", 0.0, "silo_sign")
    # the head above the cut: on up through the roof to a hatch
    top = 5.0
    with k.group("Shell_Roof"):
        k.column(x, y, r, 2.8, top, "hull_light", 24, name="silo_upper")
        k.column(x, y, r + 0.16, top - 0.15, top, "hazard", 24, name="silo_head_band")
        k.column(x, y, r + 0.2, top, top + 0.12, "hull_dark", 24, name="silo_head")
        if not open_hatch:
            k.dome(x, y, top + 0.12, r + 0.05, 0.16, "hull", 24, "silo_lid")
            k.ring(x, y, top + 0.2, 0.18, 0.025, "yellow", "z", 14, 4, "lid_wheel")
        else:
            # the lid swung up on its hinge (to the outside) and the violet warhead's nose in the open mouth
            ox, oy = x / math.hypot(x, y), y / math.hypot(x, y)
            px, py = x + ox * (r + 0.2), y + oy * (r + 0.2)
            lid = k.column(0, 0, r + 0.05, -0.04, 0.04, "hull", 24, name="silo_lid_open")
            yaw = math.atan2(oy, ox)
            lid.matrix_world = df.Matrix.Translation((px + ox * 0.02, py + oy * 0.02, top + 0.12 + r + 0.05)) @ \
                df.Matrix.Rotation(yaw, 4, "Z") @ df.Matrix.Rotation(math.radians(80), 4, "Y")
            k.disc(x, y, top + 0.08, r - 0.02, "black", "z", 24, 0.02, "silo_mouth")
            k.obox((px - ox * 0.05, py - oy * 0.05, top + 0.2), (0.2, 0.3, 0.2), math.degrees(yaw), "steel_dark", 0.0, "lid_hinge")
            k.turned(x, y, [(top - 0.1, 0.2), (top + 0.05, 0.2), (top + 0.18, 0.12), (top + 0.26, 0.0)], "glow_violet", 16, "warhead_nose")


def rack(k, length=1.75, levels=3):
    """A rack of PWTs against a wall (+y), along local x."""
    for x in (-length / 2, length / 2 - 0.06):
        for y in (-0.26, 0.18):
            k.box(x, y, 0.0, x + 0.06, y + 0.06, 1.75, "hull_dark", 0.0, "rack_post")
    for i in range(levels):
        z = 0.22 + i * 0.52
        for x in (-length * 0.3, length * 0.3):
            k.box(x - 0.05, -0.28, z - 0.17, x + 0.05, 0.26, z - 0.13, "steel", 0.0, "rack_arm")
        pwt(k, (-length / 2 + 0.08, -0.02, z + 0.04), (length / 2 - 0.02, -0.02, z + 0.04), 0.16)
    k.box(-length / 2, -0.3, 1.72, length / 2, 0.28, 1.78, "steel", 0.0, "rack_top")
    k.box(-0.3, -0.31, 1.5, 0.3, -0.29, 1.66, "glow_violet", 0.0, "rack_label")


def cradle(k):
    """A loading cradle on wheels along local x, a PWT on it."""
    k.box(-0.7, -0.28, 0.14, 0.7, 0.28, 0.22, "yellow", 0.01, "cradle_bed")
    k.box(-0.72, -0.29, 0.18, 0.72, 0.29, 0.2, "hazard", 0.0, "cradle_edge")
    for x in (-0.52, 0.52):
        for y in (-0.22, 0.22):
            k.cyl((x, y - 0.04, 0.08), (x, y + 0.04, 0.08), 0.08, "rubber", 10, "wheel")
        k.box(x - 0.06, -0.2, 0.22, x + 0.06, 0.2, 0.34, "steel_dark", 0.0, "cradle_chock")
    pwt(k, (-0.75, 0, 0.52), (0.75, 0, 0.52), 0.18)


def charger(k, x, y):
    """The pulse charger: a round pedestal, a glass column round a violet core, copper coils, a crown, cables."""
    k.column(x, y, 0.75, 0.0, 0.2, "hull_dark", 28, name="charger_base")
    k.column(x, y, 0.72, 0.2, 0.3, "hazard", 28, name="charger_band")
    k.column(x, y, 0.55, 0.3, 0.55, "steel_dark", 24, name="charger_seat")
    k.column(x, y, 0.16, 0.55, 2.0, "glow_violet", 16, name="charger_core")
    k.turned(x, y, [(0.55, 0.4), (2.0, 0.4)], "glass", 24, "charger_glass", caps=False)
    for z in (0.8, 1.25, 1.7):
        k.ring(x, y, z, 0.44, 0.04, "copper", "z", 24, 6, "charger_coil")
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        k.box(x + 0.42 * math.cos(a) - 0.04, y + 0.42 * math.sin(a) - 0.04, 0.55, x + 0.42 * math.cos(a) + 0.04,
              y + 0.42 * math.sin(a) + 0.04, 2.0, "steel_dark", 0.0, "charger_post")
    k.column(x, y, 0.5, 2.0, 2.15, "hull_dark", 24, name="charger_crown")
    k.dome(x, y, 2.15, 0.3, 0.15, "steel_dark", 16, "charger_cap")
    k.cyl((x, y, 2.25), (x, y, 2.8), 0.08, "black", 8, "charger_cable")


def arming_stand(k, cx, cy):
    """The warhead arming stand in the middle: a hazard-ringed plate, a PWT warhead standing on a turned cradle inside
    a violet-lit test ring on three posts, probe arms reaching in to it, a technician's console on the south-east."""
    k.column(cx, cy, 0.95, 0.0, 0.008, "hazard", 40, name="arm_hazard")
    k.column(cx, cy, 0.82, 0.0, 0.014, "steel_dark", 40, name="arm_plate")
    k.turned(cx, cy, [(0.0, 0.34), (0.12, 0.34), (0.18, 0.24), (0.45, 0.2), (0.5, 0.0)], "hull_dark", 24, "arm_cradle")
    k.turned(cx, cy, [(0.5, 0.19), (0.95, 0.19), (1.15, 0.15), (1.3, 0.08), (1.38, 0.0)], "hull_light", 24, "arm_warhead")
    k.column(cx, cy, 0.195, 0.82, 0.92, "glow_violet", 24, name="arm_warhead_band")
    k.column(cx, cy, 0.2, 0.55, 0.6, "yellow", 24, name="arm_warhead_ring")
    k.ring(cx, cy, 1.05, 0.62, 0.035, "glow_violet", "z", 36, 6, "test_ring")
    k.ring(cx, cy, 1.05, 0.66, 0.02, "steel", "z", 36, 4, "test_ring_frame")
    for i in range(3):
        a = i * 2 * math.pi / 3 + math.pi / 2
        px, py = cx + 0.66 * math.cos(a), cy + 0.66 * math.sin(a)
        k.column(px, py, 0.04, 0.0, 1.12, "steel_dark", 8, name="test_post")
        k.box(px - 0.06, py - 0.06, 0.0, px + 0.06, py + 0.06, 0.05, "steel_dark", 0.0, "test_post_foot")
        k.cyl((px, py, 0.95), (cx + 0.22 * math.cos(a), cy + 0.22 * math.sin(a), 0.9), 0.018, "copper", 6, "probe")
        k.ball(cx + 0.21 * math.cos(a), cy + 0.21 * math.sin(a), 0.9, 0.03, "glow_violet", 1.0, 8, "probe_tip")
    # the technician's console on the south-east edge, facing the warhead
    with k.at(cx + 0.72, cy - 0.72, 45.0):
        k.box(-0.3, -0.12, 0.0, 0.3, 0.12, 0.85, "hull_light", 0.01, "arm_console")
        k.obox((0, -0.06, 0.9), (0.64, 0.32, 0.08), 0, "gunmetal", 0.01, "arm_console_top", pitch=-25)
        k.box(-0.22, 0.02, 0.9, 0.22, 0.1, 1.22, "gunmetal", 0.0, "arm_console_riser")
        k.quad((0, 0.015, 1.07), 0.36, 0.24, 0.0, "screen_scan", 0.0, "arm_console_screen")
        for i, m in enumerate(("glow_violet", "glow_green", "glow_amber", "glow_red")):
            k.box(-0.26 + i * 0.07, -0.2, 0.89, -0.22 + i * 0.07, -0.17, 0.92, m, 0.0, "arm_key")
    k.spot(cx + 1.15, cy - 1.15, toward=(cx, cy))


def roof_director(k):
    """On the roof's cap: a hazard-framed blast plate before the silos and the fire director (a turret with a violet
    lens and a sonar mast) that guides the torpedoes."""
    z, h = k.roof_z, k.roof_half
    with k.group("Shell_Roof"):
        k.prism([(-h + 0.9, -0.2), (0.2, h - 0.9), (0.9, h - 1.6), (-h + 1.6, -0.9)], z, z + 0.1, "steel_dark", 0.0, "blast_plate")
        k.prism([(-h + 0.8, -0.1), (0.1, h - 0.8), (0.2, h - 0.9), (-h + 0.9, -0.2)], z, z + 0.14, "hazard", 0.0, "blast_kerb")
        with k.at(0.8, -0.8, 45.0, z):
            k.column(0, 0, 0.8, 0.0, 0.2, "hull_dark", 24, name="director_base")
            k.column(0, 0, 0.75, 0.2, 0.3, "hazard", 24, name="director_band")
            k.box(-0.55, -0.5, 0.3, 0.55, 0.5, 1.0, "hull", 0.03, "director")
            k.cyl((0, -0.5, 0.7), (0, -0.62, 0.7), 0.24, "steel_dark", 20, "lens_rim")
            k.cyl((0, -0.6, 0.7), (0, -0.64, 0.7), 0.18, "glow_violet", 20, "lens")
            k.column(0.3, 0.2, 0.04, 1.0, 2.0, "steel", 8, name="director_mast")
            k.dome(0.3, 0.2, 2.0, 0.18, 0.18, "hull_light", 14, "sonar_ball")
            k.ball(0.3, 0.2, 2.25, 0.06, "glow_red", 1.0, 8, "mast_lamp")
            k.cyl((-0.1, 0.2, 1.7), (0.7, 0.2, 1.7), 0.02, "steel", 6, "yard")


def build(k):
    df.extra_materials(k)
    I = k.shell(1, floor="floor_green", lining="liner_green", roof_hatch=False)
    # the three silos in the north-west, the middle one with its roof hatch open
    for i, (x, y) in enumerate(SILOS):
        silo(k, x, y, open_hatch=(i == 1))
        d = math.hypot(x, y)
        if i != 1:            # the middle silo's loader works from the cradle
            k.spot(x - x / d * (SILO_R + 0.75), y - y / d * (SILO_R + 0.75), toward=(x, y))
    # a loading cradle with a PWT, pointing at the middle silo
    with k.at(-1.56, 1.56, 135.0):
        cradle(k)
    # the PWT racks in the north-east (north wall, east wall)
    x, y, yaw = k.on_wall("N", 1.95)
    with k.at(x, y - 0.3, yaw):
        rack(k, 1.75)
    x, y, yaw = k.on_wall("E", 1.95)
    with k.at(x - 0.3, y, yaw):
        rack(k, 1.75)
    k.spot(1.95, 3.05, yaw=180.0)
    k.spot(3.05, 1.95, toward=(4.15, 1.95))
    # an overhead hoist rail from the racks over to the cradle, its hook let down: under the ceiling, it goes with the
    # roof (Shell_Roof) and fades with it when the camera flies in
    with k.group("Shell_Roof"):
        k.box(-1.8, 2.92, 2.5, 3.2, 3.04, 2.56, "yellow", 0.0, "rail_web")
        k.box(-1.8, 2.85, 2.44, 3.2, 3.11, 2.5, "yellow", 0.0, "rail_flange")
        k.box(-1.8, 2.85, 2.56, 3.2, 3.11, 2.62, "yellow", 0.0, "rail_flange")
        for x in (-1.2, 0.9, 2.9):
            k.box(x - 0.04, 2.94, 2.62, x + 0.04, 3.02, 2.8, "steel", 0.0, "rail_hanger")
        k.box(0.8, 2.78, 2.2, 1.2, 3.18, 2.44, "hull_dark", 0.02, "hoist_block")
        k.column(1.0, 2.98, 0.012, 1.95, 2.2, "black", 6, name="hoist_chain")
        k.box(0.92, 2.9, 1.8, 1.08, 3.06, 1.95, "yellow", 0.01, "hook_block")
        k.ring(1.0, 2.98, 1.72, 0.07, 0.02, "steel", "x", 12, 4, "hook")
    # the middle: the warhead arming stand
    arming_stand(k, 0.35, -0.35)
    # south-west: the pulse charger, cables to the silos
    charger(k, -2.35, -2.35)
    k.spot(-1.45, -1.45, toward=(-2.35, -2.35))
    with k.group("Shell_Roof"):
        df.cable_tray(k, [(-2.35, -2.35), (-3.3, -1.4), (-3.3, 1.0)], 2.45)
    # south wall west of the door: a guidance computer bank; south-east: fire control and its big board
    x, y, yaw = k.on_wall("S", -1.95)
    with k.at(x, y + 0.3, yaw):
        for i in range(2):
            cx = -0.3 + i * 0.6
            k.box(cx - 0.29, -0.3, 0.0, cx + 0.29, 0.3, 2.0, "hull_light", 0.01, "computer")
            k.quad((cx, -0.31, 1.45), 0.44, 0.3, 0.0, "screen_scan" if i else "screen_text", 0.0, "computer_screen")
            for j in range(6):
                for q in range(4):
                    m = ("glow_green", "glow_amber", "glow_violet", "glow_red")[(i + j * 3 + q) % 4]
                    k.box(cx - 0.2 + q * 0.11, -0.31, 0.5 + j * 0.1, cx - 0.15 + q * 0.11, -0.3, 0.54 + j * 0.1, m, 0.0, "computer_lamp")
    k.spot(-1.6, -3.1, yaw=0.0)
    df.fire_control(k, kb, "S", 1.95, ("sonar", "map", "scan"), chair="fabric_red")
    x, y, yaw = k.on_wall("E", -1.85)
    with k.at(x, y, yaw):
        k.box(-0.85, 0.0, 0.9, 0.85, 0.06, 2.3, "gunmetal", 0.0, "board_case")
        k.quad((0, -0.01, 1.6), 1.6, 1.3, 0.0, "screen_map", 0.0, "board")
        k.box(-0.85, -0.25, 0.85, 0.85, 0.0, 0.92, "steel_dark", 0.0, "board_ledge")
    k.spot(3.0, -1.85, toward=(4.15, -1.85))
    # pipes along the east wall north of the door; lights
    kb.ceiling_lamp(k, 1.3, -1.3, 2.6, 1.0)
    kb.ceiling_lamp(k, 1.3, 1.0, 2.6, 1.0)
    roof_director(k)
    k.light(-2.4, 2.4, 2.2, (190, 140, 255), 40.0, 4.0)
    k.light(-2.35, -2.35, 2.3, (190, 120, 255), 35.0, 4.0)
    k.light(0.0, 0.0, 2.3, (255, 225, 180), 60.0, 6.0)
    k.light(0.35, -0.35, 1.6, (190, 120, 255), 25.0, 2.5)
    k.focus = (-0.9, 0.9, 1.0)
