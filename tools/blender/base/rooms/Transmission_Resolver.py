"""Transmission Resolver: the alien-signal decoder. Eight resolver cabinets (1.9 m) stand in a grid, two in each
quarter with an operator's console on the quarter's inner corner facing the map table, their sides covered in banks of green indicator lamps and their tops glowing green glass; a bronze decoder
coil (a drum wound in copper, an amber core) stands in each corner of the grid; cable trays run overhead along the
gaps between them in a lattice; a round map table glows in the middle where the aisles cross (as the game's picture
has it: a lattice of green-lit panels, a brown unit at each corner). On the roof: a lattice antenna tower topped by
a ring aerial, whip aerials round it."""
import importlib.util, math, os, random

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_Transmission_Resolver", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)

C = 0.6          # a cabinet's half width
P1, P2 = 1.4, 2.8   # the grid's lines (cabinet centres) from the middle


def materials(k):
    def lamps(x, y):
        cx, cy = x // 8, y // 8
        lx, ly = x % 8, y % 8
        if 2 <= lx <= 5 and 2 <= ly <= 5:
            r = kb._rnd(cx, cy, 41)
            if r < 0.62:
                return (90, 240, 110)
            if r < 0.72:
                return (250, 180, 50)
            if r < 0.76:
                return (240, 60, 40)
            return (20, 40, 30)
        if ly in (0, 7) and cx % 2 == 0:
            return (34, 40, 48)
        return (16, 22, 28)
    k.material("lamp_bank", (255, 255, 255), 0.2, 0.4, 1.4, kb._img("tx_lamp_bank", 64, 64, lamps), 0.5)
    k.material("resolver_top", (40, 110, 70), 0.0, 0.3, 0.35)    # a dim green glass: the tops no longer flood the view
    k.material("bronze", (150, 92, 44), 0.8, 0.35, 0.0)
    k.material("copper", (196, 110, 60), 0.9, 0.3, 0.0)


def cabinet(k, seed=1, h=1.9):
    """A resolver cabinet at the origin, 2C square: a dark frame, lamp banks on all four sides, a slot strip, a
    glowing glass top under a steel grille, a yellow label."""
    rnd = random.Random(seed)
    k.box(-C, -C, 0.0, C, C, h, "hull_dark", 0.015, "cab")
    k.box(-C - 0.01, -C - 0.01, 0.0, C + 0.01, C + 0.01, 0.12, "black", 0.0, "cab_kick")
    for yaw in (0, 90, 180, 270):
        with k.at(0, 0, yaw):
            k.box(-C + 0.08, -C - 0.012, 0.45, C - 0.08, -C + 0.02, h - 0.25, "lamp_bank", 0.0, "cab_lamps")
            k.box(-C + 0.08, -C - 0.02, 0.2, C - 0.08, -C + 0.02, 0.38, "gunmetal", 0.0, "cab_drawer")
            k.box(-C + 0.14, -C - 0.03, 0.27, C - 0.5, -C - 0.01, 0.31, "black", 0.0, "cab_slot")
            k.box(C - 0.4, -C - 0.03, 0.26, C - 0.16, -C - 0.01, 0.32, rnd.choice(("glow_green", "glow_amber")), 0.0, "cab_led")
            k.box(-C + 0.1, -C - 0.025, h - 0.2, -C + 0.4, -C - 0.01, h - 0.12, "yellow", 0.0, "cab_label")
            for x in (-C + 0.04, C - 0.04):
                k.box(x - 0.03, -C - 0.03, 0.0, x + 0.03, -C + 0.03, h, "steel", 0.0, "cab_post")
    k.box(-C + 0.08, -C + 0.08, h, C - 0.08, C - 0.08, h + 0.02, "resolver_top", 0.0, "cab_top")
    for i in range(5):
        x = -C + 0.08 + (i + 0.5) * (2 * C - 0.16) / 5
        k.box(x - 0.015, -C + 0.06, h + 0.02, x + 0.015, C - 0.06, h + 0.05, "steel", 0.0, "cab_grille")
    k.box(-C + 0.06, -0.015, h + 0.02, C - 0.06, 0.015, h + 0.05, "steel", 0.0, "cab_grille")


def decoder(k, h=1.7):
    """A decoder coil at the origin: a bronze drum on a dark foot, wound with copper turns, an amber core glowing out
    of its top under a cage, a gauge, cable glands."""
    k.turned(0, 0, [(0.0, 0.62), (0.15, 0.62), (0.2, 0.5), (0.2, 0.0)], "hull_dark", 24, "dec_foot")
    k.turned(0, 0, [(0.2, 0.46), (h - 0.2, 0.46), (h - 0.1, 0.38), (h - 0.1, 0.0)], "bronze", 24, "dec_drum")
    for i in range(9):
        k.ring(0, 0, 0.42 + i * (h - 0.75) / 8, 0.47, 0.03, "copper", "z", 24, 6, "dec_turn")
    k.ring(0, 0, 0.3, 0.48, 0.03, "hazard", "z", 24, 4, "dec_band")
    k.column(0, 0, 0.22, h - 0.1, h + 0.25, "glow_amber", 16, name="dec_core")
    for i in range(6):
        a = i * math.pi / 3
        k.column(0.3 * math.cos(a), 0.3 * math.sin(a), 0.02, h - 0.1, h + 0.3, "steel", 6, name="dec_cage")
    k.ring(0, 0, h + 0.3, 0.3, 0.025, "steel", "z", 16, 4, "dec_cage_ring")
    k.disc(0, -0.48, 1.0, 0.1, "white", "y", 14, 0.03, "dec_gauge")
    k.ring(0, -0.49, 1.0, 0.1, 0.015, "steel", "y", 14, 4, "dec_gauge_rim")
    for a in (200, 340):
        x, y = 0.5 * math.cos(math.radians(a)), 0.5 * math.sin(math.radians(a))
        k.cyl((x, y, 0.1), (x * 1.25, y * 1.25, 0.1), 0.06, "steel", 10, "dec_gland")


def map_table(k, r=0.6):
    """A round map table at the origin: a pedestal, a sea chart glowing in its top, a steel rim."""
    k.turned(0, 0, [(0.0, 0.32), (0.06, 0.32), (0.12, 0.15), (0.8, 0.15), (0.85, r), (0.95, r), (0.95, 0.0)], "hull_light", 32, "map_body")
    k.ring(0, 0, 0.95, r - 0.02, 0.03, "steel", "z", 32, 6, "map_rim")
    k.quad((0, 0, 0.955), r * 1.35, r * 1.35, 0.0, "screen_map", 90.0, "map_screen")


def tray(k, a, b, z=2.5):
    """An overhead cable tray from (x, y) a to b (straight along x or y), cables in it, hangers to the ceiling."""
    (x0, y0), (x1, y1) = a, b
    along_x = abs(x1 - x0) > abs(y1 - y0)
    w = 0.16
    if along_x:
        k.box(min(x0, x1), y0 - w, z, max(x0, x1), y0 + w, z + 0.03, "steel", 0.0, "tray")
        for s in (-1, 1):
            k.box(min(x0, x1), y0 + s * w - 0.015, z, max(x0, x1), y0 + s * w + 0.015, z + 0.12, "steel", 0.0, "tray_side")
        for i, m in enumerate(("black", "green", "black", "orange")):
            k.cyl((x0, y0 - 0.09 + i * 0.06, z + 0.06), (x1, y0 - 0.09 + i * 0.06, z + 0.06), 0.028, m, 6, "tray_cable")
    else:
        k.box(x0 - w, min(y0, y1), z, x0 + w, max(y0, y1), z + 0.03, "steel", 0.0, "tray")
        for s in (-1, 1):
            k.box(x0 + s * w - 0.015, min(y0, y1), z, x0 + s * w + 0.015, max(y0, y1), z + 0.12, "steel", 0.0, "tray_side")
        for i, m in enumerate(("black", "green", "black", "orange")):
            k.cyl((x0 - 0.09 + i * 0.06, y0, z + 0.06), (x0 - 0.09 + i * 0.06, y1, z + 0.06), 0.028, m, 6, "tray_cable")


def build(k):
    materials(k)
    I = k.shell(1, floor="floor_cream", lining="liner_green", roof_hatch=False)
    z, h = k.roof_z, k.roof_half
    # --- the roof: a lattice antenna tower with a ring aerial, whip aerials at the cap's corners
    with k.group("Shell_Roof"):
        k.box(-0.8, -0.8, z, 0.8, 0.8, z + 0.2, "hull_dark", 0.02, "tower_base")
        k.box(-0.82, -0.82, z + 0.05, 0.82, 0.82, z + 0.15, "hazard", 0.0, "tower_band")
        T = 2.6
        legs = [(-0.55, -0.55), (0.55, -0.55), (0.55, 0.55), (-0.55, 0.55)]
        top = [(x * 0.35, y * 0.35) for x, y in legs]
        for (ax, ay), (bx, by) in zip(legs, top):
            k.cyl((ax, ay, z + 0.2), (bx, by, z + 0.2 + T), 0.05, "steel", 8, "tower_leg")
        for j in range(4):
            t0, t1 = j / 4.0, (j + 1) / 4.0
            def p(i, t):
                (ax, ay), (bx, by) = legs[i % 4], top[i % 4]
                return (ax + (bx - ax) * t, ay + (by - ay) * t, z + 0.2 + T * t)
            for i in range(4):
                k.cyl(p(i, t0), p(i + 1, t1), 0.022, "steel_dark", 6, "tower_brace")
                k.cyl(p(i, t1), p(i + 1, t1), 0.022, "steel", 6, "tower_ring")
        k.column(0, 0, 0.04, z + 0.2 + T, z + 0.6 + T, "steel", 8, name="tower_mast")
        k.ring(0, 0, z + 0.4 + T, 0.65, 0.06, "copper", "z", 32, 8, "ring_aerial")
        for i in range(4):
            a = i * math.pi / 2
            k.cyl((0, 0, z + 0.4 + T), (0.62 * math.cos(a), 0.62 * math.sin(a), z + 0.4 + T), 0.02, "steel", 6, "ring_spoke")
        k.ball(0, 0, z + 0.65 + T, 0.1, "glow_green", 1.0, 10, "beacon")
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * h * 0.72, sy * h * 0.72
                k.turned(x, y, [(z, 0.16), (z + 0.15, 0.16), (z + 0.2, 0.08), (z + 0.2, 0.0)], "bronze", 12, "whip_foot")
                k.column(x, y, 0.045, z + 0.2, z + 1.6, "steel", 8, r_top=0.02, name="whip")
                k.ball(x, y, z + 1.62, 0.05, "glow_green", 1.0, 8, "whip_tip")
    # --- the grid: two cabinets in each quarter, a decoder coil in its corner, and on the inner corner (toward the
    # map table) an operator's console with its chair, facing the middle
    n = 0
    for sx in (-1, 1):
        for sy in (-1, 1):
            for cx, cy in ((P1, P2), (P2, P1)):
                n += 1
                with k.at(sx * cx, sy * cy, 0.0):
                    cabinet(k, n)
            with k.at(sx * P2, sy * P2, math.degrees(math.atan2(sx * P2, -sy * P2)) + 180.0):
                decoder(k)
            yaw = math.degrees(math.atan2(-sx, sy))
            dx, dy = -sx / math.sqrt(2), -sy / math.sqrt(2)
            px, py = sx * (P1 + 0.1), sy * (P1 + 0.1)
            with k.at(px, py, yaw):
                kb.console(k, 1.1, (("sonar", "text"), ("graph", "map"), ("text", "scan"), ("map", "graph"))[n // 2 - 1])
            with k.at(px + dx * 0.72, py + dy * 0.72, yaw + 180.0):
                kb.chair(k, "fabric_teal")
            if sx == sy:
                k.spot(px + dx * 0.78 + dy * 0.35, py + dy * 0.78 - dx * 0.35, toward=(px, py))
            k.light(sx * 2.1, sy * 2.1, 2.2, (150, 255, 170), 25.0, 3.0)
    # --- overhead cable trays along the gaps (a lattice seen from above), hung from the ceiling: they go with the roof
    # (Shell_Roof) so they fade with it when the camera flies in and leave the floor and the staff in view
    g = (P1 + P2) / 2
    with k.group("Shell_Roof"):
        for v in (-g, g):
            tray(k, (-I + 0.1, v), (I - 0.1, v))
            tray(k, (v, -I + 0.1), (v, I - 0.1))
        for v in (-g, g):
            for w in (-g, g):
                k.column(v, w, 0.04, 2.65, 2.8, "steel_dark", 8, name="tray_hanger")
    # --- the middle: the map table where the aisles cross
    map_table(k, 0.6)
    k.spot(0.0, -0.95, toward=(0.0, 0.0))
    k.spot(0.9, 0.35, toward=(0.0, 0.0))
    kb.ceiling_lamp(k, 0.0, 0.0, 2.6, 1.0)
    k.light(0.0, 0.0, 2.0, (230, 245, 255), 40.0, 4.0)
    # --- staff at the cabinets: in the cross aisles and the walkway round the walls
    k.spot(0.25, 2.8, toward=(P1, 2.8))
    k.spot(-2.8, -0.25, toward=(-2.8, -P1))
    k.spot(3.8, 1.4, toward=(P2, 1.4))
    k.spot(-1.4, 3.8, toward=(-1.4, P2))
    k.spot(1.4, -3.8, toward=(1.4, -P2))
    # --- the walls behind: pipe runs high on the north and south walls, notice boards by the doors
    for side in ("N", "S"):
        for along in (-2.0, 2.0):
            x, y, yaw = k.on_wall(side, along)
            with k.at(x, y, yaw):
                kb.wall_pipes(k, -1.1, 1.1, 2.25, 2, 0.05, 0.14)
    for side in ("E", "W"):
        x, y, yaw = k.on_wall(side, -1.1)
        with k.at(x, y, yaw):
            k.box(-0.3, -0.04, 1.1, 0.3, 0.0, 1.8, "cream", 0.0, "notice_board")
            k.quad((0, -0.045, 1.45), 0.5, 0.6, 0.0, "screen_text", 0.0, "notice")
    k.focus = (0.0, -0.6, 0.9)
    k.view = {"close": 5.5, "close_elevation": 45.0}
