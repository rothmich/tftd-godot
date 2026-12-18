"""Gas Cannon: a long gold barrel standing the full height of the frame on its left half, two steel-blue bands round
its muzzle, a second gold rod along its right side, a gold bracket and pale cyan fittings on its left; on its right,
halfway down, a steel-blue breech carrying a ribbed pale cyan gas canister with a cyan dome on top, and a ribbed grip
below with a red and a green light by the trigger."""


def build(k):
    blue = k.material("housing_blue", (100, 130, 170), 0.45, 0.4)
    olive = k.material("olive", (150, 140, 60), 0.6, 0.4)
    yellow = k.material("barrel_yellow", (250, 222, 50), 0.35, 0.3)
    can = k.material("canister", (150, 210, 230), 0.3, 0.25)
    # the barrel
    k.cyl(7, 0.8, 13.2, 45, yellow, axis="y", depth=6, verts=32, name="barrel")
    k.box(9.4, 1.2, 10.4, 30, 0.4, "white", 0.1, z=2.85, name="barrel_shine")
    for y0, y1 in ((3.4, 5.0), (7.4, 9.0)):
        k.cyl(6.7, y0, 13.5, y1, blue, axis="y", depth=6.4, verts=32, bevel=0.2, name="band")
    k.cyl(12.4, 12, 15.6, 44.4, "glow_yellow", axis="y", depth=3.2, verts=16, z=1.0, name="rod")
    # fittings on the left
    k.shape([(5, 20.4), (8, 20.4), (8, 21.6), (6.4, 21.6), (6.4, 28), (8, 28), (8, 29.4), (5, 29.4)], 3.6, "glow_yellow", 0.4, z=0.4, name="bracket")
    for y0, y1 in ((18.8, 22.6), (30.6, 34.0), (38.6, 42.2)):
        k.box(7.4, y0, 10.2, y1, 6.6, "aqua", 0.5, name="fitting")
        k.box(7.8, y0 + 0.6, 9.0, y1 - 0.8, 0.4, "aqua_light", 0.1, z=3.35, name="fitting_shine")
    # the breech and canister
    k.box(14.4, 17.4, 24.6, 36.4, 6.0, blue, 1.0, z=-0.4, name="breech")
    k.slots(15.4, 19, 20.2, 35, 7, olive, depth=0.5, along="y", gap=1.0, z=2.65, name="breech_rib")
    k.lathe([(12.0, 0.0), (12.3, 1.0), (13.2, 1.8), (14.4, 1.8), (17.6, 1.8)], 22.6, "glow_blue", name="dome")
    k.cyl(19.8, 17, 26.4, 31.2, can, axis="y", depth=6.6, verts=32, z=0.4, name="canister")
    k.slots(22.6, 19.2, 26.2, 29.6, 6, "navy", depth=0.6, along="y", gap=0.9, z=3.6, name="rib")
    k.cyl(19.4, 30.4, 26.8, 32.2, blue, axis="y", depth=7.0, verts=32, z=0.4, name="canister_foot")
    # the grip
    k.shape([(15, 36), (24.6, 36), (25.6, 38), (25.6, 45), (23.8, 46.4), (17.2, 46.4), (15, 44)], 4.6, blue, 0.9, name="grip")
    for x in (18.2, 20.4, 22.6, 24.4):
        k.box(x, 40.2, x + 0.8, 45.4, 0.5, olive, 0.1, z=2.35, name="grip_rib")
    k.box(12.0, 40.2, 13.8, 44.0, 0.8, "glow_red", 0.1, z=2.8, name="light_red")
    k.box(14.6, 40.6, 15.8, 42.0, 0.8, "glow_green", 0.1, z=2.4, name="light_green")
    k.box(14.6, 42.4, 15.8, 43.8, 0.6, "navy", 0.1, z=2.4, name="light_off")
    k.cyl(10, 44.2, 17, 47.2, olive, axis="y", depth=5.6, verts=24, name="butt")
