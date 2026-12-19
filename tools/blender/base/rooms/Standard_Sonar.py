"""Standard Sonar: the base's ear. A big green acoustic transducer (an egg-shaped array head on a training turntable,
held in a yoke on a plinth) stands in the north-west quarter, its heavy orange cable snaking across the deck under a
hazard-striped cover to the transmitter cabinet; the operators' twin sonar console on the west wall, a big sonar
display over the plot console on the east wall, signal-processor racks on the north wall, a round plotting table
lit from inside and a listening desk in the south-east (as the game's picture has it: one green transducer, its
orange cable trailing away). On the roof: a green sonar radome."""
import importlib.util, math, os, random

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_Standard_Sonar", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)


def materials(k):
    k.material("radome", (62, 178, 84), 0.1, 0.3, 0.25)        # the transducer's acoustic window, rubbery green
    k.material("radome_dark", (22, 76, 44), 0.2, 0.5, 0.0)       # its element seams
    k.material("cable_orange", (236, 120, 24), 0.0, 0.55, 0.0)   # the sonar's thick signal cable


def transducer(k, s=1.0):
    """The sonar head at the origin: a plinth with a hazard band, a turntable, a yoke, and in it the green egg of the
    transducer array (its seams, its lamps); s scales it (1: 2.2 m across, 2.2 m high)."""
    R = 1.1 * s
    k.turned(0, 0, [(0.0, R + 0.2 * s), (0.015, R + 0.2 * s), (0.015, 0.0)], "hazard", 32, "tx_kerb")
    k.turned(0, 0, [(0.0, R), (0.28 * s, R), (0.32 * s, R - 0.05 * s), (0.32 * s, 0.0)], "hull_dark", 32, "tx_plinth")
    k.ring(0, 0, 0.3 * s, R - 0.02 * s, 0.02 * s, "steel", "z", 32, 4, "tx_plinth_lip")
    zt = 0.32 * s
    k.column(0, 0, 0.82 * s, zt, zt + 0.14 * s, "gunmetal", 32, name="tx_turntable")
    k.ring(0, 0, zt + 0.07 * s, 0.82 * s, 0.035 * s, "steel", "z", 32, 6, "tx_gear")
    zc = zt + 0.14 * s + 1.0 * s           # the egg's middle
    re = 0.58 * s
    sq = 1.3
    # the yoke: two posts, a cross-beam under the egg, hubs at its equator
    for sx in (-1, 1):
        px = sx * (re + 0.13 * s)
        k.box(px - 0.07 * s, -0.13 * s, zt + 0.14 * s, px + 0.07 * s, 0.13 * s, zc + 0.15 * s, "teal", 0.01, "tx_yoke")
        k.box(px - 0.075 * s, -0.135 * s, zt + 0.5 * s, px + 0.075 * s, 0.135 * s, zt + 0.62 * s, "hazard", 0.0, "tx_yoke_band")
        k.cyl((px, 0, zc), (sx * (re - 0.05 * s), 0, zc), 0.1 * s, "gunmetal", 14, "tx_hub")
        k.disc(px + sx * 0.08 * s, 0, zc, 0.08 * s, "steel", "x", 14, 0.03, "tx_hub_cap")
        k.box(px - 0.04 * s, -0.14 * s, zc - 0.35 * s, px + 0.04 * s, -0.13 * s, zc - 0.25 * s, "glow_green", 0.0, "tx_lamp")
    k.box(-re - 0.2 * s, -0.12 * s, zt + 0.14 * s, re + 0.2 * s, 0.12 * s, zt + 0.3 * s, "teal", 0.01, "tx_beam")
    # the egg and its seams (rings of hydrophone elements)
    k.ball(0, 0, zc, re, "radome", sq, 24, "tx_egg")
    for dz in (-0.55, -0.28, 0.0, 0.28, 0.55):
        h = dz * re * sq
        r = re * math.sqrt(max(0.0, 1.0 - dz * dz)) + 0.004
        k.ring(0, 0, zc + h, r, 0.012 * s, "radome_dark", "z", 24, 4, "tx_seam")
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        pts = []
        for t in range(-70, 71, 20):
            ca = math.cos(math.radians(t))
            pts.append(((re * ca + 0.006) * math.cos(a), (re * ca + 0.006) * math.sin(a), zc + re * sq * math.sin(math.radians(t))))
        k.pipe(pts, 0.012 * s, "radome_dark", "tx_meridian", 4)
    k.turned(0, 0, [(zc + re * sq - 0.04 * s, 0.16 * s), (zc + re * sq + 0.06 * s, 0.14 * s), (zc + re * sq + 0.06 * s, 0.0)], "gunmetal", 16, "tx_crown")
    k.ball(0, 0, zc + re * sq + 0.1 * s, 0.05 * s, "glow_amber", 1.0, 8, "tx_crown_lamp")
    # the cable gland at the plinth's foot (south side), where the signal cable leaves
    k.box(-0.18 * s, -R - 0.06 * s, 0.0, 0.18 * s, -R + 0.2 * s, 0.26 * s, "gunmetal", 0.01, "tx_gland")
    k.cyl((0, -R - 0.06 * s, 0.1 * s), (0, -R - 0.16 * s, 0.1 * s), 0.09 * s, "steel", 12, "tx_gland_nut")
    return zc


def rack(k, w=0.6, d=0.6, h=2.0, seed=1, body="gunmetal"):
    """A tall equipment rack, its front to -y: a steel front, rows of indicator lamps, a slot strip, a vent."""
    rnd = random.Random(seed)
    k.box(-w / 2, -d / 2, 0.0, w / 2, d / 2, h, body, 0.01, "rack")
    k.box(-w / 2 + 0.03, -d / 2 - 0.01, 0.08, w / 2 - 0.03, -d / 2 + 0.01, h - 0.08, "steel_dark", 0.0, "rack_front")
    for j in range(5):
        z = 0.35 + j * (h - 0.6) / 5
        k.box(-w / 2 + 0.06, -d / 2 - 0.02, z, w / 2 - 0.06, -d / 2, z + 0.16, "gunmetal", 0.0, "rack_unit")
        n = int((w - 0.16) / 0.06)
        for i in range(n):
            m = rnd.choice(("glow_green", "glow_green", "glow_amber", "glow_red", "black", "glow_blue"))
            x = -w / 2 + 0.09 + i * 0.06
            k.box(x, -d / 2 - 0.035, z + 0.1, x + 0.03, -d / 2 - 0.015, z + 0.13, m, 0.0, "rack_lamp")
        k.box(-w / 2 + 0.09, -d / 2 - 0.03, z + 0.03, w / 2 - 0.2, -d / 2 - 0.015, z + 0.06, "black", 0.0, "rack_slot")
    k.box(-w / 2 + 0.06, -d / 2 - 0.02, 0.1, w / 2 - 0.06, -d / 2, 0.28, "black", 0.0, "rack_vent")
    k.box(-w / 2 + 0.05, -d / 2 - 0.02, h - 0.14, w / 2 - 0.05, -d / 2, h - 0.1, "yellow", 0.0, "rack_label")


def plot_table(k, r=0.78):
    """A round plotting table at the origin: a pedestal, a steel rim, a sonar picture glowing in its top."""
    k.turned(0, 0, [(0.0, 0.4), (0.06, 0.4), (0.12, 0.18), (0.75, 0.18), (0.8, r), (0.92, r), (0.92, 0.0)], "hull_light", 32, "plot_body")
    k.ring(0, 0, 0.92, r - 0.02, 0.035, "steel", "z", 32, 6, "plot_rim")
    k.quad((0, 0, 0.925), r * 1.3, r * 1.3, 0.0, "screen_sonar", 90.0, "plot_screen")
    k.quad((0, 0, 0.926), r * 0.5, r * 0.5, 45.0, "screen_map", 90.0, "plot_screen_inset")
    for i in range(6):
        a = i * math.pi / 3 + 0.3
        k.obox((r * 0.93 * math.cos(a), r * 0.93 * math.sin(a), 0.94), (0.06, 0.06, 0.02), math.degrees(a),
               ("glow_green", "glow_amber", "glow_red")[i % 3], 0.0, "plot_key")


def amplifier(k, w=1.5):
    """The transmitter's power amplifier, backed onto a wall (+y): a tall teal cabinet with a high-voltage band,
    dials, a window of lit valves, cable glands at its foot."""
    k.box(-w / 2, -0.35, 0.0, w / 2, 0.35, 2.1, "teal", 0.02, "amp_body")
    k.box(-w / 2 - 0.01, -0.36, 1.86, w / 2 + 0.01, 0.36, 1.98, "hazard", 0.0, "amp_band")
    k.box(-w / 2 + 0.08, -0.37, 1.05, w / 2 - 0.08, -0.35, 1.65, "gunmetal", 0.0, "amp_window_frame")
    k.box(-w / 2 + 0.12, -0.38, 1.1, w / 2 - 0.12, -0.37, 1.6, "glow_amber", 0.0, "amp_window")
    for i in range(int((w - 0.3) / 0.16)):
        k.box(-w / 2 + 0.17 + i * 0.16, -0.39, 1.1, -w / 2 + 0.19 + i * 0.16, -0.38, 1.6, "gunmetal", 0.0, "amp_bar")
    for i, x in enumerate((-0.45, -0.15, 0.15, 0.45)):
        k.disc(x * w / 1.5, -0.36, 0.85, 0.09, "white", "y", 16, 0.02, "amp_dial")
        k.obox((x * w / 1.5 + 0.02, -0.375, 0.87), (0.012, 0.01, 0.08), 0, "red", 0.0, "amp_needle", 0.0)
        k.ring(x * w / 1.5, -0.37, 0.85, 0.09, 0.012, "steel", "y", 16, 4, "amp_dial_rim")
    k.box(-w / 2 + 0.1, -0.37, 0.2, w / 2 - 0.1, -0.35, 0.65, "hull_dark", 0.0, "amp_door")
    k.box(-0.05, -0.4, 0.38, 0.05, -0.37, 0.5, "steel", 0.0, "amp_handle")
    k.box(-w / 2 + 0.1, -0.37, 0.7, -w / 2 + 0.4, -0.355, 0.75, "red", 0.0, "amp_label")
    for x in (w / 2 - 0.25, w / 2 - 0.45):
        k.cyl((x, -0.35, 0.12), (x, -0.45, 0.12), 0.07, "steel", 12, "amp_gland")


def listening_desk(k):
    """A desk with two screens, a headset hung on a hook, a tape of the sea's sounds; user on -y."""
    kb.desk(k, 1.5, 0.7)
    kb.monitor(k, -0.35, 0.12, 0.76, 0.5, 0.34, "graph")
    kb.monitor(k, 0.3, 0.12, 0.76, 0.5, 0.34, "sonar")
    k.box(-0.15, -0.25, 0.76, 0.25, -0.05, 0.79, "gunmetal", 0.0, "keyboard")
    k.ring(-0.55, -0.15, 0.84, 0.08, 0.015, "black", "x", 12, 4, "headset_band")
    for s in (-1, 1):
        k.disc(-0.55 + s * 0.08, -0.15, 0.8, 0.045, "black", "x", 12, 0.04, "headset_cup")
    k.box(0.45, -0.3, 0.76, 0.65, -0.12, 0.8, "cream", 0.0, "notepad")


def build(k):
    materials(k)
    I = k.shell(1, floor="floor_blue", lining="liner", roof_hatch=False)
    z, h = k.roof_z, k.roof_half
    # --- the roof: the green sonar radome, ribbed, a hazard ring at its foot; a hydrophone mast and a cable reel
    with k.group("Shell_Roof"):
        k.column(0, 0, 1.6, z, z + 0.25, "hull_dark", 32, name="radome_seat")
        k.ring(0, 0, z + 0.25, 1.5, 0.05, "yellow", "z", 32, 6, "radome_ring")
        k.column(0, 0, 1.62, z + 0.06, z + 0.18, "hazard", 32, name="radome_band")
        k.dome(0, 0, z + 0.25, 1.45, 1.2, "radome", 32, "radome")
        for i in range(8):
            a = i * math.pi / 4
            pts = [(1.465 * math.cos(math.radians(t)) * math.cos(a), 1.465 * math.cos(math.radians(t)) * math.sin(a),
                    z + 0.25 + 1.215 * math.sin(math.radians(t))) for t in range(0, 91, 15)]
            k.pipe(pts, 0.03, "radome_dark", "radome_rib", 6)
        k.column(h * 0.75, -h * 0.75, 0.05, z, z + 1.3, "steel", 8, name="mast")
        k.cyl((h * 0.75 - 0.35, -h * 0.75, z + 1.05), (h * 0.75 + 0.35, -h * 0.75, z + 1.05), 0.03, "steel", 6, "mast_yard")
        for s in (-1, 1):
            k.column(h * 0.75 + s * 0.35, -h * 0.75, 0.05, z + 0.85, z + 1.05, "radome", 10, name="hydrophone")
        k.ball(h * 0.75, -h * 0.75, z + 1.35, 0.09, "glow_green", 1.0, 10, "beacon")
        k.cyl((-h * 0.7, -h * 0.6, z + 0.35), (-h * 0.7 + 0.7, -h * 0.6, z + 0.35), 0.25, "orange", 16, "reel_drum")
        k.box(-h * 0.7 - 0.1, -h * 0.6 - 0.3, z, -h * 0.7 + 0.8, -h * 0.6 + 0.3, z + 0.12, "hull_dark", 0.0, "reel_base")
        for x in (-h * 0.7 - 0.05, -h * 0.7 + 0.75):
            k.box(x - 0.04, -h * 0.6 - 0.1, z + 0.12, x + 0.04, -h * 0.6 + 0.1, z + 0.4, "steel_dark", 0.0, "reel_cheek")
    # --- north-west: the transducer
    TX, TY = -2.1, 2.1
    with k.at(TX, TY, 0.0):
        zc = transducer(k, 1.0)
    # a hoist rail over it from the north wall, its block parked
    k.box(TX - 0.07, TY - 0.2, 2.5, TX + 0.07, I, 2.62, "yellow", 0.0, "hoist_rail")
    k.box(TX - 0.12, I - 0.08, 2.2, TX + 0.12, I, 2.7, "steel_dark", 0.0, "hoist_bracket")
    k.box(TX - 0.12, TY - 0.1, 2.3, TX + 0.12, TY + 0.25, 2.5, "hull_dark", 0.01, "hoist_block")
    k.column(TX, TY + 0.07, 0.012, 2.1, 2.3, "black", 6, name="hoist_chain")
    k.box(TX - 0.04, TY + 0.03, 2.02, TX + 0.04, TY + 0.11, 2.1, "yellow", 0.0, "hoist_hook")
    k.spot(TX + 1.45, TY - 0.2, toward=(TX, TY))
    k.spot(TX + 0.2, TY - 1.55, toward=(TX, TY))
    k.light(TX + 0.6, TY - 0.6, 2.3, (170, 255, 190), 40.0, 4.0)
    # --- the signal cable: from the gland south, under a hazard cover across the west door's lane, to the amplifier
    gy = TY - 1.1 - 0.16
    k.pipe([(TX, gy, 0.1), (TX, gy - 0.15, 0.09), (TX + 0.35, 0.95, 0.09), (TX + 0.05, 0.85, 0.09), (TX + 0.05, -0.85, 0.09),
            (TX - 0.35, -1.3, 0.09), (TX + 0.15, -1.9, 0.09), (TX + 0.45, -2.6, 0.09), (-1.45, -3.0, 0.09), (-1.45, -3.35, 0.12)],
           0.085, "cable_orange", "sonar_cable", 8)
    k.box(TX - 0.15, -0.9, 0.0, TX + 0.25, 0.9, 0.2, "hazard", 0.01, "cable_cover")
    # a thinner green cable from the transducer to the operators' console
    k.pipe([(TX - 0.6, TY - 0.75, 0.05), (TX - 1.1, TY - 1.2, 0.05), (-3.35, 0.9, 0.05), (-3.35, -0.95, 0.05), (-3.6, -1.1, 0.05)],
           0.035, "green", "data_cable", 6)
    # --- west wall, south of the door: the operators' twin sonar console, one chair
    x, y, yaw = k.on_wall("W", -2.0)
    with k.at(x + 0.35, y, yaw):
        kb.console(k, 1.9, ("sonar", "sonar", "text"))
    with k.at(x + 1.05, y - 0.45, yaw + 180.0):
        kb.chair(k, "fabric_blue")
    k.spot(x + 1.0, y + 0.45, toward=(x, y + 0.45))
    kb.ceiling_lamp(k, x + 1.0, y, 2.6, 1.4)
    k.light(x + 1.1, y, 2.2, (255, 220, 170), 35.0, 4.0)
    # --- south wall, west part: the transmitter's power amplifier
    x, y, yaw = k.on_wall("S", -2.0)
    with k.at(x, y + 0.35, yaw):
        amplifier(k, 1.5)
    k.spot(-2.0, -2.75, yaw=0.0)
    # --- north wall, east part: three signal-processor racks
    x, y, yaw = k.on_wall("N", 1.9)
    for i in range(3):
        with k.at(x - 0.6 + i * 0.6, y - 0.3, yaw):
            rack(k, 0.58, 0.6, 2.0, 11 + i, "gunmetal" if i != 1 else "hull_dark")
    k.spot(1.9, 2.95, yaw=180.0)
    # --- east wall, north of the door: the big sonar display over the plot console
    x, y, yaw = k.on_wall("E", 1.9)
    with k.at(x, y, yaw):
        k.box(-1.0, -0.1, 1.58, 1.0, 0.0, 2.52, "gunmetal", 0.02, "display_frame")
        k.quad((0.0, -0.105, 2.05), 1.84, 0.86, 0.0, "screen_sonar", 0.0, "display")
        k.box(-1.0, -0.14, 2.5, 1.0, -0.06, 2.56, "hazard", 0.0, "display_band")
        with k.at(0.0, -0.35, 0.0):
            kb.console(k, 1.7, ("map", "text"))
        with k.at(-0.35, -1.05, 180.0):
            kb.chair(k, "fabric_blue")
    k.spot(x - 1.0, 1.35, toward=(x, 1.35))
    # --- south-east: the plotting table; the listening desk on the east wall; spares on the south wall
    with k.at(1.6, -1.8, 0.0):
        plot_table(k)
    k.spot(0.5, -1.8, toward=(1.6, -1.8))
    k.spot(1.6, -2.95, toward=(1.6, -1.8))
    k.spot(2.45, -1.05, toward=(1.6, -1.8))
    kb.ceiling_lamp(k, 1.6, -1.8, 2.6, 1.0)
    k.light(1.6, -1.8, 2.2, (200, 255, 210), 40.0, 4.0)
    x, y, yaw = k.on_wall("E", -2.05)
    with k.at(x - 0.35, y, yaw):
        listening_desk(k)
    with k.at(x - 0.95, y + 0.2, yaw + 180.0):
        kb.chair(k, "fabric_teal")
    x, y, yaw = k.on_wall("S", 2.0)
    with k.at(x, y + 0.2, yaw):
        kb.shelf(k, 1.4, 0.4, 1.9, 4, True, 5)
    k.focus = (TX + 0.6, TY - 0.8, 1.0)
