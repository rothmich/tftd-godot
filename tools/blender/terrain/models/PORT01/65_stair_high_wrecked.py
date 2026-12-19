"""The upper half of the steel stair wrecked (PORT01_64 destroyed): what is left of its top tread on
its post, torn pieces of the treads below hanging askew on a bent and a straight post, the lowest gone, a brace
snapped loose."""
import importlib.util, os

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec2 = importlib.util.spec_from_file_location("port_batch2", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "PORT01", "_batch2.py"))
b2 = importlib.util.module_from_spec(_spec2)
_spec2.loader.exec_module(b2)


def build(k):
    port.materials(k)
    # as the game draws it: the torn treads fallen to about half a level, one on a straight post near the
    # south-east corner, one on a post buckled in from the south edge; the brace hangs down from the standing post
    b2.stair(k, "n", 0.625, 1.0, legs=[(0.93, 0.12, 0.94), (0.8, 0.74, 0.47)], skip=(0,),
             spans={3: (0.4, 0.96), 2: (0.04, 0.57), 1: (0.47, 0.96)}, sag=[(2, 6.0, 0.31), (1, -8.0, 0.25)],
             legs_bent=[(0.4, 0.93, 0.5, -0.36, -0.38)], seed=65)
    k.bar((0.93, 0.12, 0.9), (0.9, 0.55, 0.6), 0.012, "steel_mid", 8, "brace")
    b2.scraps(k, 0.1, 0.6, 0.9, 0.95, seed=65)
