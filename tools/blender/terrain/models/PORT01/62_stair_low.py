"""An open steel stair's lower half: four pale treads with dark nosings across the tile, rising toward the
north from a step above the floor to half a level, a post under the top tread's east end."""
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
    b2.stair(k, "n", 0.125, 0.5, legs=[(0.92, 0.1, 0.44)])
