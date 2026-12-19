"""The laboratory: a 10 x 10 m base cell where 50 scientists (the game's laboratory space) work round an autopsy.

Laid out from the walls in (metres, x east, y north, the inner wall faces at 4.2, see ../kit.py):
  - the west wall: two benches of computer terminals, 5 places each, jars on two shelves above;
  - the east wall: microscopes on the north bench, centrifuges and sample racks on the south one, 5 places each, a
    wide viewport to the sea over each;
  - the north wall: three specimen tanks of glowing fluid (north-west) and an analysis bench (north-east), 3 each,
    viewports behind them;
  - the south wall: the corridor door, open; a big display wall where four stand (south-west, a part of Wall_S, so
    that it goes with the wall when the base view cuts it away); a sample bench of three (south-east);
  - in the middle a raised autopsy platform (3.8 x 2.3 m, 0.12 high): the table along x under a big surgical lamp, a
    scanner arm, an instrument trolley, a specimen tray, a scan monitor; eight round the table, nine more watching
    from the free floor and two by the north door.
  - a free ring about 1 m wide round the platform, and a free path from each door to it.
Outside it looks like every other room (kit_base.py): the hull's plates and a dark skirt on the walls, and a ribbed
roof sloping up to an octagonal cap with a skylight, two stacks and a beacon.
The body on the table (an Aquatoid, opened at the chest, a sheet over its legs) is a group of its own, Autopsy_Body,
and the sheet another, Autopsy_Sheet: the base view can show them, or lay its own Aquatoid on Autopsy_Table.

Built with ../kit.py, not kit_base.py (KIT below: build_rooms.py runs such rooms through that kit and also writes
Laboratory_spots.json); the Light_n empties carry kit_base's extras (colour, energy, range) for the base view's lights.
"""
import math
import numpy as np
from mathutils import Matrix, Vector

KIT = "kit.py"  # this room is modelled with ../kit.py (see build_rooms.py)

IN, OUT, H = 4.2, 4.4, 3.1  # inner wall face, outer wall face, ceiling
DOOR, DOOR_H = 0.6, 2.1      # half the door's width, its height
PLAT = (1.9, 1.15, 0.12)     # the autopsy platform: half length (x), half width (y), height
TOP = PLAT[2] + 0.95         # the table top
WALLS = {"N": 0.0, "W": 90.0, "S": 180.0, "E": -90.0}  # each wall's frame: local +y toward it, local x along it


def materials(k, kit):
    k.material("tile", (128, 146, 152), 0.1, 0.4)
    k.material("hull", (70, 150, 160), 0.55, 0.45)       # the outside, as kit_base.py's rooms
    k.material("hull_dark", (34, 82, 96), 0.6, 0.5)
    k.material("hull_rib", (40, 98, 112), 0.65, 0.4)
    k.material("skin_alien", (47, 120, 57), 0.0, 0.55)
    k.material("skin_alien_pale", (113, 154, 76), 0.0, 0.55)
    k.material("nodule", (207, 207, 152), 0.0, 0.5)
    k.material("eye_red", (200, 30, 20), 0.0, 0.25, 0.6)
    cav = k.material("cavity", (58, 6, 14), 0.0, 0.8)
    cav.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.15
    k.material("flesh", (104, 22, 34), 0.0, 0.4)
    k.material("organ_violet", (84, 40, 92), 0.0, 0.22)
    k.material("organ_yellow", (140, 128, 58), 0.0, 0.25)
    k.material("viewport", (4, 14, 26), 0.0, 0.08, 1.6, glow_image=kit.image("caustic", kit.caustic()))
    k.material("screen", (6, 12, 18), 0.0, 0.2, 1.8, glow_image=kit.image("screens", screens(kit).pixels()))
    k.material("board", (6, 12, 18), 0.0, 0.2, 1.4, glow_image=kit.image("board", board(kit).pixels()))


# --- pictures on the screens, painted from code ----------------------------------------------------------------------

def screens(kit):
    """Eight 256 px screens in a 4 x 2 atlas: traces, bars, a molecule, a body scan, lists, sonar, spectra, a gauge."""
    c = kit.Canvas(1024, 512, (4, 16, 26))
    rng = np.random.default_rng(7)
    cy, gr, wt, rd, am = (80, 230, 255), (90, 240, 140), (210, 240, 250), (255, 80, 60), (255, 190, 70)
    for t in range(8):
        x0, y0 = (t % 4) * 256, (t // 4) * 256
        c.rect(x0, y0, x0 + 256, y0 + 18, (16, 60, 80))
        c.text(x0 + 8, y0 + 6, 120, 1, wt, rng, size=3)
        c.frame(x0 + 2, y0 + 2, x0 + 254, y0 + 254, (30, 90, 110), 2)
        if t == 0:   # traces
            for row, col in enumerate((gr, cy, am)):
                base = y0 + 60 + row * 65
                pts = []
                for i in range(120):
                    x = x0 + 12 + i * 2
                    s = math.sin(i * 0.35 + row) * 6 + (22 if i % 30 == 12 else 0) - (10 if i % 30 == 14 else 0)
                    pts.append((x, base - s))
                c.poly(pts, col, 2)
        elif t == 1:  # bars
            for i in range(10):
                h = rng.uniform(30, 170)
                c.rect(x0 + 18 + i * 22, y0 + 230 - h, x0 + 34 + i * 22, y0 + 230, cy if i % 3 else am)
            c.line(x0 + 12, y0 + 232, x0 + 244, y0 + 232, wt, 2)
        elif t == 2:  # a molecule
            pts = [(x0 + 128 + 70 * math.cos(a), y0 + 138 + 70 * math.sin(a)) for a in np.linspace(0, 6.28, 7)[:-1]]
            c.poly([(int(a), int(b)) for a, b in pts], wt, 3, closed=True)
            for i, (a, b) in enumerate(pts):
                c.ellipse(a, b, 11, 11, (cy, rd, gr)[i % 3], fill=True)
                c.line(a, b, x0 + 128 + (a - x0 - 128) * 1.6, y0 + 138 + (b - y0 - 138) * 1.6, wt, 2)
        elif t == 3:  # the Aquatoid scanned
            c.ellipse(x0 + 128, y0 + 75, 48, 40, cy, 3)
            c.ellipse(x0 + 110, y0 + 82, 9, 6, rd, fill=True)
            c.ellipse(x0 + 146, y0 + 82, 9, 6, rd, fill=True)
            c.poly([(x0 + 112, y0 + 115), (x0 + 96, y0 + 200), (x0 + 112, y0 + 240)], cy, 3)
            c.poly([(x0 + 144, y0 + 115), (x0 + 160, y0 + 200), (x0 + 144, y0 + 240)], cy, 3)
            c.ellipse(x0 + 128, y0 + 160, 18, 22, am, 2)
            c.ellipse(x0 + 120, y0 + 156, 8, 10, rd, fill=True)
            c.text(x0 + 180, y0 + 120, 64, 12, gr, rng, gap=9)
        elif t == 4:  # lists
            c.text(x0 + 12, y0 + 32, 230, 26, cy, rng, gap=8)
            c.rect(x0 + 10, y0 + 110, x0 + 246, y0 + 122, (30, 100, 120))
        elif t == 5:  # sonar
            for r in (30, 60, 90, 112):
                c.ellipse(x0 + 128, y0 + 140, r, r, gr, 2)
            c.line(x0 + 128, y0 + 140, x0 + 210, y0 + 70, gr, 3)
            for i in range(6):
                a = rng.uniform(0, 6.28)
                r = rng.uniform(20, 105)
                c.ellipse(x0 + 128 + r * math.cos(a), y0 + 140 + r * math.sin(a), 4, 4, am, fill=True)
        elif t == 6:  # spectra
            for i in range(60):
                h = 80 + 70 * math.sin(i * 0.3) * math.sin(i * 0.11 + 1) + rng.uniform(0, 30)
                col = (int(60 + i * 3), int(120 + 2 * i) % 255, 255 - i * 3)
                c.rect(x0 + 10 + i * 4, y0 + 240 - h, x0 + 13 + i * 4, y0 + 240, col)
        else:         # a tank's gauge
            c.ellipse(x0 + 128, y0 + 130, 80, 80, cy, 4)
            c.line(x0 + 128, y0 + 130, x0 + 180, y0 + 80, am, 4)
            c.text(x0 + 40, y0 + 222, 176, 3, gr, rng, gap=8, size=3)
    return c


def board(kit):
    """The display wall: the Aquatoid's anatomy, its organs marked, charts and notes."""
    c = kit.Canvas(1024, 512, (8, 26, 44))
    rng = np.random.default_rng(11)
    cy, wt, rd, am, gr = (110, 220, 255), (220, 240, 250), (255, 90, 70), (255, 200, 80), (110, 240, 150)
    c.rect(0, 0, 1024, 30, (20, 80, 104))
    c.text(14, 10, 300, 1, wt, rng, size=4)
    # the body, life size on the left
    c.ellipse(200, 120, 92, 78, cy, 4)                  # the skull
    for a in np.linspace(-2.6, -0.5, 6):
        c.ellipse(200 + 80 * math.cos(a), 120 + 66 * math.sin(a), 7, 7, am, fill=True)  # its nodules
    c.ellipse(166, 132, 15, 10, rd, fill=True)
    c.ellipse(234, 132, 15, 10, rd, fill=True)
    c.poly([(180, 196), (150, 230), (130, 360), (160, 470)], cy, 4)
    c.poly([(220, 196), (250, 230), (270, 360), (240, 470)], cy, 4)
    c.poly([(150, 230), (90, 330), (80, 400)], cy, 3)
    c.poly([(250, 230), (310, 330), (320, 400)], cy, 3)
    c.ellipse(186, 270, 20, 30, rd, 3)
    c.ellipse(218, 280, 16, 26, am, 3)
    c.ellipse(200, 345, 34, 26, gr, 3)
    for (x, y), (lx, ly) in (((186, 270), (380, 230)), ((218, 280), (380, 290)), ((200, 345), (380, 360)),
                             ((166, 132), (380, 110))):
        c.line(x, y, lx, ly, wt, 1.5)
        c.text(lx + 6, ly - 4, 110, 2, wt, rng, gap=7)
    # charts in the middle
    c.frame(540, 60, 780, 240, cy, 2)
    pts = [(550 + i * 5, 220 - 120 * (1 - math.exp(-i / 14.0)) - rng.uniform(0, 8)) for i in range(45)]
    c.poly(pts, am, 3)
    c.frame(540, 270, 780, 470, cy, 2)
    for i in range(9):
        h = rng.uniform(30, 170)
        c.rect(556 + i * 25, 460 - h, 574 + i * 25, 460, gr if i % 2 else cy)
    # notes on the right
    c.rect(810, 60, 1000, 250, (40, 70, 60))
    c.text(822, 74, 168, 18, wt, rng, gap=9)
    c.rect(810, 280, 1000, 470, (70, 40, 40))
    c.text(822, 294, 168, 18, am, rng, gap=9)
    return c


# --- the shell ------------------------------------------------------------------------------------------------------

def floor(k):
    k.box(-OUT, -OUT, -0.14, OUT, OUT, -0.02, "deck_dark", name="slab")
    n, size = 6, 2 * IN / 6
    for i in range(n):
        for j in range(n):
            x0, y0 = -IN + i * size, -IN + j * size
            edge = i in (0, n - 1) or j in (0, n - 1)
            k.box(x0 + 0.012, y0 + 0.012, -0.02, x0 + size - 0.012, y0 + size - 0.012, 0.0,
                  "deck_grate" if edge and (i + j) % 2 else "deck", 0.006, "plate")
            if not edge:  # rows of rivets along the plates' edges, as round heads
                pass
    for side, yaw in WALLS.items():  # the thresholds out to the cell's edge, where the corridors join
        with k.at(0, 0, yaw):
            k.box(-DOOR, IN - 0.02, -0.02, DOOR, 5.0, 0.0, "deck_grate", 0.004, "threshold")
            for x in (-DOOR + 0.06, DOOR - 0.06):
                k.box(x - 0.04, IN, 0.0, x + 0.04, 5.0, 0.008, "hazard", 0.0, "threshold_strip")


def wall(k, side):
    """One wall in its own frame (local +y toward it): its pieces either side of the door, ribs, bands and pipes."""
    t0 = IN
    for a, b in ((-OUT, -DOOR - 0.15), (DOOR + 0.15, OUT)):
        k.box(a, t0, 0.0, b, OUT, H, "wall", 0.0, "wall")
    k.box(-DOOR - 0.15, t0, DOOR_H + 0.15, DOOR + 0.15, OUT, H, "wall", 0.0, "lintel")
    # the door frame: jambs and a header standing a little proud, striped
    for s in (-1, 1):
        k.box(s * DOOR, t0 - 0.1, 0.0, s * (DOOR + 0.18), OUT + 0.0, DOOR_H + 0.18, "trim", 0.015, "jamb")
        for i in range(6):
            z = 0.1 + i * 0.32
            k.box(s * (DOOR + 0.01), t0 - 0.105, z, s * (DOOR + 0.17), t0 - 0.095, z + 0.14, "hazard", 0.0, "stripe")
    k.box(-DOOR - 0.18, t0 - 0.1, DOOR_H, DOOR + 0.18, OUT, DOOR_H + 0.18, "trim", 0.015, "header")
    k.box(-0.18, t0 - 0.12, DOOR_H + 0.05, 0.18, t0 - 0.1, DOOR_H + 0.13, "led_green", 0.0, "door_lamp")
    k.box(DOOR + 0.22, t0 - 0.05, 1.15, DOOR + 0.42, t0, 1.45, "steel_dark", 0.01, "door_panel")
    k.box(DOOR + 0.26, t0 - 0.055, 1.3, DOOR + 0.38, t0 - 0.05, 1.4, "led_amber", 0.0, "door_button")
    # the wall's face: a dark kick band, ribs, an upper teal band
    for a, b in ((-IN, -DOOR - 0.18), (DOOR + 0.18, IN)):
        k.box(a, t0 - 0.03, 0.0, b, t0, 0.14, "wall_dark", 0.0, "kick")
        k.box(a, t0 - 0.025, 2.36, b, t0, 2.44, "trim", 0.0, "band")
        k.box(a, t0 - 0.015, 0.14, b, t0, 2.36, "wall_panel", 0.0, "panel")
    for x in (-3.55, -2.0, 2.0, 3.55):
        k.box(x - 0.07, t0 - 0.09, 0.0, x + 0.07, t0, H, "rib", 0.02, "rib")
    # pipes along the wall, high up, with brackets; they jog over the door lamp
    for z, y, r, m in ((2.56, t0 - 0.13, 0.045, "pipe"), (2.70, t0 - 0.13, 0.035, "pipe_teal"),
                       (2.62, t0 - 0.24, 0.025, "pipe_red")):
        k.pipe([(-IN + 0.02, y, z), (IN - 0.02, y, z)], r, m, 2, "wall_pipe")
    for x in (-3.55, -2.0, -0.95, 0.95, 2.0, 3.55):
        k.box(x - 0.03, t0 - 0.28, 2.5, x + 0.03, t0, 2.76, "steel_dark", 0.0, "bracket")


def corner_pipes(k):
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        x, y = sx * (IN - 0.09), sy * (IN - 0.09)
        k.cyl(x, y, 0.0, H, 0.06, "pipe", 12)
        for z in (0.4, 1.4, 2.4):
            k.cyl(x, y, z, z + 0.05, 0.075, "steel_dark", 12)
        k.cyl(x - sx * 0.12, y - sy * 0.03, 0.0, H, 0.03, "pipe_teal", 8)


def viewport(k, cx, cz, w, h):
    """A port to the sea, on the wall of the current frame (it faces -y): a heavy frame, dark glass that glows faintly
    with the light that comes down through the water."""
    y = IN
    k.box(cx - w / 2 - 0.12, y - 0.1, cz - h / 2 - 0.12, cx + w / 2 + 0.12, y, cz - h / 2, "steel_dark", 0.02, "port_frame")
    k.box(cx - w / 2 - 0.12, y - 0.1, cz + h / 2, cx + w / 2 + 0.12, y, cz + h / 2 + 0.12, "steel_dark", 0.02, "port_frame")
    k.box(cx - w / 2 - 0.12, y - 0.1, cz - h / 2, cx - w / 2, y, cz + h / 2, "steel_dark", 0.02, "port_frame")
    k.box(cx + w / 2, y - 0.1, cz - h / 2, cx + w / 2 + 0.12, y, cz + h / 2, "steel_dark", 0.02, "port_frame")
    for x in np.linspace(cx - w / 2 + w / 3, cx + w / 2 - w / 3, 2):
        k.box(x - 0.03, y - 0.06, cz - h / 2, x + 0.03, y - 0.02, cz + h / 2, "steel_dark", 0.0, "mullion")
    for sx in (-1, 1):  # bolts round the frame
        for z in np.linspace(cz - h / 2 - 0.06, cz + h / 2 + 0.06, 5):
            k.ball(cx + sx * (w / 2 + 0.06), y - 0.1, z, 0.02, "steel", segs=6)
    k.screen(cx, y - 0.03, cz, w, h, 0.0, 0.0, "viewport", (0, 0, w / 2.5, h / 2.5), "port_glass")


def ceiling(k, lights):
    with k.in_group("Shell_Roof"):
        k.box(-OUT, -OUT, H, OUT, OUT, H + 0.12, "wall_dark", 0.0, "ceiling")
        k.box(-IN, -IN, H - 0.02, IN, IN, H, "wall_panel", 0.0, "ceiling_face")
        for y in (-2.8, -1.4, 1.4, 2.8):
            k.box(-IN, y - 0.09, H - 0.16, IN, y + 0.09, H - 0.02, "rib", 0.015, "beam")
        for x in (-2.8, 2.8):
            k.box(x - 0.09, -IN, H - 0.14, x + 0.09, IN, H - 0.02, "rib", 0.015, "beam")
        for x, y, w, d in lights:
            k.box(x - w / 2 - 0.05, y - d / 2 - 0.05, H - 0.1, x + w / 2 + 0.05, y + d / 2 + 0.05, H - 0.02,
                  "steel_dark", 0.01, "light_housing")
            k.quad([(x - w / 2, y + d / 2, H - 0.105), (x + w / 2, y + d / 2, H - 0.105),
                    (x + w / 2, y - d / 2, H - 0.105), (x - w / 2, y - d / 2, H - 0.105)], "light_panel",
                   name="light_panel")
        k.pipe([(-IN, 0.0, H - 0.2), (IN, 0.0, H - 0.2)], 0.06, "pipe_teal", 2, "ceiling_main")
        k.pipe([(0.0, -IN, H - 0.26), (0.0, IN, H - 0.26)], 0.05, "pipe", 2, "ceiling_main")
        roof_top(k)
    for i, (x, y, w, d) in enumerate(lights):
        o = k.empty("Light_%d" % (i + 1), x, y, H - 0.11, 0.0, {"size": (w, d)})
        o["colour"], o["energy"], o["range"] = [0.85, 0.94, 1.0], 45.0, 5.0  # glTF extras: the base view's light


def roof_top(k):
    """The outside of the roof, as the base view sees it from above, in the shape of every other room's (kit_base.py's
    _roof): a ribbed frustum rising 1.2 m from the square top of the walls to an octagonal cap, and on the cap a glass
    skylight lit from below, two exhaust stacks and a beacon mast."""
    import bmesh
    T = H + 0.12
    rise = 1.2
    z1 = T + rise
    h = OUT - min(2.2, OUT * 0.45)          # the cap's half-width, as kit_base's
    c = 1.3 * 0.8                            # its cut corners
    cap = [(h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c), (-h + c, -h), (h - c, -h)]
    sq = [(OUT, -OUT), (OUT, OUT), (-OUT, OUT), (-OUT, -OUT)]   # SE, NE, NW, SW
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, T)) for x, y in sq]
    hi = [bm.verts.new((x, y, z1)) for x, y in cap]
    bm.faces.new(hi)
    for i in range(4):     # a side: the wall's top edge up to the cap's straight edge; a corner: a triangle
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[2 * i + 1], hi[2 * i]))
        bm.faces.new((lo[j], hi[(2 * i + 2) % 8], hi[2 * i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    k._obj("roof", bm, "hull", False, 0.0)
    # the ribs: up each corner and each side's ends, round the foot and round the cap
    for i in range(4):
        j = (i + 1) % 4
        k.bar((*sq[j], T), (*cap[2 * i + 1], z1), 0.1, "hull_rib", 8, name="roof_rib")
        k.bar((*sq[j], T), (*cap[(2 * i + 2) % 8], z1), 0.1, "hull_rib", 8, name="roof_rib")
        k.bar((*sq[i], T), (*sq[j], T), 0.11, "hull_rib", 8, name="roof_ring")
    for i in range(8):
        k.bar((*cap[i], z1), (*cap[(i + 1) % 8], z1), 0.07, "hull_rib", 8, name="cap_ring")
    # the skylight: a ring, its glow, a glass dome with ribs over it
    k.cyl(0, 0, z1, z1 + 0.2, 1.35, "hull_dark", 32, name="sky_ring")
    k.cyl(0, 0, z1 + 0.2, z1 + 0.22, 1.2, "light_panel", 32, name="sky_glow")
    k.lathe(0, 0, [(z1 + 0.2 + 0.8 * math.sin(math.radians(t)), 1.2 * math.cos(math.radians(t))) for t in range(0, 91, 10)],
            "glass", 32, "skylight")
    for i in range(6):
        a = i * math.pi / 3
        pts = [(1.22 * math.cos(math.radians(t)) * math.cos(a), 1.22 * math.cos(math.radians(t)) * math.sin(a),
                z1 + 0.2 + 0.81 * math.sin(math.radians(t))) for t in range(0, 91, 15)]
        k.pipe(pts, 0.035, "hull_rib", 2, "sky_rib")
    # the exhaust stacks from the tanks and the analysers, banded, and the beacon
    for sx, sy in ((h * 0.7, h * 0.7), (-h * 0.7, h * 0.7)):
        k.lathe(sx, sy, [(z1, 0.22), (z1 + 0.9, 0.18), (z1 + 0.9, 0.24), (z1 + 1.05, 0.24), (z1 + 1.05, 0.0)], "steel", 14,
                "stack")
        k.cyl(sx, sy, z1 + 0.45, z1 + 0.55, 0.215, "hazard", 14, name="stack_band")
    k.cyl(h * 0.75, -h * 0.75, z1, z1 + 0.9, 0.05, "steel", 8, name="mast")
    k.ball(h * 0.75, -h * 0.75, z1 + 0.95, 0.09, "led_green", segs=10, name="beacon")


def hull(k):
    """The outside of a wall, in the current wall's frame (it faces +y): the hull's plates either side of the door and
    over it, a dark skirt along its foot, as on every other room."""
    for a, b in ((-OUT, -DOOR - 0.18), (DOOR + 0.18, OUT)):
        k.box(a, OUT, 0.0, b, OUT + 0.02, H + 0.12, "hull", 0.0, "hull")
        k.box(a, OUT + 0.02, 0.0, b, OUT + 0.06, 0.5, "hull_dark", 0.0, "skirt")
    k.box(-DOOR - 0.18, OUT, DOOR_H + 0.18, DOOR + 0.18, OUT + 0.02, H + 0.12, "hull", 0.0, "hull")
    k.box(OUT - 0.14, OUT - 0.14, 0.0, OUT + 0.06, OUT + 0.06, H + 0.12, "hull_rib", 0.02, "corner_rib")


def door_leaves(k):
    """Each door's sliding leaf, a node of its own (Door_N ...): the south one open, slid into the wall."""
    for side, yaw in WALLS.items():
        with k.in_group("Door_" + side), k.at(0, 0, yaw):
            shift = 2 * DOOR + 0.1 if side == "S" else 0.0
            x0, x1 = -DOOR + shift, DOOR + shift
            k.box(x0, IN + 0.07, 0.0, x1, IN + 0.13, DOOR_H, "cabinet_light", 0.01, "leaf")
            k.box(x0 + 0.1, IN + 0.06, 1.2, x1 - 0.1, IN + 0.07, 1.8, "glass", 0.0, "leaf_window")
            k.box(x0 + 0.05, IN + 0.06, 0.25, x1 - 0.05, IN + 0.07, 0.32, "hazard", 0.0, "leaf_stripe")


# --- stations along the walls ---------------------------------------------------------------------------------------

def bench(k, x0, x1, depth=0.7, shelves=(), rng=None):
    """A bench along the wall of the current frame, local x0..x1: a cabinet base, a pale resin top at 0.9, a service
    rail behind with sockets; shelves of jars above (heights)."""
    y0 = IN - depth
    k.box(x0, y0 + 0.08, 0.0, x1, IN - 0.02, 0.1, "black", 0.0, "plinth")
    k.box(x0, y0 + 0.04, 0.1, x1, IN - 0.02, 0.85, "cabinet", 0.012, "cabinet")
    n = max(1, int(round((x1 - x0) / 0.6)))
    for i in range(n):
        a = x0 + (x1 - x0) * i / n
        b = x0 + (x1 - x0) * (i + 1) / n
        k.box(a + 0.015, y0 + 0.035, 0.13, b - 0.015, y0 + 0.04, 0.82, "cabinet_light", 0.0, "door")
        k.box((a + b) / 2 - 0.12, y0 + 0.02, 0.72, (a + b) / 2 + 0.12, y0 + 0.035, 0.745, "steel", 0.004, "handle")
    k.box(x0 - 0.01, y0, 0.85, x1 + 0.01, IN, 0.9, "white", 0.012, "top")
    k.box(x0, IN - 0.05, 0.9, x1, IN, 1.06, "white", 0.008, "splash")
    k.box(x0, IN - 0.09, 1.08, x1, IN - 0.01, 1.16, "steel_dark", 0.01, "rail")
    for x in np.arange(x0 + 0.3, x1 - 0.1, 0.69):
        k.box(x - 0.04, IN - 0.095, 1.1, x + 0.04, IN - 0.09, 1.14, "led_green" if int(x * 7) % 3 else "led_amber",
              0.0, "socket")
    for z in shelves:
        k.box(x0, IN - 0.3, z, x1, IN - 0.005, z + 0.03, "steel", 0.006, "shelf")
        for x in np.arange(x0 + 0.25, x1, 0.9):
            k.box(x - 0.015, IN - 0.26, z - 0.12, x + 0.015, IN, z, "steel_dark", 0.0, "shelf_bracket")
        x = x0 + 0.08
        while x < x1 - 0.1:
            r = rng.uniform(0.04, 0.075)
            h = rng.uniform(0.12, 0.24)
            jar(k, x + r, IN - 0.15 + rng.uniform(-0.04, 0.04), z + 0.03, r, h, rng)
            x += 2 * r + rng.uniform(0.02, 0.07)


def jar(k, x, y, z, r, h, rng):
    fluid = ("fluid_green", "fluid_amber", "fluid_teal", "fluid_violet")[rng.integers(0, 4)]
    k.cyl(x, y, z, z + h * 0.82, r * 0.86, fluid, 8)
    if rng.random() < 0.55:  # something kept in it
        k.ball(x, y, z + h * 0.4, r * 0.55, ("flesh", "organ_violet", "skin_alien", "organ_yellow")[rng.integers(0, 4)],
               (1.0, 0.9, rng.uniform(0.8, 1.6)), 8)
    k.cyl(x, y, z, z + h, r, "glass", 10)
    k.cyl(x, y, z + h, z + h + 0.025, r * 0.95, "steel_dark", 10)


def terminal(k, x, rng, tiles):
    """A computer place at local x on a bench: a main screen, a second turned in, a keyboard, a tower under the top."""
    yb = IN - 0.22
    k.box(x - 0.1, yb - 0.08, 0.9, x + 0.1, yb + 0.06, 0.915, "steel_dark", 0.005, "stand_foot")
    k.box(x - 0.025, yb, 0.915, x + 0.025, yb + 0.04, 1.12, "steel_dark", 0.0, "stand")
    k.boxc(x, yb - 0.02, 1.3, 0.56, 0.035, 0.36, "black", 0.008, 0.0, "monitor")
    k.screen(x, yb - 0.04, 1.3, 0.52, 0.32, 0.0, 0.0, "screen", tiles[rng.integers(0, 8)], "display")
    s = 1 if rng.random() < 0.5 else -1
    with k.at(x + s * 0.36, yb + 0.02, -s * 25.0, 0.0):
        k.boxc(0, -0.02, 1.2, 0.26, 0.03, 0.2, "black", 0.006, 0.0, "monitor2")
        k.screen(0, -0.04, 1.2, 0.23, 0.17, 0.0, 0.0, "screen", tiles[rng.integers(0, 8)], "display2")
        k.box(-0.015, -0.02, 0.9, 0.015, 0.0, 1.1, "steel_dark", 0.0, "stand2")
    k.box(x - 0.22, IN - 0.58, 0.9, x + 0.22, IN - 0.42, 0.92, "plastic", 0.004, "keyboard")
    k.box(x - 0.2, IN - 0.57, 0.92, x + 0.2, IN - 0.43, 0.925, "black", 0.0, "keys")
    k.box(x + 0.27, IN - 0.52, 0.9, x + 0.34, IN - 0.44, 0.92, "plastic", 0.006, "mouse")


def microscope(k, x, rng, tiles):
    yb = IN - 0.32
    k.box(x - 0.13, yb - 0.08, 0.9, x + 0.13, yb + 0.16, 0.95, "white", 0.01, "scope_base")
    k.bar((x, yb + 0.12, 0.95), (x, yb + 0.1, 1.28), 0.035, "white", 10, name="scope_pillar")
    k.bar((x, yb + 0.1, 1.28), (x, yb - 0.02, 1.33), 0.04, "white", 10, name="scope_arm")
    k.box(x - 0.09, yb - 0.1, 1.04, x + 0.09, yb + 0.06, 1.06, "black", 0.005, "scope_stage")
    k.cyl(x, yb - 0.02, 1.1, 1.2, 0.04, "steel", 12, name="scope_turret")
    k.cyl(x, yb - 0.02, 1.06, 1.1, 0.012, "steel", 8, name="scope_lens")
    k.box(x - 0.07, yb - 0.08, 1.26, x + 0.07, yb + 0.06, 1.34, "white", 0.01, "scope_head")
    for s in (-1, 1):
        k.bar((x + s * 0.03, yb - 0.06, 1.33), (x + s * 0.035, yb - 0.17, 1.42), 0.018, "black", 8, name="eyepiece")
    k.box(x - 0.04, yb - 0.08, 0.952, x + 0.04, yb - 0.04, 0.96, "led_amber", 0.0, "scope_light")
    k.box(x - 0.035, yb - 0.075, 1.06, x + 0.035, yb - 0.055, 1.063, "glass", 0.0, "slide")
    # a little screen beside it on an arm off the rail
    k.box(x + 0.22, IN - 0.08, 1.1, x + 0.25, IN - 0.02, 1.4, "steel_dark", 0.0, "screen_arm")
    k.boxc(x + 0.24, IN - 0.13, 1.45, 0.26, 0.03, 0.18, "black", 0.006, 0.0, "scope_monitor")
    k.screen(x + 0.24, IN - 0.15, 1.45, 0.23, 0.15, 0.0, 0.0, "screen", tiles[rng.integers(0, 8)], "scope_display")
    rack(k, x - 0.3, IN - 0.25, rng, 3, 2)


def rack(k, x, y, rng, nx=4, ny=3):
    """A rack of sample tubes with coloured caps."""
    w, d = nx * 0.04 + 0.02, ny * 0.04 + 0.02
    k.box(x - w / 2, y - d / 2, 0.9, x + w / 2, y + d / 2, 0.98, "white", 0.004, "rack")
    for i in range(nx):
        for j in range(ny):
            tx, ty = x - w / 2 + 0.03 + i * 0.04, y - d / 2 + 0.03 + j * 0.04
            k.cyl(tx, ty, 0.95, 1.06, 0.011, ("fluid_amber", "flesh", "fluid_green")[rng.integers(0, 3)], 6)
            k.cyl(tx, ty, 1.06, 1.08, 0.013, ("led_red", "trim", "hazard", "white")[rng.integers(0, 4)], 6)


def centrifuge(k, x, rng, tiles):
    yb = IN - 0.33
    k.lathe(x, yb, [(0.9, 0.0), (0.9, 0.2), (0.93, 0.21), (1.15, 0.21), (1.2, 0.19), (1.22, 0.12), (1.225, 0.0)],
            "white", 20, "centrifuge")
    k.lathe(x, yb, [(1.2, 0.0), (1.2, 0.17), (1.215, 0.165), (1.225, 0.0)], "glass", 16, "centrifuge_lid")
    k.box(x - 0.1, yb - 0.215, 0.98, x + 0.1, yb - 0.2, 1.1, "black", 0.0, "centrifuge_panel")
    k.box(x - 0.08, yb - 0.218, 1.04, x + 0.0, yb - 0.214, 1.08, "led_green", 0.0, "centrifuge_display")
    k.box(x + 0.03, yb - 0.218, 1.04, x + 0.07, yb - 0.214, 1.06, "led_red", 0.0, "centrifuge_led")
    rack(k, x + 0.32, IN - 0.3, rng, 4, 3)


def analyzer(k, x, rng, tiles):
    yb = IN - 0.3
    k.box(x - 0.24, yb - 0.2, 0.9, x + 0.24, yb + 0.22, 1.32, "cabinet_light", 0.015, "analyzer")
    k.box(x - 0.2, yb - 0.205, 0.96, x + 0.05, yb - 0.2, 1.14, "glass", 0.0, "analyzer_door")
    for i in range(3):
        k.cyl(x - 0.15 + i * 0.07, yb - 0.1, 0.96, 1.08, 0.02, ("fluid_teal", "fluid_amber", "fluid_violet")[i], 8)
    k.screen(x + 0.14, yb - 0.21, 1.18, 0.14, 0.1, 0.0, 15.0, "screen", tiles[rng.integers(0, 8)], "analyzer_screen")
    k.box(x + 0.08, yb - 0.208, 0.97, x + 0.2, yb - 0.2, 0.99, "led_green", 0.0, "analyzer_led")
    rack(k, x + 0.0, IN - 0.58, rng, 4, 2)


def tank(k, x, rng):
    """A specimen tank standing at the wall: a base of instruments, a glass cylinder of glowing fluid with a thing in
    it, a cap, pipes up into the ceiling."""
    y = IN - 0.38
    k.lathe(x, y, [(0.0, 0.0), (0.0, 0.32), (0.4, 0.32), (0.45, 0.3), (0.47, 0.0)], "steel_dark", 24, "tank_base")
    k.cyl(x, y, 0.06, 0.4, 0.325, "rib", 24, name="tank_band")
    k.box(x - 0.13, y - 0.33, 0.12, x + 0.13, y - 0.3, 0.34, "black", 0.0, "tank_panel")
    k.box(x - 0.1, y - 0.335, 0.24, x + 0.02, y - 0.33, 0.3, "led_green", 0.0, "tank_readout")
    k.box(x + 0.05, y - 0.335, 0.24, x + 0.1, y - 0.33, 0.29, "led_amber", 0.0, "tank_led")
    k.cyl(x, y, 0.45, 1.98, 0.27, "fluid_green" if rng.random() < 0.6 else "fluid_teal", 20, name="tank_fluid")
    k.cyl(x, y, 0.44, 2.06, 0.29, "glass", 24, name="tank_glass")
    for a in range(4):  # the glass held by four steel ribs
        ang = a * math.pi / 2 + math.pi / 4
        k.box(x + 0.29 * math.cos(ang) - 0.015, y + 0.29 * math.sin(ang) - 0.015, 0.44,
              x + 0.29 * math.cos(ang) + 0.015, y + 0.29 * math.sin(ang) + 0.015, 2.06, "steel", 0.0, "tank_rib")
    k.lathe(x, y, [(2.04, 0.0), (2.04, 0.33), (2.2, 0.31), (2.26, 0.2), (2.3, 0.0)], "steel_dark", 24, "tank_cap")
    # the specimen: a curled thing of the sea, hanging in the fluid
    sx = rng.uniform(-0.04, 0.04)
    k.ball(x + sx, y, 1.25, 0.12, "skin_alien", (1.0, 0.8, 1.5), 12)
    for i in range(5):
        a = i * 1.25
        k.bar((x + sx, y, 1.12), (x + sx + 0.15 * math.cos(a), y + 0.12 * math.sin(a), 0.75 + 0.06 * i), 0.018,
              "skin_alien_pale", 6, name="tendril")
    for i in range(6):  # bubbles
        k.ball(x + rng.uniform(-0.18, 0.18), y + rng.uniform(-0.18, 0.18), rng.uniform(0.6, 1.9), 0.015, "glass", segs=6)
    # pipes from the cap up through the ceiling: the part above 2.8 m goes with the roof
    for dx, m in ((-0.12, "pipe"), (0.12, "pipe_teal")):
        k.pipe([(x + dx, y, 2.28), (x + dx, y, ROOF_SPLIT)], 0.035, m, 2, "tank_pipe")
        with k.in_group("Shell_Roof"):
            k.pipe([(x + dx, y, ROOF_SPLIT), (x + dx, y, H)], 0.035, m, 2, "tank_pipe")


ROOF_SPLIT = 2.8


# --- the autopsy ----------------------------------------------------------------------------------------------------

def platform(k):
    px, py, pz = PLAT
    k.box(-px, -py, 0.0, px, py, pz - 0.02, "steel_dark", 0.01, "platform")
    k.box(-px + 0.05, -py + 0.05, pz - 0.02, px - 0.05, py - 0.05, pz, "tile", 0.004, "platform_top")
    for s in (-1, 1):  # nosing round the edge, striped
        k.box(-px, s * py - 0.05, pz - 0.02, px, s * py + 0.05, pz + 0.003, "hazard", 0.004, "nosing")
        k.box(s * px - 0.05, -py, pz - 0.02, s * px + 0.05, py, pz + 0.003, "hazard", 0.004, "nosing")
        k.box(-px + 0.05, s * (py + 0.004), 0.025, px - 0.05, s * (py + 0.008), 0.045, "fluid_teal", 0.0, "edge_light")
        k.box(s * (px + 0.004), -py + 0.05, 0.025, s * (px + 0.008), py - 0.05, 0.045, "fluid_teal", 0.0, "edge_light")
    # a drain grate under the table
    k.box(-1.15, -0.5, pz, 1.15, 0.5, pz + 0.004, "deck_grate", 0.0, "grate")
    for i in range(12):
        x = -1.1 + i * 0.2
        k.box(x, -0.48, pz + 0.004, x + 0.12, 0.48, pz + 0.006, "black", 0.0, "grate_slot")


def table(k):
    z = PLAT[2]
    k.cyl(0, 0, z, z + 0.05, 0.32, "steel_dark", 20, name="table_foot")
    k.cyl(0, 0, z + 0.05, TOP - 0.2, 0.11, "steel", 16, name="table_column")
    k.cyl(0, 0, z + 0.4, z + 0.48, 0.14, "steel_dark", 16, name="table_collar")
    k.box(-0.5, -0.22, TOP - 0.22, 0.5, 0.22, TOP - 0.08, "steel_dark", 0.02, "table_housing")
    k.box(-1.05, -0.38, TOP - 0.08, 1.05, 0.38, TOP - 0.02, "steel", 0.015, "table_top")
    k.box(-1.0, -0.33, TOP - 0.02, 1.0, 0.33, TOP - 0.005, "steel", 0.004, "table_bed")
    for s in (-1, 1):  # a raised lip all round, a drain trough at the foot
        k.box(-1.05, s * 0.38 - 0.03, TOP - 0.02, 1.05, s * 0.38 + 0.0 * s, TOP + 0.03, "steel", 0.006, "lip")
    k.box(-1.05, -0.38, TOP - 0.02, -1.02, 0.38, TOP + 0.03, "steel", 0.006, "lip")
    k.box(1.02, -0.38, TOP - 0.02, 1.05, 0.38, TOP + 0.03, "steel", 0.006, "lip")
    k.box(0.9, -0.28, TOP - 0.007, 0.98, 0.28, TOP - 0.004, "black", 0.0, "trough")
    k.pipe([(0.94, 0.0, TOP - 0.08), (0.94, 0.0, TOP - 0.4), (0.3, 0.0, PLAT[2] + 0.15), (0.0, 0.0, PLAT[2] + 0.15)],
           0.02, "rubber", 2, "drain_hose")
    k.box(-0.92, -0.12, TOP - 0.005, -0.72, 0.12, TOP + 0.06, "rubber", 0.02, "head_block")
    k.empty("Autopsy_Table", 0.0, 0.0, TOP, 0.0, {"length": 2.1, "width": 0.76})


LAMP_HEADS = (((-0.15, 0.55, 2.62), (-0.25, 0.92, 2.3), 0.4, (-0.2, 0.0, TOP)),
              ((-0.6, -0.55, 2.62), (-0.95, -0.82, 2.38), 0.24, (-0.6, 0.0, TOP)))


def lamps(k):
    """The surgical lamp from a ceiling mount (that part with the roof), its big head over the chest; a smaller one."""
    with k.in_group("Shell_Roof"):
        k.cyl(0, 0, H - 0.08, H, 0.22, "steel_dark", 20, name="lamp_mount")
        k.cyl(0, 0, ROOF_SPLIT, H - 0.08, 0.045, "steel", 12, name="lamp_stem")
    k.cyl(0, 0, 2.6, ROOF_SPLIT, 0.045, "steel", 12, name="lamp_stem")
    k.ball(0, 0, 2.6, 0.07, "steel_dark", segs=12)
    # The heads stand off to the side of the table and shine in at a slant, as surgical lamps are set: the big one
    # north of the chest, the small one south-west over the head; from above and from the south-east the body is clear.
    for (ax, ay, az), (hx, hy, hz), size, aim in LAMP_HEADS:
        k.bar((0, 0, 2.6), (ax, ay, az), 0.035, "steel", 10, name="lamp_arm")
        k.ball(ax, ay, az, 0.05, "steel_dark", segs=10)
        k.bar((ax, ay, az), (hx, hy, hz + 0.08), 0.03, "steel", 10, name="lamp_arm")
        d = (Vector(aim) - Vector((hx, hy, hz))).normalized()
        rot = d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
        with k.xform(Matrix.Translation((hx, hy, hz)) @ rot):
            k.lathe(0, 0, [(-0.02, 0.0), (-0.02, size * 0.92), (0.0, size), (0.06, size * 0.9), (0.11, size * 0.45),
                           (0.13, 0.0)], "white", 32, "lamp_head")
            k.cyl(0, 0, 0.13, 0.2, 0.04, "steel_dark", 12, name="lamp_hub")
            k.cyl(0, 0, -0.021, -0.02, size * 0.82, "steel_dark", 32, name="lamp_face")
            for ring, n in ((size * 0.62, 10), (size * 0.32, 6), (0.0, 1)):
                for i in range(n):
                    a = 2 * math.pi * i / n
                    k.cyl(ring * math.cos(a), ring * math.sin(a), -0.03, -0.021, size * 0.13, "lamp_glow", 12,
                          name="lamp_cell")
            k.cyl(0, 0, -0.08, -0.02, 0.03, "steel", 8, name="lamp_handle")


def scanner(k):
    """A scanner on a column at the table's north-east corner, its head on an arm over the legs."""
    x, y, z = 1.62, 0.88, PLAT[2]
    k.box(x - 0.2, y - 0.16, z, x + 0.2, y + 0.16, z + 0.06, "steel_dark", 0.015, "scanner_foot")
    k.box(x - 0.09, y - 0.08, z + 0.06, x + 0.09, y + 0.08, 1.75, "cabinet_light", 0.02, "scanner_column")
    k.box(x - 0.112, y - 0.06, 0.9, x - 0.108, y + 0.06, 1.3, "black", 0.0, "scanner_panel")
    k.box(x - 0.114, y - 0.04, 1.15, x - 0.112, y + 0.04, 1.25, "led_green", 0.0, "scanner_display")
    for i in range(4):
        k.box(x - 0.114, y - 0.045 + i * 0.03, 0.95, x - 0.112, y - 0.03 + i * 0.03, 0.98,
              ("led_red", "led_amber", "led_green", "led_green")[i], 0.0, "scanner_key")
    k.cyl(x, y, 1.75, 1.86, 0.1, "steel_dark", 16, name="scanner_joint")
    with k.at(x, y, math.degrees(math.atan2(-(0.35 - x), (0.1 - y))), 1.82):
        reach = math.hypot(0.35 - x, 0.1 - y)
        k.box(-0.05, 0.0, -0.045, 0.05, reach, 0.045, "cabinet_light", 0.015, "scanner_arm")
        k.box(-0.13, reach - 0.1, -0.2, 0.13, reach + 0.1, -0.04, "cabinet_light", 0.025, "scanner_head")
        k.box(-0.11, reach - 0.08, -0.205, 0.11, reach + 0.08, -0.2, "fluid_teal", 0.0, "scanner_window")
        k.pipe([(0.0, 0.05, 0.07), (0.0, reach * 0.5, 0.12), (0.0, reach - 0.05, 0.0)], 0.015, "rubber", 2,
               "scanner_cable")


def trolley(k, rng):
    """The instrument trolley at the table's south-east corner: two steel shelves on castors, the tools laid out."""
    x, y, z = 1.6, -0.82, PLAT[2]
    w, d = 0.6, 0.4
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.bar((x + sx * (w / 2 - 0.02), y + sy * (d / 2 - 0.02), z + 0.07),
                  (x + sx * (w / 2 - 0.02), y + sy * (d / 2 - 0.02), z + 0.92), 0.012, "steel", 8, name="trolley_leg")
            k.cyl(x + sx * (w / 2 - 0.02), y + sy * (d / 2 - 0.02), z + 0.0, z + 0.06, 0.03, "rubber", 8,
                  name="castor")
    for h in (0.3, 0.9):
        k.box(x - w / 2, y - d / 2, z + h, x + w / 2, y + d / 2, z + h + 0.02, "steel", 0.006, "trolley_shelf")
        k.box(x - w / 2, y - d / 2, z + h, x + w / 2, y - d / 2 + 0.01, z + h + 0.05, "steel", 0.0, "trolley_rim")
        k.box(x - w / 2, y + d / 2 - 0.01, z + h, x + w / 2, y + d / 2, z + h + 0.05, "steel", 0.0, "trolley_rim")
    t = z + 0.92
    k.box(x - 0.25, y - 0.16, t, x + 0.15, y + 0.16, t + 0.004, "drape_green", 0.0, "towel")
    for i in range(7):  # scalpels, forceps, probes in a row
        yy = y - 0.13 + i * 0.04
        L = rng.uniform(0.13, 0.2)
        k.box(x - 0.22, yy - 0.005, t + 0.004, x - 0.22 + L, yy + 0.005, t + 0.012, "steel", 0.0, "instrument")
    k.box(x - 0.0, y - 0.1, t + 0.004, x + 0.12, y + 0.02, t + 0.02, "steel", 0.003, "kidney_dish")
    k.box(x + 0.08, y + 0.04, t, x + 0.24, y + 0.14, t + 0.06, "cabinet_light", 0.01, "bone_saw")
    k.cyl(x + 0.24, y + 0.09, t + 0.0, t + 0.11, 0.05, "steel", 16, name="saw_blade")
    for i in range(3):  # bottles below
        k.cyl(x - 0.18 + i * 0.12, y, z + 0.32, z + 0.48, 0.035, ("fluid_amber", "fluid_teal", "glass")[i], 10)


def tray(k, rng):
    """The specimen tray on a stand at the table's head, north side: what has been taken out so far, in dishes."""
    x, y, z = -1.5, 0.82, PLAT[2]
    k.cyl(x, y, z, z + 0.03, 0.2, "steel_dark", 16, name="tray_foot")
    k.cyl(x, y, z + 0.03, z + 0.92, 0.025, "steel", 10, name="tray_post")
    t = z + 0.92
    k.box(x - 0.28, y - 0.2, t, x + 0.28, y + 0.2, t + 0.015, "steel", 0.006, "tray")
    for s in (-1, 1):
        k.box(x - 0.28, y + s * 0.2 - 0.01, t, x + 0.28, y + s * 0.2 + 0.01, t + 0.04, "steel", 0.0, "tray_rim")
        k.box(x + s * 0.28 - 0.01, y - 0.2, t, x + s * 0.28 + 0.01, y + 0.2, t + 0.04, "steel", 0.0, "tray_rim")
    for i, (dx, dy, m, sc) in enumerate(((-0.15, -0.08, "flesh", (1.2, 0.9, 0.5)), (0.0, 0.06, "organ_violet", (1.0, 1.3, 0.6)),
                                         (0.16, -0.06, "organ_yellow", (1.4, 0.8, 0.4)))):
        k.cyl(x + dx, y + dy, t + 0.015, t + 0.03, 0.075, "white", 16, name="dish")
        k.ball(x + dx, y + dy, t + 0.045, 0.045, m, sc, 12)
    k.cyl(x + 0.18, y + 0.12, t + 0.015, t + 0.12, 0.035, "fluid_green", 10)
    k.cyl(x + 0.18, y + 0.12, t + 0.015, t + 0.13, 0.04, "glass", 10)
    # a hanging scale beside it
    k.bar((x - 0.3, y + 0.2, t + 0.5), (x - 0.3, y + 0.2, t + 0.25), 0.006, "steel", 6)
    k.lathe(x - 0.3, y + 0.2, [(t + 0.18, 0.0), (t + 0.18, 0.07), (t + 0.22, 0.09), (t + 0.22, 0.0)], "steel", 16,
            "scale_pan")
    k.bar((x - 0.28, y + 0.2, t + 0.5), (x - 0.05, y + 0.2, t + 0.5), 0.008, "steel", 6)
    k.bar((x - 0.05, y + 0.2, t + 0.5), (x - 0.05, y + 0.2, t + 0.02), 0.01, "steel", 6)


def scan_monitor(k, rng, tiles):
    """A monitor on a stand at the table's head, south side, the body's scan on it, turned to the team."""
    x, y, z = -1.55, -0.85, PLAT[2]
    k.cyl(x, y, z, z + 0.03, 0.22, "steel_dark", 16, name="mon_foot")
    k.cyl(x, y, z + 0.03, z + 1.4, 0.03, "steel", 10, name="mon_pole")
    with k.at(x, y, -60.0, z):
        k.boxc(0, 0, 1.55, 0.62, 0.05, 0.42, "black", 0.01, 0.0, "mon_body")
        k.screen(0, -0.03, 1.55, 0.58, 0.38, 0.0, 0.0, "screen", tiles[3], "mon_screen")
        k.box(-0.2, 0.025, 0.95, 0.2, 0.2, 1.05, "cabinet_light", 0.01, "mon_box")


def body(k):
    """The Aquatoid on its back, head to the west: a bulbous green skull with cream nodules, red eyes, a thin body
    opened at the chest (skin drawn back, a spreader holding the ribs), arms at its sides; the legs under the sheet."""
    z = TOP
    with k.in_group("Autopsy_Body"):
        k.ball(-0.8, 0.0, z + 0.165, 0.18, "skin_alien", (0.95, 1.12, 0.9), 20)
        k.ball(-0.86, 0.0, z + 0.13, 0.15, "skin_alien", (1.0, 1.0, 0.85), 16)
        for s in (-1, 1):
            k.ball(-0.83, s * 0.07, z + 0.24, 0.09, "skin_alien", (1.2, 0.85, 0.8), 14)
            k.ball(-0.68, s * 0.075, z + 0.25, 0.034, "cavity", (1.1, 1.5, 0.6), 10)           # the socket
            k.ball(-0.672, s * 0.075, z + 0.262, 0.022, "eye_red", (1.1, 1.5, 0.6), 10)
            k.bar((-0.715, s * 0.13, z + 0.275), (-0.71, s * 0.025, z + 0.29), 0.015, "skin_alien_pale", 8,
                  name="brow")
        for row in (-0.07, 0.0, 0.07):  # rows of nodules from the brow over the crown
            for f in np.radians(np.linspace(35, 115, 5)):
                k.ball(-0.8 - 0.172 * math.sin(f), row, z + 0.165 + 0.17 * math.cos(f) - abs(row) * 0.25, 0.018,
                       "nodule", segs=8)
        k.ball(-0.635, 0.0, z + 0.19, 0.05, "skin_alien_pale", (1.0, 1.4, 0.5), 10)  # muzzle and mouth
        k.box(-0.62, -0.025, z + 0.2, -0.6, 0.025, z + 0.21, "cavity", 0.0, "mouth")
        k.bar((-0.62, 0.0, z + 0.09), (-0.53, 0.0, z + 0.085), 0.05, "skin_alien", 10, name="neck")
        # the trunk, opened from the breastbone down to the sheet
        k.ball(-0.3, 0.0, z + 0.075, 0.26, "skin_alien", (1.0, 0.6, 0.3), 18)       # its top at z + 0.153
        k.ball(-0.3, 0.0, z + 0.15, 0.2, "flesh", (0.86, 0.47, 0.04), 16)          # the opening's raw rim
        k.ball(-0.3, 0.0, z + 0.153, 0.2, "cavity", (0.76, 0.38, 0.04), 16)        # inside it, dark
        for s in (-1, 1):
            k.ball(-0.36, s * 0.04, z + 0.155, 0.045, "organ_violet", (1.3, 0.6, 0.3), 10)   # the lungs
            with k.at(-0.3, s * 0.085, 0.0, z + 0.155):  # the skin drawn back
                with k.xform(Matrix.Rotation(math.radians(-s * 28), 4, "X")):
                    k.box(-0.13, 0.0 if s > 0 else -0.05, -0.003, 0.13, 0.05 if s > 0 else 0.0, 0.003,
                          "skin_alien", 0.002, "flap")
                    k.box(-0.13, 0.0 if s > 0 else -0.012, 0.003, 0.13, 0.012 if s > 0 else 0.0, 0.004,
                          "flesh", 0.0, "flap_edge")
            k.box(-0.44, s * 0.115 - 0.008, z + 0.16, -0.16, s * 0.115 + 0.008, z + 0.178, "steel", 0.002, "spreader")
            for dx in (-0.38, -0.22):
                k.bar((dx, s * 0.115, z + 0.172), (dx, s * 0.055, z + 0.15), 0.006, "steel", 6, name="retractor")
        k.ball(-0.28, -0.01, z + 0.157, 0.034, "flesh", (1.0, 1.0, 0.6), 10)   # the heart
        k.ball(-0.2, 0.015, z + 0.155, 0.038, "organ_yellow", (1.3, 0.9, 0.3), 10)
        k.bar((-0.45, -0.15, z + 0.178), (-0.45, 0.15, z + 0.178), 0.008, "steel", 6, name="spreader_bar")
        k.box(-0.48, -0.03, z + 0.165, -0.42, 0.03, z + 0.195, "steel_dark", 0.004, "spreader_screw")
        # arms down its sides, webbed hands
        for s in (-1, 1):
            k.ball(-0.5, s * 0.16, z + 0.08, 0.05, "skin_alien", segs=10)
            k.bar((-0.5, s * 0.17, z + 0.07), (-0.28, s * 0.2, z + 0.045), 0.03, "skin_alien", 8, name="arm")
            k.bar((-0.28, s * 0.2, z + 0.045), (-0.04, s * 0.21, z + 0.035), 0.025, "skin_alien", 8, name="arm")
            k.ball(0.03, s * 0.215, z + 0.025, 0.05, "skin_alien_pale", (1.4, 0.9, 0.3), 10)
            # the legs, under the sheet
            k.bar((-0.05, s * 0.07, z + 0.06), (0.45, s * 0.08, z + 0.045), 0.045, "skin_alien", 8, name="leg")
    with k.in_group("Autopsy_Sheet"):
        def h(x, y):
            on = z + 0.035
            legs = sum(math.exp(-((y - s * 0.075) / 0.065) ** 2) for s in (-1, 1)) * 0.085 * \
                (1.0 if x < 0.48 else math.exp(-((x - 0.48) / 0.07) ** 2))
            feet = sum(math.exp(-((y - s * 0.08) / 0.05) ** 2 - ((x - 0.52) / 0.05) ** 2) for s in (-1, 1)) * 0.06
            arms = sum(math.exp(-((y - s * 0.21) / 0.04) ** 2) for s in (-1, 1)) * 0.035 * (1.0 if x < 0.1 else 0.0)
            top = on + legs + feet + arms + 0.004 * math.sin(x * 40 + y * 9)
            ay = abs(y)
            if ay > 0.37:
                top -= (ay - 0.37) * 2.6
            if x > 1.03:
                top -= (x - 1.03) * 3.0
            return top
        k.sheet(-0.06, 1.15, -0.5, 0.5, h, 40, 30, "sheet", "sheet")
        k.bar((-0.065, -0.4, z + 0.05), (-0.065, 0.4, z + 0.05), 0.022, "sheet", 10, name="sheet_fold")  # its turned edge


# --- the room --------------------------------------------------------------------------------------------------------

def build(k):
    import importlib, sys
    kit = sys.modules["base_kit"]
    rng = np.random.default_rng(1998)
    materials(k, kit)
    tiles = [((t % 4) / 4, 1 - (t // 4 + 1) / 2, (t % 4 + 1) / 4, 1 - (t // 4) / 2) for t in range(8)]
    floor(k)
    for side, yaw in WALLS.items():
        with k.in_group("Wall_" + side), k.at(0, 0, yaw):  # a node each: the base view cuts away the near walls
            wall(k, side)
            hull(k)
    corner_pipes(k)
    door_leaves(k)
    lights = [(-3.3, 2.4, 1.3, 0.4), (-3.3, -2.4, 1.3, 0.4), (3.3, 2.4, 1.3, 0.4), (3.3, -2.4, 1.3, 0.4),
              (-1.8, 3.3, 1.3, 0.4), (1.8, 3.3, 1.3, 0.4), (-1.8, -3.3, 1.3, 0.4), (1.8, -3.3, 1.3, 0.4),
              (-1.6, 0.0, 0.4, 1.3), (1.6, 0.0, 0.4, 1.3)]
    ceiling(k, lights)

    spots = []

    def spot(x, y, toward, kind, station, z=0.0):
        spots.append((x, y, z, toward, kind, station))

    seg_long = [(0.75, IN), (-IN, -0.75)]
    # West wall: terminals
    with k.at(0, 0, WALLS["W"]):
        for a, b in seg_long:
            bench(k, a, b, shelves=(1.78, 2.12), rng=rng)
            for i in range(5):
                x = a + (b - a) * (i + 0.5) / 5
                terminal(k, x, rng, tiles)
    for a, b in ((0.75, IN), (-IN, -0.75)):
        for i in range(5):
            spot(-3.15, a + (b - a) * (i + 0.5) / 5, ("dir", -1, 0), "bench", "terminal")
    # East wall: microscopes on the north bench (local x < 0), centrifuges on the south one
    with k.at(0, 0, WALLS["E"]):
        for a, b in seg_long:
            bench(k, a, b, shelves=(), rng=rng)
            with k.in_group("Wall_E"):
                viewport(k, (a + b) / 2, 1.85, b - a - 0.7, 0.8)
            for i in range(5):
                x = a + (b - a) * (i + 0.5) / 5
                (microscope if x < 0 else centrifuge)(k, x, rng, tiles)
    for a, b in ((0.75, IN), (-IN, -0.75)):
        for i in range(5):
            y = a + (b - a) * (i + 0.5) / 5
            spot(3.15, y, ("dir", 1, 0), "bench", "microscope" if y > 0 else "centrifuge")
    # North wall: tanks to the west, analysers to the east, viewports behind both
    with k.at(0, 0, WALLS["N"]):
        with k.in_group("Wall_N"):
            viewport(k, -1.8, 1.55, 1.7, 1.1)
            viewport(k, 1.8, 1.85, 1.6, 0.8)
        k.box(-2.85, IN - 0.12, 0.0, -0.75, IN, 0.12, "black", 0.0, "tank_plinth")
        for x in (-2.5, -1.8, -1.1):
            tank(k, x, rng)
        bench(k, 0.75, 2.85, shelves=(), rng=rng)
        for x in (1.1, 1.8, 2.5):
            analyzer(k, x, rng, tiles)
    for x in (-2.5, -1.8, -1.1):
        spot(x, 3.12, ("dir", 0, 1), "bench", "tank")
    for x in (1.1, 1.8, 2.5):
        spot(x, 3.15, ("dir", 0, 1), "bench", "analyzer")
    # South wall: the display wall to the west (local x > 0), a sample bench to the east (local x < 0)
    with k.at(0, 0, WALLS["S"]):
        with k.in_group("Wall_S"):  # goes with the wall: cut away, it would stand in the view as a dark slab
            k.box(0.8, IN - 0.14, 0.85, 2.8, IN, 2.2, "black", 0.015, "display_body")
            k.screen(1.8, IN - 0.145, 1.52, 1.9, 0.95, 0.0, 0.0, "board", (0, 0, 1, 1), "display_wall")
            k.box(0.9, IN - 0.35, 0.82, 2.7, IN, 0.88, "steel", 0.008, "display_ledge")
            k.box(0.95, IN - 0.33, 0.0, 2.65, IN - 0.02, 0.82, "cabinet", 0.012, "display_cabinet")
        bench(k, -2.85, -0.75, shelves=(1.6, 1.95), rng=rng)
        for x, f in ((-2.5, centrifuge), (-1.8, analyzer), (-1.1, microscope)):
            f(k, x, rng, tiles)
    for x in (1.1, 1.8, 2.5):
        spot(x, -3.15, ("dir", 0, -1), "bench", "sample bench")
    board_c = (-1.8, -IN)
    for x, y in ((-2.4, -3.25), (-1.75, -3.3), (-1.1, -3.25), (-2.05, -2.62)):
        spot(x, y, board_c, "stand", "display wall")
    # The autopsy
    platform(k)
    table(k)
    lamps(k)
    scanner(k)
    trolley(k, rng)
    tray(k, rng)
    scan_monitor(k, rng, tiles)
    body(k)
    pz = PLAT[2]
    for x in (-0.65, 0.0, 0.65):
        spot(x, 0.72, ("dir", 0, -1), "autopsy", "table, north side", pz)
        spot(x, -0.72, ("dir", 0, 1), "autopsy", "table, south side", pz)
    spot(-1.42, 0.0, ("dir", 1, 0), "autopsy", "table, head", pz)
    spot(1.3, -0.42, (1.6, -0.82), "autopsy", "instrument trolley", pz)
    # watching from the free floor, and by the north door
    for x in (-2.35, -1.65, 1.65, 2.35):
        spot(x, 2.45, (0.0, 0.0), "stand", "watching the autopsy")
    for x in (1.0, 1.7, 2.35):
        spot(x, -2.45, (0.0, 0.0), "stand", "watching the autopsy")
    for x in (-0.95, 0.95):
        spot(x, 2.5, (0.0, 0.0), "stand", "by the north door")

    out = []
    for i, (x, y, z, toward, kind, station) in enumerate(spots):
        o = k.spot("Spot_%d" % (i + 1), x, y, z, toward, kind)
        out.append({"name": o.name, "kind": kind, "station": station})
    walk = [(0, 4.7), (0, 3.3), (0, 1.65), (0, -1.65), (0, -3.6), (0, -4.7), (4.7, 0), (3.3, 0), (2.3, 0),
            (-2.3, 0), (-3.3, 0), (-4.7, 0), (2.3, 1.65), (-2.3, 1.65), (2.3, -1.65), (-2.3, -1.65)]
    return {"spots": out, "walk": walk, "staff": 50, "preview_lights": preview_lights}


def preview_lights(scene):
    """For the preview only: the sea's blue light through the viewports, the tanks' glow."""
    import sys
    kit = sys.modules["base_kit"]
    for i, (x, y, z, w, h, aim) in enumerate(((4.05, 2.475, 1.85, 2.7, 0.8, (-1, 0, -0.3)),
                                               (4.05, -2.475, 1.85, 2.7, 0.8, (-1, 0, -0.3)),
                                               (-1.8, 4.05, 1.55, 1.7, 1.1, (0, -1, -0.3)),
                                               (1.8, 4.05, 1.85, 1.6, 0.8, (0, -1, -0.3)))):
        kit.area_light(scene, "sea_%d" % i, (x, y, z), w, 60.0, (0.3, 0.6, 1.0), h, aim)
    for i, x in enumerate((-2.5, -1.8, -1.1)):
        kit.point_light(scene, "tank_%d" % i, (x, IN - 0.38, 1.2), 25.0, (0.4, 1.0, 0.7), 0.25)
