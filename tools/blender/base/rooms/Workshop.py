"""Workshop: where the engineers make things. A torpedo opened up on yellow cradles under a gantry crane in the north-
east (the room's big job, ringed by hazard lines on the floor), a long orange lathe and a workbench with a tool board
in the north-west, an orange hydraulic press and a drill press against the west wall, a welding bay behind orange
screens with its gas bottles in the south-east, red tool chests, parts shelves and a materials rack (as the game's
picture has it: orange machines down the left wall, a big job on a table in the middle, teal pipes, a light floor).
Roof: a big square cargo hatch ringed in hazard stripes, the crane's winch house and two smoke stacks."""
import importlib.util, math, os, random

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_Workshop", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)


def mats(k):
    if "curtain" not in k._mats:
        k.material("curtain", (240, 110, 20), 0.0, 0.6, 0.4, None, 1.0, 0.65)     # a welding screen, lit through
        k.material("weld_flash", (200, 230, 255), 0.0, 0.3, 20.0)


def lathe(k, L=1.9, seed=1):
    """A long orange lathe along local x, its operator on -y, its back to a wall at +y: a cabinet base, the bed's
    ways, the headstock and its chuck at -x, a workpiece, the carriage and tool post, the tailstock at +x, a chip
    guard, a control pendant and a lamp."""
    k.box(-L / 2, -0.32, 0.0, L / 2, 0.32, 0.8, "hull_dark", 0.02, "lathe_base")
    k.box(-L / 2 + 0.04, -0.34, 0.0, L / 2 - 0.04, -0.3, 0.08, "black", 0.0, "lathe_kick")
    for i in range(3):
        x = -L / 2 + 0.15 + i * (L - 0.3) / 3
        k.box(x + 0.03, -0.335, 0.15, x + (L - 0.3) / 3 - 0.03, -0.32, 0.7, "steel_dark", 0.0, "lathe_door")
    k.box(-L / 2, -0.4, 0.8, L / 2, 0.36, 0.86, "black", 0.0, "chip_tray")
    for y in (-0.12, 0.12):
        k.box(-L / 2 + 0.4, y - 0.06, 0.86, L / 2 - 0.05, y + 0.06, 1.0, "steel", 0.0, "lathe_way")
    k.box(-L / 2, -0.3, 0.86, -L / 2 + 0.48, 0.3, 1.5, "orange", 0.03, "headstock")
    k.box(-L / 2 + 0.05, -0.31, 1.3, -L / 2 + 0.4, -0.3, 1.44, "glow_amber", 0.0, "headstock_readout")
    k.cyl((-L / 2 + 0.48, 0, 1.18), (-L / 2 + 0.62, 0, 1.18), 0.17, "gunmetal", 18, "chuck")
    for a in (0, 120, 240):
        t = math.radians(a)
        k.obox((-L / 2 + 0.66, 0.11 * math.cos(t), 1.18 + 0.11 * math.sin(t)), (0.06, 0.05, 0.05), 0, "steel", 0.0, "chuck_jaw")
    k.cyl((-L / 2 + 0.62, 0, 1.18), (L / 2 - 0.45, 0, 1.18), 0.06, "steel", 12, "workpiece")
    k.box(-0.15, -0.3, 1.0, 0.25, 0.25, 1.12, "orange", 0.02, "carriage")
    k.box(-0.08, -0.15, 1.12, 0.12, 0.05, 1.22, "gunmetal", 0.0, "tool_post")
    k.cyl((0.02, -0.25, 1.06), (0.02, -0.45, 1.06), 0.012, "steel", 6, "handwheel_axle")
    k.ring(0.02, -0.45, 1.06, 0.08, 0.012, "steel", "y", 14, 4, "handwheel")
    k.box(L / 2 - 0.45, -0.22, 1.0, L / 2 - 0.1, 0.22, 1.34, "orange", 0.03, "tailstock")
    k.cyl((L / 2 - 0.45, 0, 1.18), (L / 2 - 0.55, 0, 1.18), 0.04, "steel", 10, "quill")
    k.box(-0.35, 0.2, 1.0, 0.45, 0.24, 1.55, "glass", 0.0, "chip_guard")
    k.box(-0.35, 0.2, 1.55, 0.45, 0.26, 1.58, "yellow", 0.0, "guard_top")
    # the pendant: a box on an arm from the back, its keys lit
    k.cyl((L / 2 - 0.2, 0.3, 1.5), (L / 2 - 0.2, 0.3, 1.9), 0.025, "steel", 6, "pendant_post")
    k.cyl((L / 2 - 0.2, 0.3, 1.9), (L / 2 - 0.2, -0.2, 1.9), 0.025, "steel", 6, "pendant_arm")
    k.box(L / 2 - 0.35, -0.3, 1.55, L / 2 - 0.05, -0.18, 1.9, "hull_light", 0.01, "pendant")
    k.quad((L / 2 - 0.2, -0.305, 1.79), 0.22, 0.14, 0.0, "screen_graph", 0.0, "pendant_screen")
    for i, m in enumerate(("glow_green", "glow_red", "glow_amber")):
        k.box(L / 2 - 0.3 + i * 0.08, -0.31, 1.6, L / 2 - 0.25 + i * 0.08, -0.3, 1.65, m, 0.0, "pendant_key")
    k.column(L / 2 - 0.15, 0.25, 0.02, 0.86, 1.6, "steel", 6, name="coolant_pipe")
    # a work lamp on a goose neck
    k.pipe([(-L / 2 + 0.25, 0.25, 1.5), (-L / 2 + 0.25, 0.2, 1.8), (-L / 2 + 0.5, 0.0, 1.85)], 0.015, "steel_dark", "lamp_neck", 6)
    k.turned(-L / 2 + 0.5, 0.0, [(1.7, 0.08), (1.85, 0.04), (1.87, 0)], "yellow", 12, "lamp_shade")
    k.column(-L / 2 + 0.5, 0.0, 0.07, 1.69, 1.7, "lamp", 12, name="lamp_face")


def press(k):
    """A hydraulic press, its operator on -y: an orange frame of two columns and a crown, the ram with a hazard band,
    the bed with a die, a light-curtain guard, the pump unit behind and a two-hand control stand."""
    k.box(-0.65, -0.45, 0.0, 0.65, 0.45, 0.25, "hull_dark", 0.02, "press_foot")
    for s in (-1, 1):
        k.box(s * 0.55 - 0.1, -0.3, 0.25, s * 0.55 + 0.1, 0.3, 2.3, "orange", 0.03, "press_column")
        k.box(s * 0.55 - 0.115, -0.315, 0.6, s * 0.55 + 0.115, -0.25, 1.6, "black", 0.0, "light_curtain")
        k.box(s * 0.55 - 0.1, -0.33, 0.7, s * 0.55 - 0.05, -0.3, 1.5, "glow_red", 0.0, "curtain_beam")
    k.box(-0.7, -0.4, 2.0, 0.7, 0.4, 2.55, "orange", 0.03, "press_crown")
    k.box(-0.7, -0.41, 2.32, 0.7, -0.38, 2.4, "hazard", 0.0, "crown_band")
    k.column(0, 0, 0.16, 1.7, 2.0, "steel", 16, name="press_cylinder")
    k.box(-0.42, -0.28, 1.45, 0.42, 0.28, 1.7, "gunmetal", 0.02, "press_ram")
    k.box(-0.43, -0.29, 1.45, 0.43, 0.29, 1.52, "hazard", 0.0, "ram_band")
    k.box(-0.45, -0.32, 0.25, 0.45, 0.32, 0.85, "orange", 0.02, "press_bed")
    k.box(-0.3, -0.2, 0.85, 0.3, 0.2, 0.98, "steel", 0.0, "die")
    k.box(-0.25, -0.18, 0.98, 0.2, 0.15, 1.0, "hull_light", 0.0, "blank")
    k.box(-0.5, 0.3, 0.25, 0.5, 0.45, 1.3, "hull_dark", 0.02, "pump_unit")
    k.cyl((0.3, 0.38, 1.3), (0.3, 0.1, 1.9), 0.03, "black", 6, "hose")
    k.cyl((-0.3, 0.38, 1.3), (-0.3, 0.1, 1.9), 0.03, "black", 6, "hose")
    # two-hand control stand to its front-right
    k.column(0.75, -0.6, 0.04, 0.0, 1.0, "yellow", 8, name="ctl_post")
    k.box(0.6, -0.7, 1.0, 0.9, -0.5, 1.1, "yellow", 0.01, "ctl_box")
    for x, m in ((0.66, "glow_green"), (0.84, "glow_green"), (0.75, "glow_red")):
        k.column(x, -0.6, 0.03, 1.1, 1.13, m, 10, name="ctl_button")


def drill_press(k):
    k.box(-0.3, -0.25, 0.0, 0.3, 0.25, 0.08, "gunmetal", 0.0, "drill_foot")
    k.column(0, 0.15, 0.05, 0.08, 1.9, "steel", 12, name="drill_column")
    k.box(-0.2, -0.25, 0.85, 0.2, 0.15, 0.9, "steel_dark", 0.0, "drill_table")
    k.box(-0.15, -0.2, 1.55, 0.15, 0.25, 1.9, "teal", 0.03, "drill_head")
    k.box(-0.1, 0.25, 1.65, 0.1, 0.4, 1.85, "hull_dark", 0.01, "drill_motor")
    k.column(0, -0.1, 0.03, 1.3, 1.55, "steel", 8, name="drill_spindle")
    k.column(0, -0.1, 0.008, 1.15, 1.3, "steel_dark", 6, name="drill_bit")
    for a in (0, 120, 240):
        t = math.radians(a)
        k.cyl((0.17, 0, 1.7), (0.17 + 0.03, 0.2 * math.cos(t), 1.7 + 0.2 * math.sin(t)), 0.012, "steel", 6, "drill_handle")


def workbench(k, w=1.8, seed=1):
    """A workbench against a wall (+y): a steel top on cupboards, a vice, a pegboard of tools above, a shelf of parts
    bins, a strip lamp, things on the top."""
    rnd = random.Random(seed)
    k.box(-w / 2, -0.35, 0.86, w / 2, 0.35, 0.92, "steel", 0.01, "wb_top")
    k.box(-w / 2 + 0.03, -0.32, 0.0, -w / 2 + 0.55, 0.32, 0.86, "hull_light", 0.01, "wb_drawers")
    for i in range(4):
        k.box(-w / 2 + 0.06, -0.335, 0.06 + i * 0.2, -w / 2 + 0.52, -0.32, 0.24 + i * 0.2, "steel", 0.0, "wb_drawer")
    k.box(w / 2 - 0.08, -0.3, 0.0, w / 2 - 0.03, 0.3, 0.86, "steel_dark", 0.0, "wb_leg")
    k.box(-w / 2 + 0.55, 0.25, 0.15, w / 2 - 0.08, 0.3, 0.2, "steel_dark", 0.0, "wb_rail")
    # the vice at the right-hand end
    k.box(w / 2 - 0.45, -0.38, 0.92, w / 2 - 0.15, -0.18, 1.04, "navy", 0.01, "vice_body")
    k.box(w / 2 - 0.42, -0.42, 1.04, w / 2 - 0.18, -0.34, 1.12, "steel", 0.0, "vice_jaw")
    k.box(w / 2 - 0.42, -0.28, 1.04, w / 2 - 0.18, -0.2, 1.12, "steel", 0.0, "vice_jaw")
    k.cyl((w / 2 - 0.3, -0.42, 1.0), (w / 2 - 0.3, -0.52, 1.0), 0.015, "steel", 6, "vice_screw")
    k.cyl((w / 2 - 0.4, -0.52, 1.0), (w / 2 - 0.2, -0.52, 1.0), 0.01, "steel", 6, "vice_bar")
    # on the top: a toolbox, a part being worked on, a meter with a lit face
    k.box(-0.5, -0.2, 0.92, -0.1, 0.0, 1.1, "red", 0.01, "toolbox")
    k.box(-0.48, -0.21, 1.1, -0.12, 0.01, 1.12, "steel", 0.0, "toolbox_lid")
    k.cyl((0.05, -0.1, 0.98), (0.35, -0.1, 0.98), 0.06, "hull_light", 12, "part")
    k.box(-0.05, 0.05, 0.92, 0.2, 0.2, 1.05, "gunmetal", 0.0, "meter")
    k.box(0.0, 0.049, 0.96, 0.15, 0.05, 1.02, "glow_green", 0.0, "meter_face")
    # the pegboard, tools hung on it
    k.box(-w / 2, 0.33, 1.0, w / 2, 0.36, 2.0, "cream", 0.0, "pegboard")
    for i in range(14):
        x = -w / 2 + 0.12 + i * (w - 0.24) / 13
        z = rnd.uniform(1.25, 1.8)
        kind = rnd.random()
        if kind < 0.4:
            k.box(x - 0.015, 0.31, z - 0.18, x + 0.015, 0.33, z + 0.05, rnd.choice(("red", "orange", "navy", "steel")), 0.0, "spanner")
        elif kind < 0.7:
            k.box(x - 0.05, 0.3, z - 0.02, x + 0.05, 0.33, z + 0.06, "steel", 0.0, "hammer_head")
            k.box(x - 0.012, 0.31, z - 0.25, x + 0.012, 0.33, z - 0.02, "wood", 0.0, "hammer_handle")
        else:
            k.box(x - 0.04, 0.3, z - 0.12, x + 0.04, 0.33, z + 0.04, rnd.choice(("yellow", "orange")), 0.0, "power_tool")
    # parts bins on a shelf over the board
    k.box(-w / 2, 0.1, 2.05, w / 2, 0.36, 2.08, "steel", 0.0, "bin_shelf")
    for i in range(8):
        x = -w / 2 + 0.05 + i * (w - 0.1) / 8
        k.box(x + 0.01, 0.12, 2.08, x + (w - 0.1) / 8 - 0.01, 0.34, 2.2, rnd.choice(("orange", "navy", "yellow", "red")), 0.0, "bin")
    k.box(-w / 2 + 0.1, 0.05, 1.98, w / 2 - 0.1, 0.12, 2.03, "lamp", 0.0, "wb_lamp")


def torpedo(k, L=2.8, r=0.32):
    """A big torpedo lying along x (nose to +x) on two yellow cradles, its access panel off and lying by it, cables to
    a test set: a cream body with hazard bands, a navy nose, a tail of fins round a ducted screw."""
    z = 0.85
    body0, body1 = -L / 2 + 0.55, L / 2 - 0.6
    k.cyl((body0, 0, z), (body1, 0, z), r, "hull_light", 24, "torp_body")
    k.cyl((body1, 0, z), (L / 2, 0, z), r, "navy", 24, "torp_nose", r_b=0.08)
    k.cyl((body0 - 0.45, 0, z), (body0, 0, z), r * 0.45, "steel_dark", 20, "torp_tail", r_b=r)
    for x in (body0 + 0.15, body1 - 0.2):
        k.ring(x, 0, z, r + 0.005, 0.03, "hazard", "x", 24, 6, "torp_band")
    for a in (45, 135, 225, 315):
        t = math.radians(a)
        k.obox((body0 - 0.3, 0.3 * math.cos(t), z + 0.3 * math.sin(t)), (0.3, 0.03, 0.26), 0, "navy", 0.0, "torp_fin", pitch=a - 90)
    k.ring(body0 - 0.5, 0, z, 0.32, 0.035, "steel", "x", 20, 6, "torp_duct")
    k.cyl((body0 - 0.55, 0, z), (body0 - 0.45, 0, z), 0.06, "gunmetal", 10, "torp_hub")
    for a in (0, 90, 180, 270):
        t = math.radians(a)
        k.cyl((body0 - 0.5, 0, z), (body0 - 0.5, 0.27 * math.cos(t), z + 0.27 * math.sin(t)), 0.025, "orange", 6, "screw_blade")
    # the open access bay, its guts showing, and the panel set down on the floor
    k.box(-0.35, -r - 0.01, z - 0.05, 0.35, -r + 0.1, z + 0.22, "gunmetal", 0.0, "torp_bay")
    for i, m in enumerate(("glow_green", "orange", "glow_amber", "steel")):
        k.box(-0.3 + i * 0.16, -r - 0.02, z, -0.18 + i * 0.16, -r + 0.05, z + 0.15, m, 0.0, "torp_module")
    k.obox((0.2, -0.95, 0.03), (0.7, 0.3, 0.03), 8, "hull_light", 0.0, "torp_panel")
    # the cradles
    for x in (body0 + 0.35, body1 - 0.35):
        k.box(x - 0.12, -0.45, 0.0, x + 0.12, 0.45, 0.12, "hull_dark", 0.0, "cradle_foot")
        for s in (-1, 1):
            k.obox((x, s * 0.3, 0.38), (0.2, 0.12, 0.6), 0, "yellow", 0.01, "cradle_arm", pitch=s * 18)
        k.box(x - 0.1, -0.2, 0.12, x + 0.1, 0.2, 0.52, "yellow", 0.01, "cradle_saddle")
        k.box(x - 0.11, -0.25, 0.42, x + 0.11, 0.25, 0.5, "rubber", 0.0, "cradle_pad")
    return z


def test_set(k):
    """A test set on a trolley: a cabinet with two screens and a row of lit keys; cables hang from it."""
    for x in (-0.3, 0.3):
        for y in (-0.2, 0.2):
            k.ball(x, y, 0.05, 0.05, "rubber", 1.0, 8, "castor")
    k.box(-0.35, -0.25, 0.08, 0.35, 0.25, 0.9, "hull_light", 0.02, "ts_body")
    k.box(-0.35, -0.25, 0.9, 0.35, 0.25, 1.35, "gunmetal", 0.02, "ts_head")
    k.quad((-0.15, -0.255, 1.14), 0.26, 0.2, 0.0, "screen_scan", 0.0, "ts_screen")
    k.quad((0.17, -0.255, 1.14), 0.22, 0.2, 0.0, "screen_graph", 0.0, "ts_screen")
    for i in range(6):
        k.box(-0.3 + i * 0.1, -0.26, 0.95, -0.24 + i * 0.1, -0.25, 1.0, ("glow_green", "glow_amber", "glow_red")[i % 3], 0.0, "ts_key")


def gantry(k, x0, x1, y, h=2.5):
    """A yellow gantry crane over x0..x1 at y: two legged frames, the I-beam, a trolley and a hook block on its chain."""
    for x in (x0, x1):
        k.box(x - 0.1, y - 0.6, 0.0, x + 0.1, y + 0.6, 0.12, "hull_dark", 0.0, "gantry_foot")
        for s in (-1, 1):
            k.cyl((x, y + s * 0.5, 0.12), (x, y + s * 0.08, h - 0.15), 0.06, "yellow", 8, "gantry_leg")
        k.box(x - 0.12, y - 0.2, h - 0.2, x + 0.12, y + 0.2, h - 0.08, "yellow", 0.0, "gantry_head")
        k.box(x - 0.13, y - 0.21, h - 0.18, x + 0.13, y + 0.21, h - 0.12, "hazard", 0.0, "gantry_band")
    k.box(x0 - 0.1, y - 0.08, h - 0.08, x1 + 0.1, y + 0.08, h + 0.12, "yellow", 0.01, "gantry_beam")
    tx = (x0 + x1) / 2 + 0.3
    k.box(tx - 0.2, y - 0.14, h - 0.2, tx + 0.2, y + 0.14, h - 0.08, "gunmetal", 0.01, "trolley")
    k.column(tx, y, 0.012, 1.55, h - 0.2, "steel_dark", 6, name="chain")
    k.box(tx - 0.1, y - 0.07, 1.4, tx + 0.1, y + 0.07, 1.58, "yellow", 0.01, "hook_block")
    k.ring(tx, y, 1.3, 0.07, 0.022, "steel", "y", 12, 6, "hook")


def tool_chest(k, w=0.8, h=1.0):
    k.box(-w / 2, -0.25, 0.08, w / 2, 0.25, h, "red", 0.02, "chest")
    for i in range(6):
        z = 0.12 + i * (h - 0.2) / 6
        k.box(-w / 2 + 0.03, -0.26, z + 0.01, w / 2 - 0.03, -0.25, z + (h - 0.2) / 6 - 0.01, "red", 0.0, "chest_drawer")
        k.box(-w / 2 + 0.1, -0.28, z + 0.05, w / 2 - 0.1, -0.26, z + 0.07, "steel", 0.0, "chest_handle")
    k.box(-w / 2, -0.25, h, w / 2, 0.25, h + 0.03, "black", 0.0, "chest_mat")
    for x in (-w / 2 + 0.06, w / 2 - 0.06):
        for y in (-0.19, 0.19):
            k.ball(x, y, 0.045, 0.045, "rubber", 1.0, 8, "castor")


def welding_bay(k):
    """Built facing -y with the wall behind at +y (local): a steel welding table, two hinged orange screens to its
    sides, the welder on its cart, red and blue gas bottles chained to the wall, a fume arm, a bright arc."""
    k.box(-0.7, -0.4, 0.8, 0.7, 0.4, 0.86, "steel_dark", 0.0, "weld_top")
    for x in (-0.62, 0.62):
        for y in (-0.32, 0.32):
            k.box(x - 0.03, y - 0.03, 0.0, x + 0.03, y + 0.03, 0.8, "gunmetal", 0.0, "weld_leg")
    k.box(-0.4, -0.15, 0.86, 0.3, 0.15, 0.94, "hull_light", 0.0, "weld_work")
    k.box(-0.05, -0.2, 0.86, 0.02, 0.2, 1.1, "hull_light", 0.0, "weld_work")
    k.ball(-0.02, -0.16, 0.96, 0.05, "weld_flash", 1.0, 8, "arc")
    for s in (-1, 1):
        x = s * 1.0
        k.box(x - 0.03, -0.6, 0.05, x + 0.03, 0.5, 1.9, "gunmetal", 0.0, "screen_frame")
        k.box(x - 0.01, -0.58, 0.15, x + 0.01, 0.48, 1.85, "curtain", 0.0, "screen")
        k.box(x - 0.15, -0.6, 0.0, x + 0.15, -0.5, 0.05, "black", 0.0, "screen_foot")
        k.box(x - 0.15, 0.4, 0.0, x + 0.15, 0.5, 0.05, "black", 0.0, "screen_foot")
    k.box(-0.65, 0.5, 0.05, -0.2, 0.85, 0.75, "orange", 0.02, "welder")
    k.box(-0.62, 0.49, 0.5, -0.3, 0.5, 0.68, "black", 0.0, "welder_panel")
    k.box(-0.55, 0.488, 0.6, -0.45, 0.49, 0.65, "glow_amber", 0.0, "welder_lamp")
    k.pipe([(-0.4, 0.5, 0.4), (-0.3, 0.2, 0.3), (-0.1, -0.1, 0.86), (-0.02, -0.12, 0.98)], 0.015, "black", "weld_lead", 6)
    for i, m in enumerate(("red", "navy", "red")):
        kb.gas_bottle(k, 0.1 + i * 0.25, 0.75, 0.1, 1.35, m)
    k.box(0.0, 0.85, 1.0, 0.75, 0.88, 1.05, "steel", 0.0, "bottle_chain")
    # the fume extractor's arm from the wall
    k.pipe([(0.6, 0.85, 2.3), (0.5, 0.4, 2.1), (0.2, 0.0, 1.6)], 0.06, "yellow", "fume_arm", 10)
    k.turned(0.2, 0.0, [(1.4, 0.16), (1.6, 0.07), (1.62, 0)], "yellow", 14, "fume_hood")


def build(k):
    mats(k)
    I = k.shell(1, floor="floor_cream", lining="liner", roof_hatch=False)
    z, h = k.roof_z, k.roof_half
    # --- the roof: a big square cargo hatch ringed in hazard stripes, the crane's winch house, smoke stacks
    with k.group("Shell_Roof"):
        k.box(-1.5, -0.4, z, 1.1, 2.0, z + 0.22, "hull_dark", 0.03, "cargo_coaming")
        k.box(-1.55, -0.45, z + 0.18, 1.15, 2.05, z + 0.25, "hazard", 0.0, "cargo_band")
        for i in range(2):
            x0 = -1.35 + i * 1.22
            k.box(x0, -0.25, z + 0.25, x0 + 1.18, 1.85, z + 0.32, "hull_light", 0.01, "cargo_leaf")
            for j in range(4):
                k.box(x0 + 0.05, -0.2 + j * 0.5, z + 0.32, x0 + 1.13, -0.12 + j * 0.5, z + 0.36, "rib", 0.0, "leaf_rib")
        for x in (-1.4, 0.95):
            k.cyl((x, -0.45, z + 0.3), (x, 2.05, z + 0.3), 0.06, "steel", 10, "hinge")
        k.box(1.6, -0.2, z, 2.4, 0.9, z + 0.8, "orange", 0.03, "winch_house")
        k.box(1.55, -0.25, z + 0.8, 2.45, 0.95, z + 0.9, "hull_dark", 0.01, "winch_roof")
        k.cyl((1.6, 0.35, z + 0.45), (1.2, 0.35, z + 0.45), 0.2, "gunmetal", 16, "winch_drum")
        for j in range(4):
            k.box(1.62 + j * 0.2, -0.21, z + 0.3, 1.7 + j * 0.2, -0.2, z + 0.6, "black", 0.0, "winch_louvre")
        for sx, sy in ((-h * 0.65, -h * 0.65), (h * 0.6, -h * 0.65)):
            k.turned(sx, sy, [(z, 0.26), (z + 1.1, 0.2), (z + 1.15, 0.28), (z + 1.3, 0.28), (z + 1.3, 0)], "steel", 14, "stack")
            k.ring(sx, sy, z + 0.6, 0.23, 0.035, "hazard", "z", 14, 4, "stack_band")
            k.column(sx, sy, 0.2, z + 1.3, z + 1.32, "black", 14, name="stack_mouth")
        k.column(-h * 0.7, h * 0.65, 0.05, z, z + 0.9, "steel", 8, name="mast")
        k.ball(-h * 0.7, h * 0.65, z + 0.95, 0.09, "glow_amber", 1.0, 10, "beacon")
    # --- north-east: the torpedo job on its cradles under the gantry, hazard lines round the bay, the test set
    with k.at(2.25, 2.05, 0.0):
        torpedo(k, 2.8, 0.32)
    gantry(k, 0.95, 3.45, 2.05, 2.5)
    for (x0, y0, x1, y1) in ((0.95, 0.95, 3.6, 1.03), (0.95, 0.95, 1.03, 3.0)):
        k.box(x0, y0, 0.0, x1, y1, 0.008, "hazard", 0.0, "floor_line")
    with k.at(3.45, 1.2, -90.0):
        test_set(k)
    k.pipe([(3.25, 1.2, 1.0), (2.9, 1.45, 0.25), (2.4, 1.7, 0.9)], 0.015, "black", "test_cable", 6)
    k.spot(2.2, 1.35, toward=(2.2, 2.05))
    k.spot(1.5, 2.95, toward=(1.5, 2.05))
    kb.ceiling_lamp(k, 2.2, 1.45, 2.6, 1.6)
    k.light(2.2, 2.05, 2.1, (255, 236, 200), 70.0, 5.0)
    # --- north wall, west: the workbench and its tool board; north wall, east beyond the gantry: parts shelves
    x, y, yaw = k.on_wall("N", -1.85)
    with k.at(x, y - 0.36, yaw):
        workbench(k, 1.8, 2)
    k.spot(-1.65, 3.15, yaw=180.0)
    # --- west wall: the lathe north of the door, the press and the drill press south of it
    x, _, yaw = k.on_wall("W", 1.95)
    with k.at(x + 0.34, 1.95, yaw):
        lathe(k, 1.9, 1)
    k.spot(-3.05, 1.8, toward=(-4.15, 1.8))
    x, _, yaw = k.on_wall("W", -1.65)
    with k.at(x + 0.48, -1.65, yaw):
        press(k)
    k.spot(-2.75, -1.65, toward=(-4.15, -1.65))
    with k.at(-2.65, -3.25, 180.0):
        drill_press(k)
    k.spot(-2.65, -2.6, toward=(-2.65, -3.6))
    kb.ceiling_lamp(k, -2.8, 0.0, 2.6, 1.2)
    k.light(-2.9, 1.9, 2.2, (255, 226, 180), 50.0, 4.0)
    k.light(-2.9, -1.7, 2.2, (255, 226, 180), 50.0, 4.0)
    # pipes along the west wall over the machines (the teal runs of the game's picture)
    with k.at(*k.on_wall("W", 0.0)):
        kb.wall_pipes(k, -3.0, 3.0, 2.3, 2, 0.06, 0.16, ("teal", "steel_dark"))
    # --- south-east quadrant's floor: a materials rack of bar stock and sheets
    with k.at(1.95, -1.4, 0.0):
        for x in (-0.55, 0.55):
            k.box(x - 0.04, -0.3, 0.0, x + 0.04, 0.3, 1.2, "steel_dark", 0.0, "rack_post")
            for zz in (0.4, 0.8, 1.2):
                k.box(x - 0.05, -0.32, zz - 0.04, x + 0.05, 0.32, zz, "steel_dark", 0.0, "rack_arm")
        rnd = random.Random(5)
        for zz in (0.4, 0.8):
            for i in range(5):
                yy = -0.22 + i * 0.1
                k.cyl((-0.9, yy, zz + 0.03), (0.9, yy, zz + 0.03), 0.03, rnd.choice(("steel", "hull_light", "orange")), 8, "bar_stock")
        k.box(-0.85, -0.28, 1.2, 0.85, 0.28, 1.26, "hull_light", 0.0, "sheet_stack")
        k.box(-0.8, -0.25, 1.26, 0.8, 0.25, 1.3, "teal", 0.0, "sheet_stack")
    # --- south-west floor: a pallet of new stock with a hand pallet truck under it
    with k.at(-1.85, -1.75, 15.0):
        k.box(-0.5, -0.5, 0.0, 0.5, 0.5, 0.14, "wood", 0.0, "pallet")
        with k.at(0, 0, 0, 0.14):
            kb.crate(k, 0.9, 0.9, 0.45, "hull_dark")
        k.box(-0.35, -0.35, 0.59, 0.05, 0.05, 0.85, "orange", 0.01, "carton")
        k.box(0.08, -0.3, 0.59, 0.4, 0.35, 0.8, "cream", 0.01, "carton")
        for x in (-0.25, 0.25):
            k.box(x - 0.08, -0.5, 0.02, x + 0.08, 0.5, 0.09, "red", 0.0, "truck_fork")
        k.box(-0.35, -0.75, 0.0, 0.35, -0.5, 0.25, "red", 0.01, "truck_body")
        k.cyl((0, -0.62, 0.25), (0, -1.0, 1.05), 0.02, "steel_dark", 6, "truck_handle")
        k.ring(0, -1.03, 1.1, 0.07, 0.018, "black", "x", 12, 4, "truck_grip")
    # --- south-east: the welding bay
    with k.at(2.3, -3.15, 180.0):
        welding_bay(k)
    k.spot(2.45, -2.3, toward=(2.3, -3.15))
    k.light(2.3, -2.9, 1.6, (180, 220, 255), 40.0, 3.0)
    # --- east wall: the parts shelves north of the door, tool chests south of it
    x, _, yaw = k.on_wall("E", 2.2)
    with k.at(x - 0.22, 2.55, yaw):
        kb.shelf(k, 1.0, 0.4, 2.0, 5, True, 7)
    for i, yy in enumerate((-1.15, -2.0)):
        x, _, yaw = k.on_wall("E", yy)
        with k.at(x - 0.27, yy, yaw):
            tool_chest(k, 0.8, 1.0)
    k.spot(3.3, -1.55, toward=(4.15, -1.55))
    # --- south wall, west of the door: a second bench with a grinder
    x, y, yaw = k.on_wall("S", -1.0)
    with k.at(-1.6, y + 0.3, yaw):
        k.box(-0.45, -0.3, 0.0, 0.45, 0.3, 0.86, "hull_light", 0.02, "grinder_stand")
        k.box(-0.15, -0.12, 0.86, 0.15, 0.12, 1.1, "navy", 0.02, "grinder_motor")
        for s in (-1, 1):
            k.cyl((s * 0.15, 0, 1.0), (s * 0.28, 0, 1.0), 0.13, "steel_dark", 18, "grinder_wheel")
            k.box(min(s * 0.15, s * 0.3), -0.05, 1.14, max(s * 0.15, s * 0.3), 0.1, 1.17, "glass", 0.0, "grinder_shield")
    k.focus = (2.0, 1.8, 0.9)
