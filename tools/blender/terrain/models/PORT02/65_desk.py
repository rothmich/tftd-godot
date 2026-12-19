"""An office desk at work: the bare desk (PORT02_66) with pink files and brown folders on it, an orange pen pot
and a cream desk lamp, its flex hanging over the east side."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b6", os.path.join(_HERE, "_batch6.py"))
b6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b6)


def build(k):
    port.materials(k)
    b6.extra_materials(k)
    b6.desk_frame(k)
    t = 0.524
    for i in range(4):
        k.block(0.16 + 0.006 * i, 0.30 - 0.004 * i, t + 0.012 * i, 0.5 + 0.006 * i, 0.58 - 0.004 * i, t + 0.012 * i + 0.01,
                "paper_pink", 0.002, "file")
    for i, (e, s, a) in enumerate(((0.3, 0.72, 10), (0.45, 0.66, -25), (0.58, 0.8, 30))):
        o = k.block(e - 0.12, s - 0.08, t + 0.002 + 0.004 * i, e + 0.12, s + 0.08, t + 0.006 + 0.004 * i, "paper_brown",
                    0.0, "folder")
        k.spin(o, a, e, s)
    k.column(0.55, 0.18, 0.045, t, t + 0.2, "mug", 20, 0.004, "pot")
    k.bar((0.55, 0.18, t + 0.12), (0.57, 0.16, t + 0.3), 0.008, "wood", 6, "pencil")
    # the lamp: a round foot, an arm, a shade over the east end
    k.column(0.72, 0.45, 0.07, t, t + 0.025, "lamp_cream", 24, 0.006, "foot")
    k.bar((0.72, 0.45, t + 0.02), (0.74, 0.4, t + 0.22), 0.014, "lamp_cream", 8, "arm")
    k.bar((0.74, 0.4, t + 0.22), (0.86, 0.36, t + 0.16), 0.012, "lamp_cream", 8, "arm")
    k.turned(0.87, 0.36, [(t + 0.08, 0.0), (t + 0.08, 0.08), (t + 0.11, 0.07), (t + 0.17, 0.03), (t + 0.17, 0.0)],
             "lamp_cream", 24, "shade")
    k.pipe([(0.72, 0.47, t + 0.01), (0.9, 0.5, t + 0.01), (0.985, 0.52, t - 0.05), (0.985, 0.55, 0.25),
            (0.975, 0.62, 0.02)], 0.008, "lamp_cream", "flex")
