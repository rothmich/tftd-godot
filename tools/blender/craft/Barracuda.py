"""The Barracuda: X-COM's small, fast two-seat interceptor, modelled after its UFOpaedia painting (and the base's
little picture of it).

A long low dart about 14 m long: a slender faceted forebody ending in a flat spoon of a nose that glows at its tip,
two long smoky teardrop canopies in tandem, sunk in framed wells on the deck, a dark round port on the nose, a higher and wider slab-sided engine block over the aft 40%, a broad
T-bar of swept wings hung below that block on rows of glowing green propulsor vanes, glowing pods at the wingtips with
yellow-and-black checker bands, stub hydroplanes at mid length with orange tip lights over a second green slot, and two
raked keel fins. A sea-teal alloy, lighter and bluer on the top faces.

Script coordinates: x starboard, y forward (the bow at y = +7), z up with the keel line near z = 0.25.
"""
import math
from mathutils import Vector
from craft_kit import section, ring_materials, lerp, ramp, GLOW, GLOW_SOFT

NAME = "BARRACUDA"

L = 14.0
BOW, STERN = 7.0, -7.0


def materials(k):
    k.material("hull", (22, 94, 96), 0.5, 0.35)              # the painting's saturated sea-teal
    k.material("hull_top", (50, 130, 142), 0.5, 0.3)         # the lighter blue-teal of the top faces
    k.material("hull_dark", (16, 68, 74), 0.5, 0.4)          # keel fins, the undersides of the wings
    k.material("recess", (8, 30, 34), 0.5, 0.5)              # grooves, slots, hatches
    k.material("well", (14, 46, 52), 0.5, 0.45)              # the framed wells the canopies sit in
    k.material("canopy", (20, 40, 48), 0.35, 0.06)           # dark smoky glass
    k.material("nose_glow", (246, 222, 64), 0.0, 0.4, GLOW)  # the emitter in the nose: yellow ...
    k.material("nose_edge", (250, 138, 26), 0.0, 0.4, GLOW)  # ... shading to orange at its edge
    k.material("tip_glow", (255, 150, 20), 0.0, 0.4, GLOW)   # the wingtip pods and the stubs' tips
    k.material("vane_glow", (80, 230, 60), 0.0, 0.4, GLOW)   # the green propulsor vanes
    k.material("grille_glow", (60, 170, 150), 0.0, 0.5, GLOW_SOFT)   # the dim exhaust in the stern
    k.material("check_yellow", (232, 196, 40), 0.2, 0.45)
    k.material("check_black", (16, 18, 18), 0.2, 0.5)
    k.material("pod_rim", (30, 52, 54), 0.7, 0.3)


# --- the forebody: the faceted dart from stern to the spoon of the nose ----------------------------------------------

def fore_params(y):
    """Half width, deck height, bottom height of the forebody at y."""
    if y < -1.9:                                               # narrow under the block, where the vanes are
        hw = lerp(1.3, 1.45, (y - STERN) / (-1.9 - STERN))
    elif y < -0.8:
        hw = ramp(y, -1.9, -0.8, 1.45, 1.86)
    elif y < 1.2:
        hw = 1.86
    elif y < 5.0:
        hw = lerp(1.86, 1.36, (y - 1.2) / 3.8)
    else:                                                      # the rounded spoon of the nose
        f = (y - 5.0) / (BOW - 5.0)
        hw = 1.36 * math.sqrt(max(0.0, 1.0 - f ** 2.2))
    top = ramp(y, 1.2, 7.6, 2.0, 1.3)
    bot = ramp(y, 0.8, 7.2, 0.1, 0.58)
    return max(hw, 0.12), top, bot


GROOVE_END = 0.6          # where the spine groove ends, under the rear canopy's frame


def fore_half(y):
    hw, top, bot = fore_params(y)
    h = top - bot
    g = 0.07 * ramp(y, GROOVE_END - 0.45, GROOVE_END, 1.0, 0.0)  # the spine groove ends under the rear canopy's frame
    return [(0.0, top - g), (0.12, top - g), (0.2, top), (hw * 0.7, top), (hw, top - 0.3 * h),
            (hw, bot + 0.42 * h), (hw * 0.62, bot), (0.0, bot - 0.04)]


FORE_FACES = ["recess", "recess", "hull_top", "hull_top", "hull", "hull", "hull_dark"]


def forebody(k):
    ys = [STERN + 0.02]
    y = STERN + 0.02
    while y < 4.8:
        y += 0.45
        ys.append(min(y, 4.8))
    ys += [5.2, 5.6, 5.95, 6.25, 6.45, 6.62, 6.76, 6.87, 6.94, 6.98, 6.995]
    ys = sorted(set(ys + [GROOVE_END]))
    aft = [y for y in ys if y <= GROOVE_END]
    body = [y for y in ys if GROOVE_END <= y <= 6.25]
    tip = [y for y in ys if y >= 6.25]
    # the spine groove runs from the block to the rear canopy's frame; ahead of it the deck is whole
    k.loft([section(fore_half(y), y) for y in aft], "hull", ring_mats=ring_materials(FORE_FACES), cap1=False,
           name="forebody")
    k.loft([section(fore_half(y), y) for y in body], "hull", cap0=False, cap1=False, name="forebody_fwd",
           ring_mats=ring_materials(["hull_top"] * 4 + FORE_FACES[4:]))
    # the emitter: the spoon's front glows yellow, its lower lip orange round the edge; its deck stays hull
    k.loft([section(fore_half(y), y) for y in tip], "hull", cap0=False, name="nose_tip", cap_mat="nose_glow",
           ring_mats=ring_materials(["hull_top"] * 4 + ["nose_edge"] * 3))


# --- the engine block over the aft 40% -------------------------------------------------------------------------------

BLOCK_FRONT = -0.9


def block_half(y):
    t = ramp(y, BLOCK_FRONT - 0.9, BLOCK_FRONT, 0.0, 1.0)      # 0 on the block, 1 at its sloped front
    r = ramp(y, STERN + 0.12, STERN, 0.0, 1.0)                  # the stern's rounded edge
    W = lerp(2.2, 1.8, t) - 0.1 * r
    T = lerp(2.58, 1.94, t) - 0.1 * r
    B = lerp(1.36, 1.3, t) + 0.08 * r          # hung high: the intakes under it are nearly as tall as its flank
    g = 0.08
    return [(0.0, T - g), (0.13, T - g), (0.22, T), (W - 0.34, T), (W - 0.06, T - 0.1), (W, T - 0.36),
            (W, B + 0.2), (W - 0.14, B), (0.0, B)]


def block(k):
    ys = [STERN, STERN + 0.05, STERN + 0.12, -6.0, -5.0, -4.0, -3.0, -2.2, BLOCK_FRONT - 0.9, BLOCK_FRONT - 0.6,
          BLOCK_FRONT - 0.3, BLOCK_FRONT - 0.1, BLOCK_FRONT]
    rings = [section(block_half(y), y) for y in ys]
    rm = ring_materials(["recess", "recess", "hull_top", "hull_top", "hull", "hull", "hull", "hull_dark"])
    k.loft(rings, "hull", ring_mats=rm, name="block", cap_mat="hull")
    # seams across the top: the block is built in three sections
    for y in (-2.5, -4.6):
        k.box(-2.02, y - 0.04, 2.57, 2.02, y + 0.04, 2.6, "recess", name="seam")
    # the engraved hatches and the U-shaped mark on the block's flanks (both sides)
    k.box(2.19, -3.9, 1.55, 2.22, -3.1, 1.95, "recess", mirror=True, name="hatch")
    k.box(2.19, -5.7, 1.5, 2.22, -5.55, 2.05, "recess", mirror=True, name="mark")
    k.box(2.19, -6.3, 1.5, 2.22, -6.15, 2.05, "recess", mirror=True, name="mark")
    k.box(2.19, -6.3, 1.5, 2.22, -5.55, 1.6, "recess", mirror=True, name="mark")
    k.box(1.2, -2.0, 2.59, 1.75, -1.3, 2.61, "recess", mirror=True, name="vent")
    # the stern: a recessed exhaust grille, dimly glowing
    k.box(-1.5, STERN - 0.04, 1.45, 1.5, STERN + 0.05, 2.15, "recess", name="grille")
    for i in range(7):
        x = -1.3 + i * 2.6 / 6
        k.box(x - 0.08, STERN - 0.02, 1.52, x + 0.08, STERN + 0.06, 2.08, "grille_glow", name="grille_bar")


# --- wings, vanes and pods -------------------------------------------------------------------------------------------

ROOT_X, TIP_X = 1.2, 5.25
ROOT_LE, ROOT_TE = -1.5, -5.9
SWEEP = math.radians(38)
ROOT_Z, TIP_Z = 0.24, -0.12


def wing_at(x):
    """Leading edge y, trailing edge y, middle height and thickness of the wing at x."""
    f = (x - ROOT_X) / (TIP_X - ROOT_X)
    le = ROOT_LE - (x - ROOT_X) * math.tan(SWEEP)
    chord = lerp(ROOT_TE - ROOT_LE, (ROOT_TE - ROOT_LE) * 0.35, f)
    return le, le + chord, lerp(ROOT_Z, TIP_Z, f), lerp(0.3, 0.12, f)


def wings(k):
    droop = Vector((-(TIP_Z - ROOT_Z), 0, TIP_X - ROOT_X)).normalized()   # the wing's up, tilted with its droop
    secs = []
    for x in (ROOT_X, 2.2, 3.2, 4.2, 4.75, TIP_X):
        le, te, z, th = wing_at(x)
        secs.append(((x, le, z), (x, te, z), th, droop))
    k.foil(secs, "hull_top", mirror=True, name="wing", under="hull_dark")
    # panel lines on the wing's top: a seam along the span and two across
    for x in (2.6, 3.8):
        le, te, z, th = wing_at(x)
        with k.at(x, (le + te) / 2, z + th * 0.38, roll=-math.degrees(math.atan2(ROOT_Z - TIP_Z, TIP_X - ROOT_X))):
            k.box(-0.03, (le - te) / 2 * 0.8, -0.03, 0.03, (te - le) / 2 * 0.8, 0.03, "recess", mirror=True,
                  name="wing_seam")
    # the underside darker: a thin plate a hair below (keeps the top colour clean)
    # the checker band just inboard of each tip: two rows of yellow and black squares on top
    for ci in range(4):
        for ri in range(2):
            x0 = 4.3 + ri * 0.22
            le, te, z, th = wing_at(x0 + 0.11)
            ch = te - le
            ya = le + ch * (0.12 + ci * 0.19)
            yb = ya + ch * 0.19
            zc = z + th * 0.42
            m = "check_yellow" if (ci + ri) % 2 == 0 else "check_black"
            with k.at(x0 + 0.11, (ya + yb) / 2, zc, roll=-math.degrees(math.atan2(ROOT_Z - TIP_Z, TIP_X - ROOT_X))):
                k.box(-0.11, (ya - yb) / 2, -0.03, 0.11, (yb - ya) / 2, 0.025, m, mirror=True, name="check")
    # the glowing pod at each tip, in a dark rim
    le, te, z, th = wing_at(TIP_X)
    yc = (le + te) / 2 - 0.1
    k.ball(TIP_X + 0.05, yc, z, 0.24, "pod_rim", scale=(1.0, 3.0, 0.9), segs=14, rings=7, mirror=True, name="pod")
    k.ball(TIP_X + 0.07, yc - 0.25, z, 0.235, "tip_glow", scale=(1.05, 2.4, 0.95), segs=14, rings=7, mirror=True,
           name="pod_glow")
    # the propulsor vanes: a row of glowing green slats from the wing root up to the block's underside
    # three tall intakes a side, as the painting has them: slender bars of nearly even width standing the whole
    # height from the wing to the block's underside, flared a little at the foot, tucked in under the block's
    # overhang (outer face at x 2.0, inside the flank at 2.2), with a black bay right behind them so the gaps read dark
    k.box(1.2, -1.95, 0.2, 1.62, -5.25, 1.35, "recess", mirror=True, name="vane_bay")
    for y in (-2.55, -3.55, -4.55):
        k.foil([((1.8, y + 0.32, 0.22), (1.8, y - 0.32, 0.22), 0.4, (1, 0, 0)),
                ((1.8, y + 0.24, 0.36), (1.8, y - 0.24, 0.36), 0.38, (1, 0, 0)),
                ((1.8, y + 0.2, 0.6), (1.8, y - 0.2, 0.6), 0.37, (1, 0, 0)),
                ((1.8, y + 0.18, 1.33), (1.8, y - 0.18, 1.33), 0.36, (1, 0, 0))], "vane_glow", mirror=True,
               name="vane")


# --- stub hydroplanes, the mid-flank slot and the keel fins ----------------------------------------------------------

def stubs(k):
    up = (0, 0, 1)
    secs = [((1.5, 0.25, 0.98), (1.5, -1.45, 0.98), 0.2, up),
            ((2.4, -0.35, 0.95), (2.4, -1.55, 0.95), 0.14, up),
            ((3.15, -0.95, 0.92), (3.15, -1.62, 0.92), 0.09, up)]
    k.foil(secs, "hull", mirror=True, name="stub")
    # the stubs' tips carry small orange lights, as the base picture has them (with the checker inboard)
    k.ball(3.17, -1.28, 0.92, 0.11, "pod_rim", scale=(1, 3.6, 1), segs=10, rings=5, mirror=True, name="stub_tip")
    k.ball(3.21, -1.38, 0.92, 0.105, "tip_glow", scale=(1.05, 2.6, 1.05), segs=10, rings=5, mirror=True,
           name="stub_light")
    for i in range(3):
        m = "check_yellow" if i % 2 == 0 else "check_black"
        y0 = -1.0 - i * 0.18
        k.box(2.55, y0 - 0.18, 0.97, 2.85, y0, 1.0, m, mirror=True, name="stub_check")
    # the second green slot, let into the flank under the stubs
    k.box(1.72, 0.7, 0.36, 1.87, -0.9, 1.2, "recess", mirror=True, name="slot")
    for i in range(3):
        y = 0.45 - i * 0.5
        k.box(1.76, y - 0.09, 0.42, 1.9, y + 0.09, 1.14, "vane_glow", mirror=True, name="slot_vane")


def keels(k):
    side = (1, 0, 0)
    k.foil([((0, 1.1, 0.4), (0, -0.9, 0.4), 0.3, side),
            ((0, 0.45, -0.1), (0, -1.0, -0.1), 0.26, side),
            ((0, -0.25, -0.55), (0, -1.05, -0.55), 0.16, side)], "hull_dark", name="keel")
    k.ball(0, -0.65, -0.55, 0.08, "hull_dark", scale=(1, 5, 1), segs=8, rings=4, name="keel_tip")
    k.foil([((0, 3.4, 0.55), (0, 2.3, 0.55), 0.18, side),
            ((0, 2.75, 0.12), (0, 2.25, 0.12), 0.1, side)], "hull_dark", name="keel_fwd")


# --- canopies and deck details ---------------------------------------------------------------------------------------

CANOPY_X = 0.0           # on the centreline, the spine groove running up to the rear one
CANOPY_L, CANOPY_W = 1.82, 0.86   # each about 13% of the length, twice as long as wide


def teardrop_half(t):
    """Half width (0..1) of a canopy's plan at t (0 the front, 1 the back): a round bulb forward, tapering aft."""
    u = t ** 0.62
    return math.sqrt(max(0.0, 1.0 - (2.0 * u - 1.0) ** 2))


def teardrop(k, x, yc, z, length, width, height, mat, name, n=14, segs=10):
    """A teardrop dome standing on z (a height, or a function of y so it follows a sloping deck): rings across it
    from the bow-ward tip to the aft tip, each a half ellipse."""
    rings = []
    for i in range(n + 1):
        t = i / n
        hw = max(0.012, width / 2 * teardrop_half(t))
        hh = max(0.008, height * teardrop_half(t))
        y = yc + length / 2 - t * length
        zy = z(y) if callable(z) else z
        rings.append([Vector((x + hw * math.cos(math.pi * j / segs), y, zy + hh * math.sin(math.pi * j / segs)))
                      for j in range(segs + 1)])
    return k.loft(rings, mat, name=name, sharp=50)


def canopies(k):
    for yc in (3.3, 1.38):
        # the frame: a low teardrop rim, the dark well inside it, the glass bulging out of the well; all three
        # follow the deck's slope along their length, so the rim sits evenly on the deck all round
        def deck(y, d):
            return fore_params(y)[1] - d
        teardrop(k, CANOPY_X, yc, lambda y: deck(y, 0.03), CANOPY_L + 0.26, CANOPY_W + 0.22, 0.08, "hull_top",
                 "canopy_frame")
        teardrop(k, CANOPY_X, yc, lambda y: deck(y, 0.02), CANOPY_L + 0.1, CANOPY_W + 0.08, 0.12, "well",
                 "canopy_well")
        teardrop(k, CANOPY_X, yc, lambda y: deck(y, 0.02), CANOPY_L, CANOPY_W, 0.4, "canopy", "canopy")
    # the dark round port in the nose's deck, as the base picture has it, in a rim
    hw, top, bot = fore_params(5.05)
    k.ball(0.0, 5.05, top - 0.06, 0.44, "pod_rim", scale=(1, 1, 0.3), segs=20, rings=4, zcut=0.0, name="port_rim")
    k.ball(0.0, 5.05, top - 0.05, 0.34, "canopy", scale=(1, 1, 0.42), segs=20, rings=5, zcut=0.0, name="port")
    # hatches and panel lines along the deck and flanks
    for y in (4.6, 0.3):
        hw, top, bot = fore_params(y)
        k.box(0.35, y - 0.03, top - 0.01, hw * 0.68, y + 0.03, top + 0.012, "recess", mirror=True, name="seam")
    k.box(0.45, -0.35, 1.99, 0.95, 0.2, 2.01, "recess", mirror=True, name="hatch")
    for y0, y1 in ((3.9, 3.2), (2.6, 1.9)):
        hw, top, bot = fore_params((y0 + y1) / 2)
        k.box(hw - 0.01, y1, bot + 0.42 * (top - bot) + 0.05, hw + 0.02, y0, top - 0.32 * (top - bot) - 0.05,
              "recess", mirror=True, name="flank_panel")
    # a groove along each flank at the shoulder, from the nose to the block, and chevrons on the nose's deck
    ys = [y / 4.0 for y in range(-4, 25)]
    rings = []
    for y in ys:
        hw, top, bot = fore_params(y)
        zs = top - 0.3 * (top - bot)
        c = Vector((hw - 0.005, y, zs - 0.12))
        rings.append([c + Vector(d) for d in ((0.04, 0, 0.035), (0.04, 0, -0.035), (-0.02, 0, -0.035),
                                               (-0.02, 0, 0.035))])
    k.loft(rings, "recess", mirror=True, name="flank_groove")
    for y in (5.75, 6.1):
        hw, top, bot = fore_params(y)
        with k.at(0.3, y, top - 0.005, yaw=-35):
            k.box(0, -0.03, -0.02, hw * 0.55, 0.03, 0.02, "recess", name="chevron")
        with k.at(-0.3, y, top - 0.005, yaw=35):
            k.box(-hw * 0.55, -0.03, -0.02, 0, 0.03, 0.02, "recess", name="chevron")
    # the emitter glows in a dark ring round the nose: a lip below the spoon
    hw, top, bot = fore_params(6.0)
    k.box(-0.9, 5.4, bot - 0.02, 0.9, 5.45, bot + 0.02, "recess", name="nose_seam")


HARDPOINT_X, HARDPOINT_Y = 3.1, -4.0


def mounts(k):
    """Empties only, the hull is untouched: the two weapon hardpoints (the rules give the Barracuda 2 weapon slots)
    under the wings, Hardpoint_1 starboard and Hardpoint_2 port, at the wing's underside about a third of the chord
    back from its leading edge, where a launcher's pylon (its origin) bolts on and hangs below; and the propulsion:
    Engine_1 the exhaust grille in the stern, Engine_2 and Engine_3 the green propulsor vanes starboard and port."""
    le, te, z, th = wing_at(HARDPOINT_X)
    under = z - th * 0.5 + 0.003          # the foil is th thick at 30% of its chord, about where the pylon sits
    for i, side in enumerate((1, -1)):
        k.marker("Hardpoint_%d" % (i + 1), (side * HARDPOINT_X, HARDPOINT_Y, under))
    k.marker("Engine_1", (0.0, STERN - 0.05, 1.8))
    k.marker("Engine_2", (1.8, -3.55, 0.8))
    k.marker("Engine_3", (-1.8, -3.55, 0.8))


def build(k):
    materials(k)
    forebody(k)
    block(k)
    wings(k)
    stubs(k)
    keels(k)
    canopies(k)
    mounts(k)
    k.waterline(0.1 + (2.58 - 0.1) * 2.0 / 3.0)   # a third of the hull out of the water
