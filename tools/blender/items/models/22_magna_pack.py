"""Magna-Pack Explosive: two squat yellow drums side by side. The big one on the left has a rolled lid rim round a bolted lid with a steel cap, a blue
band under it and a cyan band round its foot (each grooved and screwed), short welded stiffener ribs, and round its
middle a dark collar set with red domed lamps in steel bezels and blue bolts between. The smaller one on the right
has a cyan band and a dark foot ring, and on top a sloping pale-cyan detonator housing with a dark rim, a lime
display window in a frame, three small keys under it and a hinge at its back; a yellow armoured lead with steel
plugs at both ends runs from the big drum's side into the housing."""
import math

SQ = 0.7 # the drums are a little flatter toward the viewer


def surf(r, cx, x):
    return math.sqrt(max(r * r - (x - cx) ** 2, 0.0)) * SQ


def build(k):
    k.material("yellow", (255, 232, 30), 0.0, 0.25, 0.35)
    k.material("yellow_dark", (170, 120, 10), 0.3, 0.4)
    k.material("band_blue", (40, 110, 220), 0.3, 0.3)
    k.material("band_cyan", (90, 200, 245), 0.3, 0.28)
    k.material("cover", (190, 238, 252), 0.15, 0.22)
    k.material("lime", (150, 230, 70), 0.0, 0.25, 0.7)
    k.material("lamp", (255, 40, 25), 0.0, 0.15, 1.4)
    # --- the big drum
    cx, r = 8.5, 7.2
    k.lathe([(1.0, 0.0), (1.1, 5.6), (1.5, 6.8), (2.0, r), (14.2, r), (14.6, 6.6), (14.9, 5.4), (15.0, 0.0)], cx,
            "yellow", verts=64, squash=SQ, name="drum")
    k.torus(cx, 1.85, 6.95, 0.22, "yellow", axis="y", squash=SQ, verts=64, name="lid_rim")
    k.torus(cx, 0.95, 4.6, 0.18, "yellow_dark", axis="y", squash=SQ, verts=48, name="lid_ring") # the lid's inner ring
    k.lathe([(0.6, 0.0), (0.65, 1.3), (0.8, 1.6), (1.05, 1.6)], cx, "steel", squash=SQ, name="lid_cap")
    for a in range(0, 360, 60):
        ax, az = math.cos(math.radians(a)) * 5.6, math.sin(math.radians(a)) * 5.6 * SQ
        k.sphere(cx + ax, 0.95, 0.22, "steel", z=az, squash=0.8, name="lid_bolt")
    k.torus(cx, 14.45, 6.7, 0.2, "steel_dark", axis="y", squash=SQ, verts=64, name="foot_ring")
    for (y0, y1, m) in ((2.6, 4.0, "band_blue"), (11.0, 13.0, "band_cyan")):
        k.lathe([(y0, r), (y0 + 0.15, r + 0.25), (y1 - 0.15, r + 0.25), (y1, r)], cx, m, verts=64, squash=SQ, name="band")
        k.torus(cx, (y0 + y1) / 2, r + 0.25, 0.05, "navy", axis="y", squash=SQ, verts=64, name="band_groove")
        for x in (2.6, 6.0, 11.0, 14.4):
            k.screw(x, (y0 + y1) / 2 - (0.4 if y1 - y0 > 1.5 else 0.0), surf(r + 0.25, cx, x) - 0.1, 0.2, "steel")
    # the lamp collar: a dark ring round the middle, lamps in bezels, bolts between
    k.lathe([(6.5, r), (6.6, r + 0.2), (8.5, r + 0.2), (8.6, r)], cx, "gunmetal", verts=64, squash=SQ, name="lamp_collar")
    for x in (2.4, 5.4, 8.4, 11.4, 14.4):
        z = surf(r + 0.2, cx, x)
        k.torus(x, 7.55, 0.62, 0.13, "steel", axis="z", z=z, name="bezel")
        k.sphere(x, 7.55, 0.55, "lamp", z=z, squash=0.6, name="lamp")
    for x in (3.9, 6.9, 9.9, 12.9):
        k.screw(x, 7.55, surf(r + 0.2, cx, x) - 0.05, 0.22, "navy")
    for x in (4.2, 12.6): # welded stiffener ribs between the bands
        z = surf(r, cx, x)
        k.box(x - 0.2, 4.4, x + 0.2, 6.2, 0.5, "yellow", 0.15, z=z, name="rib")
        k.box(x - 0.2, 9.0, x + 0.2, 10.6, 0.5, "yellow", 0.15, z=z, name="rib")
    # --- the small drum
    cx2, r2 = 23.6, 6.4
    k.lathe([(8.4, 0.0), (8.5, 5.4), (9.0, 6.2), (9.4, r2), (14.4, r2), (14.9, 5.6), (15.2, 0.0)], cx2, "yellow",
            verts=64, squash=SQ, name="drum2")
    k.lathe([(11.0, r2), (11.15, r2 + 0.25), (13.45, r2 + 0.25), (13.6, r2)], cx2, "band_cyan", verts=64, squash=SQ,
            name="drum2_band")
    k.torus(cx2, 12.3, r2 + 0.25, 0.05, "navy", axis="y", squash=SQ, verts=64, name="band_groove")
    for x in (19.0, 22.4, 25.8, 28.8):
        k.screw(x, 12.3, surf(r2 + 0.25, cx2, x) - 0.1, 0.2, "steel")
    k.torus(cx2, 14.7, 5.9, 0.2, "steel_dark", axis="y", squash=SQ, verts=64, name="foot_ring2")
    # the detonator housing on top: sloping cover over a dark rim
    k.box(17.6, 7.3, 30.0, 8.7, 5.2, "aqua_dark", 0.35, name="cover_rim")
    k.shape([(18.0, 1.4), (23.6, 1.4), (29.8, 6.0), (30.2, 7.6), (18.0, 7.6)], 6.0, "cover", 0.6, name="cover")
    f = 3.0
    k.shape([(20.6, 2.4), (24.2, 2.4), (27.8, 5.2), (27.8, 5.8), (20.6, 5.8)], 0.3, "steel_dark", 0.08, z=f + 0.08, name="window_frame")
    k.shape([(21.0, 2.8), (24.0, 2.8), (27.2, 5.4), (21.0, 5.4)], 0.3, "lime", 0.06, z=f + 0.2, name="window")
    for i in range(4): # display lines in the window
        k.groove(21.4, 3.3 + i * 0.55, 22.6 + i * 0.9, 3.42 + i * 0.55, f + 0.36, "navy")
    for x in (21.4, 22.8, 24.2): # three small keys under it
        k.cyl(x - 0.45, 6.25, x + 0.45, 7.05, "navy", axis="z", depth=0.35, z=f + 0.12, verts=12, bevel=0.06, name="key")
    k.cyl(17.9, 1.6, 18.9, 2.9, "steel", axis="x", depth=5.0, verts=16, bevel=0.1, name="hinge")
    for x in (28.6,):
        k.screw(x, 7.0, f, 0.25, "steel")
    # the armoured lead between them, plugged in at both ends
    k.tube([(15.2, 4.6, 1.4), (16.0, 4.3, 1.8), (17.2, 4.4, 2.0), (18.6, 4.7, 2.2)], 0.55, "yellow", name="lead")
    for p in ((15.4, 4.6, 1.4), (16.4, 4.4, 1.85), (17.4, 4.5, 2.0)):
        k.torus(p[0], p[1], 0.45, 0.08, "yellow_dark", axis="y", z=p[2], name="lead_rib")
        k.turn(k.parts[-1], 90, about=(p[0], p[1]))
    k.cyl(14.5, 3.9, 15.6, 5.3, "steel", axis="x", depth=1.4, z=1.3, verts=16, bevel=0.1, name="plug")
    k.cyl(18.2, 3.9, 19.2, 5.5, "steel", axis="x", depth=1.4, z=2.3, verts=16, bevel=0.1, name="plug2")
