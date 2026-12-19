"""The desk wrecked (PORT02_66 destroyed): its top gone, the legs snapped off low and bent, the runners left
on the floor, pieces of the top beside them."""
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
    b6.desk_frame(k, broken=True)
    for i, (e, s) in enumerate(((0.35, 0.55), (0.6, 0.35), (0.55, 0.7))):
        port.chunk(k, e, s, 0.02, 0.07, ("office", "office_light")[i % 2], 670 + i, 0.25, "top_piece")
