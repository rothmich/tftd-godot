"""A stair tower's open steel frame a level high, the twin of PORT01_66 turned for a stair rising
west: four slim posts, rings of struts at three heights and crossed braces between the lower two."""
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
    b2.post_tower(k, [(0.05, 0.14), (0.98, 0.29), (0.99, 0.8), (0.17, 0.98)])
