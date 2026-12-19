"""A block of the pier: a concrete deck three quarters of a level up on four square legs at the tile's corners, the
pale stone band round the deck's edge, its top laid with dark sodden planks bolted down, weed grown up the legs."""
import importlib.util, os, random

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_here, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_batch1", os.path.join(_here, "..", "PORT01", "_batch1.py"))
b1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b1)

DECK0, DECK1 = 0.74, 0.975  # the deck's underside and its top, under the planks
LEG = 0.18                  # a leg's side


def build(k):
    port.materials(k)
    b1.materials(k)
    rnd = random.Random(72)
    # the legs, a hair short of the deck's underside
    for e, s in ((0.0, 0.0), (1.0 - LEG, 0.0), (0.0, 1.0 - LEG), (1.0 - LEG, 1.0 - LEG)):
        k.block(e + 0.01, s + 0.01, 0.0, e + LEG - 0.01, s + LEG - 0.01, DECK0 + 0.004, "quay", 0.01, "leg")
        k.block(e + 0.004, s + 0.004, DECK0 - 0.05, e + LEG - 0.004, s + LEG - 0.004, DECK0 + 0.002, "quay_dark",
                0.006, "leg_head")
        # weed up the leg's foot on its south and east sides
        for i in range(14):
            side = i % 2
            f = rnd.uniform(0.15, 0.85)
            pe, ps = ((e + LEG * f, s + LEG - 0.004) if side == 0 else (e + LEG - 0.004, s + LEG * f))
            h = rnd.uniform(0.16, 0.34)
            lean = rnd.uniform(-0.02, 0.02)
            k.pipe([(pe, ps, 0.0), (pe + lean, ps + 0.01 * (1 - side), h * 0.5),
                    (pe + 2 * lean + 0.008 * side, ps + 0.006 * (1 - side), h)],
                   rnd.uniform(0.008, 0.012), ("weed", "weed_light", "weed_dark")[i % 3], "weed")
    # the deck: concrete, the band round its edge, a darker joint under the planks
    k.block(0.003, 0.003, DECK0, 0.997, 0.997, DECK1, "quay", 0.008, "deck")
    port.band(k, 0.0, 0.0, 1.0, 1.0, DECK0 + 0.06, DECK1 - 0.012, "nsew", 72)
    # the planks along e, in shades of sodden blue and grey, a hair apart, bolted down in rows
    n = 7
    shades = ("plank_blue", "plank_navy", "silt_grey", "plank_blue", "tarmac", "plank_navy", "silt_grey")
    for i in range(n):
        s0, s1 = i / n + 0.004, (i + 1) / n - 0.004
        k.block(0.006, s0, DECK1, 0.994, s1, DECK1 + 0.022, shades[i], 0.005, "plank")
        for j in range(4):
            if rnd.random() < 0.7:
                e = 0.12 + j * 0.25 + rnd.uniform(-0.03, 0.03)
                sm = (s0 + s1) / 2
                k.block(e - 0.014, sm - 0.014, DECK1 + 0.02, e + 0.014, sm + 0.014, DECK1 + 0.027, "black", 0.0, "bolt")
