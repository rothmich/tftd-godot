"""The lower half of the west-rising steel stair wrecked (PORT01_69 destroyed): what is left of
its top tread still up on two posts, the next tread gone, torn pieces of the lower two fallen askew to the floor among
scraps of steel."""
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
    b2.stair(k, "w", 0.125, 0.5, legs=[(0.12, 0.46, 0.44), (0.12, 0.92, 0.44)], skip=(2,),
             spans={3: (0.42, 0.96), 1: (0.3, 0.62), 0: (0.04, 0.6)}, sag=[(0, -4.0, 0.0), (1, 12.0, 0.02)], seed=70)
    b2.scraps(k, 0.5, 0.1, 0.95, 0.9, seed=70)
