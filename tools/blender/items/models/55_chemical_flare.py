"""Chemical Flare: a short upright light-stick. A clear plastic tube full of glowing sea-green chemical, its glass
ampoule visible inside as a bright lime streak, a few glowing bubbles, with two fine moulded rings round the tube; white plastic caps at
both ends, each with grip ribs and a stepped lip, the top one with a raised hub."""

import math

CX = 8.9


def build(k):
    k.material("flare", (30, 140, 125), 0.0, 0.25, 0.55)
    k.material("flare_mid", (90, 200, 90), 0.0, 0.3, 0.8)
    k.material("bubble", (200, 255, 200), 0.0, 0.1, 1.0)
    k.material("flare_core", (180, 250, 80), 0.0, 0.3, 1.6)
    tube = k.material("flare_tube", (200, 240, 235), 0.0, 0.05)
    b = tube.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.45
    k.material("cap", (248, 250, 255), 0.0, 0.35, 0.15)
    k.material("cap_shade", (180, 190, 210), 0.0, 0.5)
    # the glowing chemical, the ampoule inside it, and the clear tube round them
    k.lathe([(3.6, 2.45), (12.4, 2.45)], CX, "flare", verts=40, name="chemical")
    k.lathe([(4.6, 0.0), (4.9, 0.45), (11.0, 0.45), (11.4, 0.0)], CX - 1.1, "flare_core", z=2.05, squash=0.6, name="ampoule")
    for dx, y, r in ((0.8, 5.2, 0.28), (-0.2, 7.7, 0.2), (1.4, 9.3, 0.24), (0.3, 11.2, 0.17), (-1.6, 10.4, 0.15)):
        z = math.sqrt(2.45 ** 2 - dx * dx) - r * 0.5
        k.sphere(CX + dx, y, r, "bubble", z=z, name="bubble") # bubbles at the front of the chemical
    k.lathe([(4.4, 0.0), (4.8, 0.9), (11.2, 0.9), (11.8, 0.0)], CX - 1.0, "flare_mid", z=1.95, squash=0.45, name="glow")
    k.lathe([(3.6, 2.75), (12.4, 2.75)], CX, "flare_tube", verts=48, name="tube")
    for y in (6.2, 9.8):
        k.torus(CX, y, 2.76, 0.07, "flare_tube", axis="y", name="tube_ring")
    # the caps, ribbed, with a stepped lip toward the tube
    k.lathe([(1.4, 0.0), (1.45, 1.0), (1.7, 2.2), (2.1, 2.75), (3.7, 2.75), (3.8, 3.0), (4.2, 3.0), (4.3, 0.0)], CX,
            "cap", verts=40, name="cap_top")
    k.lathe([(0.9, 0.0), (0.95, 0.8), (1.5, 1.0), (1.55, 0.0)], CX, "cap", name="cap_hub")
    k.lathe([(11.8, 0.0), (11.9, 3.0), (12.3, 3.0), (12.4, 2.75), (14.0, 2.75), (14.5, 2.3), (14.8, 1.2), (14.85, 0.0)],
            CX, "cap", verts=40, name="cap_foot")
    for y in (2.6, 3.2):
        k.torus(CX, y, 2.76, 0.07, "cap_shade", axis="y", name="cap_rib")
    for y in (13.0, 13.6):
        k.torus(CX, y, 2.76, 0.07, "cap_shade", axis="y", name="cap_rib")
