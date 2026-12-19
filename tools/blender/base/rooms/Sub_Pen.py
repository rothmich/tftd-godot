"""Sub Pen: the 2 x 2 hangar where the base's craft docks. As the game's picture has it, a long moon pool of open sea
water fills the middle (its water surface Water_1 at z = -0.3, open to the sea bed below, lit from its walls), ringed
by a yellow-black coaming, rubber fenders and green mooring bollards at its corners; four hydraulic docking clamps
reach over the water from the side decks and a boarding gangway swings out from the east deck. A gantry crane on
floor rails spans the hangar, parked over the south deck with a crate on its hook. Round the pool: catwalk rails, the
dock master's glass booth (north-west), a workbench and tool board and parts shelves (west and south-west), pallets
of torpedoes and stores (south), a fuel bowser (south-east), air and fuel tanks with hose reels (east), power
cabinets (north-east). Our own Triton floats in the pool as the node "Craft_Triton" (Godot shows it while a craft is
docked); the empty "Craft_Dock" marks where Godot puts the craft (its -y axis =
the craft's bow, toward the north; extras give the pool's size and the water's height). The roof has a big two-leaf
cargo hatch over the pool, beacons and vents."""
import importlib.util, math, os
import bmesh

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("base_kit_for_Sub_Pen", os.path.join(_here, "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)
_spec = importlib.util.spec_from_file_location("defence_for_Sub_Pen", os.path.join(_here, "_defence.py"))
df = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(df)

# the moon pool
PX0, PX1, PY0, PY1 = -3.5, 3.5, -4.5, 6.5
WATER_Z = -0.3
DEPTH = -4.0
CRANE_Y = -7.0 # parked over the south deck, clear of the doorways at y = -5
RAIL_X = 6.2
CRANE_CAB_X = -2.4


def pool(k):
    """The pool's walls (seen from inside), its open bottom, lamps under the water, the water sheet, the coaming,
    fenders and bollards."""
    t = 0.3
    q = 0.01       # the walls' faces stand a little inside the hole's cut faces
    k.box(PX0 - t, PY0 - t, DEPTH, PX0 + q, PY1 + t, -0.13, "hull_dark", 0.0, "pool_wall")
    k.box(PX1 - q, PY0 - t, DEPTH, PX1 + t, PY1 + t, -0.13, "hull_dark", 0.0, "pool_wall")
    k.box(PX0 + q, PY0 - t, DEPTH, PX1 - q, PY0 + q, -0.13, "hull_dark", 0.0, "pool_wall")
    k.box(PX0 + q, PY1 - q, DEPTH, PX1 - q, PY1 + t, -0.13, "hull_dark", 0.0, "pool_wall")
    k.box(PX0, PY0, DEPTH - 0.1, PX1, PY1, DEPTH, "black", 0.0, "pool_bottom")       # the open sea below
    # lamps under the water on the long walls, and a band of hazard paint at the water line
    y = PY0 + 1.0
    while y < PY1 - 0.5:
        k.box(PX0 + 0.01, y - 0.3, -1.3, PX0 + 0.05, y + 0.3, -1.15, "glow_blue", 0.0, "pool_lamp")
        k.box(PX1 - 0.05, y - 0.3, -1.3, PX1 - 0.01, y + 0.3, -1.15, "glow_blue", 0.0, "pool_lamp")
        y += 2.0
    for (x0, y0, x1, y1) in ((PX0 - 0.01, PY0, PX0 + 0.01, PY1), (PX1 - 0.01, PY0, PX1 + 0.01, PY1),
                             (PX0, PY0 - 0.01, PX1, PY0 + 0.01), (PX0, PY1 - 0.01, PX1, PY1 + 0.01)):
        k.box(x0, y0, WATER_Z - 0.05, x1, y1, -0.13, "hazard", 0.0, "water_line")
    k.water((PX0 + PX1) / 2, (PY0 + PY1) / 2, WATER_Z, size=(PX1 - PX0, PY1 - PY0))
    # the coaming: a hazard kerb all round the edge, a steel lip on the water side
    c = 0.3
    for (x0, y0, x1, y1) in ((PX0 - c, PY0 - c, PX0, PY1 + c), (PX1, PY0 - c, PX1 + c, PY1 + c),
                             (PX0, PY0 - c, PX1, PY0), (PX0, PY1, PX1, PY1 + c)):
        k.box(x0, y0, 0.0, x1, y1, 0.1, "hazard", 0.0, "coaming")
    for (x0, y0, x1, y1) in ((PX0 - 0.05, PY0 - 0.05, PX0 + 0.0, PY1 + 0.05), (PX1, PY0 - 0.05, PX1 + 0.05, PY1 + 0.05),
                             (PX0, PY0 - 0.05, PX1, PY0), (PX0, PY1, PX1, PY1 + 0.05)):
        k.box(x0, y0, 0.1, x1, y1, 0.14, "steel", 0.0, "coaming_lip")
    # rubber fenders hung on the long sides, just above the water
    y = PY0 + 1.2
    while y < PY1 - 0.8:
        for x, s in ((PX0, 1), (PX1, -1)):
            k.cyl((x + s * 0.13, y - 0.6, -0.05), (x + s * 0.13, y + 0.6, -0.05), 0.12, "rubber", 10, "fender")
        y += 2.2
    # green mooring bollards at the four corners (as the game's picture has them)
    for x in (PX0 - 0.55, PX1 + 0.55):
        for y in (PY0 - 0.55, PY1 + 0.55):
            k.turned(x, y, [(0.0, 0.26), (0.08, 0.26), (0.08, 0.15), (0.42, 0.15), (0.48, 0.22), (0.56, 0.22), (0.6, 0.0)], "green", 16, "bollard")
            k.column(x, y, 0.27, 0.0, 0.03, "steel_dark", 16, name="bollard_plate")


def loft(k, sections, mat, name="loft", p=3.0, verts=32):
    """A closed body lofted along y through rounded-rectangle sections [(y, half_width, z_bottom, z_top)...]
    (superellipse exponent p: 2 round, higher boxier), its two ends capped."""
    bm = bmesh.new()
    rings = []
    for (y, hw, zb, zt) in sections:
        zm, hh = (zb + zt) / 2, (zt - zb) / 2
        ring = []
        for i in range(verts):
            t = 2 * math.pi * i / verts
            c, sn = math.cos(t), math.sin(t)
            x = hw * math.copysign(abs(c) ** (2.0 / p), c)
            z = zm + hh * math.copysign(abs(sn) ** (2.0 / p), sn)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for ra, rb in zip(rings, rings[1:]):
        for i in range(verts):
            j = (i + 1) % verts
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0)


def triton_materials(k):
    if "triton_hull" not in k._mats:
        k.material("triton_hull", (150, 166, 176), 0.55, 0.42, 0.0,
                   kb.tex_panel("tx_triton_hull", (150, 166, 176), 0.6), 1.6)
        k.material("triton_belly", (58, 74, 84), 0.5, 0.5, 0.0)
        k.material("triton_glass", (110, 200, 235), 0.2, 0.08, 1.2)     # the cabin's lit windows


def triton(k):
    """Our own Triton transport sub, afloat at the water line (z = 0 here), bow to +y, 10.5 m long and 4.2 m in the
    beam: a broad rounded hull with a dark belly, a long low cabin with a wrap-round window band and a top hatch, a
    deck of grating with rails and hatches, two thruster pods at the stern with ducted screws, a tail fin, a sonar
    dome at the bow, a rubbing strake, a yellow band, running lights and a searchlight."""
    triton_materials(k)
    hull = [(-5.0, 0.9, -0.5, 0.55), (-4.5, 1.6, -1.0, 0.9), (-3.4, 2.05, -1.25, 1.1), (2.2, 2.1, -1.25, 1.1),
            (3.6, 1.85, -1.1, 1.0), (4.6, 1.25, -0.8, 0.8), (5.15, 0.45, -0.35, 0.45), (5.3, 0.06, 0.02, 0.1)]
    loft(k, hull, "triton_hull", "triton_hull", 3.0, 40)
    # the dark belly below the water line (a slightly fuller body, only its lower half shows)
    loft(k, [(y + (0.02 if i == 0 else -0.02 if i == len(hull) - 1 else 0.0), hw + 0.015, zb - 0.015, 0.0 - 0.15)
             for i, (y, hw, zb, zt) in enumerate(hull[:-1])], "triton_belly", "triton_belly", 3.0, 40)
    # a yellow band round the hull aft of the cabin, and the rubbing strake along the sides at the water line
    loft(k, [(-3.0, 2.07, -1.27, 1.12), (-2.8, 2.07, -1.27, 1.12)], "yellow", "triton_band", 3.0, 40)
    for sx in (-1, 1):
        k.box(sx * 2.03 - 0.12, -3.2, 0.05, sx * 2.03 + 0.12, 2.6, 0.27, "rubber", 0.02, "strake")
    # the deck: a strip of grating on the flat top, rails, two hatches ringed in hazard paint, cleats
    k.box(-0.8, -3.4, 1.05, 0.8, 3.2, 1.13, "grating", 0.0, "deck")
    for y in (-2.4, 3.0):
        k.column(0, y, 0.38, 1.13, 1.18, "hazard", 20, name="hatch_ring")
        k.column(0, y, 0.3, 1.18, 1.24, "triton_hull", 20, name="hatch")
        k.ring(0, y, 1.27, 0.16, 0.02, "steel", "z", 14, 4, "hatch_wheel")
    for sx in (-1, 1):
        kb.railing(k, [(sx * 0.78, -3.3), (sx * 0.78, -0.9)], 0.8, "yellow")
        for y in (-3.2, 3.1):
            k.box(sx * 0.7 - 0.05, y - 0.15, 1.13, sx * 0.7 + 0.05, y + 0.15, 1.22, "steel_dark", 0.0, "cleat")
    # the cabin: a long low superstructure with a window band wrapping its front, a hatch, mast and lights on top
    cabin = [(-0.7, 0.3, 1.0, 1.5), (-0.3, 0.78, 1.0, 1.95), (1.4, 0.82, 1.0, 2.05), (2.3, 0.65, 1.0, 1.85),
             (2.75, 0.15, 1.0, 1.35)]
    loft(k, cabin, "triton_hull", "cabin", 4.0, 32)
    loft(k, [(-0.2, 0.8, 1.6, 1.84), (1.4, 0.85, 1.62, 1.88), (2.3, 0.68, 1.53, 1.77), (2.7, 0.22, 1.38, 1.53)],
         "triton_glass", "cabin_windows", 4.0, 32)
    k.column(0, 0.6, 0.28, 2.0, 2.08, "hazard", 18, name="cabin_hatch_ring")
    k.column(0, 0.6, 0.22, 2.08, 2.14, "triton_hull", 18, name="cabin_hatch")
    k.column(0, -0.1, 0.04, 1.9, 2.7, "steel", 8, name="mast")
    k.cyl((-0.3, -0.1, 2.55), (0.3, -0.1, 2.55), 0.02, "steel", 6, "mast_yard")
    k.ball(0, -0.1, 2.72, 0.05, "glow_amber", 1.0, 8, "mast_lamp")
    k.ball(-0.8, 1.2, 1.75, 0.06, "glow_red", 1.0, 8, "port_light")
    k.ball(0.8, 1.2, 1.75, 0.06, "glow_green", 1.0, 8, "starboard_light")
    k.cyl((0.35, 1.9, 2.0), (0.35, 2.15, 2.0), 0.1, "steel_dark", 12, "searchlight")
    k.disc(0.35, 2.155, 2.0, 0.08, "lamp", "y", 12, 0.01, "searchlight_lens")
    # the bow: a dark sonar dome under the stem, a towing eye
    k.ball(0, 4.75, -0.55, 0.42, "triton_belly", 0.8, 16, "sonar_dome")
    k.ring(0, 5.25, 0.3, 0.1, 0.025, "steel", "x", 12, 4, "towing_eye")
    # the stern: two thruster pods with ducted screws, a tail fin
    for sx in (-1, 1):
        x = sx * 1.75
        k.cyl((x, -2.4, -0.45), (x, -4.9, -0.45), 0.42, "triton_hull", 20, "pod")
        k.ball(x, -2.4, -0.45, 0.42, "triton_hull", 1.0, 16, "pod_nose")
        k.ring(x, -4.95, -0.45, 0.46, 0.08, "triton_belly", "y", 24, 8, "duct")
        k.ring(x, -4.6, -0.45, 0.44, 0.03, "yellow", "y", 24, 4, "pod_band")
        k.cyl((x, -4.9, -0.45), (x, -5.05, -0.45), 0.1, "steel_dark", 10, "screw_hub")
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4
            k.obox((x + 0.22 * math.cos(a), -5.0, -0.45 + 0.22 * math.sin(a)), (0.36, 0.03, 0.1), 0, "steel", 0.0,
                   "screw_blade")
    loft(k, [(-5.05, 0.05, 0.4, 1.75), (-4.1, 0.08, 0.7, 1.55), (-3.3, 0.04, 1.0, 1.08)], "triton_hull", "tail_fin", 4.0, 16)
    k.box(-0.09, -4.9, 1.5, 0.09, -4.5, 1.6, "glow_red", 0.0, "tail_light")


def clamp(k):
    """A docking clamp backed on the deck at the pool's edge, reaching over the water toward local -y: a hazard
    housing, a hydraulic arm, a rubber-faced pad."""
    k.box(-0.45, 0.25, 0.0, 0.45, 1.15, 0.7, "yellow", 0.03, "clamp_housing")
    k.box(-0.46, 0.24, 0.0, 0.46, 1.16, 0.18, "hazard", 0.0, "clamp_foot")
    k.box(-0.3, 1.15, 0.1, 0.3, 1.45, 0.55, "hull_dark", 0.02, "clamp_pump")
    k.box(-0.15, -1.05, 0.3, 0.15, 0.4, 0.55, "steel_dark", 0.01, "clamp_arm")
    k.cyl((0.0, 0.3, 0.62), (0.0, -0.75, 0.6), 0.06, "steel", 8, "clamp_ram")
    k.cyl((0.0, 0.3, 0.62), (0.0, -0.1, 0.62), 0.09, "yellow", 10, "clamp_ram_body")
    k.box(-0.45, -1.3, -0.25, 0.45, -1.05, 0.65, "hull_dark", 0.02, "clamp_pad_back")
    k.box(-0.42, -1.38, -0.22, 0.42, -1.3, 0.62, "rubber", 0.02, "clamp_pad")
    k.box(-0.2, 0.24, 0.45, 0.2, 0.23, 0.6, "glow_green", 0.0, "clamp_lamp")


def gangway(k, L=1.4):
    """A boarding gangway swung out over the water toward local -y from a pivot drum on the deck."""
    k.column(0, 0.35, 0.4, 0.0, 0.35, "hull_dark", 20, name="gangway_drum")
    k.column(0, 0.35, 0.42, 0.25, 0.32, "hazard", 20, name="gangway_band")
    k.box(-0.6, -L, 0.06, 0.6, 0.35, 0.14, "grating", 0.0, "gangway_deck")
    for x in (-0.6, 0.56):
        k.box(x, -L, 0.0, x + 0.04, 0.35, 0.16, "steel_dark", 0.0, "gangway_side")
        for y in (-L + 0.05, -L / 2, 0.3):
            k.column(x + 0.02, y, 0.022, 0.14, 1.05, "yellow", 6, name="gangway_post")
        k.cyl((x + 0.02, -L + 0.05, 1.05), (x + 0.02, 0.3, 1.05), 0.03, "yellow", 8, "gangway_rail")
        k.cyl((x + 0.02, -L + 0.05, 0.6), (x + 0.02, 0.3, 0.6), 0.02, "yellow", 8, "gangway_rail")
    k.box(-0.6, -L - 0.08, 0.0, 0.6, -L, 0.14, "rubber", 0.0, "gangway_lip")


def crane(k):
    """The gantry crane on its floor rails, parked over the south deck: legs, bogies, the box girder, a cab, the
    trolley and its hook with a crate slung."""
    for x in (-RAIL_X, RAIL_X):
        k.box(x - 0.12, -8.2, 0.0, x + 0.12, 7.4, 0.05, "steel", 0.0, "crane_rail")
        k.box(x - 0.22, -8.25, 0.0, x + 0.22, 7.45, 0.015, "hull_dark", 0.0, "rail_bed")
        for y in (-8.25, 7.45):
            k.box(x - 0.25, y - 0.08, 0.0, x + 0.25, y + 0.08, 0.35, "hazard", 0.0, "rail_stop")
    y = CRANE_Y
    for s in (-1, 1):
        x = s * RAIL_X
        k.box(x - 0.3, y - 1.1, 0.05, x + 0.3, y + 1.1, 0.45, "yellow", 0.02, "bogie")
        k.box(x - 0.31, y - 1.0, 0.1, x + 0.31, y - 0.7, 0.4, "hazard", 0.0, "bogie_band")
        k.box(x - 0.31, y + 0.7, 0.1, x + 0.31, y + 1.0, 0.4, "hazard", 0.0, "bogie_band")
        for dy in (-0.8, 0.8):
            k.cyl((x - 0.32, y + dy, 0.17), (x + 0.32, y + dy, 0.17), 0.15, "steel_dark", 12, "bogie_wheel")
        for dy in (-0.9, 0.9):
            k.cyl((x, y + dy, 0.45), (x, y + dy * 0.25, 2.3), 0.13, "yellow", 10, "crane_leg")
        k.cyl((x, y - 0.7, 1.2), (x, y + 0.7, 1.2), 0.07, "yellow", 8, "leg_brace")
    k.box(-RAIL_X - 0.45, y - 0.4, 2.3, RAIL_X + 0.45, y + 0.4, 2.72, "yellow", 0.03, "girder")
    for s in (-1, 1):
        k.box(s * RAIL_X - 0.46, y - 0.41, 2.35, s * RAIL_X + 0.46, y + 0.41, 2.67, "hazard", 0.0, "girder_end")
    k.box(-RAIL_X, y - 0.42, 2.25, RAIL_X, y - 0.38, 2.3, "steel_dark", 0.0, "girder_track")
    # the operator's cab under the girder west of the middle (clear of the lanes from the south doors), the trolley
    # and hook over the middle of the deck
    cx = CRANE_CAB_X
    k.box(cx - 0.55, y + 0.4, 1.35, cx + 0.55, y + 1.3, 2.3, "hull_light", 0.02, "cab")
    k.box(cx - 0.5, y + 1.31, 1.7, cx + 0.5, y + 1.32, 2.2, "glass_blue", 0.0, "cab_window")
    k.box(cx - 0.56, y + 0.6, 1.7, cx - 0.55, y + 1.2, 2.2, "glass_blue", 0.0, "cab_window")
    tx = 0.0
    k.box(tx - 0.45, y - 0.55, 2.0, tx + 0.45, y + 0.55, 2.3, "hull_dark", 0.02, "trolley")
    k.box(tx - 0.46, y - 0.56, 2.08, tx + 0.46, y - 0.54, 2.2, "hazard", 0.0, "trolley_band")
    for dx in (-0.15, 0.15):
        k.column(tx + dx, y, 0.015, 1.5, 2.0, "black", 6, name="hoist_cable")
    k.box(tx - 0.2, y - 0.12, 1.32, tx + 0.2, y + 0.12, 1.52, "yellow", 0.01, "hook_block")
    k.ring(tx, y, 1.22, 0.08, 0.025, "steel", "y", 12, 4, "hook")
    for dx, dy in ((-0.45, -0.35), (0.45, -0.35), (-0.45, 0.35), (0.45, 0.35)):
        k.cyl((tx, y, 1.15), (tx + dx, y + dy, 0.75), 0.01, "black", 4, "sling")
    with k.at(tx, y, 0.0, 0.0):
        kb.crate(k, 1.0, 0.8, 0.75, "navy")
    # floodlights under the girder
    for x in (-3.0, 3.0):
        k.box(x - 0.25, y - 0.2, 2.12, x + 0.25, y + 0.2, 2.3, "steel_dark", 0.0, "flood")
        k.box(x - 0.2, y - 0.15, 2.11, x + 0.2, y + 0.15, 2.12, "lamp", 0.0, "flood_lamp")


def booth(k):
    """The dock master's booth: a low-walled glass cabin with a console looking east over the pool."""
    x0, y0, x1, y1 = -8.85, 6.0, -6.5, 7.9
    k.box(x0, y0, 0.0, x1, y1, 0.12, "hull_dark", 0.0, "booth_floor")
    zt = 2.35
    walls = ((x0, y0, x1, y0 + 0.1), (x0, y1 - 0.1, x1, y1), (x1 - 0.1, y0, x1, y1), (x0, y0, x0 + 0.1, y1))
    for i, (a, b, c, d) in enumerate(walls):
        if i == 0:     # the south side: a door gap at its east end
            k.box(a, b, 0.12, c - 0.9, d, 1.0, "cream", 0.01, "booth_wall")
            k.box(a, b, 1.0, c - 0.9, d, 1.05, "hull_dark", 0.0, "booth_sill")
            k.box(a + 0.02, b + 0.03, 1.05, c - 0.92, d - 0.03, zt - 0.05, "glass", 0.0, "booth_glass")
            k.box(c - 0.95, b, 0.12, c - 0.9, d, zt, "hull_dark", 0.0, "booth_post")
            continue
        k.box(a, b, 0.12, c, d, 1.0, "cream", 0.01, "booth_wall")
        k.box(a, b, 1.0, c, d, 1.05, "hull_dark", 0.0, "booth_sill")
        if i != 3:
            k.box(a + 0.02, b + 0.02, 1.05, c - 0.02, d - 0.02, zt - 0.05, "glass", 0.0, "booth_glass")
        else:
            k.box(a, b, 1.05, c, d, zt - 0.05, "liner", 0.0, "booth_back")
    for x in (x0, x1 - 0.1):
        for y in (y0, y1 - 0.1):
            k.box(x, y, 0.12, x + 0.1, y + 0.1, zt, "hull_dark", 0.0, "booth_post")
    for (a, b, c, d) in walls:
        k.box(a, b, zt - 0.08, c, d, zt, "hull_dark", 0.0, "booth_frame_top")
    # the console along the east glass, the chair, a wall screen on the back
    with k.at(x1 - 0.5, (y0 + y1) / 2, -90.0, 0.12):
        kb.console(k, 1.8, ("sonar", "map", "text"), "hull_light")
    k.quad((x0 + 0.11, (y0 + y1) / 2, 1.6), 1.2, 0.7, 90.0, "screen_map", 0.0, "booth_board")
    k.box(x0 + 0.1, (y0 + y1) / 2 - 0.65, 1.2, x0 + 0.13, (y0 + y1) / 2 + 0.65, 2.0, "gunmetal", 0.0, "booth_board_case")
    k.dome(x1 - 0.2, y1 - 0.2, zt, 0.1, 0.12, "lamp_red", 12, "booth_lamp")


def workbench(k, w=2.2):
    """A heavy workbench against a wall (+y): a steel top, a vice, drawers, a tool board on the wall behind."""
    k.box(-w / 2, -0.4, 0.85, w / 2, 0.4, 0.92, "steel", 0.01, "bench_top")
    k.box(-w / 2 + 0.02, -0.36, 0.0, -w / 2 + 0.55, 0.38, 0.85, "hull_light", 0.01, "bench_drawers")
    for i in range(4):
        k.box(-w / 2 + 0.06, -0.38, 0.06 + i * 0.2, -w / 2 + 0.51, -0.36, 0.22 + i * 0.2, "steel_dark", 0.0, "bench_drawer")
    k.box(w / 2 - 0.06, -0.36, 0.0, w / 2 - 0.02, 0.38, 0.85, "steel_dark", 0.0, "bench_leg")
    k.box(-w / 2 + 0.55, 0.3, 0.15, w / 2 - 0.06, 0.38, 0.85, "hull_light", 0.0, "bench_back")
    k.box(0.4, -0.38, 0.92, 0.62, -0.18, 1.08, "steel_dark", 0.0, "vice")
    k.cyl((0.51, -0.5, 1.0), (0.51, -0.38, 1.0), 0.02, "steel", 6, "vice_screw")
    k.box(-0.3, -0.2, 0.92, 0.1, 0.1, 1.05, "orange", 0.01, "toolbox")
    k.box(-0.6, -0.25, 0.92, -0.45, 0.0, 0.97, "red", 0.0, "rag")
    # the tool board on the wall: pegboard with spanners, a saw, a coil of line
    k.box(-w / 2 + 0.1, 0.36, 1.15, w / 2 - 0.1, 0.4, 2.1, "cream", 0.0, "tool_board")
    for i in range(7):
        x = -w / 2 + 0.3 + i * 0.25
        k.box(x - 0.02, 0.34, 1.35, x + 0.02, 0.36, 1.35 + 0.15 + 0.05 * (i % 3), "steel_dark", 0.0, "spanner")
    k.ring(w / 2 - 0.45, 0.33, 1.75, 0.18, 0.035, "orange", "y", 16, 6, "line_coil")
    k.box(-w / 2 + 0.3, 0.34, 1.75, -w / 2 + 0.9, 0.36, 1.85, "steel", 0.0, "saw")
    k.box(-w / 2 + 0.3, 0.33, 1.73, -w / 2 + 0.45, 0.35, 1.9, "red", 0.0, "saw_grip")


def bowser(k):
    """A fuel bowser along local x: a tank on a wheeled chassis, a hose reel, a hazard band, a cab end."""
    k.box(-1.3, -0.55, 0.3, 1.3, 0.55, 0.45, "hull_dark", 0.01, "bowser_chassis")
    for x in (-0.9, 0.9):
        for y in (-0.55, 0.55):
            k.cyl((x, y - 0.08, 0.28), (x, y + 0.08, 0.28), 0.28, "rubber", 14, "bowser_wheel")
    k.cyl((-1.1, 0, 1.0), (0.8, 0, 1.0), 0.55, "orange", 20, "bowser_tank")
    k.disc(-1.1, 0, 1.0, 0.55, "orange", "x", 20, 0.04, "bowser_endplate")
    k.disc(0.8, 0, 1.0, 0.55, "orange", "x", 20, 0.04, "bowser_endplate")
    k.cyl((-0.2, 0, 1.0), (0.0, 0, 1.0), 0.57, "hazard", 20, "bowser_band")
    k.column(-0.5, 0, 0.15, 1.5, 1.65, "steel", 12, name="bowser_manhole")
    k.box(0.85, -0.5, 0.45, 1.3, 0.5, 1.3, "hull_light", 0.02, "bowser_pump")
    k.ring(1.31, 0, 0.88, 0.25, 0.07, "black", "x", 18, 8, "bowser_hose")


def tank_station(k):
    """Air and fuel tanks against a wall (+y), along local x: three tall tanks, a manifold, two hose reels."""
    for i, (x, m) in enumerate(((-1.4, "yellow"), (-0.55, "yellow"), (0.35, "orange"))):
        k.turned(x, 0.0, [(0.0, 0.36), (2.0, 0.36), (2.2, 0.24), (2.26, 0.0)], m, 20, "station_tank")
        k.column(x, 0.0, 0.37, 0.3, 0.42, "hazard", 20, name="station_band")
        k.pipe([(x, 0.0, 2.26), (x, 0.0, 2.45), (x, 0.38, 2.45)], 0.04, "steel_dark", "station_pipe")
    k.cyl((-1.7, -0.45, 1.1), (1.4, -0.45, 1.1), 0.05, "steel_dark", 8, "manifold")
    for x in (-1.4, -0.55, 0.35):
        k.cyl((x, -0.36, 1.1), (x, -0.45, 1.1), 0.05, "steel", 8, "manifold_tap")
    for x in (1.0, 1.55):
        k.box(x - 0.25, -0.05, 0.0, x + 0.25, 0.3, 1.4, "hull_dark", 0.01, "reel_stand")
        k.ring(x, -0.2, 1.0, 0.28, 0.08, "black" if x < 1.2 else "orange", "y", 18, 8, "reel_hose")
        k.cyl((x, -0.05, 1.0), (x, -0.3, 1.0), 0.1, "steel", 10, "reel_hub")
    k.disc(-0.95, -0.48, 1.45, 0.1, "white", "y", 14, 0.02, "station_gauge")


def power_cabinets(k, n=3):
    """Shore-power cabinets for the craft (+y the wall): lamps, a meter, a thick cable coiled on a hook."""
    w = 0.65
    for i in range(n):
        x = -n * w / 2 + i * w + w / 2
        k.box(x - w / 2 + 0.01, -0.3, 0.0, x + w / 2 - 0.01, 0.3, 1.9, "hull_light", 0.01, "power_cab")
        k.box(x - w / 2 + 0.05, -0.31, 0.1, x + w / 2 - 0.05, -0.3, 1.8, "cream", 0.0, "power_door")
        k.quad((x, -0.315, 1.45), 0.4, 0.22, 0.0, "screen_graph", 0.0, "power_meter")
        for j, m in enumerate(("glow_green", "glow_amber", "glow_red")):
            k.box(x - 0.18 + j * 0.12, -0.32, 1.66, x - 0.12 + j * 0.12, -0.31, 1.72, m, 0.0, "power_lamp")
        k.box(x - 0.05, -0.33, 0.8, x + 0.05, -0.3, 1.0, "red", 0.0, "power_handle")
    k.ring(n * w / 2 + 0.35, -0.1, 1.2, 0.3, 0.06, "black", "y", 18, 8, "power_cable_coil")
    k.box(n * w / 2 + 0.3, 0.2, 1.4, n * w / 2 + 0.4, 0.3, 1.6, "steel", 0.0, "coil_hook")


def railing_run(k, pts):
    kb.railing(k, pts, 1.05, "yellow")


def roof(k):
    """The roof's cap: a big two-leaf cargo hatch over the pool, hazard-bordered, its hinges and rams; vents, beacons,
    a winch house."""
    z, h = k.roof_z, k.roof_half
    with k.group("Shell_Roof"):
        x0, x1, y0, y1 = -3.2, 3.2, -4.0, 6.0
        k.box(x0 - 0.45, y0 - 0.45, z, x1 + 0.45, y1 + 0.45, z + 0.18, "hull_dark", 0.02, "hatch_coaming")
        k.box(x0 - 0.47, y0 - 0.47, z + 0.04, x1 + 0.47, y1 + 0.47, z + 0.14, "hazard", 0.0, "hatch_band")
        for s in (-1, 1):
            a, b = (x0, 0.0) if s < 0 else (0.0, x1)
            k.box(a + 0.03, y0, z + 0.18, b - 0.03, y1, z + 0.32, "hull", 0.02, "hatch_leaf")
            for i in range(5):
                yy = y0 + 0.9 + i * 2.05
                k.box(a + 0.15, yy - 0.08, z + 0.32, b - 0.15, yy + 0.08, z + 0.4, "rib", 0.0, "leaf_rib")
            xe = x0 - 0.2 if s < 0 else x1 + 0.2
            for yy in (y0 + 1.0, (y0 + y1) / 2, y1 - 1.0):
                k.cyl((xe, yy - 0.3, z + 0.3), (xe, yy + 0.3, z + 0.3), 0.12, "steel_dark", 10, "hatch_hinge")
        k.box(-0.03, y0, z + 0.32, 0.03, y1, z + 0.36, "black", 0.0, "hatch_seam")
        for x in (-h + 0.7, h - 0.7):
            for y in (-h + 0.7, h - 0.7):
                k.column(x, y, 0.06, z, z + 1.0, "steel", 8, name="mast")
                k.ball(x, y, z + 1.05, 0.11, "glow_amber" if y > 0 else "glow_red", 1.0, 10, "beacon")
        for x in (-h + 1.6, h - 1.6):
            k.obox((x, -h + 1.4, z + 0.25), (1.4, 0.8, 0.5), 0, "hull_dark", 0.03, "vent")
            for i in range(5):
                k.obox((x - 0.5 + i * 0.25, -h + 0.99, z + 0.25), (0.1, 0.02, 0.36), 0, "black", 0.0, "vent_slot")
        k.box(4.6, 2.0, z, 6.4, 4.4, z + 1.1, "hull_light", 0.03, "winch_house")
        k.box(4.58, 2.4, z + 0.3, 4.6, 4.0, z + 0.8, "hazard", 0.0, "winch_band")
        k.cyl((5.5, 4.4, z + 0.55), (5.5, 4.9, z + 0.55), 0.35, "yellow", 16, "winch_drum")


def build(k):
    df.extra_materials(k)
    n = len(k.parts)
    I = k.shell(2, floor="floor_cream", lining="liner", doors_at=(-5.0, 5.0)) # a door at each cell's edge
    pad, fl = k.parts[n], k.parts[n + 1]
    assert pad.name.startswith("pad") and fl.name.startswith("floor"), (pad.name, fl.name)
    df.cut_box(k, pad, PX0, PY0, PX1, PY1)
    df.cut_box(k, fl, PX0, PY0, PX1, PY1)
    pool(k)
    roof(k)
    # our own Triton, afloat at the dock: a node of its own ("Craft_Triton", its pivot at the dock on the water line)
    # that Godot shows while a craft is in the pen and hides when it is out
    dx, dy = (PX0 + PX1) / 2, (PY0 + PY1) / 2
    with k.group("Craft_Triton", origin=(dx, dy, WATER_Z)):
        with k.at(dx, dy, 0.0, WATER_Z):
            triton(k)
    # where the craft floats: its bow to the north (the empty's -y axis), at the water line
    df.marker(k, "Craft_Dock", (PX0 + PX1) / 2, (PY0 + PY1) / 2, WATER_Z, 180.0,
              {"length": PY1 - PY0, "width": PX1 - PX0, "water_z": WATER_Z, "depth": -DEPTH})
    # deck markings: yellow walk lines on the side decks
    for x in (-5.0, 5.0):
        k.box(x - 0.06, -8.0, 0.0, x + 0.06, 7.8, 0.006, "yellow", 0.0, "deck_line")
    k.box(-3.8, -7.6, 0.0, 3.8, -7.48, 0.006, "yellow", 0.0, "deck_line")
    # docking clamps: two each side, and the gangway on the east side
    for x, s in ((PX0, -1), (PX1, 1)):
        for y in (-1.6, 4.0):
            with k.at(x + s * 0.2, y, 90.0 if s < 0 else -90.0):
                clamp(k)
    with k.at(PX1 + 0.75, 1.5, -90.0):
        gangway(k, 1.5)
    k.spot(PX1 + 1.8, 1.5, toward=(PX1 + 1.1, 1.5))
    k.spot(PX0 - 2.1, -1.6, toward=(PX0 - 1.0, -1.6))
    k.spot(PX1 + 2.1, 4.0, toward=(PX1 + 1.0, 4.0))
    # catwalk rails along the pool's edges (gaps at the clamps, the gangway and the lanes from the doors)
    e = 0.45
    railing_run(k, [(PX0 - e, PY0 + 0.3), (PX0 - e, -2.4)])
    railing_run(k, [(PX0 - e, -0.8), (PX0 - e, 3.2)])
    railing_run(k, [(PX0 - e, 4.8), (PX0 - e, PY1 - 0.3)])
    railing_run(k, [(PX1 + e, PY0 + 0.3), (PX1 + e, -2.4)])
    railing_run(k, [(PX1 + e, 2.3), (PX1 + e, 3.2)])
    railing_run(k, [(PX1 + e, 4.8), (PX1 + e, PY1 - 0.3)])
    railing_run(k, [(PX0 + 0.3, PY1 + e), (-0.9, PY1 + e)])
    railing_run(k, [(0.9, PY1 + e), (PX1 - 0.3, PY1 + e)])
    # the gantry crane over the south deck
    crane(k)
    k.spot(CRANE_CAB_X, CRANE_Y + 1.7, toward=(CRANE_CAB_X, CRANE_Y + 0.85))
    # the dock master's booth in the north-west
    booth(k)
    k.spot(-7.65, 6.95, toward=(-6.9, 6.95))
    # west wall, between its doors: the workbench; south-west corner (between the south and west doors): shelves
    x, y, yaw = k.on_wall("W", -2.4)
    with k.at(x + 0.4, y, yaw):
        workbench(k, 2.2)
    k.spot(-7.85, -2.4, toward=(-8.75, -2.4))
    x, y, yaw = k.on_wall("S", -7.0)
    with k.at(x, y + 0.25, yaw):
        kb.shelf(k, 1.2, 0.45, 1.9, 4, True, 11)
    x, y, yaw = k.on_wall("W", -6.9)
    with k.at(x + 0.25, y, yaw):
        kb.shelf(k, 1.2, 0.45, 1.9, 4, True, 21)
    k.spot(-7.3, -7.3, toward=(-8.2, -8.2))
    # the south deck: pallets of torpedoes and stores for the craft either side of the lane
    with k.at(-2.4, -8.0, 0.0):
        k.box(-1.1, -0.6, 0.0, 1.1, 0.6, 0.12, "wood", 0.0, "pallet")
        for i, z in enumerate((0.33, 0.33, 0.68)):
            yy = (-0.25, 0.25, 0.0)[i]
            df.torpedo(k, (-1.0, yy, z), (1.0, yy, z), 0.2, "hull_light", "orange", "yellow")
        for xx in (-0.6, 0.6):
            k.box(xx - 0.06, -0.5, 0.12, xx + 0.06, 0.5, 0.2, "steel_dark", 0.0, "pallet_chock")
    with k.at(2.6, -8.0, 0.0, 0.0):
        k.box(-1.1, -0.6, 0.0, 1.1, 0.6, 0.12, "wood", 0.0, "pallet")
        for (cx, cy, cz, w) in ((-0.5, 0.0, 0.12, 0.9), (0.5, 0.0, 0.12, 0.9), (0.0, 0.0, 0.72, 0.9)):
            with k.at(cx, cy, 0.0, cz):
                kb.crate(k, w, 1.0, 0.6, "hull_dark" if cz < 0.5 else "navy")
    k.spot(2.6, -6.95, toward=(2.6, -8.0))
    # south-east: the fuel bowser; east wall north of the door: the air and fuel tanks
    with k.at(7.4, -1.9, 90.0):     # between the east doors
        bowser(k)
    x, y, yaw = k.on_wall("E", 1.7)
    with k.at(x - 0.45, y, yaw):
        tank_station(k)
    k.spot(7.4, 1.4, toward=(8.6, 1.4))
    # north-east: shore power cabinets on the north wall; north deck: hose reel by the bow
    x, y, yaw = k.on_wall("N", 1.6)     # between the north doors
    with k.at(x, y - 0.3, yaw):
        power_cabinets(k, 3)
    k.spot(1.6, 7.9, yaw=180.0)
    x, y, yaw = k.on_wall("N", -2.2)
    with k.at(x, y, yaw):
        kb.wall_pipes(k, -1.8, 1.8, 2.1, 2, 0.06, 0.16)
    x, y, yaw = k.on_wall("S", 2.0)
    with k.at(x, y, yaw):
        kb.wall_pipes(k, -2.0, 2.0, 2.1, 2, 0.06, 0.16, ("steel_dark", "orange"))
    # lamps: strips over the side decks, light markers
    for x in (-6.5, 6.5):
        for y in (-3.0, 3.0):
            kb.ceiling_lamp(k, x, y, 2.6, 1.4)
            k.light(x, y, 2.3, (255, 220, 170), 90.0, 8.0)
    k.light(0.0, -7.5, 2.0, (255, 220, 170), 70.0, 7.0)
    for y in (-1.5, 4.0):     # strip lamps hung over the pool, a cool light on the water
        kb.ceiling_lamp(k, 0.0, y, 2.6, 1.6)
        k.light(1.2, y, 2.4, (200, 230, 255), 80.0, 8.0)
    k.light(0.0, 7.6, 2.2, (255, 220, 170), 60.0, 6.0)
    k.focus = (0.6, 1.2, 0.6)
    k.view = {"close": 9.5, "close_azimuth": 40.0, "close_elevation": 32.0}
