"""General Stores: the base's warehouse. Tall pallet racks of teal uprights and orange beams along the north and west
walls, loaded with crates, cartons, drums and shrink-wrapped stock; an orange forklift carrying a pallet in the north-
east; a caged armoury rack of harpoon guns on the east wall; a stock-control desk with its terminal by the south door;
drums and gas bottles in a hazard-lined bay; walkway lines painted on a green floor (as the game's picture has it:
orange crates stacked in racks along the walls, partitions, a green floor). Roof: a cargo hatch and a deck crane."""
import importlib.util, math, os, random

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_General_Stores", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)


def mats(k):
    if "wrap" not in k._mats:
        k.material("wrap", (220, 230, 236), 0.0, 0.25, 0.0, None, 1.0, 0.8)      # shrink-wrap over cartons
        k.material("mesh_cage", (60, 70, 80), 0.6, 0.4, 0.0, None, 1.0, 0.45)     # wire mesh, seen through


def load(k, w, d, rnd):
    """A pallet's load on a pallet at the origin (top of pallet at 0.12), w x d: one of crates, cartons, drums, a
    wrapped stack or a long case."""
    k.box(-w / 2, -d / 2, 0.0, w / 2, d / 2, 0.12, "wood", 0.0, "pallet")
    for x in (-w / 2 + 0.05, 0.0, w / 2 - 0.05):
        k.box(x - 0.05, -d / 2 - 0.005, 0.02, x + 0.05, d / 2 + 0.005, 0.09, "black", 0.0, "pallet_gap")
    kind = rnd.random()
    top = 0.12
    hmax = 0.62
    if kind < 0.3:     # a big crate with a hazard band and a stencil plate
        h = rnd.uniform(0.45, hmax)
        m = rnd.choice(("orange", "hull_dark", "orange", "navy"))
        k.box(-w / 2 + 0.03, -d / 2 + 0.03, top, w / 2 - 0.03, d / 2 - 0.03, top + h, m, 0.02, "crate")
        k.box(-w / 2 + 0.02, -d / 2 + 0.02, top + h * 0.4, w / 2 - 0.02, d / 2 - 0.02, top + h * 0.55, "hazard", 0.0, "crate_band")
        k.box(-0.12, -d / 2 + 0.015, top + h * 0.65, 0.12, -d / 2 + 0.03, top + h * 0.85, "cream", 0.0, "stencil")
    elif kind < 0.55:  # stacked cartons
        n = 2
        cw, cd = (w - 0.08) / n, (d - 0.08) / 2
        for i in range(n):
            for j in range(2):
                hh = rnd.choice((0.25, 0.3))
                for lvl in range(2):
                    z0 = top + lvl * hh
                    k.box(-w / 2 + 0.04 + i * cw + 0.01, -d / 2 + 0.04 + j * cd + 0.01, z0, -w / 2 + 0.04 + (i + 1) * cw - 0.01,
                          -d / 2 + 0.04 + (j + 1) * cd - 0.01, z0 + hh - 0.01, rnd.choice(("cream", "wood", "cream", "white")), 0.0, "carton")
    elif kind < 0.78:  # drums
        for x in (-w / 4, w / 4):
            for y in (-d / 4, d / 4):
                r = min(w, d) / 4 - 0.03
                m = rnd.choice(("navy", "yellow", "red", "teal"))
                k.column(x, y, r, top, top + 0.55, m, 14, name="drum")
                k.ring(x, y, top + 0.2, r, 0.012, "steel_dark", "z", 14, 4, "drum_hoop")
                k.column(x + r * 0.4, y, 0.03, top + 0.55, top + 0.57, "steel", 8, name="drum_bung")
    else:              # a shrink-wrapped stack of boxes
        h = rnd.uniform(0.4, hmax)
        k.box(-w / 2 + 0.06, -d / 2 + 0.06, top, w / 2 - 0.06, d / 2 - 0.06, top + h - 0.02, rnd.choice(("orange", "aqua", "cream")), 0.0, "stack")
        k.box(-w / 2 + 0.04, -d / 2 + 0.04, top, w / 2 - 0.04, d / 2 - 0.04, top + h, "wrap", 0.0, "wrap")


def rack(k, w=2.0, d=0.9, levels=(0.0, 0.85, 1.7), h=2.55, seed=1):
    """A pallet rack w wide, d deep against a wall (+y): teal uprights with cross-bracing, orange beams at each
    level, a pallet of stock on each bay and level, a hazard-striped foot guard on each upright."""
    rnd = random.Random(seed)
    bays = max(1, int(round(w / 1.0)))
    bw = w / bays
    for i in range(bays + 1):
        x = -w / 2 + i * bw
        for y in (-d / 2, d / 2 - 0.08):
            k.box(x - 0.04, y, 0.0, x + 0.04, y + 0.08, h, "teal", 0.0, "upright")
        k.box(x - 0.06, -d / 2 - 0.04, 0.0, x + 0.06, -d / 2 + 0.1, 0.35, "hazard", 0.0, "foot_guard")
        for z0 in (0.3, 1.2, 2.0):
            k.cyl((x, -d / 2 + 0.04, z0), (x, d / 2 - 0.04, z0 + 0.6), 0.015, "teal", 4, "brace")
    for lvl in levels:
        if lvl > 0:
            for y in (-d / 2 - 0.02, d / 2 - 0.1):
                k.box(-w / 2, y, lvl - 0.1, w / 2, y + 0.1, lvl, "orange", 0.0, "beam")
        for i in range(bays):
            x = -w / 2 + (i + 0.5) * bw
            if rnd.random() < 0.88:
                with k.at(x, 0.0, 0.0, lvl):
                    load(k, bw - 0.14, d - 0.1, rnd)
    # a label strip on the front of each beam
    for lvl in levels[1:]:
        for i in range(bays):
            x = -w / 2 + (i + 0.5) * bw
            k.box(x - 0.12, -d / 2 - 0.035, lvl - 0.08, x + 0.12, -d / 2 - 0.02, lvl - 0.02, "white", 0.0, "bay_label")


def forklift(k):
    """An orange forklift, its forks to -y: the body and counterweight, four wheels, a seat under an overhead guard,
    a steering wheel, the twin-rail mast with the fork carriage raised a little and a pallet on the forks."""
    for x in (-0.42, 0.42):
        for y in (-0.45, 0.55):
            r = 0.22 if y < 0 else 0.18
            k.cyl((x - 0.09 * (1 if x > 0 else -1), y, r), (x + 0.04 * (1 if x > 0 else -1), y, r), r, "rubber", 16, "wheel")
            k.cyl((x + 0.045 * (1 if x > 0 else -1), y, r), (x + 0.05 * (1 if x > 0 else -1), y, r), r * 0.55, "yellow", 12, "hub")
    k.box(-0.38, -0.65, 0.15, 0.38, 0.65, 0.7, "orange", 0.04, "fl_body")
    k.box(-0.44, 0.45, 0.15, 0.44, 0.85, 0.95, "gunmetal", 0.05, "counterweight")
    k.box(-0.45, 0.62, 0.6, 0.45, 0.86, 0.66, "hazard", 0.0, "cw_band")
    k.box(-0.36, 0.86, 0.75, -0.24, 0.87, 0.85, "glow_red", 0.0, "tail_lamp")
    k.box(0.24, 0.86, 0.75, 0.36, 0.87, 0.85, "glow_red", 0.0, "tail_lamp")
    k.box(-0.25, 0.05, 0.7, 0.25, 0.45, 0.8, "black", 0.02, "seat_base")
    k.box(-0.24, 0.08, 0.8, 0.24, 0.42, 0.88, "fabric_blue", 0.02, "seat")
    k.box(-0.24, 0.38, 0.85, 0.24, 0.46, 1.3, "fabric_blue", 0.02, "seat_back")
    k.cyl((0, -0.3, 0.7), (0, -0.15, 1.15), 0.03, "black", 8, "steer_column")
    k.ring(0, -0.14, 1.17, 0.15, 0.018, "black", "z", 16, 4, "steer_wheel")
    for x in (-0.38, 0.38):
        for y in (-0.5, 0.75):
            k.box(x - 0.03, y - 0.03, 0.7, x + 0.03, y + 0.03, 2.0, "yellow", 0.0, "guard_post")
    k.box(-0.42, -0.55, 2.0, 0.42, 0.8, 2.05, "yellow", 0.0, "guard_frame")
    for i in range(5):
        y = -0.45 + i * 0.28
        k.box(-0.4, y - 0.015, 2.05, 0.4, y + 0.015, 2.07, "gunmetal", 0.0, "guard_slat")
    k.ball(0.3, 0.75, 2.12, 0.06, "glow_amber", 1.0, 8, "flasher")
    for x in (-0.3, 0.3):
        k.box(x - 0.05, -0.85, 0.12, x + 0.05, -0.75, 2.1, "steel_dark", 0.0, "mast_rail")
    k.box(-0.3, -0.85, 2.0, 0.3, -0.75, 2.1, "steel_dark", 0.0, "mast_top")
    k.box(-0.35, -0.95, 0.25, 0.35, -0.86, 0.75, "gunmetal", 0.0, "carriage")
    k.cyl((0, -0.8, 0.2), (0, -0.8, 1.6), 0.04, "steel", 8, "lift_ram")
    for x in (-0.2, 0.2):
        k.box(x - 0.05, -2.0, 0.25, x + 0.05, -0.95, 0.3, "steel_dark", 0.0, "fork")
    with k.at(0, -1.47, 0, 0.3):
        load(k, 1.0, 1.0, random.Random(4))
    k.box(-0.15, -0.66, 0.7, 0.15, -0.6, 0.82, "lamp", 0.0, "headlamp")


def armoury(k, w=1.8):
    """A caged gun rack against a wall (+y): a back board with harpoon guns and rifles in a row, ammunition boxes on
    a shelf below, a mesh door with a lock."""
    k.box(-w / 2, 0.15, 0.0, w / 2, 0.2, 2.1, "hull_dark", 0.0, "gun_board")
    k.box(-w / 2, -0.35, 0.0, w / 2, 0.15, 0.05, "steel_dark", 0.0, "cage_floor")
    k.box(-w / 2 + 0.05, -0.2, 0.55, w / 2 - 0.05, 0.15, 0.58, "steel", 0.0, "ammo_shelf")
    rnd = random.Random(3)
    for i in range(7):
        x = -w / 2 + 0.2 + i * (w - 0.4) / 6
        kind = i % 3
        body = ("aqua", "gunmetal", "aqua")[kind]
        k.box(x - 0.035, 0.07, 0.8, x + 0.035, 0.15, 1.85, body, 0.0, "gun_body")
        k.box(x - 0.03, 0.02, 1.0, x + 0.03, 0.07, 1.25, "black", 0.0, "gun_grip")
        k.box(x - 0.02, 0.05, 1.85, x + 0.02, 0.12, 2.0 if kind != 1 else 1.95, "steel", 0.0, "gun_barrel")
        if kind == 0:
            k.box(x - 0.04, 0.03, 1.45, x + 0.04, 0.08, 1.6, "yellow", 0.0, "harpoon_clip")
        k.box(x - 0.05, 0.1, 1.2, x + 0.05, 0.15, 1.24, "steel_dark", 0.0, "gun_hook")
    for i in range(5):
        x = -w / 2 + 0.15 + i * (w - 0.3) / 5
        k.box(x, -0.15, 0.05, x + 0.3, 0.1, 0.25, "navy" if i % 2 else "hull_dark", 0.01, "ammo_box")
        k.box(x + 0.02, -0.15, 0.58, x + 0.28, 0.1, 0.72, rnd.choice(("orange", "yellow", "navy")), 0.01, "ammo_box")
    for x in (-w / 2, w / 2 - 0.04):
        k.box(x, -0.4, 0.0, x + 0.04, 0.2, 2.2, "steel_dark", 0.0, "cage_post")
    k.box(-w / 2, -0.4, 2.16, w / 2, 0.2, 2.2, "steel_dark", 0.0, "cage_top")
    k.box(-w / 2 + 0.04, -0.39, 0.05, w / 2 - 0.04, -0.37, 2.16, "mesh_cage", 0.0, "cage_mesh")
    k.box(-0.05, -0.43, 1.0, 0.05, -0.39, 1.15, "yellow", 0.0, "cage_lock")
    k.box(-w / 2 + 0.05, -0.43, 1.8, w / 2 - 0.05, -0.4, 1.95, "red", 0.0, "cage_sign")


def stock_desk(k):
    """The storeman's desk, its user on -y: a desk with a terminal, a label printer, a clipboard; a chair."""
    kb.desk(k, 1.4, 0.7)
    kb.monitor(k, -0.25, 0.1, 0.76, 0.5, 0.34, "text", 0.0)
    k.box(-0.45, -0.3, 0.76, -0.05, -0.12, 0.78, "gunmetal", 0.0, "keyboard")
    k.box(0.2, 0.0, 0.76, 0.5, 0.25, 0.92, "cream", 0.01, "printer")
    k.box(0.25, -0.01, 0.85, 0.45, 0.0, 0.88, "glow_green", 0.0, "printer_lamp")
    k.box(0.1, -0.3, 0.76, 0.32, -0.05, 0.775, "white", 0.0, "clipboard")
    k.box(0.15, -0.12, 0.775, 0.27, -0.09, 0.79, "steel", 0.0, "clip")
    with k.at(0, -0.65, 180.0):
        kb.chair(k, "fabric_teal")


def build(k):
    mats(k)
    I = k.shell(1, floor="floor_green", lining="liner", roof_hatch=False)
    z, h = k.roof_z, k.roof_half
    # --- the roof: a loading hatch and a deck crane to swing stores down through it
    with k.group("Shell_Roof"):
        k.box(-1.6, -1.6, z, 0.6, 0.6, z + 0.2, "hull_dark", 0.03, "load_coaming")
        k.box(-1.65, -1.65, z + 0.16, 0.65, 0.65, z + 0.23, "hazard", 0.0, "load_band")
        k.box(-1.45, -1.45, z + 0.23, 0.45, 0.45, z + 0.3, "hull_light", 0.01, "load_hatch")
        for j in range(5):
            k.box(-1.4 + j * 0.42, -1.4, z + 0.3, -1.33 + j * 0.42, 0.4, z + 0.34, "rib", 0.0, "hatch_rib")
        cx, cy = h * 0.6, h * 0.55
        k.column(cx, cy, 0.45, z, z + 0.25, "hull_dark", 20, name="crane_ring")
        k.column(cx, cy, 0.28, z + 0.25, z + 1.3, "yellow", 16, name="crane_post")
        k.box(cx - 0.35, cy - 0.3, z + 1.1, cx + 0.35, cy + 0.3, z + 1.6, "yellow", 0.03, "crane_cab")
        k.box(cx - 0.36, cy - 0.31, z + 1.3, cx + 0.36, cy - 0.29, z + 1.5, "porthole", 0.0, "cab_window")
        k.cyl((cx, cy, z + 1.5), (-0.6, -0.6, z + 2.2), 0.12, "yellow", 10, "crane_jib")
        k.cyl((cx, cy, z + 1.75), (-0.6, -0.6, z + 2.25), 0.015, "steel_dark", 4, "jib_stay")
        k.column(-0.6, -0.6, 0.012, z + 0.8, z + 2.2, "steel_dark", 4, name="crane_wire")
        k.box(-0.72, -0.72, z + 0.65, -0.48, -0.48, z + 0.82, "hazard", 0.0, "crane_block")
        k.ball(cx, cy, z + 1.68, 0.07, "glow_amber", 1.0, 8, "beacon")
        for sx in (-h * 0.62, h * 0.62):
            k.obox((sx, -h * 0.6, z + 0.2), (0.9, 0.5, 0.4), 0, "hull_dark", 0.03, "vent")
            for j in range(4):
                k.obox((sx - 0.3 + j * 0.2, -h * 0.6 - 0.26, z + 0.2), (0.08, 0.02, 0.3), 0, "black", 0.0, "vent_slot")
    # --- painted walkway lines: a box round the middle where the forklift turns
    for (x0, y0, x1, y1) in ((-3.0, 0.85, 3.0, 0.92), (-3.0, -0.92, 3.0, -0.85), (-0.92, -3.0, -0.85, 3.0), (0.85, -3.0, 0.92, 3.0)):
        k.box(x0, y0, 0.0, x1, y1, 0.008, "yellow", 0.0, "floor_line")
    # --- north wall: two racks either side of the door
    for i, along in enumerate((-1.95, 1.95)):
        x, y, yaw = k.on_wall("N", along)
        with k.at(x, y - 0.45, yaw):
            rack(k, 2.0, 0.9, (0.0, 0.85, 1.7), 2.55, 10 + i)
    # --- west wall: two racks either side of the door
    for i, along in enumerate((1.95, -1.95)):
        x, y, yaw = k.on_wall("W", along)
        with k.at(x + 0.45, y, yaw):
            rack(k, 2.0, 0.9, (0.0, 0.85, 1.7), 2.55, 20 + i)
    k.spot(-1.95, 2.85, yaw=180.0)
    k.spot(-2.85, 1.95, toward=(-4.15, 1.95))
    k.spot(-2.85, -1.0, toward=(-4.15, -1.3))
    # --- north-east: pallets of new stock set down, a crate on one, a sack trolley
    rnd = random.Random(31)
    for cx, cy, yaw in ((1.75, 2.15, 5.0), (2.8, 1.5, -6.0)):
        with k.at(cx, cy, yaw):
            load(k, 1.0, 1.0, rnd)
    with k.at(1.75, 2.15, 5.0, 0.75):
        kb.crate(k, 0.7, 0.6, 0.4, "orange")
    with k.at(1.3, 1.2, 30.0):
        k.box(-0.25, -0.05, 0.0, 0.25, 0.25, 0.04, "steel", 0.0, "sack_toe")
        for x in (-0.22, 0.22):
            k.cyl((x, 0.2, 0.05), (x, 0.32, 1.25), 0.02, "red", 6, "sack_rail")
            k.cyl((x + 0.03 * (1 if x > 0 else -1), 0.25, 0.12), (x + 0.07 * (1 if x > 0 else -1), 0.25, 0.12), 0.12, "rubber", 12, "sack_wheel")
        k.box(-0.2, 0.0, 0.04, 0.2, 0.25, 0.45, "cream", 0.0, "sack_box")
    k.spot(2.2, 1.1, toward=(2.8, 1.5))
    # --- east wall: the caged armoury north of the door, the stock-control desk south of it
    x, _, yaw = k.on_wall("E", 2.05)
    with k.at(x - 0.25, 2.05, yaw):
        armoury(k, 1.7)
    k.spot(3.25, 2.6, toward=(4.15, 2.6))
    x, _, yaw = k.on_wall("E", -1.75)
    with k.at(x - 0.35, -1.75, yaw):
        stock_desk(k)
    k.spot(3.0, -1.2, toward=(3.8, -1.6))
    k.light(3.3, -1.75, 2.2, (255, 226, 180), 40.0, 3.5)
    # --- south-east: the orange forklift, its forks to the south under a pallet it is lifting
    with k.at(2.0, -1.8, 0.0):
        forklift(k)
    k.spot(1.25, -2.35, toward=(2.0, -2.9))
    # --- south-west: a bay of drums and gas bottles behind a hazard kerb, a shelf of small stores on the south wall
    with k.at(-2.0, -2.3, 0.0):
        k.box(-0.95, -0.75, 0.0, 0.95, 0.8, 0.012, "concrete", 0.0, "bay_floor")
        for (x0, y0, x1, y1) in ((-0.95, 0.72, 0.95, 0.8), (0.87, -0.75, 0.95, 0.8)):
            k.box(x0, y0, 0.0, x1, y1, 0.1, "hazard", 0.0, "bay_kerb")
        rnd = random.Random(11)
        for i, (dx, dy) in enumerate(((-0.6, 0.35), (-0.1, 0.4), (0.35, 0.35), (-0.4, -0.15), (0.1, -0.1))):
            m = rnd.choice(("navy", "yellow", "red", "teal"))
            k.column(dx, dy, 0.24, 0.012, 0.9, m, 16, name="drum")
            for zz in (0.3, 0.6):
                k.ring(dx, dy, zz, 0.24, 0.014, "steel_dark", "z", 16, 4, "drum_hoop")
            k.column(dx + 0.1, dy, 0.035, 0.9, 0.92, "steel", 8, name="drum_bung")
        for i in range(3):
            kb.gas_bottle(k, 0.55, -0.55 + i * 0.25, 0.11, 1.4, ("yellow", "orange", "white")[i])
        k.box(0.42, -0.7, 1.0, 0.7, -0.1, 1.05, "steel", 0.0, "bottle_chain")
    x, y, yaw = k.on_wall("S", -1.95)
    with k.at(x, y + 0.21, yaw):
        kb.shelf(k, 1.5, 0.42, 2.1, 5, True, 9)
    k.spot(-0.95, -2.9, toward=(-1.6, -2.4))
    for x, y in ((-1.95, 1.95), (1.95, -1.95)):
        kb.ceiling_lamp(k, x, y, 2.6, 1.6)
        k.light(x, y, 2.2, (255, 236, 200), 50.0, 5.0)
    k.focus = (-1.6, 2.0, 1.1)
    k.view = {"close_azimuth": 25.0}
