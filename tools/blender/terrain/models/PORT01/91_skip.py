"""A small yellow skip: an open steel tub, its long sides upright and its ends sloped, a bright rolled rim round its
mouth, stood on dark blue feet."""
import importlib.util, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_HERE, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_b4", os.path.join(_HERE, "..", "PORT01", "_batch4.py"))
b4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4)


def tub(k, rim, bend=None, seed=91):
    e0, s0, e1, s1 = 0.2, 0.03, 0.88, 0.95
    U = rim
    inset = 0.1 # the ends' slope
    t = 0.03
    # the floor
    k.block(e0 + 0.02, s0 + inset, 0.04, e1 - 0.02, s1 - inset, 0.07, "yellow_dirty", 0.004, "tub_floor")
    # the long sides (west, east): trapezoids, upright
    for e, n in ((e0, 1.0), (e1 - t, 1.0)):
        b4.hull(k, [(e, s0 + inset, 0.04), (e + t, s0 + inset, 0.04), (e, s1 - inset, 0.04), (e + t, s1 - inset, 0.04),
                    (e, s0, U), (e + t, s0, U), (e, s1, U), (e + t, s1, U)], "yellow_bright", 0.004, "side")
    # the sloped ends (north, south)
    for a, b in ((s0 + inset, s0), (s1 - inset, s1)):
        d = 0.02 if b > a else -0.02
        b4.hull(k, [(e0 + t + 0.003, a, 0.04), (e1 - t - 0.003, a, 0.04), (e0 + t + 0.003, b, U),
                    (e1 - t - 0.003, b, U), (e0 + t + 0.003, a + d, 0.04), (e1 - t - 0.003, a + d, 0.04),
                    (e0 + t + 0.003, b + d, U), (e1 - t - 0.003, b + d, U)], "yellow", 0.004, "end")
    # the rim
    r = 0.022
    for a, b in (((e0, s0), (e1, s0)), ((e1, s0), (e1, s1)), ((e1, s1), (e0, s1)), ((e0, s1), (e0, s0))):
        k.bar((a[0], a[1], U), (b[0], b[1], U), r, "yellow_bright", 8, "rim")
    for e, s in ((e0, s0), (e1, s0), (e0, s1), (e1, s1)):
        k.ball(e, s, U, r, "yellow_bright", name="rim_corner")
    # feet
    for e, s in ((e0 + 0.08, s0 + inset + 0.04), (e1 - 0.08, s0 + inset + 0.04), (e0 + 0.08, s1 - inset - 0.04),
                 (e1 - 0.08, s1 - inset - 0.04)):
        k.block(e - 0.05, s - 0.04, 0.0, e + 0.05, s + 0.04, 0.045, "navy", 0.006, "foot")


def build(k):
    port.materials(k)
    tub(k, 0.32)
