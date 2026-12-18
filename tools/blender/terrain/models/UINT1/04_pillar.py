"""The alien sub's inside pillar, at a tile's north-west corner where its walls meet: a square teal column with its
upright edges chamfered, a collar at its foot and a cap at its top, and up each face a row of dark blue ports."""


def build(k):
    k.material("pillar", (54, 188, 190), 0.4, 0.4)
    k.material("wall_rib", (70, 220, 204), 0.4, 0.35)
    k.material("wall_seam", (10, 44, 128), 0.3, 0.45)
    k.material("port", (12, 52, 150), 0.2, 0.2, 0.15)
    W = 0.22
    c = 0.03 # the chamfer on its upright edges
    k.prism([(0, 0), (W - c, 0), (W, c), (W, W - c), (W - c, W), (0, W)], 0.0, 1.0, "pillar", 0.006, name="column")
    k.prism([(0, 0), (W + 0.015 - c, 0), (W + 0.015, c), (W + 0.015, W + 0.015 - c), (W + 0.015 - c, W + 0.015), (0, W + 0.015)],
            0.0, 0.09, "wall_rib", 0.008, name="collar")
    k.prism([(0, 0), (W + 0.01 - c, 0), (W + 0.01, c), (W + 0.01, W + 0.01 - c), (W + 0.01 - c, W + 0.01), (0, W + 0.01)],
            0.95, 1.02, "wall_rib", 0.008, name="cap")
    for u in (0.12, 0.3, 0.88): # seams round it
        k.block(W - 0.002, 0.0, u, W + 0.004, W - c, u + 0.012, "wall_seam", 0.0, name="seam")
        k.block(0.0, W - 0.002, u, W - c, W + 0.004, u + 0.012, "wall_seam", 0.0, name="seam")
    for u in (0.38, 0.55, 0.72): # the ports: a raised rim, a dark glass
        for east in (True, False):
            lo, hi = 0.08, 0.14
            if east:
                k.block(W - 0.004, lo - 0.015, u - 0.015, W + 0.01, hi + 0.015, u + 0.105, "wall_rib", 0.004, name="port_rim")
                k.block(W + 0.004, lo, u, W + 0.014, hi, u + 0.09, "port", 0.003, name="port")
            else:
                k.block(lo - 0.015, W - 0.004, u - 0.015, hi + 0.015, W + 0.01, u + 0.105, "wall_rib", 0.004, name="port_rim")
                k.block(lo, W + 0.004, u, hi, W + 0.014, u + 0.09, "port", 0.003, name="port")
