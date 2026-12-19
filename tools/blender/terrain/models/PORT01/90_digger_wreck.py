"""The yellow digger's body wrecked: its bonnet crushed down and split, the cab's blue glass smashed across it, its
grille hanging, a wheel knocked loose."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)
import random


def build(k):
    port.materials(k)
    for e, s in ((0.14, 0.2), (0.86, 0.2), (0.86, 0.86)):
        k.block(e - 0.1, s - 0.08, 0.0, e + 0.1, s + 0.08, 0.12, "navy", 0.02, "wheel")
    b4.hull(k, [(0.04, 0.12, 0.06), (0.95, 0.1, 0.06), (0.04, 0.96, 0.06), (0.95, 0.96, 0.06),
                (0.06, 0.95, 0.18), (0.9, 0.94, 0.2),
                (0.2, 0.2, 0.3), (0.92, 0.18, 0.26), (0.22, 0.62, 0.28), (0.92, 0.6, 0.24)], "yellow_bright", 0.02, "body")
    rnd = random.Random(90)
    # the cab's glass and roof, smashed flat across the bonnet's back
    for i, (a, b, c, d) in enumerate((((0.3, 0.16), (0.95, 0.12), (0.95, 0.5), (0.4, 0.62)),
                                     ((0.5, 0.4), (0.92, 0.5), (0.85, 0.75), (0.45, 0.7)))):
        b4.plate(k, [(a[0], a[1], 0.31 + 0.02 * i), (b[0], b[1], 0.29), (c[0], c[1], 0.3 + 0.03 * i), (d[0], d[1], 0.32)],
                 0.02, ("glass_dark", "sheet")[i], 0.004, "smashed_cab")
    # the smashed cab: blue glass and torn panel heaped on the crushed bonnet
    for i in range(40):
        e, s = rnd.uniform(0.25, 0.95), rnd.uniform(0.12, 0.75)
        port.chunk(k, e, s, 0.28 + rnd.uniform(0.0, 0.1), rnd.uniform(0.05, 0.1),
                   ("glass_dark", "sheet", "trim", "navy", "trim_light", "glass_dark")[i % 6], 9000 + i, 0.4, "wreck")
    for i in range(6): # bent bonnet plates
        e, s = rnd.uniform(0.1, 0.5), rnd.uniform(0.55, 0.9)
        port.chunk(k, e, s, 0.22, rnd.uniform(0.05, 0.08), ("yellow_bright", "cream_light", "yellow")[i % 3],
                   9100 + i, 0.3, "plate")
    port.chunk(k, 0.16, 0.9, 0.08, 0.08, "navy", 9200, 0.8, "wheel")
