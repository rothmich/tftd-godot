"""Air Lock: the base's way in and out under the sea. A round dive pool in the middle of a steel-plated deck, its
water open to the sea below (Water_1), a yellow-black coaming and hand rail round it, a hoist on a gantry over it;
a decompression chamber, a rack of hard diving suits, air bottles and a compressor, crates of gear, and the lock's
control console (as the game's picture has it: a square hatch ringed in yellow and black)."""
import importlib.util, math, os, random

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_Air_Lock", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)

POOL_R = 1.25


def lined(k, profile, mat, name, n=96):
    """Revolve an annular section, including the two returns. Leave the diving aperture open."""
    import bmesh
    bm = bmesh.new()
    rings = [[bm.verts.new((r*math.cos(math.tau*i/n), r*math.sin(math.tau*i/n), z))
              for i in range(n)] for z, r in profile]
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for i in range(n):
            j = (i+1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0)


def pool(k):
    """The dive pool at the origin: a shaft down through the floor and the pad, lit blue, its water 0.3 m down."""
    R = POOL_R
    if getattr(k, "hydraulic", False):
        lined(k, [(-2.4, R), (-2.37, R-.018), (-2.32, R-.018), (-2.3, R),
                  (-1.98, R), (-1.965, R-.012), (-1.931, R-.012), (-1.916, R),
                  (-.4, R), (-.377, R-.012), (-.355, R-.012), (-.34, R),
                  (-.275, R), (-.275, R+.028), (-2.4, R+.028)], "hull_dark", "shaft")
    else:
        k.flip(k.turned(0, 0, [(-2.4, R), (0.0, R)], "hull_dark", 32, "shaft", caps=False))
    k.disc(0, 0, -2.4, R, "black", "z", 32, 0.02, "shaft_floor")                    # the open sea, far below
    for i in range(8):
        a = i * math.pi / 4
        k.obox((math.cos(a) * (R - 0.02), math.sin(a) * (R - 0.02), -1.0), (0.04, 0.25, 0.08), math.degrees(a) + 90, "glow_blue", 0.0, "shaft_lamp")
    k.water(0, 0, -0.3, r=R)
    # the coaming: a hazard-striped kerb round the hole, a steel lip
    if getattr(k, "hydraulic", False):
        lined(k, [(-.309, R-.008), (-.294, R-.017), (.274, R-.017),
                  (.303, R-.009), (.32, R+.012), (.32, R+.076), (.313, R+.1),
                  (.29, R+.12), (.053, R+.12), (.042, R+.113), (.028, R+.113),
                  (.015, R+.12), (-.04, R+.12), (-.069, R+.055), (-.309, R+.055)],
              "hazard", "coaming")
    else:
        k.flip(k.turned(0, 0, [(-0.3, R), (0.32, R)], "hazard", 32, "coaming_in", caps=False))
        k.turned(0, 0, [(0.0, R + 0.12), (0.3, R + 0.12), (0.32, R + 0.06), (0.32, 0.0)], "hazard", 32, "coaming")
        k.cut(k.parts[-1], 0, 0, R)
    k.ring(0, 0, 0.32, R + 0.06, 0.04, "steel", "z", 32, 6, "coaming_lip")
    # the hand rail, open to the south where the ladder goes down
    pts = []
    for i in range(13):
        a = math.radians(-60 + i * 25)
        pts.append(((R + 0.3) * math.cos(a), (R + 0.3) * math.sin(a)))
    kb.railing(k, pts, 1.0, "yellow")
    for x in (-0.25, 0.25):
        k.box(x - 0.03, -R - 0.06, -1.6, x + 0.03, -R + 0.0, 1.1, "steel", 0.0, "ladder_side")
    for i in range(8):
        z = -1.5 + i * 0.3
        k.box(-0.25, -R - 0.05, z, 0.25, -R - 0.01, z + 0.04, "steel", 0.0, "ladder_rung")


def hardsuit(k, mat="yellow"):
    """An armoured diving suit on its stand, facing -y: legs, barrel body, arms with joint rings, a glass helmet."""
    k.box(-0.35, -0.3, 0.0, 0.35, 0.3, 0.1, "hull_dark", 0.01, "stand")
    k.column(0.0, 0.22, 0.04, 0.1, 1.6, "steel", 8, name="stand_post")
    for s in (-1, 1):
        x = s * 0.13
        k.box(x - 0.09, -0.16, 0.1, x + 0.09, 0.1, 0.2, "gunmetal", 0.02, "suit_boot")
        k.turned(x, 0, [(0.2, 0.09), (0.5, 0.1), (0.52, 0.12), (0.56, 0.1), (0.9, 0.11), (0.9, 0)], mat, 12, "suit_leg")
        k.ring(x, 0, 0.54, 0.11, 0.025, "gunmetal", "z", 12, 4, "knee_ring")
    k.turned(0, 0, [(0.88, 0.2), (1.0, 0.26), (1.3, 0.28), (1.45, 0.22), (1.5, 0.0)], mat, 16, "suit_body")
    k.ring(0, 0, 0.95, 0.25, 0.03, "gunmetal", "z", 16, 4, "waist_ring")
    k.box(-0.15, 0.2, 1.0, 0.15, 0.34, 1.4, "gunmetal", 0.02, "suit_pack")
    k.box(-0.1, -0.29, 1.15, 0.1, -0.26, 1.28, "glow_green", 0.0, "suit_lamp")
    for s in (-1, 1):
        x = s * 0.33
        k.ball(x, 0, 1.36, 0.1, mat, 1.0, 10, "suit_shoulder")
        k.cyl((x, 0, 1.36), (x + s * 0.04, -0.02, 1.08), 0.075, mat, 10, "suit_arm")
        k.ring(x + s * 0.04, -0.02, 1.08, 0.075, 0.02, "gunmetal", "z", 10, 4, "elbow_ring")
        k.cyl((x + s * 0.04, -0.02, 1.08), (x + s * 0.05, -0.1, 0.84), 0.065, mat, 10, "suit_forearm")
        k.ball(x + s * 0.05, -0.11, 0.8, 0.06, "gunmetal", 1.2, 8, "suit_claw")
    k.column(0, 0, 0.17, 1.46, 1.52, "gunmetal", 16, name="neck_ring")
    k.ball(0, 0, 1.68, 0.2, "glass", 1.0, 16, "helmet")
    k.ball(0, 0, 1.7, 0.12, "gunmetal", 1.0, 10, "helmet_inside")
    k.column(0.0, 0.0, 0.05, 1.86, 1.92, "glow_amber", 8, name="helmet_lamp")


def chamber(k, L=2.4, r=0.72):
    """A decompression chamber lying along x on saddles, its hatch at the +x end, a porthole on its -y side."""
    z = r + 0.18
    k.cyl((-L / 2, 0, z), (L / 2, 0, z), r, "hull_light", 28, "chamber_body")
    for s in (-1, 1):
        o = k.ball(0, 0, z, r, "hull_light", 1.0, 20, "chamber_end")
        o.scale = (0.45, 1.0, 1.0)
        o.location = (s * L / 2, 0, 0)
        k.ring(s * (L / 2 - 0.02), 0, z, r + 0.01, 0.04, "steel", "x", 28, 6, "chamber_seam")
        k.box(s * L / 3 - 0.18, -r * 0.8, 0.0, s * L / 3 + 0.18, r * 0.8, z - r * 0.5, "hull_dark", 0.02, "saddle")
    # the hatch on the +x end, its wheel and hinge
    hx = L / 2 + r * 0.45
    k.cyl((hx - 0.05, 0, z), (hx + 0.06, 0, z), 0.42, "hull", 24, "hatch")
    k.ring(hx + 0.1, 0, z, 0.24, 0.025, "yellow", "x", 20, 6, "hatch_wheel")
    k.cyl((hx + 0.05, 0, z), (hx + 0.12, 0, z), 0.05, "steel", 8, "hatch_hub")
    for i in range(3):
        a = i * math.pi / 3
        k.cyl((hx + 0.1, -0.24 * math.cos(a), z - 0.24 * math.sin(a)), (hx + 0.1, 0.24 * math.cos(a), z + 0.24 * math.sin(a)), 0.015, "yellow", 6, "wheel_spoke")
    # porthole and gauges on its side
    k.ring(-0.3, -r - 0.01, z + 0.1, 0.16, 0.035, "steel", "y", 16, 6, "chamber_port_rim")
    k.disc(-0.3, -r - 0.02, z + 0.1, 0.14, "porthole", "y", 16, 0.02, "chamber_port")
    for i, m in enumerate(("white", "white", "glow_red")):
        k.disc(0.3 + i * 0.22, -r * 0.96, z + 0.25, 0.07, m, "y", 12, 0.03, "gauge")
    k.pipe([(-0.6, 0, z + r), (-0.6, 0, z + r + 0.25), (-0.6, 1.65, z + r + 0.25), (-0.6, 1.65, 0.3)], 0.04, "teal", "chamber_pipe")
    k.pipe([(0.2, 0, z + r), (0.2, 0, z + r + 0.15), (0.2, 1.65, z + r + 0.15)], 0.03, "steel_dark", "chamber_pipe")


def compressor(k):
    """An air compressor against a wall (+y): a cabinet with a fan grille, a tank on top, pipes to the wall."""
    k.box(-0.7, -0.4, 0.0, 0.7, 0.4, 1.1, "teal", 0.03, "comp_body")
    k.ring(-0.25, -0.41, 0.6, 0.3, 0.03, "steel", "y", 20, 6, "fan_rim")
    k.disc(-0.25, -0.41, 0.6, 0.28, "gunmetal", "y", 20, 0.02, "fan")
    for i in range(5):
        k.box(-0.52, -0.43, 0.38 + i * 0.1, 0.02, -0.42, 0.4 + i * 0.1, "black", 0.0, "fan_grille")
    k.box(0.25, -0.42, 0.55, 0.6, -0.4, 0.95, "gunmetal", 0.0, "comp_panel")
    for i, m in enumerate(("glow_green", "glow_amber", "glow_red")):
        k.box(0.3 + i * 0.1, -0.43, 0.85, 0.36 + i * 0.1, -0.42, 0.9, m, 0.0, "comp_lamp")
    k.disc(0.42, -0.43, 0.68, 0.08, "white", "y", 12, 0.02, "comp_gauge")
    k.cyl((-0.6, 0.05, 1.35), (0.6, 0.05, 1.35), 0.25, "yellow", 20, "comp_tank")
    for s in (-1, 1):
        k.ball(s * 0.6, 0.05, 1.35, 0.25, "yellow", 1.0, 14, "tank_end")
        k.box(s * 0.4 - 0.05, -0.15, 1.1, s * 0.4 + 0.05, 0.25, 1.2, "hull_dark", 0.0, "tank_saddle")
    k.pipe([(0.0, 0.2, 1.55), (0.0, 0.2, 1.9), (0.0, 0.42, 1.9)], 0.04, "steel_dark", "comp_pipe")
    k.pipe([(0.5, 0.3, 0.8), (0.5, 0.42, 0.8)], 0.05, "steel_dark", "comp_pipe")


def bottle_rack(k, n=6):
    """A wall rack of air bottles (+y the wall): a frame, n bottles, chains."""
    w = n * 0.28
    k.box(-w / 2, 0.05, 0.0, w / 2, 0.15, 1.6, "hull_dark", 0.0, "rack_back")
    for z in (0.45, 1.15):
        k.box(-w / 2, -0.25, z, w / 2, 0.05, z + 0.05, "steel", 0.0, "rack_bar")
    k.box(-w / 2, -0.25, 0.0, w / 2, 0.15, 0.06, "steel_dark", 0.0, "rack_foot")
    for i in range(n):
        kb.gas_bottle(k, -w / 2 + 0.14 + i * 0.28, -0.1, 0.11, 1.35, "yellow" if i % 3 else "orange")


def build(k):
    I = k.shell(1, floor="grating", lining="liner", holes=[(0.0, 0.0, POOL_R)], roof_hatch=False)
    # the roof: the lock trunk, a wide pressure hatch ringed in yellow and black (the game's picture of it), a winch
    z, h = k.roof_z, k.roof_half
    with k.group("Shell_Roof"):
        k.turned(0, 0, [(z, 1.5), (z + 0.35, 1.5), (z + 0.45, 1.35), (z + 0.45, 0)], "hull_dark", 32, "trunk")
        k.column(0, 0, 1.5, z + 0.1, z + 0.3, "hazard", 32, name="trunk_band")
        k.column(0, 0, 1.1, z + 0.45, z + 0.6, "hull_light", 32, name="lock_hatch")
        k.ring(0, 0, z + 0.62, 0.55, 0.05, "yellow", "z", 24, 6, "lock_wheel")
        for i in range(4):
            a = i * math.pi / 4
            k.cyl((-0.55 * math.cos(a), -0.55 * math.sin(a), z + 0.62), (0.55 * math.cos(a), 0.55 * math.sin(a), z + 0.62), 0.025, "yellow", 6, "wheel_spoke")
        for i in range(12):
            a = i * math.pi / 6
            k.column(1.25 * math.cos(a), 1.25 * math.sin(a), 0.05, z + 0.45, z + 0.52, "steel", 8, name="dog")
        k.obox((1.2, 1.45, z + 0.06 + 0.25), (0.6, 0.4, 0.5), 0, "yellow", 0.03, "hinge")
        k.cyl((-h * 0.8, h * 0.6, z + 0.35), (-h * 0.8 + 0.8, h * 0.6, z + 0.35), 0.25, "yellow", 16, "winch_drum")
        k.box(-h * 0.8 - 0.1, h * 0.6 - 0.3, z, -h * 0.8 + 0.9, h * 0.6 + 0.3, z + 0.12, "hull_dark", 0.0, "winch_base")
        k.column(h * 0.75, -h * 0.75, 0.05, z, z + 0.9, "steel", 8, name="mast")
        k.ball(h * 0.75, -h * 0.75, z + 0.95, 0.09, "glow_red", 1.0, 10, "beacon")
    pool(k)
    # the hoist: a gantry beam across the room north to south over the pool, a trolley, its hook let down
    for s in (-1, 1):
        k.box(-0.08, s * I - 0.1 if s > 0 else -I, 2.0, 0.08, s * I if s > 0 else -I + 0.1, 2.7, "steel_dark", 0.0, "gantry_bracket")
    k.box(-0.06, -I, 2.55, 0.06, I, 2.7, "yellow", 0.0, "gantry_web")
    k.box(-0.14, -I, 2.5, 0.14, I, 2.55, "yellow", 0.0, "gantry_flange")
    k.box(-0.14, -I, 2.7, 0.14, I, 2.75, "yellow", 0.0, "gantry_flange")
    k.box(-0.25, -0.35, 2.3, 0.25, 0.35, 2.5, "hull_dark", 0.02, "trolley")
    k.box(-0.2, -0.36, 2.35, 0.2, -0.35, 2.45, "hazard", 0.0, "trolley_band")
    k.column(0, 0, 0.015, 1.25, 2.3, "black", 6, name="hoist_cable")
    k.box(-0.08, -0.08, 1.12, 0.08, 0.08, 1.27, "yellow", 0.01, "hook_block")
    k.ring(0, 0, 1.02, 0.07, 0.02, "steel", "y", 12, 4, "hook")
    # north-west: the decompression chamber
    with k.at(-2.3, 2.45, 0.0):
        chamber(k, 2.2, 0.68)
    k.spot(-0.75, 1.6, toward=(-1.0, 2.45))
    # north wall, east part: three hard suits on their stands
    x, y, yaw = k.on_wall("N", 1.95)
    for i in range(3):
        with k.at(x - 0.75 + i * 0.75, y - 0.35, yaw):
            hardsuit(k, "yellow" if i != 1 else "orange")
    k.spot(1.95, 2.85, yaw=180.0)
    # east wall: air bottles (north of the door), the compressor (south)
    x, y, yaw = k.on_wall("E", 1.9)
    with k.at(x - 0.15, y, yaw):
        bottle_rack(k, 6)
    k.spot(3.2, 1.9, toward=(4.2, 1.9))
    x, y, yaw = k.on_wall("E", -1.9)
    with k.at(x - 0.4, y, yaw):
        compressor(k)
    k.spot(2.9, -1.6, toward=(4.2, -1.6))
    # south-east: crates of gear, a pallet
    k.box(1.0, -3.4, 0.0, 2.6, -2.3, 0.12, "wood", 0.0, "pallet")
    for (cx, cy, h, w) in ((1.45, -2.85, 0.0, 0.8), (2.2, -2.85, 0.0, 0.6), (1.6, -2.8, 0.6, 0.6)):
        with k.at(cx, cy, 0.0, 0.12 + h):
            kb.crate(k, w, 0.9, 0.55, "hull_dark" if w > 0.7 else "navy")
    k.spot(1.8, -1.9, toward=(1.8, -2.85))
    # south wall, west part: the lock's control console and its chair, gauges on the wall
    x, y, yaw = k.on_wall("S", -1.95)
    with k.at(x, y + 0.35, yaw):
        kb.console(k, 1.9, ("sonar", "text", "graph"))
    with k.at(x, y + 1.05, yaw + 180.0):
        kb.chair(k, "fabric_teal")
    k.spot(-1.95, -2.9, yaw=0.0)
    # west wall: diving gear lockers south of the door, a hose reel north of it
    x, y, yaw = k.on_wall("W", -1.7)
    with k.at(x + 0.25, y, yaw):
        kb.locker_row(k, 2, 0.55, 2.0, 0.5, "hull")
    x, y, yaw = k.on_wall("W", 1.3)
    with k.at(x, y, yaw):
        k.box(-0.3, 0.0, 0.8, 0.3, 0.1, 1.5, "hull_dark", 0.0, "reel_plate")
        k.ring(0, -0.15, 1.15, 0.22, 0.07, "orange", "y", 20, 8, "hose")
        k.cyl((0, 0.0, 1.15), (0, -0.25, 1.15), 0.08, "steel", 12, "reel_hub")
    # the pool's edge: two places to stand
    k.spot(0.0, -POOL_R - 0.55, yaw=180.0)
    k.spot(1.6, 0.55, toward=(0.0, 0.0))
    k.light(0.0, 0.0, 2.2, (230, 240, 255), 70.0, 6.0)
    k.light(-2.0, -2.5, 2.2, (255, 214, 160), 40.0, 4.0)
    kb.ceiling_lamp(k, -1.5, 0.0, 2.6, 1.0)
    kb.ceiling_lamp(k, 1.5, 0.0, 2.6, 1.0)
    k.focus = (0.3, -0.2, 0.4)
