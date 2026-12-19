"""Alien Containment: a round holding chamber in the middle of the room, its glass wall lit green from within and split
in two by an armoured bulkhead, a captive in each cell (a big-eyed amphibious biped in one, a tentacled crawler in the
other, both our own inventions, each its own node Captive_1 / Captive_2 for Godot to show by the count held), a ring of hazard stripes and posts round it, life-support pipes up from its lid; the
warden's console and a monitoring desk on the north wall, the life-support pumps and filters, a transfer cage on
wheels, a rack of shock prods and a feed dispenser (as the game's picture has it: a round green-lit cylinder with a bar
across it and a console beside it). Roof: the chamber's armoured cap rises through it, ringed in green light."""
import importlib.util, math, os, random

_spec = importlib.util.spec_from_file_location(
    "base_kit_for_Alien_Containment", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit_base.py"))
kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kb)

R = 1.75        # the chamber's glass wall radius
TOP = 2.3       # its lid's underside


def mats(k):
    if "cell_glass" not in k._mats:
        k.material("cell_glass", (140, 255, 170), 0.0, 0.05, 0.25, None, 1.0, 0.22)   # the barrier glass, faintly lit
        k.material("cell_floor", (60, 150, 90), 0.0, 0.4, 0.9)                        # the cells' lit floor
        # a deep, saturated violet with a faint glow of its own: the green-lit cell and the warm lamps washed the old
        # mauve out to peach in Godot
        k.material("crawler", (96, 34, 150), 0.0, 0.3, 0.35)


def biped(k):
    """A squat amphibious biped (our own): stout legs, a pear body, long arms, a domed head with big black eyes and a
    frill, facing -y."""
    for s in (-1, 1):
        k.cyl((s * 0.12, 0, 0.05), (s * 0.13, 0.02, 0.6), 0.08, "alien_skin", 10, "leg")
        k.ball(s * 0.12, -0.06, 0.04, 0.09, "alien_skin", 0.45, 10, "foot")
        k.cyl((s * 0.26, 0, 1.12), (s * 0.4, -0.12, 0.62), 0.05, "alien_skin", 8, "arm")
        k.ball(s * 0.41, -0.13, 0.58, 0.06, "alien_skin", 1.0, 8, "hand")
    k.turned(0, 0, [(0.55, 0.16), (0.75, 0.25), (1.0, 0.25), (1.2, 0.18), (1.28, 0.0)], "alien_skin", 16, "body")
    k.ball(0, -0.02, 1.45, 0.2, "alien_skin", 1.1, 16, "head")
    for s in (-1, 1):
        k.ball(s * 0.09, -0.17, 1.48, 0.065, "black", 1.2, 10, "eye")
        k.obox((s * 0.2, 0.05, 1.5), (0.02, 0.2, 0.22), s * 20, "specimen", 0.0, "frill")
    k.box(-0.08, -0.2, 1.36, 0.08, -0.18, 1.38, "black", 0.0, "mouth")


def crawler(k):
    """A tentacled crawler (our own): a bulbous mantle on a ring of curling tentacles, a row of glowing spots."""
    k.ball(0, 0, 0.55, 0.32, "crawler", 1.25, 16, "mantle")
    k.ball(0, -0.18, 0.5, 0.16, "crawler", 1.0, 12, "snout")
    for s in (-1, 1):
        k.ball(s * 0.12, -0.28, 0.58, 0.05, "glow_amber", 1.0, 8, "eye")
    for i in range(7):
        a = i * 2 * math.pi / 7
        c, sn = math.cos(a), math.sin(a)
        k.pipe([(0.2 * c, 0.2 * sn, 0.35), (0.45 * c, 0.45 * sn, 0.12), (0.62 * c, 0.62 * sn, 0.05),
                (0.7 * math.cos(a + 0.5), 0.7 * math.sin(a + 0.5), 0.15)], 0.045, "crawler", "tentacle", 6)
    for i in range(5):
        a = math.radians(-60 + i * 30)
        k.ball(0.31 * math.sin(a), 0.31 * math.cos(a) * 0.3, 0.78, 0.03, "glow_blue", 1.0, 6, "spot")


def chamber(k):
    """The holding chamber at the origin."""
    # plinth and the hazard ring round it
    k.turned(0, 0, [(0, R + 0.45), (0.3, R + 0.45), (0.35, R + 0.38), (0.35, 0)], "hull_dark", 40, "plinth")
    k.turned(0, 0, [(0, R + 0.75), (0.01, R + 0.75), (0.01, 0)], "hazard", 40, "hazard_ring")
    k.column(0, 0, R - 0.02, 0.35, 0.37, "cell_floor", 40, name="cell_floor")
    for i in range(3):     # drain gratings in the cells' floors
        for s in (-1, 1):
            k.obox((s * 0.9, -0.6 + i * 0.6, 0.375), (0.5, 0.08, 0.01), 0, "black", 0.0, "drain")
    # the glass wall, open both ends (seen from outside), its frame posts and rings
    k.turned(0, 0, [(0.37, R), (TOP, R)], "cell_glass", 40, "cell_wall", caps=False)
    for zz in (0.37, TOP):
        k.ring(0, 0, zz, R + 0.02, 0.06, "steel", "z", 40, 6, "wall_ring")
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        x, y = (R + 0.05) * math.cos(a), (R + 0.05) * math.sin(a)
        k.column(x, y, 0.06, 0.35, TOP + 0.05, "hull_dark", 8, name="cell_post")
        k.box(x - 0.04, y - 0.04, 1.2, x + 0.04, y + 0.04, 1.4, "glow_red", 0.0, "post_lamp")
    # the bulkhead through the middle (north-south), its face hazard-striped
    k.box(-0.12, -R - 0.05, 0.35, 0.12, R + 0.05, TOP + 0.05, "hull", 0.02, "bulkhead")
    k.box(-0.13, -R - 0.06, 0.35, 0.13, -R + 0.25, 0.65, "hazard", 0.0, "bulkhead_foot")
    k.box(-0.13, R - 0.25, 0.35, 0.13, R + 0.06, 0.65, "hazard", 0.0, "bulkhead_foot")
    k.box(-0.13, -R - 0.06, 1.0, 0.13, -R + 0.4, 1.5, "gunmetal", 0.0, "cell_panel")
    k.box(-0.135, -R - 0.065, 1.2, 0.135, -R + 0.2, 1.3, "glow_green", 0.0, "cell_readout")
    # the lid: a slim steel rim round an open grille of a few thin bars, so the cells show from above
    k.cut(k.column(0, 0, R + 0.1, TOP, TOP + 0.12, "steel", 40, name="lid_ring"), 0, 0, R - 0.06, TOP - 0.5, TOP + 0.5, 40)
    k.box(-0.05, -R + 0.02, TOP + 0.04, 0.05, R - 0.02, TOP + 0.12, "steel_dark", 0.0, "lid_beam")
    for y in (-0.9, 0.9):
        h = math.sqrt(R * R - y * y) - 0.04
        k.box(-h, y - 0.015, TOP + 0.06, h, y + 0.015, TOP + 0.1, "steel_dark", 0.0, "lid_bar")
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        x, y = (R + 0.02) * math.cos(a), (R + 0.02) * math.sin(a)
        k.column(x, y, 0.08, TOP + 0.12, 2.78, ("teal", "steel_dark")[i % 2], 10, name="life_pipe")
        k.column(x, y, 0.1, TOP + 0.3, TOP + 0.36, "hazard", 10, name="pipe_band")
        k.column(x, y, 0.11, 2.7, 2.78, "hull_dark", 10, name="pipe_flange")
    # the captives, each a node of its own ("Captive_1" the biped in the west cell, "Captive_2" the crawler in the
    # east cell; pivots on the cell floor) so Godot shows only as many as the base holds
    with k.group("Captive_1", origin=(-0.85, 0.1, 0.37)):
        with k.at(-0.85, 0.1, 35.0, 0.37):
            biped(k)
    with k.group("Captive_2", origin=(0.9, -0.1, 0.37)):
        with k.at(0.9, -0.1, 110.0, 0.37):
            crawler(k)


def pump_skid(k, w=2.0):
    """Life-support pumps against a wall (+y): two horizontal tanks on saddles, a pump and motor, filters, gauges,
    pipes into the floor toward the chamber."""
    k.box(-w / 2, -0.4, 0.0, w / 2, 0.4, 0.15, "hull_dark", 0.01, "skid")
    k.cyl((-w / 2 + 0.1, 0.12, 0.65), (0.2, 0.12, 0.65), 0.32, "teal", 20, "tank")
    for x in (-w / 2 + 0.3, -0.1):
        k.box(x - 0.08, -0.15, 0.15, x + 0.08, 0.4, 0.4, "hull_dark", 0.0, "saddle")
    k.ring(-0.35, 0.12, 0.65, 0.325, 0.025, "hazard", "x", 20, 4, "tank_band")
    for x in (0.45, 0.75):
        k.turned(x, 0.15, [(0.15, 0.14), (1.1, 0.14), (1.2, 0.08), (1.25, 0)], "white", 14, "filter")
        k.column(x, 0.15, 0.145, 0.6, 0.7, "navy", 14, name="filter_band")
    k.cyl((0.3, -0.2, 0.35), (0.85, -0.2, 0.35), 0.15, "orange", 16, "pump")
    k.cyl((0.85, -0.2, 0.35), (0.95, -0.2, 0.35), 0.1, "steel", 12, "pump_shaft")
    k.pipe([(0.2, 0.12, 0.65), (0.3, -0.2, 0.65), (0.3, -0.2, 0.5)], 0.06, "steel_dark", "pump_pipe")
    k.pipe([(-0.3, -0.25, 0.65), (-0.3, -0.45, 0.65), (-0.3, -0.45, 0.0)], 0.07, "teal", "floor_pipe")
    for i, x in enumerate((-0.7, -0.45, 0.0)):
        k.cyl((x, 0.35, 1.6), (x, 0.2, 1.6), 0.07, "steel", 14, "gauge")
        k.disc(x, 0.195, 1.6, 0.055, ("glow_green", "white", "glow_amber")[i], "y", 14, 0.01, "gauge_face")
    k.pipe([(-w / 2 + 0.1, 0.3, 1.3), (w / 2 - 0.1, 0.3, 1.3)], 0.05, "steel_dark", "header_pipe")
    for x in (-0.7, -0.45, 0.0):
        k.pipe([(x, 0.3, 1.3), (x, 0.3, 1.55)], 0.025, "steel_dark", "gauge_pipe")


def transfer_cage(k):
    """A wheeled transfer cage, its door to -y: a base with castors, bars, a roof, a hazard sign and a push bar."""
    for x in (-0.45, 0.45):
        for y in (-0.45, 0.45):
            k.ball(x, y, 0.06, 0.06, "rubber", 1.0, 8, "castor")
    k.box(-0.55, -0.55, 0.12, 0.55, 0.55, 0.25, "hull_dark", 0.02, "cage_base")
    k.box(-0.55, -0.55, 1.75, 0.55, 0.55, 1.85, "hull_dark", 0.02, "cage_roof")
    for i in range(8):
        t = -0.5 + i / 7
        for (x, y) in ((t, -0.5), (t, 0.5), (-0.5, t), (0.5, t)):
            k.column(x, y, 0.018, 0.25, 1.75, "steel", 6, name="cage_bar")
    k.box(-0.56, -0.56, 0.9, 0.56, 0.56, 0.95, "hazard", 0.0, "cage_band")
    k.box(-0.15, -0.58, 1.4, 0.15, -0.56, 1.6, "yellow", 0.0, "cage_sign")
    k.box(-0.08, -0.59, 1.45, 0.08, -0.58, 1.55, "black", 0.0, "cage_sign_mark")
    k.cyl((-0.4, 0.62, 1.1), (0.4, 0.62, 1.1), 0.025, "yellow", 8, "push_bar")


def prod_rack(k):
    """A wall rack of shock prods and restraints (wall at +y)."""
    k.box(-0.6, 0.15, 0.6, 0.6, 0.2, 2.0, "hull_dark", 0.0, "prod_board")
    for i in range(5):
        x = -0.48 + i * 0.24
        k.box(x - 0.025, 0.08, 0.9, x + 0.025, 0.15, 1.75, "black", 0.0, "prod")
        k.box(x - 0.03, 0.07, 1.6, x + 0.03, 0.15, 1.78, "yellow", 0.0, "prod_head")
        k.box(x - 0.01, 0.1, 1.78, x + 0.01, 0.13, 1.85, "glow_blue", 0.0, "prod_tip")
    for i in range(3):
        k.ring(-0.35 + i * 0.35, 0.12, 0.75, 0.08, 0.015, "steel", "y", 12, 4, "shackle")
    k.box(-0.6, -0.1, 0.55, 0.6, 0.2, 0.6, "steel", 0.0, "rack_shelf")


def feeder(k):
    """A feed dispenser (wall at +y): a cream cabinet with a hopper on top, a chute, sacks of feed by it."""
    k.box(-0.45, -0.3, 0.0, 0.45, 0.3, 1.3, "cream", 0.02, "feeder")
    k.turned(0, 0.0, [(1.3, 0.25), (1.9, 0.4), (2.05, 0.4), (2.05, 0)], "hull_light", 16, "hopper")
    k.box(-0.15, -0.35, 0.5, 0.15, -0.3, 0.8, "gunmetal", 0.0, "chute")
    k.box(-0.35, -0.31, 1.0, -0.15, -0.3, 1.15, "glow_amber", 0.0, "feeder_lamp")
    k.quad((0.18, -0.305, 1.08), 0.3, 0.2, 0.0, "screen_text", 0.0, "feeder_screen")
    for i, (x, y) in enumerate(((0.65, -0.1), (0.7, 0.2))):
        k.ball(x, y, 0.22, 0.25, ("wood", "cream")[i], 0.9, 10, "sack")


def build(k):
    mats(k)
    I = k.shell(1, floor="grating", lining="liner", roof_hatch=False)
    z, h = k.roof_z, k.roof_half
    # --- the roof: the chamber's armoured cap through it, ringed in green light, clamps, vents, a red beacon
    with k.group("Shell_Roof"):
        k.column(0, 0, 1.9, z, z + 0.15, "hull_dark", 40, name="cap_base")
        k.column(0, 0, 1.75, z + 0.15, z + 0.22, "glow_green", 40, name="cap_glow")
        k.turned(0, 0, [(z + 0.22, 1.7), (z + 0.5, 1.6), (z + 0.75, 1.2), (z + 0.85, 0.5), (z + 0.85, 0)], "hull", 40, "cap")
        k.ring(0, 0, z + 0.5, 1.6, 0.06, "hazard", "z", 40, 6, "cap_band")
        for i in range(8):
            a = i * math.pi / 4
            x, y = 1.75 * math.cos(a), 1.75 * math.sin(a)
            k.obox((x, y, z + 0.3), (0.3, 0.2, 0.35), math.degrees(a), "gunmetal", 0.02, "clamp")
        k.column(0, 0, 0.45, z + 0.85, z + 1.05, "hull_dark", 20, name="cap_vent")
        k.column(0, 0, 0.35, z + 1.05, z + 1.07, "black", 20, name="cap_vent_mouth")
        for sx, sy in ((h * 0.75, h * 0.75), (-h * 0.75, -h * 0.75)):
            k.column(sx, sy, 0.05, z, z + 0.9, "steel", 8, name="mast")
            k.ball(sx, sy, z + 0.95, 0.1, "glow_red", 1.0, 10, "beacon")
    # --- the chamber in the middle, its light
    chamber(k)
    k.light(-0.85, 0.0, 1.9, (120, 255, 150), 70.0, 3.5)
    k.light(0.85, 0.0, 1.9, (120, 255, 150), 70.0, 3.5)
    # guards by the chamber, watching it
    k.spot(-2.55, -1.9, toward=(0.0, 0.0))
    k.spot(2.3, 1.55, toward=(0.0, 0.0))
    # --- north wall: the warden's console west of the door, the life-support pumps east of it
    x, y, yaw = k.on_wall("N", -2.0)
    with k.at(x, y - 0.35, yaw):
        kb.console(k, 1.8, ("scan", "graph", "text"))
    with k.at(x - 0.3, y - 1.05, yaw + 180.0):
        kb.chair(k, "fabric_red")
    k.spot(-1.55, 3.05, yaw=180.0)
    x, y, yaw = k.on_wall("N", 2.0)
    with k.at(x, y - 0.4, yaw):
        pump_skid(k, 2.0)
    k.spot(2.3, 3.0, yaw=180.0)
    # --- west wall: the shock prods north of the door, the feed dispenser south of it
    x, _, yaw = k.on_wall("W", 2.1)
    with k.at(x + 0.2, 2.1, yaw):
        prod_rack(k)
    x, _, yaw = k.on_wall("W", -1.9)
    with k.at(x + 0.32, -1.9, yaw):
        feeder(k)
    k.spot(-3.1, -1.4, toward=(-4.15, -1.7))
    # --- east wall: the transfer cage north of the door, a monitoring desk south of it
    with k.at(3.35, 2.0, 90.0):
        transfer_cage(k)
    x, _, yaw = k.on_wall("E", -1.9)
    with k.at(x - 0.35, -1.9, yaw):
        kb.desk(k, 1.4, 0.7)
        kb.monitor(k, -0.3, 0.12, 0.76, 0.5, 0.34, "scan", 0.0)
        kb.monitor(k, 0.25, 0.12, 0.76, 0.5, 0.34, "graph", 0.0)
    with k.at(x - 1.0, -1.9, yaw + 180.0):
        kb.chair(k, "fabric_red")
    k.spot(2.95, -1.4, toward=(4.15, -1.9))
    # --- south wall: lockers west of the door, a decontamination shower east of it
    x, y, yaw = k.on_wall("S", -2.0)
    with k.at(x, y + 0.26, yaw):
        kb.locker_row(k, 3, 0.5, 2.0, 0.5, "hull_light")
    x, y, yaw = k.on_wall("S", 2.0)
    with k.at(x, y + 0.5, yaw):
        k.box(-0.5, -0.5, 0.0, 0.5, 0.5, 0.05, "steel", 0.0, "shower_tray")
        k.box(-0.52, -0.5, 0.0, 0.52, -0.46, 0.1, "hazard", 0.0, "shower_kerb")
        for s in (-1, 1):
            k.box(s * 0.5 - 0.03, -0.5, 0.05, s * 0.5 + 0.03, 0.5, 2.2, "hull_light", 0.0, "shower_side")
            k.box(s * 0.5 - 0.015, -0.48, 0.3, s * 0.5 + 0.015, 0.48, 2.1, "glass", 0.0, "shower_glass")
        k.box(-0.5, -0.5, 2.2, 0.5, 0.5, 2.28, "hull_light", 0.0, "shower_top")
        k.column(0, 0.0, 0.18, 2.15, 2.2, "steel", 14, name="shower_rose")
        k.box(-0.25, 0.45, 1.3, 0.25, 0.5, 1.6, "yellow", 0.0, "shower_sign")
    # warning lamps and pipes on the walls
    for side in ("W", "E"):
        with k.at(*k.on_wall(side, 0.0)):
            kb.wall_pipes(k, -3.0, 3.0, 2.35, 2, 0.05, 0.14, ("steel_dark", "teal"))
    k.light(-2.0, 3.0, 2.2, (255, 226, 180), 40.0, 4.0)
    k.focus = (0.0, 0.0, 1.0)
    k.view = {"close": 6.0}
