"""Wide Array Sonar: four green transducers, one in each quarter, each on its turntable with a maintenance panel
facing the walkway; a cross of steel grating walkways between them from door to door, studded with orange marker
lamps; the four orange signal cables run in floor troughs to a hazard-striped junction in the middle, where a
cluster of screens hangs from the ceiling (the beam-former's picture); signal racks and wall panels between the
transducers (as the game's picture has it: four green transducers, a cross between them with orange marks).
On the roof: four small green radomes joined by cable trunks, a central antenna mast."""
import importlib.util, math, os, random

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("base_kit_for_Wide_Array_Sonar", os.path.join(_here, "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)
# the transducer, the rack and the materials are the Standard Sonar's
_spec = importlib.util.spec_from_file_location("base_room_parts_Standard_Sonar_for_Wide_Array", os.path.join(_here, "Standard_Sonar.py"))
ss = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ss)

D = 2.35        # the transducers' distance from the middle along x and y
S = 0.72        # their scale


def panel_post(k):
    """A maintenance panel on a post (user on -y): a sloped face of keys and a small screen, a yellow cap."""
    k.box(-0.12, -0.1, 0.0, 0.12, 0.1, 0.95, "hull_dark", 0.01, "post")
    k.obox((0, -0.05, 1.05), (0.5, 0.32, 0.22), 0, "hull_light", 0.02, "post_head", -25.0)
    k.quad((0, -0.205, 1.08), 0.28, 0.14, 0.0, "screen_graph", 25.0, "post_screen")
    rnd = random.Random(7)
    for i in range(4):
        k.obox((-0.18 + i * 0.12, -0.17, 0.98), (0.06, 0.04, 0.04), 0, rnd.choice(("glow_green", "glow_amber", "glow_red")), 0.0, "post_key", -25.0)
    k.box(-0.13, -0.11, 0.3, 0.13, 0.11, 0.4, "hazard", 0.0, "post_band")


def wall_box(k, w=0.7, seed=1):
    """A shallow wall-mounted junction box (wall at +y): a door with a lit gauge strip, cable conduits up the wall."""
    rnd = random.Random(seed)
    k.box(-w / 2, -0.25, 0.8, w / 2, 0.0, 1.9, "hull_light", 0.02, "jbox")
    k.box(-w / 2 + 0.05, -0.26, 0.85, w / 2 - 0.05, -0.25, 1.85, "steel", 0.0, "jbox_door")
    k.quad((0, -0.265, 1.55), w - 0.2, 0.3, 0.0, "screen_sonar" if seed % 2 else "screen_graph", 0.0, "jbox_screen")
    for i in range(5):
        k.box(-w / 2 + 0.12 + i * (w - 0.24) / 5, -0.28, 1.2, -w / 2 + 0.17 + i * (w - 0.24) / 5, -0.26, 1.25,
              rnd.choice(("glow_green", "glow_amber", "black")), 0.0, "jbox_lamp")
    for x in (-w / 4, w / 4):
        k.column(x, -0.08, 0.04, 1.9, 2.7, "steel_dark", 8, name="conduit")
        k.column(x, -0.08, 0.04, 0.05, 0.8, "steel_dark", 8, name="conduit")


def build(k):
    ss.materials(k)
    I = k.shell(1, floor="floor_green", lining="liner", roof_hatch=False)
    z, h = k.roof_z, k.roof_half
    # --- the roof: four small radomes on seats, cable trunks between them, an antenna mast in the middle
    with k.group("Shell_Roof"):
        q = h * 0.52
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * q, sy * q
                k.column(x, y, 0.72, z, z + 0.18, "hull_dark", 24, name="radome_seat")
                k.column(x, y, 0.74, z + 0.04, z + 0.12, "hazard", 24, name="radome_band")
                k.dome(x, y, z + 0.18, 0.62, 0.62, "radome", 24, "radome")
                for i in range(4):
                    a = i * math.pi / 2
                    pts = [(x + 0.63 * math.cos(math.radians(t)) * math.cos(a), y + 0.63 * math.cos(math.radians(t)) * math.sin(a),
                            z + 0.18 + 0.63 * math.sin(math.radians(t))) for t in range(0, 91, 18)]
                    k.pipe(pts, 0.022, "radome_dark", "radome_rib", 4)
        for sy in (-1, 1):
            k.box(-q + 0.7, sy * q - 0.12, z, q - 0.7, sy * q + 0.12, z + 0.16, "hull_dark", 0.0, "trunk")
        for sx in (-1, 1):
            k.box(sx * q - 0.12, -q + 0.7, z, sx * q + 0.12, q - 0.7, z + 0.16, "hull_dark", 0.0, "trunk")
        k.turned(0, 0, [(z, 0.35), (z + 0.2, 0.35), (z + 0.25, 0.2), (z + 0.25, 0.0)], "hull_light", 16, "mast_base")
        k.column(0, 0, 0.06, z + 0.25, z + 1.6, "steel", 8, name="mast")
        for zz, L in ((z + 0.9, 0.5), (z + 1.25, 0.35)):
            k.cyl((-L, 0, zz), (L, 0, zz), 0.025, "steel", 6, "mast_yard")
            k.cyl((0, -L, zz), (0, L, zz), 0.025, "steel", 6, "mast_yard")
        k.ball(0, 0, z + 1.65, 0.09, "glow_green", 1.0, 10, "beacon")
    # --- the cross of walkways (grating, raised a little) with orange marker lamps along their edges
    W = 0.7
    k.box(-W, -I, 0.0, W, I, 0.03, "grating", 0.0, "walk_ns")
    k.box(-I, -W, 0.0, -W, W, 0.03, "grating", 0.0, "walk_w")
    k.box(W, -W, 0.0, I, W, 0.03, "grating", 0.0, "walk_e")
    for t in (-3.3, -2.5, -1.7, 1.7, 2.5, 3.3):
        for e in (-1, 1):
            k.box(e * (W - 0.04) - 0.05, t - 0.05, 0.0, e * (W - 0.04) + 0.05, t + 0.05, 0.05, "glow_amber", 0.0, "walk_lamp")
            k.box(t - 0.05, e * (W - 0.04) - 0.05, 0.0, t + 0.05, e * (W - 0.04) + 0.05, 0.05, "glow_amber", 0.0, "walk_lamp")
    for e in (-1, 1):
        for a, b in (((-I, e * W), (-W, e * W)), ((W, e * W), (I, e * W)), ((e * W, -I), (e * W, -W)), ((e * W, W), (e * W, I))):
            k.box(min(a[0], b[0]) - 0.02, min(a[1], b[1]) - 0.02, 0.0, max(a[0], b[0]) + 0.02, max(a[1], b[1]) + 0.02, 0.035, "hazard", 0.0, "walk_edge")
    # --- the junction in the middle, the hanging screen cluster over it
    k.turned(0, 0, [(0.0, 0.5), (0.18, 0.5), (0.24, 0.42), (0.24, 0.0)], "hazard", 8, "junction")
    k.turned(0, 0, [(0.24, 0.3), (0.32, 0.3), (0.32, 0.0)], "gunmetal", 8, "junction_cap")
    k.ball(0, 0, 0.36, 0.07, "glow_green", 1.0, 8, "junction_lamp")
    k.column(0, 0, 0.06, 2.45, 2.8, "steel_dark", 8, name="cluster_rod")
    k.turned(0, 0, [(2.05, 0.1), (2.1, 0.42), (2.48, 0.42), (2.52, 0.1), (2.52, 0.0)], "gunmetal", 4, "cluster")
    for i in range(4):
        a = i * 90.0 + 45.0
        r = 0.3
        k.quad((r * math.sin(math.radians(a)), -r * math.cos(math.radians(a)), 2.29), 0.4, 0.3, a,
               ("screen_sonar", "screen_graph", "screen_sonar", "screen_map")[i], 0.0, "cluster_screen")
    k.spot(0.0, -1.0, yaw=180.0)
    k.spot(0.95, 0.55, toward=(0.0, 0.0))
    k.light(0.0, 0.0, 1.6, (190, 255, 200), 30.0, 3.5)
    # --- the four transducers, their cables, their maintenance panels facing the walkway
    for i, (sx, sy) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
        cx, cy = sx * D, sy * D
        L = math.hypot(cx, cy)
        ux, uy = -cx / L, -cy / L                     # toward the middle
        yaw = math.degrees(math.atan2(ux, -uy))       # turns the transducer's gland (its -y) toward the middle
        with k.at(cx, cy, yaw):
            ss.transducer(k, S)
        # the cable from the gland to the junction, low in a steel trough
        g = 1.1 * S + 0.16 * S
        p0 = (cx + ux * g, cy + uy * g)
        k.pipe([(p0[0], p0[1], 0.09), (p0[0] + ux * 0.4, p0[1] + uy * 0.4, 0.08), (-ux * 0.55, -uy * 0.55, 0.08),
                (-ux * 0.45, -uy * 0.45, 0.12)], 0.07, "cable_orange", "array_cable", 8)
        a0, b0 = (p0[0] + ux * 0.3, p0[1] + uy * 0.3), (-ux * 0.5, -uy * 0.5)
        k.obox(((a0[0] + b0[0]) / 2, (a0[1] + b0[1]) / 2, 0.035), (0.24, math.hypot(a0[0] - b0[0], a0[1] - b0[1]), 0.07),
               math.degrees(math.atan2(-ux, uy)), "steel_dark", 0.0, "cable_trough")
        # the maintenance panel on the walkway side (east or west of the transducer, by the N-S walk)
        px, py = sx * (W + 0.25), cy + sy * 0.15
        with k.at(px, py, 90.0 if sx < 0 else -90.0):
            panel_post(k)
        k.spot(px - sx * 0.55, py, toward=(px, py))
        k.light(cx, cy, 2.2, (180, 255, 200), 35.0, 3.5)
    # --- racks on the north and south walls beside the doors; junction boxes on the east and west walls
    for side in ("N", "S"):
        for along in (-1.15, 1.15):
            x, y, yaw = k.on_wall(side, along)
            off = -0.27 if side == "N" else 0.27
            with k.at(x, y + off, yaw):
                ss.rack(k, 0.6, 0.5, 2.0, int(along * 10) + (3 if side == "N" else 7), "gunmetal")
    for n, side in enumerate(("E", "W")):
        for m, along in enumerate((-1.15, 1.15)):
            with k.at(*k.on_wall(side, along)):
                wall_box(k, 0.66, n * 2 + m)
    k.spot(1.15, -3.05, yaw=0.0)
    k.spot(-3.05, 1.15, toward=(-4.15, 1.15))
    for x, y in ((-2.0, 0.0), (2.0, 0.0)):
        kb.ceiling_lamp(k, x, y, 2.6, 1.2)
    k.focus = (-D + 0.6, D - 0.8, 0.9)
    k.view = {"close": 5.5}
