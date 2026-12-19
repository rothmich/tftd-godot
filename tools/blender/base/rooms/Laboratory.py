"""Laboratory: specimen tanks glowing green along the west wall, an autopsy table under a surgical lamp and a cryo
cabinet to the south-west, two benches of orange analysers in the east half, a fume hood, glassware shelves, a
spectrometer and a computer console; light tiles, blue lining (as the game's picture has it: round vats on the left,
two orange benches in the middle, a computer on the right, blue walls)."""
import importlib.util, math, os, random

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_Laboratory", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)


def tank(k, r=0.42, h=2.2, seed=1):
    """A specimen tank: a glass cylinder of glowing green fluid on a steel plinth, a creature floating inside,
    bubbles, a cap with pipes up to the wall (+y)."""
    rnd = random.Random(seed)
    k.turned(0, 0, [(0, r + 0.08), (0.3, r + 0.08), (0.34, r + 0.03), (0.34, 0)], "hull_dark", 24, "tank_plinth")
    k.ring(0, 0, 0.32, r + 0.06, 0.03, "hazard", "z", 24, 6, "tank_band")
    k.turned(0, 0, [(0.34, r - 0.03), (h - 0.3, r - 0.03), (h - 0.3, 0)], "glass_green", 20, "tank_fluid")
    k.turned(0, 0, [(0.34, r), (h - 0.25, r), (h - 0.25, 0)], "glass", 24, "tank_glass")
    k.turned(0, 0, [(h - 0.25, r + 0.06), (h - 0.05, r + 0.06), (h, r - 0.05), (h, 0)], "hull", 24, "tank_cap")
    for a in (45, 135, 225, 315):
        x, y = (r + 0.03) * math.cos(math.radians(a)), (r + 0.03) * math.sin(math.radians(a))
        k.column(x, y, 0.025, 0.34, h - 0.25, "steel", 6, name="tank_strut")
    # the specimen: a squat body, a head, trailing limbs (an alien creature of the deep, our own invention)
    z = 0.4 + h * 0.4
    k.ball(0, 0, z, 0.18, "specimen", 1.3, 12, "body")
    k.ball(0, -0.05, z + 0.28, 0.12, "specimen", 1.0, 12, "head")
    k.ball(0.05, -0.15, z + 0.3, 0.03, "black", 1.0, 6, "eye")
    k.ball(-0.05, -0.15, z + 0.3, 0.03, "black", 1.0, 6, "eye")
    for i in range(4):
        a = i * math.pi / 2 + 0.4
        k.pipe([(0.1 * math.cos(a), 0.1 * math.sin(a), z - 0.1), (0.22 * math.cos(a), 0.22 * math.sin(a), z - 0.35),
                (0.18 * math.cos(a + 0.5), 0.18 * math.sin(a + 0.5), z - 0.6)], 0.025, "specimen", "tendril", 6)
    for i in range(6):
        k.ball(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), rnd.uniform(0.6, h - 0.4), rnd.uniform(0.015, 0.035), "white", 1.0, 6, "bubble")
    k.pipe([(0.12, 0.0, h), (0.12, 0.0, h + 0.2), (0.12, r + 0.12, h + 0.2), (0.12, r + 0.12, 1.2)], 0.035, "teal", "tank_pipe")
    k.pipe([(-0.12, 0.0, h), (-0.12, 0.0, h + 0.12), (-0.12, r + 0.1, h + 0.12), (-0.12, r + 0.1, 0.4)], 0.03, "steel_dark", "tank_pipe")
    k.box(-0.15, -r - 0.12, 0.8, 0.15, -r - 0.06, 1.05, "gunmetal", 0.01, "tank_panel")
    k.box(-0.1, -r - 0.125, 0.85, 0.1, -r - 0.12, 1.0, "glow_green", 0.0, "tank_readout")


def bench(k, w=2.2, d=0.9, seed=1):
    """A lab bench island w x d (both sides usable): cupboards, a cream top, a shelf riser down its middle, and on it
    an orange analyser, a microscope, racks of test tubes, beakers and a screen."""
    rnd = random.Random(seed)
    k.box(-w / 2 + 0.05, -d / 2 + 0.05, 0.0, w / 2 - 0.05, d / 2 - 0.05, 0.86, "teal", 0.01, "bench_body")
    k.box(-w / 2 + 0.05, -d / 2 + 0.03, 0.0, w / 2 - 0.05, d / 2 - 0.03, 0.08, "black", 0.0, "bench_kick")
    for s in (-1, 1):
        for i in range(4):
            x = -w / 2 + 0.1 + i * (w - 0.2) / 4
            k.box(x + 0.02, s * (d / 2 - 0.04) - 0.01, 0.12, x + (w - 0.2) / 4 - 0.02, s * (d / 2 - 0.04) + 0.01, 0.82, "hull_light", 0.0, "bench_door")
    k.box(-w / 2, -d / 2, 0.86, w / 2, d / 2, 0.92, "cream", 0.01, "bench_top")
    k.box(-w / 2 + 0.1, -0.05, 0.92, w / 2 - 0.1, 0.05, 1.5, "hull_light", 0.0, "bench_riser")
    k.box(-w / 2 + 0.1, -0.15, 1.45, w / 2 - 0.1, 0.15, 1.5, "steel", 0.0, "bench_shelf")
    k.box(-w / 2 + 0.15, -0.14, 1.42, w / 2 - 0.15, 0.14, 1.44, "lamp", 0.0, "bench_light")
    # the orange analyser (one end), its window lit
    k.box(0.35, -0.4, 0.92, 0.95, -0.08, 1.28, "orange", 0.03, "analyser")
    k.box(0.45, -0.41, 1.05, 0.85, -0.4, 1.2, "glow_amber", 0.0, "analyser_window")
    k.column(0.85, -0.25, 0.05, 1.28, 1.34, "gunmetal", 10, name="analyser_port")
    k.box(-0.95, 0.1, 0.92, -0.35, 0.42, 1.22, "orange", 0.03, "centrifuge")
    k.column(-0.65, 0.26, 0.12, 1.22, 1.25, "glass", 16, name="centrifuge_lid")
    k.box(-0.9, 0.42, 1.0, -0.7, 0.43, 1.06, "glow_green", 0.0, "centrifuge_lamp")
    # a microscope
    k.box(-0.3, -0.38, 0.92, -0.05, -0.18, 0.95, "white", 0.0, "scope_foot")
    k.box(-0.2, -0.2, 0.95, -0.14, -0.14, 1.2, "white", 0.0, "scope_arm")
    k.cyl((-0.17, -0.2, 1.18), (-0.17, -0.3, 1.05), 0.025, "gunmetal", 10, "scope_tube")
    k.cyl((-0.17, -0.18, 1.2), (-0.17, -0.1, 1.3), 0.018, "gunmetal", 8, "scope_eyepiece")
    # test tubes in racks and beakers
    for rx, ry in ((0.1, -0.3), (0.55, 0.25)):
        k.box(rx - 0.12, ry - 0.04, 0.92, rx + 0.12, ry + 0.04, 0.98, "white", 0.0, "tube_rack")
        for i in range(5):
            k.column(rx - 0.1 + i * 0.05, ry, 0.012, 0.95, 1.08, rnd.choice(("glass_green", "specimen", "glass", "glow_amber")), 6, name="test_tube")
    for bx, by in ((-0.45, -0.3), (0.85, 0.3), (0.85, 0.15)):
        r = rnd.uniform(0.04, 0.06)
        k.turned(bx, by, [(0.92, r), (0.92 + r * 2.2, r), (0.92 + r * 2.2, r * 0.6), (0.92 + r * 2.6, r * 0.6), (0.92 + r * 2.6, 0)], "glass", 12, "beaker")
        k.turned(bx, by, [(0.925, r * 0.9), (0.92 + r * 1.2, r * 0.9), (0.92 + r * 1.2, 0)], rnd.choice(("glass_green", "glow_blue", "specimen")), 12, "beaker_fill")
    kb.monitor(k, 0.0, 0.25, 0.92, 0.42, 0.28, "scan", 180.0)


def autopsy_table(k):
    """A steel table on a pedestal (head to -x), a dead alien under a sheet, a surgical lamp on an arm, an
    instrument trolley at its -y side."""
    k.turned(0, 0, [(0, 0.3), (0.05, 0.3), (0.1, 0.12), (0.8, 0.12), (0.8, 0)], "steel_dark", 16, "pedestal")
    k.box(-1.0, -0.4, 0.8, 1.0, 0.4, 0.9, "steel", 0.02, "slab")
    k.box(-1.0, -0.42, 0.88, 1.0, -0.38, 0.95, "steel", 0.0, "slab_lip")
    k.box(-1.0, 0.38, 0.88, 1.0, 0.42, 0.95, "steel", 0.0, "slab_lip")
    # the body: head, chest, limbs; the sheet over its legs
    k.ball(-0.72, 0, 1.03, 0.14, "alien_skin", 0.9, 12, "alien_head")
    k.ball(-0.66, -0.07, 1.1, 0.035, "black", 1.0, 6, "alien_eye")
    k.ball(-0.66, 0.07, 1.1, 0.035, "black", 1.0, 6, "alien_eye")
    k.ball(-0.3, 0, 1.0, 0.24, "alien_skin", 0.5, 14, "alien_chest")
    k.box(-0.32, -0.12, 1.08, -0.1, 0.12, 1.1, "specimen", 0.01, "incision")
    for s in (-1, 1):
        k.cyl((-0.35, s * 0.25, 0.98), (0.1, s * 0.3, 0.97), 0.05, "alien_skin", 8, "alien_arm")
    k.box(-0.05, -0.33, 0.9, 0.9, 0.33, 1.08, "white", 0.05, "sheet")
    k.ball(0.85, 0, 1.0, 0.12, "white", 0.7, 10, "sheet_feet")
    # the lamp, on an arm from a post at the table's head
    k.column(-1.25, 0.5, 0.05, 0.0, 2.45, "steel", 10, name="lamp_post")
    k.cyl((-1.25, 0.5, 2.4), (-0.4, 0.1, 2.25), 0.04, "steel", 8, "lamp_arm")
    k.turned(-0.4, 0.1, [(1.95, 0.32), (2.02, 0.34), (2.22, 0.16), (2.3, 0)], "white", 20, "lamp_head")
    k.column(-0.4, 0.1, 0.28, 1.94, 1.96, "lamp_cool", 20, name="lamp_face")
    # the instrument trolley
    for x in (-0.3, 0.3):
        for y in (-0.95, -0.65):
            k.column(x, y, 0.015, 0.05, 0.85, "steel", 6, name="trolley_leg")
            k.ball(x, y, 0.04, 0.035, "rubber", 1, 6, "castor")
    k.box(-0.33, -0.98, 0.84, 0.33, -0.62, 0.87, "steel", 0.0, "trolley_tray")
    k.box(-0.33, -0.98, 0.4, 0.33, -0.62, 0.42, "steel", 0.0, "trolley_shelf")
    for i in range(5):
        k.box(-0.25 + i * 0.1, -0.9, 0.87, -0.23 + i * 0.1, -0.7, 0.885, "steel" if i % 2 else "gunmetal", 0.0, "instrument")
    k.box(-0.25, -0.95, 0.42, 0.0, -0.75, 0.55, "red", 0.01, "bio_bin")


def fume_hood(k, w=1.8):
    """A fume hood against a wall (+y): a cabinet, a lit glass-fronted chamber with flasks, a duct up to the ceiling."""
    k.box(-w / 2, -0.4, 0.0, w / 2, 0.4, 0.9, "hull_light", 0.01, "hood_base")
    k.box(-w / 2, -0.4, 0.9, -w / 2 + 0.08, 0.4, 2.2, "hull_light", 0.0, "hood_side")
    k.box(w / 2 - 0.08, -0.4, 0.9, w / 2, 0.4, 2.2, "hull_light", 0.0, "hood_side")
    k.box(-w / 2, -0.4, 1.85, w / 2, 0.4, 2.3, "hull_light", 0.01, "hood_top")
    k.box(-w / 2 + 0.08, 0.35, 0.9, w / 2 - 0.08, 0.4, 1.85, "white", 0.0, "hood_back")
    k.box(-w / 2 + 0.08, -0.4, 0.9, w / 2 - 0.08, 0.35, 0.93, "white", 0.0, "hood_floor")
    k.box(-w / 2 + 0.1, -0.1, 1.8, w / 2 - 0.1, 0.3, 1.84, "lamp_cool", 0.0, "hood_light")
    k.box(-w / 2 + 0.08, -0.38, 1.3, w / 2 - 0.08, -0.36, 1.85, "glass", 0.0, "hood_sash")
    k.box(-w / 2 + 0.08, -0.4, 1.28, w / 2 - 0.08, -0.36, 1.32, "yellow", 0.0, "hood_handle")
    for i, (x, m) in enumerate(((-0.5, "glow_green"), (-0.1, "glow_blue"), (0.35, "specimen"))):
        k.turned(x, 0.1, [(0.93, 0.1), (1.05, 0.1), (1.2, 0.03), (1.3, 0.03), (1.3, 0)], "glass", 14, "flask")
        k.turned(x, 0.1, [(0.935, 0.09), (1.02, 0.09), (1.02, 0)], m, 14, "flask_fill")
    k.column(0.6, 0.1, 0.06, 0.93, 1.0, "gunmetal", 12, name="burner")
    k.box(-0.3, 0.0, 2.3, 0.3, 0.35, 2.75, "steel", 0.0, "hood_duct")


def build(k):
    I = k.shell(1, floor="floor_cream", lining="liner_blue", roof_hatch=False)
    # the roof: a glass skylight dome lit from below, ribbed, two exhaust stacks from the fume hood and the vats
    z, h = k.roof_z, k.roof_half
    with k.group("Shell_Roof"):
        k.column(0, 0, 1.35, z, z + 0.2, "hull_dark", 32, name="sky_ring")
        k.column(0, 0, 1.2, z + 0.2, z + 0.22, "lamp_cool", 32, name="sky_glow")
        k.dome(0, 0, z + 0.2, 1.2, 0.8, "glass", 32, "skylight")
        for i in range(6):
            a = i * math.pi / 3
            pts = [(1.22 * math.cos(math.radians(t)) * math.cos(a), 1.22 * math.cos(math.radians(t)) * math.sin(a),
                    z + 0.2 + 0.81 * math.sin(math.radians(t))) for t in range(0, 91, 15)]
            k.pipe(pts, 0.035, "rib", "sky_rib", 6)
        for sx, sy in ((h * 0.7, h * 0.7), (-h * 0.7, h * 0.7)):
            k.turned(sx, sy, [(z, 0.22), (z + 0.9, 0.18), (z + 0.95, 0.24), (z + 1.05, 0.24), (z + 1.05, 0)], "steel", 14, "stack")
            k.ring(sx, sy, z + 0.5, 0.2, 0.03, "hazard", "z", 14, 4, "stack_band")
        k.column(h * 0.75, -h * 0.75, 0.05, z, z + 0.9, "steel", 8, name="mast")
        k.ball(h * 0.75, -h * 0.75, z + 0.95, 0.09, "glow_green", 1.0, 10, "beacon")
    # --- west: two specimen tanks north of the door, a cryo cabinet south of it
    for i, y in enumerate((1.5, 2.6)):
        x, _, yaw = k.on_wall("W", y)
        with k.at(x + 0.6, y, yaw):
            tank(k, 0.42, 2.2, i + 1)
    x, y, yaw = k.on_wall("W", -2.0)
    with k.at(x + 0.35, y, yaw):
        k.box(-0.8, -0.35, 0.0, 0.8, 0.35, 2.1, "hull_light", 0.02, "cryo")
        for j in range(2):
            k.box(-0.75 + j * 0.76, -0.37, 0.1, -0.03 + j * 0.76, -0.34, 2.0, "glass_blue", 0.0, "cryo_door")
            k.box(-0.08 + j * 0.76, -0.4, 0.9, -0.05 + j * 0.76, -0.36, 1.2, "steel", 0.0, "cryo_handle")
        k.box(-0.3, -0.37, 2.02, 0.3, -0.35, 2.08, "glow_blue", 0.0, "cryo_readout")
    k.spot(-2.6, 2.05, toward=(-3.5, 2.05))
    # --- south-west: the autopsy table
    with k.at(-1.8, -2.35, 0.0):
        autopsy_table(k)
    k.spot(-1.6, -1.45, toward=(-1.6, -2.35))
    k.spot(-0.45, -2.35, toward=(-1.0, -2.35))
    k.light(-2.2, -2.3, 2.0, (220, 240, 255), 60.0, 4.0)
    # --- north wall: glassware shelves (west part), the fume hood (east part)
    x, y, yaw = k.on_wall("N", -1.95)
    with k.at(x, y - 0.2, yaw):
        kb.shelf(k, 1.6, 0.4, 2.0, 5, True, 3)
    k.spot(-1.95, 3.25, yaw=180.0)
    x, y, yaw = k.on_wall("N", 1.95)
    with k.at(x, y - 0.4, yaw):
        fume_hood(k, 1.8)
    k.spot(1.95, 3.05, yaw=180.0)
    # --- east half: two benches
    with k.at(1.45, 1.55, 0.0):
        bench(k, 2.0, 0.9, 1)
    with k.at(1.45, -1.75, 0.0):
        bench(k, 2.0, 0.9, 2)
    k.spot(1.3, 0.8, yaw=180.0)
    k.spot(1.9, 2.3, yaw=0.0)
    k.spot(1.5, -1.0, yaw=0.0)
    kb.ceiling_lamp(k, 1.55, 1.55, 2.6, 1.6)
    kb.ceiling_lamp(k, 1.55, -1.75, 2.6, 1.6)
    k.light(1.55, 1.55, 2.3, (240, 245, 255), 50.0, 5.0)
    k.light(1.55, -1.75, 2.3, (240, 245, 255), 50.0, 5.0)
    # --- east wall: the spectrometer (north of the door), the console (south)
    x, y, yaw = k.on_wall("E", 1.85)
    with k.at(x - 0.4, y, yaw):
        k.box(-0.6, -0.4, 0.0, 0.6, 0.4, 1.9, "hull_light", 0.03, "spectro")
        k.cyl((-0.45, -0.3, 1.15), (0.45, -0.3, 1.15), 0.22, "orange", 20, "spectro_drum")
        k.ring(0.0, -0.52, 1.15, 0.13, 0.03, "steel", "y", 16, 6, "spectro_port_rim")
        k.disc(0.0, -0.53, 1.15, 0.12, "glow_amber", "y", 16, 0.02, "spectro_port")
        k.box(-0.5, -0.41, 0.3, 0.5, -0.39, 0.7, "gunmetal", 0.0, "spectro_panel")
        k.quad((0.0, -0.415, 0.5), 0.8, 0.3, 0.0, "screen_graph", 0.0, "spectro_screen")
    k.spot(2.95, 1.85, toward=(4.2, 1.85))
    x, y, yaw = k.on_wall("E", -1.9)
    with k.at(x - 0.35, y, yaw):
        kb.console(k, 1.7, ("scan", "graph"))
    with k.at(x - 1.05, y, yaw + 180.0):
        kb.chair(k, "fabric_blue")
    k.spot(2.9, -1.9, toward=(4.2, -1.9))
    # --- south wall, east part: a sample fridge and a bin
    x, y, yaw = k.on_wall("S", 1.9)
    with k.at(x, y + 0.3, yaw):
        k.box(-0.45, -0.3, 0.0, 0.45, 0.3, 1.9, "white", 0.02, "fridge")
        k.box(-0.4, -0.32, 0.1, 0.4, -0.29, 1.8, "glass_blue", 0.0, "fridge_door")
        for j in range(4):
            k.box(-0.38, -0.25, 0.4 + j * 0.38, 0.38, 0.25, 0.42 + j * 0.38, "steel", 0.0, "fridge_shelf")
    k.focus = (-1.6, 0.2, 1.0)
