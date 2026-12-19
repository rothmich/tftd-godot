"""M.C. Generator: the alien mind-control field generator, built from captured technology. In the middle of a blue
room a great dark sphere hangs in a gimbal of two rings over a pedestal, blue light seeping from slits round its
waist and glowing eyes over its skin; four hazard-striped conduits run from a hub above it to the walls over the
four doors; red and green cables trail from its pedestal to four focus pylons in the corners, each a stack of blue
rings holding a crystal; monitoring consoles on the west and east walls, racks on the north and south walls (as the
game's picture has it: a blue room, a dark sphere in the middle, striped cables in a cross, red and green wires).
On the roof: a dark dome banded in blue, four claw-like antennae leaning in over it."""
import importlib.util, math, os, random

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_MC_Generator", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)

ZS, RS = 1.45, 0.92     # the sphere's middle height and radius


def materials(k):
    k.material("mc_shell", (22, 26, 44), 0.7, 0.15, 0.0)       # the sphere's dark glossy alloy
    k.material("mc_glow", (40, 120, 255), 0.0, 0.3, 1.6)        # its blue light
    k.material("mc_crystal", (150, 200, 255), 0.0, 0.1, 3.0)
    k.material("cable_red", (190, 40, 34), 0.0, 0.55, 0.0)
    k.material("cable_green", (60, 160, 70), 0.0, 0.55, 0.0)


def sphere(k):
    """The sphere at (0, 0, ZS) with its pedestal, claws, gimbal rings, glowing slits and eyes."""
    # the pedestal: a stepped round base, a hazard kerb painted round it on the floor
    k.turned(0, 0, [(0.0, 1.5), (0.015, 1.5), (0.015, 0.0)], "hazard", 40, "kerb")
    k.turned(0, 0, [(0.0, 1.2), (0.2, 1.2), (0.24, 1.05), (0.34, 1.0), (0.38, 0.6), (0.38, 0.0)], "hull_dark", 40, "pedestal")
    k.ring(0, 0, 0.2, 1.2, 0.03, "steel", "z", 40, 4, "pedestal_lip")
    k.column(0, 0, 0.55, 0.38, 0.42, "mc_glow", 32, name="pedestal_glow")
    # four claws from the pedestal up round the sphere's lower half
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        pts = []
        for t in range(0, 7):
            ang = math.radians(-90 + t * 15)
            rr = RS + 0.13
            pts.append(((rr * math.cos(ang) + 0.0) * c, (rr * math.cos(ang)) * s, ZS + rr * math.sin(ang)))
        pts[0] = (0.75 * c, 0.75 * s, 0.38)
        k.pipe(pts, 0.07, "steel_dark", "claw", 8)
        k.ball(pts[-1][0], pts[-1][1], pts[-1][2], 0.1, "gunmetal", 1.0, 10, "claw_tip")
    # the sphere and its light
    k.ball(0, 0, ZS, RS, "mc_shell", 1.0, 32, "sphere")
    k.ring(0, 0, ZS, RS + 0.005, 0.035, "mc_glow", "z", 48, 6, "sphere_waist")
    for dz in (-0.3, 0.3):
        r = math.sqrt(RS * RS - dz * dz) + 0.004
        k.ring(0, 0, ZS + dz, r, 0.015, "mc_glow", "z", 40, 4, "sphere_slit")
    rnd = random.Random(5)
    for i in range(22):
        th = rnd.uniform(0, 2 * math.pi)
        ph = rnd.uniform(-1.1, 1.2)
        x, y, zz = RS * math.cos(ph) * math.cos(th), RS * math.cos(ph) * math.sin(th), RS * math.sin(ph)
        k.ball(x, y, ZS + zz, rnd.uniform(0.035, 0.06), "mc_glow", 1.0, 8, "sphere_eye")
    # the halo: a ring round its waist held by the claws' tips
    k.ring(0, 0, ZS, RS + 0.15, 0.05, "steel_dark", "z", 48, 8, "halo")
    # the feed from the hub above into its crown
    k.column(0, 0, 0.14, ZS + RS - 0.05, 2.5, "gunmetal", 16, name="feed")
    for zz in (ZS + RS + 0.15, ZS + RS + 0.35):
        k.ring(0, 0, zz, 0.15, 0.03, "mc_glow", "z", 16, 4, "feed_ring")


def pylon(k, seed=1):
    """A focus pylon at the origin: a dark foot, a stack of blue glowing rings round a steel post, a crystal on top
    in three prongs, a small panel on its -y side."""
    k.turned(0, 0, [(0.0, 0.42), (0.18, 0.42), (0.24, 0.3), (0.24, 0.0)], "hull_dark", 20, "pylon_foot")
    k.column(0, 0, 0.12, 0.24, 1.9, "steel", 12, name="pylon_post")
    for i in range(5):
        zz = 0.45 + i * 0.28
        k.turned(0, 0, [(zz, 0.3), (zz + 0.12, 0.3), (zz + 0.12, 0.0)], "gunmetal", 20, "pylon_disc")
        k.ring(0, 0, zz + 0.06, 0.31, 0.02, "mc_glow", "z", 20, 4, "pylon_ring")
    for i in range(3):
        a = i * 2 * math.pi / 3
        k.cyl((0.1 * math.cos(a), 0.1 * math.sin(a), 1.88), (0.2 * math.cos(a), 0.2 * math.sin(a), 2.2), 0.025, "steel", 6, "pylon_prong")
    k.turned(0, 0, [(1.95, 0.0), (2.08, 0.12), (2.3, 0.0)], "mc_crystal", 6, "crystal")
    k.box(-0.15, -0.44, 0.6, 0.15, -0.4, 0.85, "gunmetal", 0.0, "pylon_panel")
    k.box(-0.11, -0.445, 0.65, 0.11, -0.44, 0.8, "glow_blue", 0.0, "pylon_readout")


def conduit(k, a, b, z=2.62, w=0.3, t=0.16):
    """A hazard-striped square conduit along x or y from (x, y) a to b, at height z; brackets up to the ceiling."""
    (x0, y0), (x1, y1) = a, b
    if abs(x1 - x0) > abs(y1 - y0):
        k.box(min(x0, x1), y0 - w / 2, z, max(x0, x1), y0 + w / 2, z + t, "hazard", 0.0, "conduit")
        for t in (0.35, 0.75):
            x = x0 + (x1 - x0) * t
            k.box(x - 0.05, y0 - w / 2 - 0.03, z - 0.03, x + 0.05, y0 + w / 2 + 0.03, 2.8, "steel_dark", 0.0, "conduit_bracket")
    else:
        k.box(x0 - w / 2, min(y0, y1), z, x0 + w / 2, max(y0, y1), z + t, "hazard", 0.0, "conduit")
        for t in (0.35, 0.75):
            y = y0 + (y1 - y0) * t
            k.box(x0 - w / 2 - 0.03, y - 0.05, z - 0.03, x0 + w / 2 + 0.03, y + 0.05, 2.8, "steel_dark", 0.0, "conduit_bracket")


def build(k):
    materials(k)
    I = k.shell(1, floor="floor_blue", lining="liner_blue", roof_hatch=False)
    z, h = k.roof_z, k.roof_half
    # --- the roof: a dark dome banded in blue, four claws leaning in over it
    with k.group("Shell_Roof"):
        k.column(0, 0, 1.45, z, z + 0.2, "hull_dark", 40, name="dome_seat")
        k.column(0, 0, 1.47, z + 0.05, z + 0.15, "hazard", 40, name="dome_band")
        k.dome(0, 0, z + 0.2, 1.3, 1.0, "mc_shell", 40, "dome")
        for zz, r in ((z + 0.5, 1.23), (z + 0.85, 0.98)):
            k.ring(0, 0, zz, r, 0.035, "mc_glow", "z", 40, 6, "dome_glow")
        k.ball(0, 0, z + 1.2, 0.12, "mc_glow", 1.0, 12, "dome_eye")
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4
            c, s = math.cos(a), math.sin(a)
            pts = [(1.7 * c, 1.7 * s, z), (1.85 * c, 1.85 * s, z + 0.8), (1.6 * c, 1.6 * s, z + 1.5), (1.05 * c, 1.05 * s, z + 1.85)]
            k.turned(1.7 * c, 1.7 * s, [(z, 0.2), (z + 0.15, 0.2), (z + 0.15, 0.0)], "gunmetal", 12, "claw_foot")
            k.pipe(pts, 0.07, "steel_dark", "roof_claw", 8)
            k.ball(*pts[-1], 0.1, "mc_glow", 1.0, 10, "claw_tip")
    # --- the sphere in the middle, the hub over it and the conduits to the walls over the doors
    sphere(k)
    k.turned(0, 0, [(2.45, 0.42), (2.8, 0.42), (2.8, 0.0)], "hull_dark", 20, "hub")
    k.column(0, 0, 0.44, 2.5, 2.58, "mc_glow", 20, name="hub_glow")
    for a, b in (((0.0, 0.42), (0.0, I)), ((0.0, -0.42), (0.0, -I)), ((0.42, 0.0), (I, 0.0)), ((-0.42, 0.0), (-I, 0.0))):
        conduit(k, a, b)
    k.light(0.0, 0.0, 2.1, (110, 170, 255), 70.0, 5.0)
    k.light(0.0, -1.3, 0.9, (110, 170, 255), 35.0, 3.0)
    # --- the four pylons in the corners, red and green cables to them from the pedestal
    P = 2.75
    for n, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        cx, cy = sx * P, sy * P
        yaw = math.degrees(math.atan2(-cx, cy))       # its panel (-y) toward the middle
        with k.at(cx, cy, yaw):
            pylon(k, n)
        u = (cx / math.hypot(cx, cy), cy / math.hypot(cx, cy))
        for off, m, r in ((-0.08, "cable_red", 0.035), (0.08, "cable_green", 0.035)):
            px, py = -u[1] * off, u[0] * off
            pts = [(u[0] * 1.1 + px, u[1] * 1.1 + py, 0.05), (u[0] * 1.9 + px * 2 + u[1] * 0.2, u[1] * 1.9 + py * 2 - u[0] * 0.2, 0.04),
                   (u[0] * (math.hypot(cx, cy) - 0.42) + px, u[1] * (math.hypot(cx, cy) - 0.42) + py, 0.06)]
            k.pipe(pts, r, m, "pylon_cable", 6)
        k.light(cx * 0.92, cy * 0.92, 2.3, (120, 180, 255), 20.0, 2.5)
    k.spot(1.75, 1.0, toward=(2.75, 2.75))
    k.spot(-1.75, -1.0, toward=(-2.75, -2.75))
    k.spot(1.05, -1.7, toward=(0.0, 0.0))
    k.spot(-1.2, 1.65, toward=(0.0, 0.0))
    # --- west wall (south of the door) and east wall (north of it): monitoring consoles and chairs
    for side, along in (("W", -1.75), ("E", 1.75)):
        x, y, yaw = k.on_wall(side, along)
        sx = -1 if side == "W" else 1
        with k.at(x - sx * 0.35, y, yaw):
            kb.console(k, 1.4, ("scan", "graph"))
        with k.at(x - sx * 1.05, y - sx * 0.3, yaw + 180.0):
            kb.chair(k, "fabric_blue")
        k.spot(x - sx * 1.0, y + sx * 0.35, toward=(x, y + sx * 0.35))
    # --- north wall (west of the door) and south wall (east): racks of field monitors
    for side, along in (("N", -1.75), ("S", 1.75)):
        x, y, yaw = k.on_wall(side, along)
        sy = 1 if side == "N" else -1
        for i in range(2):
            with k.at(x - 0.3 + i * 0.6, y - sy * 0.25, yaw):
                k.box(-0.29, -0.25, 0.0, 0.29, 0.25, 1.9, "hull_dark", 0.01, "mon_rack")
                k.box(-0.24, -0.26, 1.0, 0.24, -0.25, 1.6, "gunmetal", 0.0, "mon_rack_bezel")
                k.quad((0, -0.262, 1.3), 0.42, 0.5, 0.0, "screen_scan" if i else "screen_graph", 0.0, "mon_rack_screen")
                for j in range(4):
                    k.box(-0.2 + j * 0.11, -0.27, 0.6, -0.14 + j * 0.11, -0.25, 0.66, ("glow_blue", "glow_green", "glow_red", "glow_blue")[j], 0.0, "mon_rack_lamp")
                k.box(-0.24, -0.26, 0.15, 0.24, -0.25, 0.45, "steel", 0.0, "mon_rack_door")
    kb.ceiling_lamp(k, -2.9, -1.75, 2.6, 1.0)
    kb.ceiling_lamp(k, 2.9, 1.75, 2.6, 1.0)
    k.focus = (0.0, 0.0, 1.3)
