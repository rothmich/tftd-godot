"""The small yellow skip wrecked: its tub crushed flat, the sides burst outward and buckled, the rim torn up into a
spike at the back, blue-grey muck spilt in it."""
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
    rnd = random.Random(92)
    k.block(0.17, 0.2, 0.0, 0.84, 0.8, 0.05, "yellow_dirty", 0.006, "tub_floor")
    # the muck it held
    k.prism([(0.22, 0.28), (0.6, 0.22), (0.8, 0.4), (0.74, 0.7), (0.4, 0.76), (0.2, 0.6)], 0.05, 0.075, "steel_dark",
            0.0, "muck")
    # the sides, burst outward and buckled: plates leaning out
    plates = [((0.15, 0.25), (0.15, 0.75), (-1, 0)), ((0.86, 0.25), (0.86, 0.75), (1, 0)),
              ((0.2, 0.2), (0.8, 0.2), (0, -1)), ((0.2, 0.8), (0.8, 0.8), (0, 1))]
    for i, ((ea, sa), (eb, sb), (ne, ns)) in enumerate(plates):
        n = 3
        for j in range(n):
            f0, f1 = j / n, (j + 1) / n
            a = (ea + (eb - ea) * f0, sa + (sb - sa) * f0)
            b = (ea + (eb - ea) * f1, sa + (sb - sa) * f1)
            lean = rnd.uniform(0.08, 0.16)
            h = rnd.uniform(0.06, 0.14)
            b4.plate(k, [(a[0], a[1], 0.02), (b[0], b[1], 0.02), (b[0] + ne * lean, b[1] + ns * lean, h),
                         (a[0] + ne * lean, a[1] + ns * lean, h + rnd.uniform(-0.04, 0.04))], 0.025,
                     ("yellow", "yellow_dirty")[(i + j) % 2], 0.004, "side")
            k.bar((a[0] + ne * lean, a[1] + ns * lean, h), (b[0] + ne * lean, b[1] + ns * lean, h), 0.018,
                  "yellow_bright", 8, "rim")
    # the torn rim sticking up at the back
    k.pipe([(0.5, 0.2, 0.05), (0.52, 0.18, 0.14), (0.5, 0.16, 0.24)], 0.018, "yellow_bright", "spike")
    for e, s in ((0.25, 0.3), (0.78, 0.3), (0.25, 0.72), (0.78, 0.72)):
        k.block(e - 0.05, s - 0.04, 0.0, e + 0.05, s + 0.04, 0.03, "navy", 0.006, "foot")
    port.rubble(k, 0.3, 0.3, 0.75, 0.7, 0.1, ["yellow", "steel_dark", "yellow_bright"], n=8, seed=92,
                size=(0.02, 0.05), u0=0.05)
