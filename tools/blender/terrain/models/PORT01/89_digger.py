"""The yellow digger's body: a squat bonnet sloping down to its front at the south-west, a grille and lamps in cream
on the slope, its blue cab glass at the back on the east, dark blue wheels under it."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)


def body(k, top=0.42, crushed=False):
    b4.hull(k, [(0.04, 0.12, 0.08), (0.95, 0.1, 0.08), (0.04, 0.96, 0.08), (0.95, 0.96, 0.08),
                (0.06, 0.96, 0.24), (0.9, 0.95, 0.26),
                (0.22, 0.2, top), (0.92, 0.18, top - 0.02), (0.24, 0.62, top), (0.92, 0.6, top - 0.03)],
            "yellow_bright", 0.02, "body")


def build(k):
    port.materials(k)
    for e, s in ((0.14, 0.2), (0.86, 0.2), (0.14, 0.86), (0.86, 0.86)):
        k.block(e - 0.1, s - 0.08, 0.0, e + 0.1, s + 0.08, 0.12, "navy", 0.02, "wheel")
    body(k)
    k.block(0.3, 0.24, 0.41, 0.88, 0.56, 0.44, "yellow", 0.01, "deck")
    b4.hull(k, [(0.56, 0.24, 0.43), (0.84, 0.24, 0.43), (0.56, 0.46, 0.43), (0.84, 0.46, 0.43),
                (0.6, 0.27, 0.68), (0.8, 0.27, 0.68), (0.6, 0.43, 0.68), (0.8, 0.43, 0.68)], "glass_dark", 0.01, "cab")
    # the grille and lamps on the sloped front: cream bars laid on the slope
    for i, e in enumerate((0.12, 0.26, 0.4)):
        for j, f in enumerate((0.35, 0.6)):
            s = 0.62 + (0.96 - 0.62) * f
            u = 0.42 + (0.24 - 0.42) * f
            b4.hull(k, [(e, s - 0.04, u + 0.03), (e + 0.1, s - 0.04, u + 0.03), (e, s + 0.04, u - 0.02),
                        (e + 0.1, s + 0.04, u - 0.02), (e, s - 0.04, u + 0.005), (e + 0.1, s - 0.04, u + 0.005),
                        (e, s + 0.04, u - 0.045), (e + 0.1, s + 0.04, u - 0.045)], "cream_light", 0.0, "grille")
