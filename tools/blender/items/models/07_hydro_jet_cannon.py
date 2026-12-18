"""Hydro-Jet Cannon: a big light blue water drum standing upright in the top half, girded by gold rings, a small
nozzle on its top right; below it a steel-blue housing with two white, gold-rimmed fins sticking out to the left, a
slanted ribbed grip out to the right, a yellow-framed panel at the front with a column of red lights down its left
and a lit red and green gauge, and a pale steel tank under it all."""


def build(k):
    blue = k.material("housing_blue", (100, 130, 170), 0.45, 0.4)
    pale = k.material("tank_pale", (170, 200, 220), 0.6, 0.3)
    lav = k.material("fin_white", (226, 226, 240), 0.1, 0.3)
    # the drum
    k.cyl(17.6, 0.4, 21.2, 4, "aqua_light", axis="y", depth=3.6, z=0.5, name="nozzle")
    k.cyl(8, 3.6, 22, 22.4, "aqua", axis="y", depth=10, verts=32, name="drum")
    for y0, y1 in ((3.4, 5.0), (7.4, 8.8), (15.6, 17.2), (21.2, 23.4)):
        k.cyl(7.6, y0, 22.4, y1, "gold", axis="y", depth=10.6, verts=32, bevel=0.2, name="ring")
    k.box(10.2, 5.4, 11.4, 21, 0.4, "white", 0.1, z=4.9, name="drum_shine")
    # the housing
    k.box(9, 22.8, 23.6, 33, 8, blue, 1.0, name="housing")
    for y in (24.2, 28.2):
        k.box(5.6, y, 16.8, y + 2.4, 5.6, lav, 0.9, z=2.0, name="fin")
        k.box(5.6, y - 0.5, 16.8, y + 0.3, 5.8, "gold", 0.25, z=2.0, name="fin_rim")
        k.box(12.8, y + 0.6, 14.6, y + 2.1, 0.6, "black", 0.1, z=4.85, name="fin_socket")
        k.box(16.8, y - 0.4, 23.2, y + 0.6, 0.5, "gold_dark", 0.1, z=4.05, name="band")
        k.box(17.4, y + 0.8, 19.0, y + 2.4, 0.5, "navy", 0.1, z=4.05, name="socket")
    # the grip
    k.shape([(19, 31.6), (24.4, 31.8), (27.6, 33), (27.6, 37.6), (25.8, 38.6), (22.4, 38.2), (19.6, 36.2)], 4.4, blue, 0.9, z=-0.6, name="grip")
    for x in (21.4, 23.6, 25.8):
        k.box(x, 33, x + 0.9, 37.4, 0.5, "gold", 0.1, z=1.65, name="grip_rib")
    # the panel
    k.box(8.4, 32, 19.6, 41.6, 7.0, blue, 0.6, name="panel_back")
    f = 3.55
    k.box(8.2, 32.2, 11.8, 43.2, 0.6, "glow_yellow", 0.15, z=f, name="light_frame")
    k.box(8.2, 32.2, 9.0, 43.2, 0.7, "white", 0.1, z=f + 0.05, name="frame_shine")
    for y in (33.4, 35.4, 37.4, 39.4, 41.4):
        k.box(9.6, y, 11.2, y + 1.2, 0.8, "glow_red", 0.1, z=f + 0.1, name="light")
    k.box(13.8, 32.4, 16.2, 40.4, 0.8, "glow_yellow", 0.15, z=f, name="gauge")
    k.box(14.4, 34.6, 15.6, 38.6, 0.9, "glow_red", 0.1, z=f + 0.05, name="gauge_red")
    k.box(17.0, 32.4, 18.8, 40.4, 0.7, "gold", 0.15, z=f, name="gauge2")
    k.box(17.3, 35.6, 18.5, 37.2, 0.8, "glow_green", 0.1, z=f + 0.05, name="gauge_green")
    # the tank
    k.cyl(8.8, 40.2, 19.4, 47.2, pale, axis="y", depth=8.4, verts=32, z=0.2, name="tank")
    k.cyl(10.2, 46.4, 18, 47.6, "steel", axis="y", depth=6.6, verts=32, z=0.2, name="tank_foot")
