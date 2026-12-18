"""Chemical Flare: a short upright stick of glowing sea-green chemical in a clear tube, white caps at both ends."""

CX = 8.9


def build(k):
    k.material("flare", (40, 120, 115), 0.0, 0.3, 0.35)
    k.material("flare_core", (170, 240, 70), 0.0, 0.3, 1.0)
    k.lathe([(3.4, 2.9), (12.6, 2.9)], CX, "flare", name="stick")
    k.lathe([(4.4, 0.6), (11.6, 0.6)], CX - 1.4, "flare_core", z=2.2, squash=0.6, name="glow")
    k.lathe([(1.0, 0.0), (1.2, 2.2), (1.8, 2.7), (4.0, 2.7), (4.2, 0.0)], CX, "white", name="cap_top")
    k.lathe([(11.8, 0.0), (12.0, 2.7), (14.2, 2.7), (14.8, 2.2), (15.0, 0.0)], CX, "white", name="cap_foot")
