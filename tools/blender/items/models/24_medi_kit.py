"""Medi-Kit: a squat khaki-yellow field case standing on its end. On top a carrying handle: a steel bar wrapped in
navy rubber grip rings between two bright yellow posts with screwed caps. Its yellow top band is screwed on; below it
a dark blue diagnostic screen with a glowing grid sits in a gunmetal bezel with corner screws, a cyan lamp lens in a
rim and two small white buttons to its left, and a slotted vent under it. Across its middle a raised pink control
panel: cyan, orange, white and green keycaps in bezels, a navy keypad row of steel keys, a red lamp dome at the left
and a darker pink side flap. Under it a screwed yellow band, a darker khaki section with green and cyan LEDs and a
latch, and a navy foot with a ribbed peach dressing pad, a small cyan-tipped nozzle and rubber feet. A navy side
plate down its right side."""


def build(k):
    k.material("khaki", (240, 224, 100), 0.05, 0.4)
    k.material("khaki_dark", (176, 160, 84), 0.1, 0.5)
    k.material("yellow", (255, 230, 40), 0.25, 0.32)
    k.material("pink", (248, 172, 200), 0.0, 0.38)
    k.material("pink_dark", (210, 136, 176), 0.0, 0.45)
    k.material("peach", (250, 176, 140), 0.0, 0.6)
    k.material("peach_dark", (214, 130, 104), 0.0, 0.6)
    k.material("screen", (12, 34, 140), 0.1, 0.1, 0.25)
    k.material("grid", (50, 100, 230), 0.0, 0.3, 0.6)
    k.material("rubber", (36, 56, 130), 0.0, 0.65)
    k.material("side", (26, 44, 130), 0.3, 0.4)
    d = 5.0
    f = d / 2

    # --- the carrying handle ---
    for x0 in (1.2, 11.6):
        k.box(x0, 0.6, x0 + 2.2, 5.0, 3.0, "yellow", 0.6, name="post")
        k.screw(x0 + 1.1, 1.6, 1.5, 0.45, "steel", name="post_screw")
    k.cyl(3.2, 0.7, 11.8, 2.5, "steel", axis="x", depth=1.8, verts=20, name="grip_bar")
    for i in range(7):
        x = 3.6 + i * 1.18
        k.cyl(x, 0.3, x + 0.8, 2.9, "rubber", axis="x", depth=2.6, verts=20, bevel=0.2, name="grip_ring")

    # --- the upper case ---
    k.box(0, 4.2, 14.4, 17.2, d, "khaki", 0.8, name="upper")
    k.box(14.0, 4.8, 15.3, 16.8, d - 0.8, "side", 0.4, name="side_plate")
    for y in (6.0, 15.6):
        k.screw(15.3, y, 0.0, 0.3, "steel", name="side_screw")
    k.box(-0.2, 4.0, 14.6, 5.8, d + 0.4, "yellow", 0.4, name="top_band")
    for x in (0.9, 13.5):
        k.screw(x, 4.9, (d + 0.4) / 2, 0.38, "steel", name="band_screw")
    # the screen in its bezel
    k.box(3.2, 5.9, 13.0, 15.1, 0.6, "gunmetal", 0.25, z=f + 0.2, name="bezel")
    k.box(3.8, 6.5, 12.4, 14.5, 0.5, "screen", 0.12, z=f + 0.45, name="screen")
    for x in (5.95, 8.1, 10.25):
        k.box(x - 0.12, 6.6, x + 0.12, 14.4, 0.1, "grid", 0.0, z=f + 0.72, name="grid_v")
    for y in (8.5, 10.5, 12.5):
        k.box(3.9, y - 0.12, 12.3, y + 0.12, 0.1, "grid", 0.0, z=f + 0.72, name="grid_h")
    for x, y in ((3.6, 6.3), (12.6, 6.3), (3.6, 14.7), (12.6, 14.7)):
        k.screw(x, y, f + 0.5, 0.22, "steel", name="bezel_screw")
    # the cyan lamp and two white buttons
    k.box(0.6, 8.2, 3.2, 12.8, 0.5, "gunmetal", 0.2, z=f + 0.15, name="lamp_rim")
    k.box(0.95, 8.55, 2.85, 12.45, 0.8, "glow_blue", 0.4, z=f + 0.3, name="lamp")
    for y in (6.4, 13.2):
        k.cyl(1.0, y, 2.6, y + 1.1, "steel_dark", axis="z", depth=0.3, z=f + 0.1, verts=16, bevel=0.05, name="btn_rim")
        k.cyl(1.2, y + 0.15, 2.4, y + 0.95, "white", axis="z", depth=0.5, z=f + 0.3, verts=16, bevel=0.15, name="btn")
    # the vent under the screen
    k.box(2.6, 15.4, 12.8, 16.7, 0.4, "gunmetal", 0.15, z=f + 0.1, name="vent_plate")
    k.slots(3.0, 15.65, 12.4, 16.45, 7, "black", depth=0.2, along="x", gap=0.5, z=f + 0.3, name="vent")

    # --- the pink control panel ---
    k.box(-0.2, 17.0, 15.4, 23.4, d + 0.4, "pink", 0.5, name="panel")
    fp = (d + 0.4) / 2
    k.box(12.9, 17.6, 15.0, 22.8, 0.4, "pink_dark", 0.15, z=fp + 0.1, name="flap")
    k.groove(13.3, 19.9, 14.7, 20.1, fp + 0.3, "pink_dark", name="flap_line")
    for x0, m in ((3.9, "glow_blue"), (6.1, "glow_orange"), (8.3, "white"), (10.5, "glow_green")):
        k.box(x0 - 0.15, 17.8, x0 + 2.05, 20.2, 0.4, "gunmetal", 0.15, z=fp + 0.1, name="key_bezel")
        k.box(x0 + 0.1, 18.05, x0 + 1.8, 19.95, 0.9, m, 0.35, z=fp + 0.4, name="key")
    k.box(3.5, 20.6, 12.7, 22.6, 0.5, "navy", 0.15, z=fp + 0.1, name="keypad")
    for i in range(5):
        x = 3.8 + i * 1.8
        k.box(x, 20.85, x + 1.4, 22.35, 0.55, "steel", 0.22, z=fp + 0.4, name="pad_key")
    k.torus(1.4, 21.2, 0.85, 0.2, "steel", axis="z", z=fp + 0.1, name="lamp_red_rim")
    k.sphere(1.4, 21.2, 0.72, "glow_red", z=fp, squash=0.8, name="lamp_red")
    for x, y in ((0.6, 17.6), (0.6, 22.8), (12.4, 17.6), (12.4, 22.8)):
        k.screw(x, y, fp, 0.25, "steel", name="panel_screw")

    # --- the lower case and foot ---
    k.box(-0.1, 23.2, 14.5, 25.0, d + 0.2, "yellow", 0.4, name="lower_band")
    for x in (0.9, 13.5):
        k.screw(x, 24.1, (d + 0.2) / 2, 0.35, "steel", name="band_screw")
    k.box(0.4, 25.0, 14.0, 28.2, d - 0.4, "khaki_dark", 0.5, name="lower")
    fl = (d - 0.4) / 2
    k.box(5.0, 25.4, 9.0, 26.8, 0.3, "gunmetal", 0.1, z=fl + 0.05, name="led_plate")
    k.cyl(5.3, 25.6, 7.1, 26.6, "glow_green", axis="z", depth=0.6, z=fl + 0.3, verts=16, bevel=0.15, name="led_g")
    k.cyl(7.4, 25.6, 8.7, 26.6, "glow_blue", axis="z", depth=0.6, z=fl + 0.3, verts=16, bevel=0.15, name="led_b")
    k.box(11.6, 25.4, 13.8, 27.9, 0.6, "khaki", 0.25, z=fl + 0.15, name="latch")
    k.box(12.2, 26.4, 13.2, 26.9, 0.3, "steel", 0.1, z=fl + 0.5, name="latch_catch")
    k.box(1.6, 27.6, 12.8, 31.0, d - 1.0, "side", 0.6, name="foot")
    ff = (d - 1.0) / 2
    k.box(2.8, 28.3, 9.8, 30.5, 0.6, "peach", 0.25, z=ff + 0.1, name="pad")
    for i in range(5):
        x = 3.3 + i * 1.3
        k.box(x, 28.6, x + 0.35, 30.2, 0.2, "peach_dark", 0.05, z=ff + 0.45, name="pad_rib")
    k.cyl(9.9, 28.7, 11.5, 30.3, "steel", axis="z", depth=0.6, z=ff + 0.2, verts=16, bevel=0.12, name="nozzle")
    k.cyl(10.3, 29.1, 11.1, 29.9, "glow_blue", axis="z", depth=0.4, z=ff + 0.55, verts=12, bevel=0.1, name="nozzle_tip")
    for x in (2.2, 11.2):
        k.box(x, 30.8, x + 1.4, 31.5, d - 1.6, "black", 0.25, name="rubber_foot")
