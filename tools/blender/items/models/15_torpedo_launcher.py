"""Aqua-Jet Torpedo Launcher: a fat yellow launch tube standing muzzle up. At each end a wide flared collar with a
rolled lip, a knurled grip ring and a raised dark blue band with a light rib, screws round its face and a dark bore
with a steel liner; clamp rings round the tube. On the right of the upper tube a blue-and-white ribbed sight on a
screwed steel mount, a lens at its top and a cable down into the breech. Below it a boxy yellow breech with panel
seams and corner screws: on its upper face two hatches (white frames, dark blue recesses, steel latches with
hinge pins), a louvred dark blue vent and a charging rail with its knob; under a seam the lamp panel, yellow cells
in black frames, a red and a green domed lamp in steel bezels and two toggle switches; a screwed dark base plate.
A blue pistol grip with finger grooves and a ribbed back juts out to the right, its trigger in a guard."""
import math

CX = 16.5 # the tube's axis


def surf(r, dx):
    return math.sqrt(max(r * r - dx * dx, 0.0))


def collar(k, y0, flip):
    """The flared end collar, 8 pixels tall, its blue band nearer the open end."""
    def Y(y): # y from the open end
        return y0 + (y if not flip else 8.2 - y)
    prof = [(0.0, 5.6), (0.4, 6.6), (1.2, 7.2), (4.0, 7.5), (7.0, 7.2), (7.6, 6.4), (8.2, 4.6)]
    pts = [(Y(y), r) for y, r in prof]
    if flip:
        pts = list(reversed(pts))
    k.lathe(pts, CX, "yellow", verts=64, name="collar")
    k.torus(CX, Y(0.15), 6.0, 0.35, "yellow", axis="y", verts=64, name="lip") # the rolled lip
    # the bore with its steel liner
    e = Y(-0.06)
    k.lathe([(e, 0.0), (e, 5.0)], CX, "black", verts=48, name="bore")
    k.torus(CX, e, 5.1, 0.2, "steel", axis="y", verts=48, name="liner")
    # a knurled grip ring on the bulge
    for i in range(4):
        k.torus(CX, Y(1.5 + i * 0.35), 7.35, 0.1, "yellow_dark", axis="y", verts=64, tube_verts=6, name="knurl")
    # the raised blue band with a light rib
    b = 3.2 if not flip else 3.0
    ya, yb = sorted((Y(b), Y(b + 2.0)))
    k.lathe([(ya, 7.2), (ya + 0.2, 7.75), (yb - 0.2, 7.75), (yb, 7.2)], CX, "navy", verts=64, name="band")
    k.torus(CX, (ya + yb) / 2, 7.78, 0.12, "aqua_light", axis="y", verts=64, name="band_rib")
    # screws round its face, below the band
    for dx in (-5.4, -2.8, 0.0, 2.8, 5.4):
        y = Y(6.2)
        k.screw(CX + dx, y, surf(7.25, dx) - 0.2, 0.3, "steel")


def build(k):
    k.material("grip_blue", (70, 115, 205), 0.25, 0.35)
    k.material("grip_dark", (30, 55, 130), 0.3, 0.45)
    k.material("yellow", (255, 232, 30), 0.0, 0.25, 0.35)
    k.material("yellow_dark", (190, 140, 10), 0.2, 0.4)
    k.material("lamp_red", (255, 40, 25), 0.0, 0.12, 1.4)
    k.material("lamp_green", (110, 240, 60), 0.0, 0.12, 1.2)
    d = 8.0 # the breech's thickness
    f = d / 2 + 0.05
    collar(k, 0.8, False)
    # the tube with its clamp rings
    k.lathe([(8.6, 4.4), (21.5, 4.4)], CX, "yellow", verts=48, name="tube")
    for y in (10.0, 12.6, 20.0):
        k.lathe([(y - 0.4, 4.4), (y - 0.3, 4.65), (y + 0.3, 4.65), (y + 0.4, 4.4)], CX, "steel", verts=48, name="clamp")
    k.torus(CX, 16.3, 4.4, 0.05, "yellow_dark", axis="y", verts=48, name="tube_seam")
    # the ribbed sight on its mount
    k.box(19.6, 12.2, 21.2, 20.8, 2.0, "steel_dark", 0.25, z=-0.5, name="sight_mount")
    for y in (13.0, 20.0):
        k.screw(20.4, y, 0.5, 0.28, "steel")
    sx = 22.2
    k.lathe([(10.6, 0.0), (10.7, 1.4), (11.0, 1.7), (21.8, 1.7), (22.0, 0.0)], sx, "aqua_dark", z=-0.5, name="sight_core")
    for i in range(6):
        y = 11.0 + i * 1.8
        k.lathe([(y, 1.7), (y + 0.15, 2.05), (y + 0.3, 2.15), (y + 0.8, 2.15), (y + 0.95, 2.05), (y + 1.1, 1.7)], sx,
                "aqua_light", z=-0.5, name="rib")
    k.cyl(sx - 1.1, 10.2, sx + 1.1, 11.2, "steel", axis="y", depth=2.2, z=-0.5, bevel=0.12, name="sight_cap")
    k.torus(sx + 0.2, 11.9, 0.55, 0.12, "steel", axis="z", z=1.75, name="lens_rim")
    k.sphere(sx + 0.2, 11.9, 0.48, "glass", z=1.65, squash=0.5, name="lens")
    k.tube([(sx - 0.4, 21.8, 0.4), (sx - 0.8, 23.2, 1.6), (20.9, 24.2, 2.6), (20.4, 24.6, 3.0)], 0.22, "black", name="sight_cable")
    # the breech
    k.box(8.0, 20.4, 20.6, 38.8, d, "yellow", 1.2, name="breech")
    for x0, y0, x1, y1 in ((8.6, 21.0, 20.0, 21.1), (8.6, 30.7, 20.0, 30.8), (8.6, 31.5, 20.0, 31.6)): # panel seams
        k.groove(x0, y0, x1, y1, f - 0.02, "yellow_dark")
    for x, y in ((9.0, 21.8), (19.5, 21.8), (19.5, 30.0)):
        k.screw(x, y, f, 0.3, "steel")
    # the two hatches: white frames, dark blue recesses, steel latches on hinge pins
    for y in (21.8, 26.4):
        k.box(9.0, y, 13.4, y + 3.0, 0.5, "white", 0.15, z=f + 0.05, name="hatch_frame")
        k.box(9.5, y + 0.9, 12.9, y + 2.6, 0.5, "aqua_dark", 0.12, z=f + 0.12, name="hatch")
        k.cyl(10.1, y + 1.3, 11.7, y + 2.3, "steel", axis="x", depth=0.9, z=f + 0.55, verts=16, bevel=0.1, name="latch")
        k.cyl(9.2, y + 0.15, 13.2, y + 0.75, "steel_dark", axis="x", depth=0.6, z=f + 0.35, verts=12, bevel=0.06, name="hinge_pin")
    # the louvred vent
    k.box(14.0, 21.0, 15.8, 31.0, 0.5, "navy", 0.12, z=f + 0.0, name="vent")
    for i in range(8):
        y = 21.6 + i * 1.15
        k.box(14.2, y, 15.6, y + 0.55, 0.4, "grip_dark", 0.08, z=f + 0.25, name="louvre")
    # the charging rail and knob
    k.box(16.6, 23.0, 17.8, 30.6, 0.4, "aqua_dark", 0.12, z=f, name="rail")
    k.box(17.0, 23.4, 17.4, 30.2, 0.3, "black", 0.0, z=f + 0.15, name="rail_slot")
    k.cyl(16.5, 25.6, 17.9, 27.0, "steel", axis="z", depth=0.7, z=f + 0.45, verts=16, bevel=0.12, name="knob")
    k.box(18.2, 22.2, 19.4, 23.2, 0.5, "white", 0.12, z=f + 0.05, name="tab")
    k.box(18.2, 27.6, 19.4, 28.6, 0.5, "white", 0.12, z=f + 0.05, name="tab")
    # the lamp panel
    for x0, x1 in ((8.8, 12.4), (12.8, 16.0), (16.4, 19.8)):
        k.box(x0, 32.2, x1, 37.6, 0.4, "black", 0.1, z=f, name="cell_frame")
        k.box(x0 + 0.5, 32.7, x1 - 0.5, 37.1, 0.5, "yellow", 0.15, z=f + 0.1, name="cell")
    for x, y, m in ((14.4, 34.8, "lamp_red"), (17.8, 34.8, "lamp_green")):
        k.torus(x, y, 0.95, 0.2, "steel", axis="z", z=f + 0.45, name="lamp_bezel")
        k.cyl(x - 0.9, y - 1.6, x + 0.9, y + 1.6, m, axis="z", depth=0.4, z=f + 0.4, verts=20, bevel=0.15, name="lamp_base")
        k.sphere(x, y, 0.8, m, z=f + 0.6, squash=0.55, name="lamp")
    for y in (33.5, 36.2): # toggle switches
        k.cyl(9.4, y - 0.6, 10.6, y + 0.6, "navy", axis="z", depth=0.4, z=f + 0.3, verts=16, bevel=0.08, name="switch_base")
        k.tube([(10.0, y, f + 0.5), (10.6, y - 0.3, f + 1.1)], 0.13, "steel", name="toggle")
    # the base plate
    k.box(9.0, 37.8, 21.6, 39.2, d - 1.0, "gunmetal", 0.3, name="base")
    for x in (10.2, 20.4):
        k.screw(x, 38.5, (d - 1.0) / 2, 0.25, "steel")
    # the pistol grip, finger grooves on its front, ribs on its back, and a trigger in its guard
    gz = -0.6
    k.shape([(20.2, 29.0), (22.6, 29.0), (22.6, 32.2), (25.6, 32.6), (27.2, 34.2), (27.2, 39.0), (25.0, 39.0),
             (24.4, 36.4), (22.4, 36.6), (20.2, 38.6)], 4.4, "grip_blue", 0.8, z=gz, name="grip")
    for y in (34.6, 35.6, 36.6, 37.6, 38.4):
        k.box(25.4, y, 27.0, y + 0.4, 0.4, "grip_dark", 0.08, z=gz + 2.2, name="grip_rib")
    k.screw(23.8, 33.6, gz + 2.2, 0.3, "steel")
    k.tube([(22.6, 34.0, 1.2), (23.4, 34.4, 1.5), (23.8, 35.6, 1.6), (23.6, 36.8, 1.5)], 0.28, "grip_dark", name="trigger")
    k.tube([(22.4, 33.2, 1.0), (24.8, 33.4, 1.4), (25.0, 36.0, 1.6), (24.4, 37.4, 1.5), (22.8, 37.4, 1.2)], 0.18,
           "steel_dark", name="trigger_guard")
    collar(k, 38.8, True)
