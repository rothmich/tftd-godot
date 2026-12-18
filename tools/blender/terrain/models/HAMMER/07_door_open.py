"""The Hammerhead's door, open (map tile (4, 8), a north wall): the pod has gone, leaving its sill along the tile's
north edge, a navy step with a pale tread and the slot the hatch ran in."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location(
    "hammer_hull", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_hull.py"))
hull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hull)


def build(k):
    hull.materials(k)
    t = hull.LIN + 0.02 # the sill reaches from the lining's face to under where the pod stood
    k.block(0.0, 0.0, 0.0, 1.0, t + 0.05, 0.035, "hh_under", 0.004, "sill")
    k.block(0.0, 0.0, 0.035, 1.0, t, 0.05, "ln_pale", 0.003, "tread")
    k.block(0.0, t, 0.0, 1.0, t + 0.012, 0.038, "hh_slot", 0.0, "slot")
    for i in range(8):
        e = (i + 0.5) / 8
        k.ball(e, t * 0.5, 0.05, 0.006, "hh_rib", 0.5, "stud")
