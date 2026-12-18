"""HJ-AP Shells: a long, low steel-blue sheet-metal clip lying across the top of the frame. At its left a chunkier end
cap with rounded edges, a ribbed thumb grip down its left edge, a cyan release button at its top corner and four
screws; along its right two thirds an open window with a dark steel frame, through which the row of shells stands in
the clip, each a round-bodied cartridge with a crimp band and a pointed nose poking out of the feed lips along the
clip's top edge. AP shells are green, light and dark in turn, the light ones with pale noses. A pale pressed rail
runs along the top and bottom of the window, with rivets, and a small latch and a round count window sit between the
cap and the window. clip() is shared by the HE and Phosphor shells."""

SHELL = ((120, 210, 60), (34, 110, 56)) # light and dark green in turn


def clip(k, colours, tip=(224, 244, 244)):
    blue = k.material("clip_blue", (96, 140, 184), 0.55, 0.35)
    blue_d = k.material("clip_blue_dark", (46, 70, 112), 0.6, 0.4)
    pale = k.material("clip_pale", (200, 220, 232), 0.65, 0.25)
    tipm = k.material("shell_tip", tip, 0.4, 0.25)
    mats = [k.material(f"shell{i}", c, 0.15, 0.3, 0.15) for i, c in enumerate(colours)]
    F = 3.0 # the clip's front face

    # the body: a back wall, ends and rails, so the window is a real opening
    k.box(7.0, 4.8, 30.0, 11.6, 2.0, blue_d, 0.3, z=-2.0, name="back")
    k.box(7.0, 5.6, 12.8, 11.0, 6.0, blue, 0.5, name="body_left")
    k.box(29.2, 5.0, 30.4, 11.0, 6.0, blue, 0.4, name="end")
    k.box(7.4, 4.5, 30.4, 6.0, 6.4, pale, 0.45, name="top_rail")
    k.box(7.4, 10.0, 30.4, 11.4, 6.4, pale, 0.45, name="bottom_rail")
    k.box(7.6, 11.2, 30.2, 12.2, 5.6, blue, 0.4, name="foot")
    for x in range(14, 30, 3):
        k.sphere(x, 10.7, 0.22, "steel", z=3.2, squash=0.6, name="rivet", rings=6)
    k.groove(7.6, 11.25, 30.0, 11.35, 2.9, name="seam")
    # the window's frame
    k.box(12.6, 5.9, 29.4, 6.3, 0.4, "steel_dark", 0.05, z=F + 0.1, name="frame")
    k.box(12.6, 9.7, 29.4, 10.1, 0.4, "steel_dark", 0.05, z=F + 0.1, name="frame")
    k.box(12.6, 5.9, 13.0, 10.1, 0.4, "steel_dark", 0.05, z=F + 0.1, name="frame")
    k.box(12.4, 6.0, 29.4, 9.9, 0.3, "navy", 0.0, z=-0.9, name="window_back")
    # the shells inside
    for i in range(8):
        cx = 14.0 + 2.0 * i
        m = mats[i % 2]
        k.lathe([(6.0, 0.9), (6.2, 0.95), (10.4, 0.95)], cx, m, verts=20, z=1.3, name="shell")
        k.torus(cx, 6.7, 0.96, 0.1, "steel", axis="y", z=1.3, verts=20, tube_verts=6, name="crimp")
        k.torus(cx, 9.4, 0.96, 0.08, "gold_dark", axis="y", z=1.3, verts=20, tube_verts=6, name="band")
        k.lathe([(3.2, 0.0), (3.4, 0.3), (4.0, 0.65), (4.9, 0.88), (6.0, 0.92)], cx, tipm if i % 2 == 0 else m, verts=20,
                z=1.3, name="nose")
    # feed lips curling over the noses
    k.tube([(12.8, 4.3, -1.4), (29.6, 4.3, -1.4)], 0.3, "steel", name="feed_lip")
    # the latch and count window between cap and window
    k.box(8.2, 8.0, 12.2, 9.3, 0.5, "steel_dark", 0.15, z=F + 0.2, name="latch_slot")
    k.box(9.0, 8.1, 10.4, 9.2, 0.7, "steel", 0.2, z=F + 0.4, name="latch")
    k.torus(10.2, 6.9, 0.65, 0.13, "steel", axis="z", z=F + 0.15, name="count_rim")
    k.cyl(9.6, 6.3, 10.8, 7.5, mats[0], axis="z", depth=0.3, z=F + 0.05, verts=16, bevel=0.05, name="count")

    # the end cap
    k.box(1.0, 3.0, 7.6, 13.0, 7.0, blue, 1.1, name="cap")
    k.box(1.6, 12.4, 7.2, 13.6, 6.0, blue_d, 0.4, name="cap_foot")
    for y in (5.8, 7.0, 8.2, 9.4, 10.6):
        k.box(1.3, y, 2.6, y + 0.6, 0.5, pale, 0.2, z=3.55, name="grip_rib")
    k.cyl(1.6, 3.4, 4.4, 5.4, "aqua", axis="z", depth=0.6, z=3.55, verts=20, bevel=0.15, name="release")
    k.torus(3.0, 4.4, 1.4, 0.16, "steel", axis="z", z=3.6, name="release_rim")
    for x, y in ((6.6, 4.0), (6.6, 12.0), (3.4, 12.0)):
        k.screw(x, y, 3.5, 0.32, "steel")
    k.groove(3.0, 6.0, 3.1, 11.0, 3.5, name="cap_seam")
    k.groove(1.6, 11.3, 7.0, 11.4, 3.5, name="cap_seam")
    k.box(5.0, 6.4, 6.6, 10.4, 0.4, blue_d, 0.15, z=3.55, name="cap_vent_plate")
    k.slots(5.2, 6.7, 6.4, 10.1, 4, "black", depth=0.3, z=3.75, along="y", gap=0.35)


def build(k):
    clip(k, SHELL)
