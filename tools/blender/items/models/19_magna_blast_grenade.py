"""Magna Blast Grenade: a pearl-white egg of a hand grenade. Two steel magnetic bands round its belly, a ribbed
steel fuse head with a dark top plate and two screws, a curved spoon lever down its right side held by a pin with a
pull ring, and on its face a small sensor lens in a dark socket with a red pip (where the game's picture has its
dark spot). Shaded toward blue-grey underneath, as the picture is."""

CX = 9.6 # the body's axis


def build(k):
    k.material("pearl", (238, 238, 246), 0.05, 0.28)
    k.material("pearl_shade", (176, 186, 214), 0.1, 0.35)
    # the body: an egg, fuller low down
    k.lathe([(6.4, 0.0), (6.5, 1.8), (6.9, 2.9), (7.8, 3.7), (9.2, 4.2), (10.8, 4.35), (12.2, 4.0), (13.4, 3.2),
             (14.2, 2.0), (14.6, 0.0)], CX, "pearl", name="body")
    k.lathe([(13.0, 3.55), (13.4, 3.2), (14.2, 2.0), (14.6, 0.0)], CX, "pearl_shade", name="belly") # the blue-grey base
    for y, r in ((9.0, 4.22), (12.1, 4.02)): # magnetic bands
        k.torus(CX, y, r, 0.22, "steel", axis="y")
    # fuse head: a ribbed steel collar under a dark plate
    k.cyl(CX - 2.6, 5.1, CX + 2.6, 6.7, "steel", axis="y", verts=32, bevel=0.15, name="collar")
    for y in (5.5, 5.9, 6.3):
        k.torus(CX, y, 2.62, 0.09, "steel_dark", axis="y", tube_verts=6)
    k.cyl(CX - 3.4, 4.4, CX + 3.6, 5.2, "pearl", axis="y", verts=40, bevel=0.2, name="lid") # a wide white lid
    k.cyl(CX - 2.0, 4.2, CX + 2.0, 4.5, "steel", axis="y", verts=32, bevel=0.08, name="lid_boss")
    k.screw(CX - 1.8, 4.8, 2.2, 0.3, "steel")
    k.screw(CX + 2.0, 4.8, 2.0, 0.3, "steel")
    # the spoon lever, from the head down the right side, close along the body
    k.tube([(CX + 2.4, 5.4, 0.8), (CX + 3.6, 6.2, 1.0), (CX + 4.35, 8.0, 1.1), (CX + 4.4, 10.2, 1.0), (CX + 4.0, 11.6, 0.9)],
           0.32, "pearl_shade", name="lever")
    # the pin through the head and its pull ring hanging in front
    k.tube([(CX + 2.2, 6.0, 0.8), (CX + 3.4, 6.1, 2.0)], 0.12, "steel", name="pin")
    k.torus(CX + 3.9, 7.0, 0.85, 0.13, "steel", axis="z", z=2.2, name="pull_ring")
    # the sensor on its face
    k.torus(CX + 1.5, 10.0, 1.45, 0.25, "navy", axis="z", z=3.95, name="socket_rim")
    k.cyl(CX + 0.1, 8.6, CX + 2.9, 11.4, "black", axis="z", depth=0.8, z=3.75, verts=20, bevel=0.05, name="socket")
    k.sphere(CX + 1.5, 10.0, 0.8, "glass", z=4.05, squash=0.6, name="lens")
    k.sphere(CX + 1.7, 9.8, 0.25, "glow_red", z=4.45, name="pip")
