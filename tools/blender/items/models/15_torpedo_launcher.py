"""Aqua-Jet Torpedo Launcher: a fat yellow launch tube standing muzzle up, a wide flared collar at each end with a
dark blue band round it, a blue-and-white ribbed sight on the right of the upper tube, a boxy yellow breech below it
with grey-blue workings, a red and a green lamp low on its face, and a blue pistol grip jutting out to the right."""

CX = 16.5 # the tube's axis


def collar(k, y0, flip):
    """The flared end collar, 8 pixels tall, its blue band nearer the open end."""
    prof = [(0.0, 5.6), (0.4, 6.6), (1.2, 7.2), (4.0, 7.5), (7.0, 7.2), (7.6, 6.4), (8.2, 4.6)]
    if flip:
        prof = [(8.2 - y, r) for y, r in reversed(prof)]
    k.lathe([(y0 + y, r) for y, r in prof], CX, "yellow", name="collar")
    band = 3.2 if not flip else 3.0
    k.lathe([(y0 + band, 7.2), (y0 + band + 0.2, 7.75), (y0 + band + 1.8, 7.75), (y0 + band + 2.0, 7.2)], CX, "navy", name="band")
    k.lathe([(y0 + band + 0.6, 7.6), (y0 + band + 0.7, 7.9), (y0 + band + 1.3, 7.9), (y0 + band + 1.4, 7.6)], CX, "aqua_light", name="band_shine")
    k.lathe([(y0 + (0.3 if not flip else 7.9), 0.0), (y0 + (0.3 if not flip else 7.9), 5.0)], CX, "black", name="bore")


def build(k):
    k.material("grip_blue", (70, 110, 190), 0.3, 0.4)
    k.material("yellow", (255, 228, 30), 0.3, 0.3)
    k.material("yellow_dark", (190, 150, 20), 0.3, 0.4)
    d = 8.0 # the breech's thickness
    f = d / 2 + 0.05
    collar(k, 0.8, False)
    k.lathe([(8.6, 4.4), (21.5, 4.4)], CX, "yellow", name="tube")
    for i in range(6): # the ribbed sight
        y = 11.0 + i * 1.8
        k.lathe([(y, 1.6), (y + 0.2, 2.1), (y + 0.9, 2.1), (y + 1.1, 1.6)], 22.2, "aqua_light", z=-0.5, name="rib")
        k.lathe([(y + 0.9, 1.7), (y + 1.8, 1.7)], 22.2, "aqua_dark", z=-0.5, name="rib_gap")
    k.box(19.6, 12.5, 21.0, 20.5, 2.0, "steel_dark", 0.2, z=-0.5, name="sight_mount")
    k.box(8.0, 20.4, 20.6, 38.8, d, "yellow", 1.2, name="breech")
    # the grey-blue workings on the upper face
    for y in (21.8, 26.4):
        k.box(9.0, y, 13.4, y + 1.0, 0.6, "white", 0.15, z=f, name="works")
        k.box(9.4, y + 1.0, 13.0, y + 2.8, 0.5, "aqua_dark", 0.15, z=f - 0.1, name="works")
        k.box(10.2, y + 1.4, 11.6, y + 2.4, 0.7, "steel", 0.1, z=f + 0.1, name="works")
    k.box(14.2, 21.0, 15.6, 31.0, 0.6, "navy", 0.15, z=f, name="slot")
    k.box(16.6, 23.0, 17.8, 30.6, 0.6, "aqua_dark", 0.15, z=f, name="slot")
    k.box(8.4, 30.8, 20.4, 31.6, 0.4, "yellow_dark", 0.1, z=f, name="seam")
    # the lamp panel below
    for x0, x1 in ((8.8, 12.4), (12.8, 16.0), (16.4, 19.8)):
        k.box(x0, 32.2, x1, 37.6, 0.4, "black", 0.1, z=f, name="cell_frame")
        k.box(x0 + 0.5, 32.7, x1 - 0.5, 37.1, 0.5, "yellow", 0.1, z=f + 0.1, name="cell")
    k.box(13.6, 33.0, 15.2, 36.6, 0.8, "glow_red", 0.15, z=f + 0.3, name="lamp_red")
    k.box(17.2, 33.0, 18.4, 36.6, 0.8, "glow_green", 0.15, z=f + 0.3, name="lamp_green")
    for y in (33.0, 35.8):
        k.box(9.4, y, 10.6, y + 1.0, 0.7, "navy", 0.1, z=f + 0.3, name="stud")
    k.box(9.0, 37.8, 21.6, 39.2, d - 1.0, "gunmetal", 0.3, name="base")
    k.shape([(20.2, 29.0), (22.6, 29.0), (22.6, 32.2), (25.6, 32.6), (27.2, 34.2), (27.2, 39.0), (25.0, 39.0),
             (24.4, 36.4), (22.4, 36.6), (20.2, 38.6)], 4.4, "grip_blue", 0.8, z=-0.6, name="grip")
    k.box(23.2, 35.0, 24.4, 37.6, 0.5, "navy", 0.1, z=1.65, name="trigger")
    collar(k, 38.8, True)
