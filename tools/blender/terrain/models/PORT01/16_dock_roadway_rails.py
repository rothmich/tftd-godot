"""The grey-violet roadway with tram rails let into it."""
import importlib.util, os

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(_here, "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)
_spec = importlib.util.spec_from_file_location("port_batch1", os.path.join(_here, "_batch1.py"))
b1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b1)


def build(k):
    port.materials(k)
    b1.materials(k)
    port.slab(k, "tarmac")
    # three rails running a little east of south, and a track crossing them south-west to north-east: lower, so that
    # no faces of the two meet in one plane where they cross
    for c in (0.021, 0.354, 0.6875):
        ab = b1.clip_line((c, 0.0), (1.0, 3.0))
        if ab:
            b1.rail(k, port, *ab)
    b1.rail(k, port, (0.0, 1.0), (1.0, 0.0), dz=-0.0035)
    b1.rail(k, port, (0.485, 0.955), (0.895, 0.545), dz=-0.0035)
