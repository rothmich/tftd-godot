"""The quay's paving blown away: the dark rough seabed concrete under it, broken up, and ragged pieces of the blue slabs
left round its edges, most at the north-west and south-east corners."""
import importlib.util, math, os, random

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_here, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_batch1", os.path.join(_here, "_batch1.py"))
b1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b1)


def ragged_path(rnd, a, b, n, amp):
    """Points from a to b (each (e, s)), each knocked aside of the straight line by up to amp: a broken edge."""
    (ea, sa), (eb, sb) = a, b
    ln = math.hypot(eb - ea, sb - sa)
    ne, ns = -(sb - sa) / ln, (eb - ea) / ln
    pts = []
    for i in range(n + 1):
        t = i / n
        o = 0.0 if i in (0, n) else rnd.uniform(-amp, amp)
        pts.append((min(1.0, max(0.0, ea + (eb - ea) * t + ne * o)), min(1.0, max(0.0, sa + (sb - sa) * t + ns * o))))
    return pts


def remnant(k, pts):
    """A broken piece of the paving left standing at its full height, its broken edge's arris catching the light."""
    # a hair inside the tile's edges, so that its sides never share a plane with the bed's
    pts = [(min(0.996, max(0.004, e)), min(0.996, max(0.004, s))) for e, s in pts]
    k.prism(pts, -port.FLOOR_T + 0.004, 0.0, "quay", 0.006, "slab_left")


def build(k):
    port.materials(k)
    b1.materials(k)
    rnd = random.Random(2)
    port.slab(k, "quay_abyss", top=-0.008)
    b1.gravel(k, port, 2, ("quay_abyss", "quay_deep", "quay_dark", "quay_deep", "quay_joint"), n=200, top=-0.002)
    # what is left of the paving: the slabs' corners at the tile's north-west and south-east (where the game's picture
    # keeps them), a thin broken strip along the north and west edges, a scrap at the south-west corner
    remnant(k, [(0.0, 0.0)] + ragged_path(rnd, (0.34, 0.0), (0.0, 0.3), 6, 0.035))
    remnant(k, [(1.0, 1.0)] + ragged_path(rnd, (0.66, 1.0), (1.0, 0.68), 6, 0.035))
    remnant(k, [(0.37, 0.0), (1.0, 0.0)] + ragged_path(rnd, (1.0, 0.07), (0.37, 0.05), 9, 0.025))
    remnant(k, [(0.0, 0.33), (0.0, 0.86)] + ragged_path(rnd, (0.05, 0.86), (0.04, 0.33), 7, 0.02))
    remnant(k, [(0.0, 0.89), (0.0, 1.0), (0.1, 1.0)] + ragged_path(rnd, (0.1, 1.0), (0.0, 0.89), 3, 0.02)[1:-1])
    remnant(k, [(1.0, 0.1), (1.0, 0.3)] + ragged_path(rnd, (1.0, 0.3), (0.95, 0.1), 3, 0.015)[1:-1])
