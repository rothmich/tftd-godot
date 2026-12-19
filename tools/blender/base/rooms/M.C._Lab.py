"""M.C. Lab: where aquanauts' minds are trained and tested. Two rows of four training booths face each other across
the room, each a padded couch reclined under a hood ringed in violet light, cables to the wall, a small screen on its
partition; a glowing violet conduit runs down the floor between the rows to a lit focus ring in the middle; the
supervisor's console and a records desk between the rows on the west, two tall psionic amplifier coils on the east
aquanauts in training lie in six of the couches (nodes Trainee_1..6, for Godot to show by
the count in training) (as the game's picture has it: two rows of booths with seats either side of a blue channel). Roof: an antenna spire
of glowing rings, and smaller emitter spikes at its foot."""
import importlib.util, math, os, random

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_M_C_Lab", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)

BOOTH_W = 0.95


def mats(k):
    if "glow_violet" not in k._mats:
        k.material("glow_violet", (180, 110, 255), 0.0, 0.4, 3.5)
        k.material("violet_glass", (190, 140, 255), 0.0, 0.1, 0.6, None, 1.0, 0.45)
        k.material("leather", (128, 76, 50), 0.0, 0.55, 0.0)
        k.material("conduit", (120, 80, 255), 0.0, 0.2, 2.0)


def booth(k, seed=1):
    """One booth, its back to a wall at +y, its open front to -y: partitions to either side, a plinth, a couch
    reclined with its head to the wall, the hood over the head on an arm, cables, a screen, a front lamp strip."""
    rnd = random.Random(seed)
    w = BOOTH_W
    d = 1.65
    k.box(-w / 2 + 0.05, -d / 2 + 0.2, 0.0, w / 2 - 0.05, d / 2, 0.06, "navy", 0.0, "booth_floor")
    k.box(-w / 2 + 0.05, -d / 2 + 0.2, 0.0, w / 2 - 0.05, -d / 2 + 0.26, 0.065, "glow_violet", 0.0, "booth_sill")
    # the couch: a plinth, the leg rest, the seat, the reclined back and head rest
    k.box(-0.18, -0.45, 0.06, 0.18, 0.45, 0.32, "gunmetal", 0.01, "couch_plinth")
    k.obox((0, -0.45, 0.42), (0.52, 0.6, 0.12), 0, "leather", 0.03, "couch_legs", pitch=-10)
    k.obox((0, 0.0, 0.42), (0.56, 0.45, 0.14), 0, "leather", 0.03, "couch_seat")
    k.obox((0, 0.38, 0.65), (0.56, 0.55, 0.14), 0, "leather", 0.03, "couch_back", pitch=42)
    k.obox((0, 0.58, 0.95), (0.3, 0.2, 0.12), 0, "leather", 0.02, "head_rest", pitch=42)
    for s in (-1, 1):
        k.box(s * 0.3 - 0.04, -0.25, 0.42, s * 0.3 + 0.04, 0.2, 0.6, "gunmetal", 0.0, "arm_rest")
        k.box(s * 0.3 - 0.045, -0.15, 0.6, s * 0.3 + 0.045, 0.0, 0.62, "glow_violet", 0.0, "grip_pad")
    # the hood: an arm from the wall, a helmet dome ringed in violet over the head rest
    k.box(-0.06, d / 2 - 0.1, 0.9, 0.06, d / 2, 1.9, "hull_dark", 0.0, "hood_post")
    k.cyl((0, d / 2 - 0.05, 1.85), (0, 0.55, 1.45), 0.05, "steel", 8, "hood_arm")
    k.dome(0, 0.52, 1.18, 0.24, 0.22, "steel", 20, "hood")
    k.ring(0, 0.52, 1.18, 0.25, 0.03, "glow_violet", "z", 20, 6, "hood_ring")
    k.column(0, 0.52, 0.2, 1.16, 1.18, "violet_glass", 20, name="hood_glow")
    for s in (-1, 1):
        k.pipe([(s * 0.12, 0.6, 1.38), (s * 0.2, 0.7, 1.6), (s * 0.15, d / 2 - 0.05, 1.7)], 0.018, ("black", "navy")[s > 0], "hood_cable", 6)
    # partitions with a rounded front edge, a screen on the left one, an indicator strip on top
    for s in (-1, 1):
        x = s * w / 2
        k.box(x - 0.03, -d / 2 + 0.25, 0.0, x + 0.03, d / 2, 1.9, "hull_light", 0.01, "partition")
        k.column(x, -d / 2 + 0.25, 0.045, 0.0, 1.9, "hull", 10, name="partition_edge")
        k.box(x - 0.035, -d / 2 + 0.3, 1.82, x + 0.035, d / 2 - 0.05, 1.86, "glow_violet" if rnd.random() < 0.7 else "glow_blue", 0.0, "partition_strip")
    k.box(-w / 2 + 0.03, -0.1, 1.05, -w / 2 + 0.04, 0.3, 1.35, "gunmetal", 0.0, "booth_screen_case")
    s = k.quad((-w / 2 + 0.045, 0.1, 1.2), 0.36, 0.26, -90.0, rnd.choice(("screen_graph", "screen_scan")), 0.0, "booth_screen")
    # a numbered plate over the opening
    k.box(-w / 2, -d / 2 + 0.26, 1.9, w / 2, -d / 2 + 0.36, 2.02, "hull", 0.0, "booth_header")
    k.box(-0.15, -d / 2 + 0.24, 1.92, 0.15, -d / 2 + 0.26, 2.0, "cream", 0.0, "booth_plate")
    k.box(0.18, -d / 2 + 0.24, 1.94, 0.24, -d / 2 + 0.26, 1.98, "glow_green" if rnd.random() < 0.6 else "glow_red", 0.0, "booth_lamp")


def trainee(k):
    """An aquanaut lying back in a booth's couch (booth coordinates: the couch's head toward +y), the hood down over
    the head, hands on the grip pads: a navy training suit, orange trim, bare head under the hood."""
    n = (0.0, -0.764, 0.645)                  # the couch back's front normal
    d = (0.0, 0.645, 0.764)                   # up along the couch back
    c = (0.0, 0.326, 0.695)                   # the middle of the back's front face

    def on_back(t, off):
        return tuple(c[i] + d[i] * t + n[i] * off for i in range(3))
    hip, shoulders, head = on_back(-0.2, 0.15), on_back(0.27, 0.15), on_back(0.5, 0.12)
    k.cyl(hip, shoulders, 0.16, "navy", 14, "trainee_torso")
    k.ball(hip[0], hip[1], hip[2], 0.16, "navy", 1.0, 12, "trainee_hips")
    k.cyl(on_back(0.05, 0.31), on_back(0.2, 0.31), 0.06, "coverall_hi", 8, "trainee_badge")
    k.ball(head[0], head[1], head[2], 0.11, "skin", 1.1, 14, "trainee_head")
    for s in (-1, 1):
        x = s * 0.1
        knee, foot = (x, -0.4, 0.63), (x, -0.74, 0.58)
        k.cyl((x, hip[1], hip[2] - 0.02), knee, 0.075, "navy", 10, "trainee_thigh")
        k.cyl(knee, foot, 0.065, "navy", 10, "trainee_shin")
        k.box(x - 0.06, -0.86, 0.5, x + 0.06, -0.72, 0.72, "rubber", 0.02, "trainee_boot")
        sh = (s * 0.21, shoulders[1] - 0.02, shoulders[2] - 0.04)
        el = (s * 0.29, 0.1, 0.72)
        k.ball(sh[0], sh[1], sh[2], 0.065, "navy", 1.0, 8, "trainee_shoulder")
        k.cyl(sh, el, 0.055, "navy", 8, "trainee_upper_arm")
        k.cyl(el, (s * 0.3, -0.08, 0.67), 0.05, "coverall_hi", 8, "trainee_fore_arm")
        k.ball(s * 0.3, -0.1, 0.67, 0.045, "rubber", 1.1, 8, "trainee_glove")


def coil(k):
    """A tall psionic amplifier: a base drum, a stack of violet-lit rings on a column, a glass sleeve, a cap with a
    discharge ball, cables."""
    k.turned(0, 0, [(0, 0.45), (0.3, 0.45), (0.35, 0.38), (0.5, 0.3), (0.5, 0)], "hull_dark", 20, "coil_base")
    k.ring(0, 0, 0.32, 0.43, 0.035, "hazard", "z", 20, 6, "coil_band")
    k.column(0, 0, 0.12, 0.5, 2.3, "gunmetal", 14, name="coil_core")
    for i in range(6):
        zz = 0.7 + i * 0.27
        k.ring(0, 0, zz, 0.2, 0.05, "glow_violet" if i % 2 == 0 else "steel", "z", 18, 6, "coil_ring")
    k.turned(0, 0, [(0.55, 0.3), (2.25, 0.3)], "violet_glass", 20, "coil_sleeve", caps=False)
    k.turned(0, 0, [(2.25, 0.34), (2.4, 0.34), (2.5, 0.2), (2.5, 0)], "hull_dark", 20, "coil_cap")
    k.ball(0, 0, 2.6, 0.1, "glow_violet", 1.0, 12, "coil_ball")
    k.pipe([(0.3, 0.3, 0.2), (0.6, 0.4, 0.05), (0.9, 0.3, 0.05)], 0.04, "black", "coil_cable", 6)


def build(k):
    mats(k)
    I = k.shell(1, floor="floor_blue", lining="liner", roof_hatch=False)
    z, h = k.roof_z, k.roof_half
    # --- the roof: a spire of glowing rings, four emitter spikes, a ring of plating
    with k.group("Shell_Roof"):
        k.column(0, 0, 1.0, z, z + 0.2, "hull_dark", 32, name="spire_base")
        k.ring(0, 0, z + 0.2, 0.9, 0.06, "glow_violet", "z", 32, 6, "spire_base_ring")
        k.turned(0, 0, [(z + 0.2, 0.5), (z + 0.5, 0.35), (z + 2.0, 0.12), (z + 2.3, 0.0)], "hull", 20, "spire")
        for i, (zz, rr) in enumerate(((z + 0.8, 0.7), (z + 1.3, 0.5), (z + 1.75, 0.32))):
            k.ring(0, 0, zz, rr, 0.045, "glow_violet", "z", 28, 6, "spire_ring")
            for a in (0, 120, 240):
                t = math.radians(a + i * 40)
                k.cyl((0.0, 0.0, zz), (rr * math.cos(t), rr * math.sin(t), zz), 0.025, "steel", 6, "spire_spoke")
        k.ball(0, 0, z + 2.35, 0.1, "glow_violet", 1.0, 12, "spire_tip")
        for sx, sy in ((h * 0.65, h * 0.65), (-h * 0.65, h * 0.65), (h * 0.65, -h * 0.65), (-h * 0.65, -h * 0.65)):
            k.column(sx, sy, 0.15, z, z + 0.15, "hull_dark", 12, name="spike_foot")
            k.column(sx, sy, 0.08, z + 0.15, z + 0.9, "steel", 10, r_top=0.01, name="spike")
            k.ball(sx, sy, z + 0.5, 0.06, "glow_violet", 1.0, 8, "spike_bead")
    # --- the rows of booths: four on the north wall, four on the south wall, either side of the door lanes
    xs = (-2.375, -1.425, 1.425, 2.375)
    n_trainee = 0
    for row, (wall_y, yaw) in enumerate(((I - 0.825, 0.0), (-(I - 0.825), 180.0))):
        for i, x in enumerate(xs):
            with k.at(x, wall_y, yaw):
                booth(k, row * 4 + i + 1)
            # an aquanaut in training in three booths in each row; each is a node of its own ("Trainee_<n>") so
            # Godot can show as many as the base has in training
            if i != (3, 0)[row]:
                n_trainee += 1
                with k.group("Trainee_%d" % n_trainee):
                    with k.at(x, wall_y, yaw):
                        trainee(k)
    # technicians at two booths in each row, standing well out in front of the couch (clear of the partitions)
    for x in (-2.375, 1.425):
        k.spot(x, I - 2.35, yaw=180.0)
    for x in (-1.425, 2.375):
        k.spot(x, -(I - 2.35), yaw=0.0)
    # violet lights in the rows
    for x in (-1.9, 1.9):
        for y in (I - 0.8, -(I - 0.8)):
            k.light(x, y, 2.0, (200, 140, 255), 35.0, 3.0)
    # --- the conduit down the middle of the floor (east-west) and the focus ring at its centre
    for i in range(10):
        x0 = -3.6 + i * 0.73
        k.box(x0, -0.2, 0.0, x0 + 0.66, 0.2, 0.012, "conduit", 0.0, "conduit_panel")
    k.box(-3.7, -0.26, 0.0, 3.7, -0.2, 0.014, "steel", 0.0, "conduit_rim")
    k.box(-3.7, 0.2, 0.0, 3.7, 0.26, 0.014, "steel", 0.0, "conduit_rim")
    k.column(0, 0, 0.9, 0.0, 0.016, "steel_dark", 40, name="focus_plate")
    k.ring(0, 0, 0.016, 0.75, 0.035, "glow_violet", "z", 40, 6, "focus_ring")
    k.column(0, 0, 0.45, 0.016, 0.02, "violet_glass", 32, name="focus_lens")
    k.light(0, 0, 1.2, (190, 130, 255), 40.0, 3.0)
    # --- west, between the rows: the supervisor's console north of the door, a records desk south of it
    x, _, yaw = k.on_wall("W", 1.55)
    with k.at(x + 0.35, 1.55, yaw):
        kb.console(k, 1.2, ("graph", "scan"))
    with k.at(x + 1.05, 1.55, yaw + 180.0):
        kb.chair(k, "fabric_blue")
    k.spot(-3.1, 1.05, toward=(-4.15, 1.4))
    x, _, yaw = k.on_wall("W", -1.55)
    with k.at(x + 0.35, -1.55, yaw):
        kb.desk(k, 1.2, 0.7)
        kb.monitor(k, -0.2, 0.12, 0.76, 0.45, 0.3, "text", 0.0)
        k.box(0.15, -0.2, 0.76, 0.45, 0.1, 0.84, "cream", 0.0, "files")
        k.box(0.17, -0.18, 0.84, 0.43, 0.08, 0.88, "navy", 0.0, "files")
    with k.at(x + 1.0, -1.55, yaw + 180.0):
        kb.chair(k, "fabric_blue")
    k.spot(-3.15, -1.0, toward=(-4.15, -1.4))
    # --- east, between the rows: two amplifier coils behind a hazard kerb, a cables up the wall
    for y in (1.55, -1.55):
        with k.at(3.45, y, 0.0):
            coil(k)
        k.turned(3.45, y, [(0, 0.62), (0.01, 0.62), (0.01, 0)], "hazard", 24, "coil_kerb")
    for y in (1.55, -1.55):
        k.pipe([(3.7, y + 0.35 * (1 if y > 0 else -1), 0.1), (4.05, y + 0.5 * (1 if y > 0 else -1), 0.1), (4.05, y + 0.5 * (1 if y > 0 else -1), 2.4)], 0.05, "black", "coil_feed", 6)
    k.spot(2.6, 1.05, toward=(3.45, 1.55))
    k.focus = (-1.9, 2.6, 0.9)
    k.view = {"close": 5.0, "close_azimuth": 15.0}
